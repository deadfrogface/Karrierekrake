import pytest

from scripts.build_msix import msix_version, render_manifest


def test_version():
    assert msix_version("1.0-alpha") == "1.0.0.0"
    assert msix_version("2.3.4") == "2.3.4.0"


def test_manifest_renders():
    xml = render_manifest("DFF.Karrierekrake", "CN=Test & Co", "1.0-alpha", "Karrierekrake", "DFF")
    assert 'Name="DFF.Karrierekrake"' in xml and "CN=Test &amp; Co" in xml and "${" not in xml


def test_rejects_bad_input():
    with pytest.raises(SystemExit):
        render_manifest("x", "CN=a", "1.0", "K", "D")
    with pytest.raises(SystemExit):
        render_manifest("DFF.Karrierekrake", "a", "1.0", "K", "D")
