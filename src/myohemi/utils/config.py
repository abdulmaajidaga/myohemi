"""
Centralised configuration loader.

Paths in config/settings.yaml are relative to the repository root, which is
located by walking up from this file until pyproject.toml is found. That keeps
scripts working regardless of the directory they are invoked from.
"""
import os
import yaml

_config = None
_project_root = None

_ROOT_MARKER = "pyproject.toml"


def get_project_root():
    """Absolute path to the repository root (the directory holding pyproject.toml)."""
    global _project_root
    if _project_root is None:
        d = os.path.dirname(os.path.abspath(__file__))
        while True:
            if os.path.exists(os.path.join(d, _ROOT_MARKER)):
                _project_root = d
                break
            parent = os.path.dirname(d)
            if parent == d:
                raise RuntimeError(
                    "Could not locate %s above %s" % (_ROOT_MARKER, __file__)
                )
            d = parent
    return _project_root


def model_dir():
    """Absolute path to the bundled MuJoCo models, independent of settings.yaml."""
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")


def load_config():
    """Load and return the full config dictionary from settings.yaml."""
    global _config
    if _config is None:
        config_path = os.path.join(get_project_root(), "config", "settings.yaml")
        with open(config_path, "r") as f:
            _config = yaml.safe_load(f)
    return _config


def get_path(key):
    """
    Get an absolute path from the config's paths section.

    Usage:
        model_path = get_path("mujoco_arm_model")
    """
    cfg = load_config()
    relative = cfg["paths"][key]
    return os.path.join(get_project_root(), relative)


def get(section, key=None, default=None):
    """
    Get a config value from any section.

    Usage:
        data_rate = get("pipeline", "data_rate")
        val = get("ik_solver", "max_iterations", default=100)
    """
    cfg = load_config()
    if key is None:
        return cfg.get(section, default)
    section_data = cfg.get(section)
    if section_data is None:
        return default
    return section_data.get(key, default)
