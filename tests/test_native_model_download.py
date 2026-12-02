"""Native setup downloads only verified common model parts, atomically."""
import hashlib

import pytest

from core import native_model_download as model
from guenther import model_manager


def fixture(tmp_path, monkeypatch):
    blocks = [b'first model bytes', b'second model bytes']
    sha = lambda value: hashlib.sha256(value).hexdigest()
    monkeypatch.setattr(model, 'CV_MODEL_SHA256', sha(b''.join(blocks)))
    monkeypatch.setattr(model_manager, 'default_models_dir', lambda: tmp_path)
    tag = 'update-42-' + 'a' * 12
    manifest = {'tag': tag, 'model': {'path': model.MODEL_PATH,
        'sha256': sha(b''.join(blocks)), 'size': sum(map(len, blocks)), 'parts': [
            {'url': f'https://github.com/{model.REPOSITORY}/releases/download/{tag}/model-{i:03d}.bin',
             'size': len(value), 'sha256': sha(value)} for i, value in enumerate(blocks, 1)]}}
    return blocks, manifest


@pytest.mark.parametrize('failure', [None, 'corrupt', 'cancel'])
def test_download_is_model_only_and_atomic(tmp_path, monkeypatch, failure):
    blocks, manifest = fixture(tmp_path, monkeypatch)
    dest = tmp_path / model.CV_MODEL_DIRNAME / model.CV_MODEL_FILENAME
    dest.parent.mkdir()
    dest.write_bytes(b'previous model')
    profile = tmp_path / 'profile.json'
    profile.write_text('preserved')
    requested = []
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def iter_content(self, size):
            yield b'x' * len(blocks[len(requested) - 1]) if failure == 'corrupt' else blocks[len(requested) - 1]
    def get(url, **kwargs):
        requested.append(url)
        return Response()
    monkeypatch.setattr(model, '_get', get)
    if failure:
        with pytest.raises((ValueError, RuntimeError)):
            model.download(manifest, cancelled=lambda: failure == 'cancel')
        assert dest.read_bytes() == b'previous model'
    else:
        assert model.download(manifest) == dest
        assert dest.read_bytes() == b''.join(blocks)
        assert requested == [part['url'] for part in manifest['model']['parts']]
    assert profile.read_text() == 'preserved'
    assert not list(dest.parent.glob('*.part'))


def test_foreign_program_url_rejected_before_download(tmp_path, monkeypatch):
    _, manifest = fixture(tmp_path, monkeypatch)
    manifest['model']['parts'][0]['url'] = 'https://github.com/evil/releases/app-001.bin'
    monkeypatch.setattr(model, '_get', lambda *a, **k: pytest.fail('invalid model initiated a download'))
    with pytest.raises(ValueError, match='invalid_model_part'):
        model.download(manifest)


def test_native_activation_uses_hardware_setup_catalog(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from guenther import setup_models
    from tests.test_setup_hr_approval import approval
    monkeypatch.setattr(model, 'validate', lambda manifest: {})
    # Automatic choice: fits AND measured peak AND HR approval (test fixtures only).
    monkeypatch.setattr(setup_models, 'inspect_setup_device', lambda: SimpleNamespace(
        model_id='qwen3-8b-gsq', fits={'qwen3-8b-gsq': True}, peak_unverified={'qwen3-8b-gsq': False}))
    monkeypatch.setattr(setup_models, 'HR_APPROVAL', {'qwen3-8b-gsq': approval('qwen3-8b-gsq')})
    selected = []
    def install(identifier, *, cancelled, progress):
        selected.append(identifier)
        progress(SimpleNamespace(bytes_done=100, bytes_total=100))
        return tmp_path / 'synthetic.gguf'
    monkeypatch.setattr(setup_models, 'install_recommended_model', install)
    progress = []
    result = model.install_and_activate({}, progress=lambda done, total: progress.append((done, total)))
    assert selected == ['qwen3-8b-gsq']
    assert result == tmp_path / 'synthetic.gguf'
    assert progress[0][0] < progress[0][1]
    assert progress[-1][0] == progress[-1][1]


class _Resp:
    """Fake streamed response; ``drop_after`` raises a connection error mid-body."""

    def __init__(self, body, status=200, content_range='', drop_after=None):
        self.body, self.status_code = body, status
        self.headers = {'Content-Range': content_range} if content_range else {}
        self.drop_after = drop_after

    def __enter__(self): return self
    def __exit__(self, *args): return False

    def iter_content(self, size):
        if self.drop_after is None:
            yield self.body
            return
        yield self.body[:self.drop_after]
        raise ConnectionError('connection dropped')


def _range_server(blocks, manifest, *, drops=(), ignore_range=False):
    urls = [part['url'] for part in manifest['model']['parts']]
    calls = []
    dropped = set()

    def get(url, stream=False, headers=None):
        index = urls.index(url)
        rng = (headers or {}).get('Range')
        calls.append((index, rng))
        body = blocks[index]
        if rng and not ignore_range:
            offset = int(rng.split('=')[1].rstrip('-'))
            return _Resp(body[offset:], 206, f'bytes {offset}-{len(body) - 1}/{len(body)}')
        if index in drops and index not in dropped:
            dropped.add(index)
            return _Resp(body, drop_after=5)
        return _Resp(body)
    return get, calls


def test_connection_drop_resumes_with_range(tmp_path, monkeypatch):
    blocks, manifest = fixture(tmp_path, monkeypatch)
    get, calls = _range_server(blocks, manifest, drops={1})
    monkeypatch.setattr(model, '_get', get)
    dest = model.download(manifest)
    assert dest.read_bytes() == b''.join(blocks)
    assert calls == [(0, None), (1, None), (1, 'bytes=5-')]
    assert not list(dest.parent.glob('*.part'))


def test_cancel_keeps_finished_part_for_next_start(tmp_path, monkeypatch):
    blocks, manifest = fixture(tmp_path, monkeypatch)
    get, calls = _range_server(blocks, manifest)
    monkeypatch.setattr(model, '_get', get)
    seen = []

    def cancel():
        seen.append(1)
        return len(calls) == 2  # cancel as soon as the second part starts
    with pytest.raises(RuntimeError, match='cancelled'):
        model.download(manifest, cancelled=cancel)
    dest_dir = tmp_path / model.CV_MODEL_DIRNAME
    assert [p.stat().st_size for p in dest_dir.glob('*.part')] == [len(blocks[0])]
    calls.clear()
    dest = model.download(manifest)
    assert dest.read_bytes() == b''.join(blocks)
    assert calls == [(1, None)]  # the verified first part is not downloaded again


def test_server_ignoring_range_rewrites_the_part(tmp_path, monkeypatch):
    blocks, manifest = fixture(tmp_path, monkeypatch)
    get, calls = _range_server(blocks, manifest, drops={0}, ignore_range=True)
    monkeypatch.setattr(model, '_get', get)
    dest = model.download(manifest)
    assert dest.read_bytes() == b''.join(blocks)
    assert calls == [(0, None), (0, 'bytes=5-'), (1, None)]


def test_corrupt_kept_part_is_dropped_not_trusted(tmp_path, monkeypatch):
    blocks, manifest = fixture(tmp_path, monkeypatch)
    dest_dir = tmp_path / model.CV_MODEL_DIRNAME
    dest_dir.mkdir()
    stale = dest_dir / f".model-{manifest['model']['sha256'][:16]}.part"
    stale.write_bytes(b'y' * len(blocks[0]))
    get, calls = _range_server(blocks, manifest)
    monkeypatch.setattr(model, '_get', get)
    assert model.download(manifest).read_bytes() == b''.join(blocks)
    assert calls[0] == (0, None)
