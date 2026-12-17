"""Verified common GGUF download into native user data; never downloads apps."""
from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path

from core.app_updates import MODEL_PATH, REPOSITORY, _get
from core.cv_llm_runtime import (
    CV_MODEL_DIRNAME,
    CV_MODEL_FILENAME,
    CV_MODEL_SHA256,
    resolve_cv_model_path,
)


def available() -> bool:
    return resolve_cv_model_path() is not None


def validate(manifest: dict) -> dict:
    tag = manifest.get('tag', '')
    if not re.fullmatch(r'update-[0-9]+-[a-f0-9]{12}', tag):
        raise ValueError('invalid_model_release')
    model = manifest.get('model', {})
    if (model.get('path') != MODEL_PATH or model.get('sha256') != CV_MODEL_SHA256
            or type(model.get('size')) is not int or not 0 < model['size'] <= 8_000_000_000):
        raise ValueError('invalid_model_component')
    parts = model.get('parts', [])
    if not isinstance(parts, list) or not 1 <= len(parts) <= 8:
        raise ValueError('invalid_model_parts')
    for index, part in enumerate(parts, 1):
        url = f'https://github.com/{REPOSITORY}/releases/download/{tag}/model-{index:03d}.bin'
        if (part.get('url') != url or type(part.get('size')) is not int
                or not 0 < part['size'] <= 1_000_000_000
                or not re.fullmatch(r'[a-f0-9]{64}', str(part.get('sha256', '')))):
            raise ValueError('invalid_model_part')
    if sum(part['size'] for part in parts) != model['size']:
        raise ValueError('invalid_model_sizes')
    return model


# Connection drops per part before the download gives up (the .part stays for later).
PART_ATTEMPTS = 3
_BLOCK = 1024 * 1024


def _hash_range(path: Path, start: int, size: int) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as f:
        f.seek(start)
        left = size
        while left:
            block = f.read(min(_BLOCK, left))
            if not block:
                break
            digest.update(block)
            left -= len(block)
    return digest.hexdigest()


def _verified_prefix(path: Path, parts: list[dict], have: int) -> tuple[int, int]:
    """Return (index of first part to fetch, byte offset where it starts) for a kept .part."""
    start = 0
    for index, part in enumerate(parts):
        if start + part['size'] > have or _hash_range(path, start, part['size']) != part['sha256']:
            return index, start
        start += part['size']
    return len(parts), start


def _fetch_part(part: dict, path: Path, start: int, *, cancelled, progress, total: int) -> None:
    """Append one part at ``start``; resume with Range after a connection drop."""
    for attempt in range(PART_ATTEMPTS):
        have = path.stat().st_size - start
        if have == part['size']:
            break
        headers = {'Range': f'bytes={have}-'} if have else None
        try:
            with _get(part['url'], stream=True, headers=headers) as response:
                status = getattr(response, 'status_code', 200)
                content_range = str(getattr(response, 'headers', {}).get('Content-Range', ''))
                if have and not (status == 206 and content_range.startswith(f'bytes {have}-')):
                    have = 0  # server ignored Range: rewrite this part from its start
                with path.open('r+b') as out:
                    out.seek(start + have)
                    out.truncate()
                    for block in response.iter_content(_BLOCK):
                        if cancelled():
                            raise RuntimeError('model_download_cancelled')
                        have += len(block)
                        if have > part['size']:
                            raise ValueError('model_size_mismatch')
                        out.write(block)
                        progress(start + have, total)
        except OSError:  # requests errors are OSError too (connection drop, TLS EOF)
            if attempt == PART_ATTEMPTS - 1:
                raise
    if path.stat().st_size - start != part['size'] or _hash_range(path, start, part['size']) != part['sha256']:
        with path.open('r+b') as out:
            out.truncate(start)
        raise ValueError('model_part_integrity_failed')


def download(manifest: dict, *, cancelled=lambda: False, progress=lambda done, total: None) -> Path:
    """Download all parts into one stable .part file and replace the model only after the full hash.

    Cancel or a connection drop keeps the .part: the next call verifies finished
    parts on disk and continues the open part with an HTTP Range request.
    """
    from core.model_manager import default_models_dir
    model = validate(manifest)
    dest = default_models_dir() / CV_MODEL_DIRNAME / CV_MODEL_FILENAME
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.parent / f'.model-{model["sha256"][:16]}.part'
    if dest.is_symlink() or temp.is_symlink():
        raise ValueError('unsafe_model_target')
    have = temp.stat().st_size if temp.is_file() else 0
    if have > model['size']:
        temp.unlink()
        have = 0
    if shutil.disk_usage(dest.parent).free < model['size'] - have + 100_000_000:
        raise OSError('insufficient_model_space')
    temp.touch()
    try:
        first, start = _verified_prefix(temp, model['parts'], have)
        if first < len(model['parts']) and have >= start + model['parts'][first]['size']:
            with temp.open('r+b') as out:
                out.truncate(start)
        progress(min(have, model['size']), model['size'])
        for part in model['parts'][first:]:
            _fetch_part(part, temp, start, cancelled=cancelled, progress=progress, total=model['size'])
            start += part['size']
        if start != model['size'] or _hash_range(temp, 0, model['size']) != model['sha256']:
            temp.unlink(missing_ok=True)
            raise ValueError('model_integrity_failed')
        temp.replace(dest)
        return dest
    finally:
        if temp.is_file() and temp.stat().st_size == 0:
            temp.unlink(missing_ok=True)


def install_and_activate(manifest: dict, *, model_id: str | None = None,
                         cancelled=lambda: False, progress=lambda done, total: None) -> Path:
    """Use the same resumable installer and isolated probe as first-run setup.

    Without ``model_id`` the choice is automatic and uses the wizard's
    preselection gate (``setup_models.automatic_model_id`` →
    ``preselection_eligible``: fits AND attested peak AND HR approval). If
    the recommended model is not eligible there is no automatic choice
    (``model_choice_required``). An explicit ``model_id`` (user selection)
    installs any catalog model that fits this device.
    """
    from core import model_catalog as setup_models
    from core.model_catalog import SETUP_MODEL_CATALOG
    validate(manifest)
    recommendation = setup_models.inspect_setup_device()
    if model_id is not None:
        fits = getattr(recommendation, "fits", None)
        if model_id not in SETUP_MODEL_CATALOG or not isinstance(fits, dict) or fits.get(model_id) is not True:
            raise ValueError("model_not_selectable")
    elif recommendation.model_id is None:
        raise RuntimeError("no_model_fits_available_hardware")
    else:
        model_id = setup_models.automatic_model_id(recommendation)
        if model_id is None:
            raise RuntimeError("model_choice_required")
    total_expected = SETUP_MODEL_CATALOG[model_id]["approx_bytes"]
    def report(value):
        done = getattr(value, "bytes_done", 0)
        total = getattr(value, "bytes_total", 0) or total_expected
        progress(min(done, total * .99), total)
    path = setup_models.install_recommended_model(model_id, cancelled=cancelled, progress=report)
    progress(total_expected, total_expected)
    return path
