"""The UI font (Inter, SIL OFL 1.1) ships with the program, loads offline and is packaged with its license."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_font_and_license_are_in_the_repo_and_package_list():
    import importlib.util

    spec = importlib.util.spec_from_file_location("kk_content_policy_font", ROOT / "packaging" / "kk_content_policy.py")
    policy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(policy)
    assert ("assets/fonts", "assets/fonts") in policy.ALLOWED_DATAS
    assert (ROOT / "assets/fonts/InterVariable.ttf").stat().st_size > 500_000


def test_font_loads(qapp):
    from desktop.design_system.fonts import load_bundled_fonts
    from desktop.design_system.tokens import TypographyTokens

    families = load_bundled_fonts()
    assert families == ["Inter Variable"]
    assert TypographyTokens().font_family.startswith('"Inter Variable"')
    assert "Open Font License" in (ROOT / "assets/fonts/OFL-1.1-Inter.txt").read_text(encoding="utf-8")
