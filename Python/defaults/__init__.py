import os
import yaml

class DefaultsLoader:
    _cache = None
    _values_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "defaults.yaml"
    )

    @classmethod
    def _load_values(cls):
        if cls._cache is None:
            path = os.path.abspath(cls._values_path)
            if not os.path.exists(path):
                raise FileNotFoundError(f"defaults.yaml not found at {path}")
            with open(path, "r") as f:
                cls._cache = yaml.safe_load(f)
        return cls._cache

    @classmethod
    def get_defaults(cls, category, component):
        values = cls._load_values()
        return values.get(category, {}).get(component, None)

    @classmethod
    def get_all_for_category(cls, category):
        values = cls._load_values()
        return values.get(category, {})

    @classmethod
    def clear_cache(cls):
        cls._cache = None
