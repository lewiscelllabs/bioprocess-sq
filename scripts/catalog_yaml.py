"""Safe YAML parsing for catalog files and review snapshots."""

import yaml


SafeLoader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def safe_load(source):
    """Construct only standard YAML types, using LibYAML when available."""
    return yaml.load(source, Loader=SafeLoader)
