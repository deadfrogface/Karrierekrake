"""Config YAML is read with a SafeLoader: Python object tags never run."""
import pytest
import yaml

from core import config


def test_config_loader_is_safe():
    assert issubclass(config._SafeLoader, yaml.SafeLoader) or config._SafeLoader.__name__ == "CSafeLoader"


def test_python_tags_are_rejected(tmp_path):
    bad = tmp_path / "settings.yaml"
    bad.write_text("x: !!python/object/apply:os.system ['echo boom']\n", encoding="utf-8")
    with pytest.raises(yaml.YAMLError):
        config._load_yaml(bad)


def test_plain_mapping_loads(tmp_path):
    good = tmp_path / "settings.yaml"
    good.write_text("search:\n  radius_km: 25\n", encoding="utf-8")
    assert config._load_yaml(good) == {"search": {"radius_km": 25}}
