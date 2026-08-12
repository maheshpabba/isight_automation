"""
Base class for all Intersight classes with centralized proxy management.
"""

import os
import re
import json
import logging
from .proxy_manager import get_intersight_client

# Config and inventory paths relative to this package
_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_DIR = os.path.dirname(_PKG_DIR)
_CONFIG_FILE = os.path.join(_REPO_DIR, "config.json")
_INVENTORY_DIR = os.path.join(_PKG_DIR, "inventory")


# Populated once by gather_details after the org list is fetched.
# All policy/pool classes check this before making individual API calls.
_ORG_NAME_CACHE: dict = {}
# MOIDs that returned 404 (Cisco system/platform orgs) — never retry or log them again.
_UNRESOLVABLE_ORG_MOIDS: set = set()


def populate_org_cache(orgs: list) -> None:
    """Store {moid: name} from the org list so per-policy lookups can skip the API."""
    global _ORG_NAME_CACHE
    _ORG_NAME_CACHE = {o["id"]: o["name"] for o in orgs if "id" in o and "name" in o}


def cached_org_name(moid: str):
    """Return org name from cache, or None if the moid was never fetched."""
    return _ORG_NAME_CACHE.get(moid)


def resolve_org_name(org_api_instance, moid: str):
    """Resolve org name with full caching; silently ignores system/platform orgs (404)."""
    if not moid:
        return None
    if moid in _UNRESOLVABLE_ORG_MOIDS:
        return None
    hit = _ORG_NAME_CACHE.get(moid)
    if hit:
        return hit
    try:
        import intersight
        org = org_api_instance.get_organization_organization_by_moid(moid)
        if org and org.name:
            _ORG_NAME_CACHE[moid] = org.name
            return org.name
        _UNRESOLVABLE_ORG_MOIDS.add(moid)
        return None
    except Exception:
        _UNRESOLVABLE_ORG_MOIDS.add(moid)
        return None


def build_payload(resource_data: dict, category: str, component: str) -> dict:
    """Merge defaults.yaml base into resource_data; explicit user values always win.

    Tries multiple normalizations of `component` to handle the mixed naming in
    defaults.yaml (e.g. 'bios_policy' vs 'kvmpolicy' vs 'EthernetAdapterPolicy').
    Falls back to returning resource_data unchanged if no defaults entry is found.
    """
    from .defaults import DefaultsLoader

    # Candidate keys in lookup priority order
    snake = re.sub(r'(?<!^)(?=[A-Z])', '_', component).lower().replace(" ", "")
    normalizations = [
        component,                                             # exact
        component.lower().replace(" ", ""),                   # lowercase, keep underscores
        component.lower().replace("_", "").replace(" ", ""),  # lowercase, no underscores
        snake,                                                 # CamelCase → snake_case
    ]
    defaults = None
    for key in dict.fromkeys(normalizations):  # deduplicate, preserve order
        defaults = DefaultsLoader.get_defaults(category, key)
        if defaults is not None:
            break

    if defaults is None:
        return resource_data

    # Top-level fields: defaults fill the base, user data overwrites
    merged = {**defaults, **resource_data}
    # Merge 'others' separately so individual user keys override individual defaults
    merged["others"] = {**defaults.get("others", {}), **resource_data.get("others", {})}
    return merged


def load_config():
    """Load config.json from the repo root."""
    if not os.path.exists(_CONFIG_FILE):
        raise FileNotFoundError(
            f"config.json not found at {_CONFIG_FILE}. "
            "Copy it from the template and fill in your Intersight API credentials."
        )
    with open(_CONFIG_FILE, "r") as f:
        return json.load(f)


class IntersightBase:
    """Base class for all Intersight classes."""

    def __init__(self, deployment=None, endpoint=None):
        """
        Args:
            deployment: ignored, kept for subclass call-site compatibility
            endpoint: Intersight endpoint URL; falls back to config.json value
        """
        config = load_config()
        self.endpoint = endpoint or config.get("endpoint", "https://intersight.com")
        self.asbuilt_data = {}  # placeholder so deploy __call__ methods don't crash
        self.client = get_intersight_client(self.endpoint)
        logging.info(f"Initialized {self.__class__.__name__}")

    def _save_to_file(self, data, filename):
        """Save data to JSON in Python/inventory/."""
        os.makedirs(_INVENTORY_DIR, exist_ok=True)
        file_path = os.path.join(_INVENTORY_DIR, filename)
        with open(file_path, "w") as f:
            json.dump(data, f, indent=4, default=self._default_serializer)
        logging.debug(f"Saved {file_path}")

    def _load_from_file(self, filename):
        """Load JSON from Python/inventory/."""
        file_path = os.path.join(_INVENTORY_DIR, filename)
        try:
            with open(file_path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError) as e:
            logging.error(f"Error loading {file_path}: {e}")
            return {}
    
    @staticmethod
    def _default_serializer(obj):
        """Custom serializer for datetime and Intersight SDK models."""
        from datetime import datetime
        if isinstance(obj, datetime):
            return obj.isoformat()
        if hasattr(obj, "to_dict"):
            return obj.to_dict()
        raise TypeError(f"Type {type(obj)} not serializable")

    def make_api_call(self, api_method, *args, timeout=15, retries=2, **kwargs):
        """Make an API call with timeout handling and retry logic."""
        import time
        from intersight.exceptions import ApiException

        for attempt in range(retries + 1):
            start_time = time.time()
            try:
                kwargs['_request_timeout'] = timeout
                result = api_method(*args, **kwargs)
                elapsed = time.time() - start_time
                if attempt > 0:
                    logging.info(f"API call succeeded on attempt {attempt + 1} after {elapsed:.2f}s")
                else:
                    logging.debug(f"API call completed in {elapsed:.2f}s")
                return result
            except (ApiException, Exception) as e:
                elapsed = time.time() - start_time
                if attempt < retries:
                    logging.warning(f"API call attempt {attempt + 1} failed after {elapsed:.2f}s: {e}")
                    logging.info(f"Retrying in 2s... ({attempt + 1}/{retries})")
                    time.sleep(2)
                    continue
                else:
                    logging.error(f"API call failed after {retries + 1} attempts ({elapsed:.2f}s): {e}")
                    raise
