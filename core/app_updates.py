"""Public GitHub release updates; data directories are never installation targets."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlparse
import zipfile

REPOSITORY = 'deadfrogface/Karrierekrake'
API = f'https://api.github.com/repos/{REPOSITORY}/releases/latest'
PROTOCOL = 1
CURRENT = 'update-current.json'
MODEL_PATH = 'models/qwen3.5-4b/Qwen3.5-4B-Q4_K_M.gguf'
TARGETS = {'app': 'Karrierekrake.exe', 'model': MODEL_PATH}
MAX_BYTES = {'app': 2_000_000_000, 'model': 8_000_000_000}
# The program is a folder (onedir): the 'app' component is a ZIP with exactly these two top-level entries, which
# the installer replaces as a whole. TARGETS['app'] only marks where the installed program lives.
APP_ARCHIVE = 'app.zip'
APP_ITEMS = ('Karrierekrake.exe', '_internal')
MAX_UNPACKED = 4_000_000_000


def staged_name(name: str, item: dict) -> str:
    return APP_ARCHIVE if name == 'app' else item['path']


def verify_app_archive(path: Path) -> None:
    """Refuse an app archive with unexpected, unsafe or oversized content before it reaches the installer."""
    total = 0
    with zipfile.ZipFile(path) as archive:
        names = set()
        for info in archive.infolist():
            name = info.filename
            parts = PurePosixPath(name).parts
            if (not parts or name.startswith(('/', '\\')) or '\\' in name or '..' in parts or ':' in parts[0]
                    or ((info.external_attr >> 16) & 0o170000) == 0o120000):
                raise ValueError('unsafe_app_archive_member')
            if parts[0] not in APP_ITEMS or (parts[0] == 'Karrierekrake.exe' and len(parts) > 1):
                raise ValueError('unexpected_app_archive_member')
            total += info.file_size
            names.add(name)
        if 'Karrierekrake.exe' not in names or not any(n.startswith('_internal/') for n in names) or total > MAX_UNPACKED:
            raise ValueError('invalid_app_archive')


def installed_app_bytes(root: Path) -> int:
    size = 0
    for item in APP_ITEMS:
        base = root / item
        if base.is_file():
            size += base.stat().st_size
        elif base.is_dir():
            size += sum(f.stat().st_size for f in base.rglob('*') if f.is_file())
    return size


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def install_root() -> Path:
    return Path(sys.executable).resolve().parent


def read_current(root: Path) -> dict:
    try:
        return json.loads((root / CURRENT).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def validate_manifest(value: dict, tag: str) -> dict:
    if not isinstance(value, dict) or value.get('protocol') != PROTOCOL:
        raise ValueError('unsupported_update_protocol')
    if value.get('target', 'windows-x86_64') != 'windows-x86_64':
        raise ValueError('wrong_update_platform')
    if not re.fullmatch(r'update-[0-9]+-[a-f0-9]{12}', tag):
        raise ValueError('invalid_release_tag')
    if value.get('tag') != tag or type(value.get('sequence')) is not int or value['sequence'] <= 0:
        raise ValueError('invalid_release_version')
    if set(value.get('components', {})) != set(TARGETS):
        raise ValueError('invalid_update_components')
    for name, component in value['components'].items():
        if not isinstance(component, dict):
            raise ValueError('invalid_update_component')
        if component.get('path') != TARGETS[name]:
            raise ValueError('invalid_update_target')
        parts = component.get('parts')
        if not isinstance(parts, list) or not 1 <= len(parts) <= 8:
            raise ValueError('invalid_update_parts')
        for index, part in enumerate(parts, 1):
            asset = f'{name}-{index:03d}.bin'
            expected = f'https://github.com/{REPOSITORY}/releases/download/{tag}/{asset}'
            if part.get('url') != expected or type(part.get('size')) is not int or not 0 < part['size'] <= 1_000_000_000:
                raise ValueError('invalid_update_part')
            if not re.fullmatch(r'[a-f0-9]{64}', str(part.get('sha256', ''))):
                raise ValueError('invalid_update_part_digest')
        if sum(part['size'] for part in parts) != component.get('size'):
            raise ValueError('invalid_update_part_sizes')
        if not re.fullmatch(r'[a-f0-9]{64}', str(component.get('sha256', ''))):
            raise ValueError('invalid_update_digest')
        if type(component.get('size')) is not int or not 0 < component['size'] <= MAX_BYTES[name]:
            raise ValueError('invalid_update_size')
    return value


def failure_code(error: Exception) -> str:
    """Expose a useful stable cause, never exception text containing user paths."""
    known = {
        'insufficient_update_space', 'unsafe_install_target',
        'installed_component_modified', 'update_part_integrity_failed',
        'update_integrity_failed', 'update_size_mismatch', 'update_cancelled',
        'managed_install_required', 'insecure_update_redirect',
        'update_downgrade_refused', 'partial_cross_version_update',
        # Native model download (core.native_model_download.install_and_activate):
        # no automatic choice without fit + attested peak + HR approval.
        'model_choice_required', 'no_model_fits_available_hardware',
        'model_not_selectable',
    }
    if isinstance(error, (ValueError, RuntimeError, OSError)) and str(error) in known:
        return str(error)
    # requests loads with the first download; an error from it means it is already imported.
    requests = sys.modules.get('requests')
    if requests is None:
        pass
    elif isinstance(error, requests.HTTPError) and error.response is not None:
        return f'http_{error.response.status_code}'
    elif isinstance(error, requests.Timeout):
        return 'connection_timeout'
    elif isinstance(error, requests.exceptions.SSLError):
        return 'tls_failed'
    elif isinstance(error, requests.exceptions.ChunkedEncodingError):
        return 'connection_interrupted'
    elif isinstance(error, requests.ConnectionError):
        return 'connection_failed'
    if isinstance(error, PermissionError):
        return 'write_permission_denied'
    if isinstance(error, OSError) and error.errno == 28:
        return 'insufficient_update_space'
    return 'update_failed'


def _get(url: str, *, stream=False, headers: dict | None = None):
    # No credentials, proxies still follow the user's requests/Windows setup.
    # Every REST API URL needs the JSON Accept; octet-stream gets HTTP 415
    # (the native updater's release list is not API). ``headers`` only adds
    # Range for resumed model downloads.
    import requests

    api = urlparse(url).hostname == 'api.github.com'
    response = requests.get(url, timeout=(5, 20), stream=stream,
                            headers={'Accept': 'application/vnd.github+json' if api else 'application/octet-stream',
                                     'User-Agent': 'Karrierekrake-Updater/1', **(headers or {})})
    response.raise_for_status()
    if urlparse(response.url).scheme != 'https':
        response.close()
        raise ValueError('insecure_update_redirect')
    return response


def _json(url: str) -> dict:
    with _get(url, stream=True) as response:
        body = bytearray()
        for block in response.iter_content(65536):
            body.extend(block)
            if len(body) > 1_000_000:
                raise ValueError('update_metadata_too_large')
        return json.loads(body)


def check_for_update(root: Path | None = None) -> dict | None:
    root = root or install_root()
    if not (root / CURRENT).is_file():
        return None  # Source checkouts and old standalone builds do not self-modify.
    installed = read_current(root)
    validate_manifest(installed, installed.get('tag', ''))
    import requests

    try:
        release = _json(API)
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 404:
            return None
        raise
    if release.get('draft') or release.get('prerelease'):
        return None
    tag = release.get('tag_name', '')
    expected = f'https://github.com/{REPOSITORY}/releases/download/{tag}/update-manifest.json'
    if not any(a.get('browser_download_url') == expected for a in release.get('assets', [])):
        return None
    manifest = validate_manifest(_json(expected), tag)
    return manifest if manifest['sequence'] > installed['sequence'] else None


def changed_components(manifest: dict, root: Path) -> list[str]:
    from guenther.setup_models import selected_model_path
    selected = selected_model_path() is not None
    current = read_current(root).get('components', {})
    return [name for name, item in manifest['components'].items()
            if not (name == 'model' and selected)
            and (current.get(name, {}).get('sha256') != item['sha256'] or not (root / item['path']).is_file())]


def bootstrap_manifest(root: Path | None = None) -> dict:
    """Return the installed manifest when it can bootstrap a missing model.

    The public setup intentionally omits the large GGUF.  Therefore a fresh
    install must be able to stage the model component from its *current*
    manifest without waiting for a newer release.
    """
    root = root or install_root()
    manifest = read_current(root)
    tag = str(manifest.get('tag', ''))
    validate_manifest(manifest, tag)
    if (root / MODEL_PATH).is_file():
        raise ValueError('model_already_installed')
    return manifest


def stage_update(manifest: dict, root: Path | None = None, *, cancelled=lambda: False, progress=lambda done, total: None, only_components: set[str] | None = None) -> Path:
    root = (root or install_root()).resolve()
    validate_manifest(manifest, manifest.get('tag', ''))
    if not (root / CURRENT).is_file():
        raise ValueError('managed_install_required')
    installed = read_current(root)
    validate_manifest(installed, installed.get('tag', ''))
    if manifest['sequence'] < installed['sequence']:
        raise ValueError('update_downgrade_refused')
    if only_components is not None and set(only_components) - set(TARGETS):
        raise ValueError('invalid_component_selection')
    # Initial model setup always uses the installed release's model bytes,
    # even if a newer application release is already discoverable.
    if only_components == {'model'} and not (root / MODEL_PATH).is_file():
        manifest = bootstrap_manifest(root)
    elif only_components is not None and manifest['sequence'] > installed['sequence'] and set(only_components) != set(TARGETS):
        raise ValueError('partial_cross_version_update')
    # Fail before downloading if the user cannot write the installation folder.
    with tempfile.TemporaryFile(dir=root):
        pass
    for relative in [*TARGETS.values(), APP_ITEMS[1], CURRENT]:
        target = root / relative
        if not target.resolve().is_relative_to(root) or any(p.is_symlink() for p in [target, *target.parents] if p != root):
            raise ValueError('unsafe_install_target')
    stage = Path(tempfile.mkdtemp(prefix='.kk-update-', dir=root))
    try:
        changed = changed_components(manifest, root)
        if only_components is not None:
            unknown = set(only_components) - set(TARGETS)
            if unknown:
                raise ValueError('invalid_component_selection')
            changed = [name for name in changed if name in only_components]
        if not changed:
            raise ValueError('no_components_to_install')
        # Same-release component staging keeps the installed manifest unchanged.
        partial = only_components is not None and manifest['sequence'] == installed['sequence']
        required = sum(manifest['components'][n]['size'] for n in changed)
        backup_bytes = sum(installed_app_bytes(root) if n == 'app' else (root / TARGETS[n]).stat().st_size
                           for n in changed if (root / TARGETS[n]).is_file())
        if shutil.disk_usage(root).free < required + backup_bytes + 100_000_000:
            raise OSError('insufficient_update_space')
        downloaded = 0
        for name in changed:
            item = manifest['components'][name]
            target = stage / staged_name(name, item)
            target.parent.mkdir(parents=True, exist_ok=True)
            size = 0
            with target.open('wb') as out:
                for part in item['parts']:
                    part_hash = hashlib.sha256()
                    part_size = 0
                    with _get(part['url'], stream=True) as response:
                        for block in response.iter_content(1024 * 1024):
                            if cancelled():
                                raise RuntimeError("update_cancelled")
                            size += len(block)
                            part_size += len(block)
                            if size > item['size'] or part_size > part['size']:
                                raise ValueError('update_size_mismatch')
                            part_hash.update(block)
                            out.write(block)
                            downloaded += len(block)
                            progress(downloaded, required)
                    if part_size != part['size'] or part_hash.hexdigest() != part['sha256']:
                        raise ValueError('update_part_integrity_failed')
            if size != item['size'] or digest(target) != item['sha256']:
                raise ValueError('update_integrity_failed')
            if name == 'app':
                verify_app_archive(target)
        # Every retained component must still match. No model download on UI changes.
        for name in set(TARGETS) - set(changed):
            from guenther.setup_models import selected_model_path
            if name == 'model' and selected_model_path() is not None:
                continue  # Setup models are independently verified and live in user data.
            retained = root / TARGETS[name]
            # A bootstrap install deliberately starts without the model.  Other
            # retained components must still be present and match exactly.
            if name == 'model' and not retained.is_file():
                continue
            if name == 'app':
                # The component hash is that of the archive; the installed folder is checked by its entry point.
                if not retained.is_file() or not (root / APP_ITEMS[1]).is_dir():
                    raise ValueError('installed_component_modified')
                continue
            if not retained.is_file() or digest(retained) != manifest['components'][name]['sha256']:
                raise ValueError('installed_component_modified')
        (stage / CURRENT).write_text(json.dumps(installed if partial else manifest), encoding='utf-8')
        staged = {n: staged_name(n, manifest['components'][n]) for n in changed}
        plan = {'root': str(root), 'files': [staged[n] for n in changed] + [CURRENT],
                'hashes': {staged[n]: manifest['components'][n]['sha256'] for n in changed},
                'archives': [staged[n] for n in changed if n == 'app']}
        (stage / 'plan.json').write_text(json.dumps(plan), encoding='utf-8')
        return stage
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


# Fixed helper, never downloaded from a release. Wait for normal GUI shutdown.
HELPER = r'''
param([string]$Stage, [int]$ParentId)
$ErrorActionPreference = 'Stop'
# A pwsh -> Python -> powershell.exe launch can inherit incompatible PS7
# modules. This fixed helper only needs modules shipped with its own shell.
$env:PSModulePath = Join-Path $PSHOME 'Modules'
# Start the restarted application from a clean environment, independent of the process that is ending.
$env:PYINSTALLER_RESET_ENVIRONMENT = '1'
$plan = Get-Content -LiteralPath (Join-Path $Stage 'plan.json') -Raw | ConvertFrom-Json
$root = $plan.root
$backup = Join-Path $Stage 'backup'
New-Item -ItemType Directory -Path $backup -Force | Out-Null
Wait-Process -Id $ParentId -ErrorAction SilentlyContinue
$done = @()
try {
  foreach ($rel in $plan.files) {
    $source = Join-Path $Stage $rel
    $dest = Join-Path $root $rel
    $old = Join-Path $backup $rel
    if ($rel -ne 'update-current.json') {
      $expected = $plan.hashes.PSObject.Properties[$rel].Value
      if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLower() -ne $expected) { throw 'Integrity failure' }
    }
    if ($plan.archives -contains $rel) {
      # The program folder: unpack, then move the old entries aside and the new ones in. Same volume, so these are renames.
      Add-Type -AssemblyName System.IO.Compression.FileSystem
      $fresh = Join-Path $Stage 'app-new'
      [System.IO.Compression.ZipFile]::ExtractToDirectory($source, $fresh)
      foreach ($item in @('Karrierekrake.exe', '_internal')) {
        $target = Join-Path $root $item
        $aside = Join-Path $backup $item
        $had = Test-Path -LiteralPath $target
        if ($had) { Move-Item -LiteralPath $target -Destination $aside -Force }
        $done += @{ dest=$target; old=$aside; existed=$had; moved=$true }
        Move-Item -LiteralPath (Join-Path $fresh $item) -Destination $target -Force
      }
      continue
    }
    New-Item -ItemType Directory -Path (Split-Path $dest) -Force | Out-Null
    New-Item -ItemType Directory -Path (Split-Path $old) -Force | Out-Null
    $existed = Test-Path -LiteralPath $dest
    if ($existed) { Copy-Item -LiteralPath $dest -Destination $old -Force }
    $done += @{ dest=$dest; old=$old; existed=$existed; moved=$false }
    Copy-Item -LiteralPath $source -Destination $dest -Force
  }
  if (Test-Path -LiteralPath (Join-Path $root 'update-error.txt')) { Remove-Item -LiteralPath (Join-Path $root 'update-error.txt') -Force -ErrorAction SilentlyContinue }
  Start-Process -FilePath (Join-Path $root 'Karrierekrake.exe') -WorkingDirectory $root
  Remove-Item -LiteralPath $Stage -Recurse -Force -ErrorAction SilentlyContinue
} catch {
  # Emit only the stable error identifier, never paths or downloaded contents.
  Write-Warning ('Update rollback: ' + $_.FullyQualifiedErrorId)
  [array]::Reverse($done)
  foreach ($entry in $done) {
    if ($entry.moved) {
      if (Test-Path -LiteralPath $entry.dest) { Remove-Item -LiteralPath $entry.dest -Recurse -Force -ErrorAction SilentlyContinue }
      if ($entry.existed) { Move-Item -LiteralPath $entry.old -Destination $entry.dest -Force }
    }
    elseif ($entry.existed) { Copy-Item -LiteralPath $entry.old -Destination $entry.dest -Force }
    elseif (Test-Path -LiteralPath $entry.dest) { Remove-Item -LiteralPath $entry.dest -Force }
  }
  'Update fehlgeschlagen. Die vorherige Version wurde wiederhergestellt.' | Set-Content -LiteralPath (Join-Path $root 'update-error.txt')
  Start-Process -FilePath (Join-Path $root 'Karrierekrake.exe') -WorkingDirectory $root
}
'''


def launch_installer(stage: Path) -> None:
    if sys.platform != 'win32' or not getattr(sys, 'frozen', False):
        raise RuntimeError('windows_release_required')
    helper = stage / 'install.ps1'
    helper.write_text(HELPER, encoding='utf-8-sig')
    powershell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    env = os.environ.copy()
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    subprocess.Popen([str(powershell), '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                      '-File', str(helper), '-Stage', str(stage), '-ParentId', str(os.getpid())],
                     creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True, env=env)


def __getattr__(name: str):
    # ``requests`` (about 0.3 s with urllib3 and charset detection) loads on the first download, not with Settings.
    if name == 'requests':
        import requests

        return requests
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
