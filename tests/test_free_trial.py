"""Gratis-Test: 3 abgeschickte Bewerbungen, nur wenn der Verkauf aktiv ist."""
import pytest

from core.commercial import trial


@pytest.fixture
def selling(monkeypatch):
    state = {"sales": True, "full": False}
    monkeypatch.setattr("core.commercial.release_policy.load_policy", lambda: {"sales_enabled": state["sales"]})
    monkeypatch.setattr("core.commercial.license_file.feature_allowed",
                        lambda feature: state["full"] and feature == trial.FULL_VERSION_FEATURE)
    return state


def test_three_applications_then_stop(tmp_path, selling):
    path = tmp_path / "trial.json"
    for job in ("a", "b", "c"):
        assert trial.application_allowed(job, path=path)
        trial.record_application(job, path=path)
    assert not trial.application_allowed("d", path=path)
    assert trial.application_allowed("b", path=path)  # retry of a counted job stays allowed
    assert trial.status(path=path).left == 0


def test_counting_is_idempotent_and_without_job_ids(tmp_path, selling):
    path = tmp_path / "trial.json"
    trial.record_application("https://firma.example/job/123", path=path)
    trial.record_application("https://firma.example/job/123", path=path)
    assert trial.status(path=path).used == 1
    assert "firma.example" not in path.read_text(encoding="utf-8")


def test_no_limit_while_sales_are_off(tmp_path, selling):
    selling["sales"] = False
    path = tmp_path / "trial.json"
    for job in "abcdef":
        trial.record_application(job, path=path)
    assert trial.application_allowed("z", path=path)
    assert not path.exists()
    assert trial.status(path=path).active is False


def test_full_version_lifts_the_limit(tmp_path, selling):
    path = tmp_path / "trial.json"
    for job in "abc":
        trial.record_application(job, path=path)
    selling["full"] = True
    assert trial.application_allowed("d", path=path)


def test_broken_policy_never_blocks(tmp_path, monkeypatch):
    def broken():
        raise ValueError("invalid_commercial_policy")
    monkeypatch.setattr("core.commercial.release_policy.load_policy", broken)
    assert trial.application_allowed("x", path=tmp_path / "t.json")


def test_shipped_policy_has_sales_off_so_alpha_is_unlimited():
    from core.commercial.release_policy import load_policy
    assert load_policy()["sales_enabled"] is False
    assert trial.status().active is False
