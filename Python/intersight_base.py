"""
Base class for all Intersight classes with centralized proxy management.
"""

import os
import re
import json
import logging
from .authentication import iAuthentication
import traceback
# Config and inventory paths relative to this package
_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_DIR = os.path.dirname(_PKG_DIR)
_CONFIG_FILE = os.path.join(_REPO_DIR, "config.json")


# Populated once by gather_details after the org list is fetched.
# All policy/pool classes check this before making individual API calls.
_ORG_NAME_CACHE: dict = {}
# Reverse of _ORG_NAME_CACHE, plus incremental entries from resolve_org_moid() lookups.
_ORG_MOID_CACHE: dict = {}
# MOIDs that returned 404 (Cisco system/platform orgs) — never retry or log them again.
_UNRESOLVABLE_ORG_MOIDS: set = set()


def populate_org_cache(orgs: list) -> None:
    """Store {moid: name} and {name: moid} from the org list so lookups can skip the API."""
    global _ORG_NAME_CACHE, _ORG_MOID_CACHE
    _ORG_NAME_CACHE = {o["id"]: o["name"] for o in orgs if "id" in o and "name" in o}
    _ORG_MOID_CACHE = {o["name"]: o["id"] for o in orgs if "id" in o and "name" in o}


def cached_org_name(moid: str):
    """Return org name from cache, or None if the moid was never fetched."""
    return _ORG_NAME_CACHE.get(moid)


def _is_moid(value) -> bool:
    """A moid is a 24-character hex string; anything else is treated as a name."""
    return isinstance(value, str) and len(value) == 24 and all(c in '0123456789abcdef' for c in value.lower())


def normalize_sdk_result(item):
    """Convert an SDK API result item to a snake_case dict, whether it's a typed model object
    (whose .to_dict() already returns snake_case) or a raw dict with PascalCase keys (what you get
    back when a call is made with _check_return_type=False to work around an overly strict SDK
    response model — e.g. a non-nullable field that the live API legitimately returns as null)."""
    if hasattr(item, 'to_dict'):
        return item.to_dict()
    if isinstance(item, dict):
        def to_snake(name):
            return re.sub(r'(?<!^)(?=[A-Z])', '_', name).lstrip('_').lower()

        def convert(obj):
            if isinstance(obj, dict):
                return {to_snake(k): convert(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [convert(v) for v in obj]
            return obj
        return convert(item)
    return {}


def resolve_org_moid(org_api_instance, name_or_moid: str = None):
    """Resolve an organization name to its moid; pass through unchanged if already a moid."""
    name_or_moid = (name_or_moid or "default").strip()
    if _is_moid(name_or_moid):
        return name_or_moid
    cached = _ORG_MOID_CACHE.get(name_or_moid)
    if cached:
        return cached
    try:
        odata = {"filter": f"Name eq '{name_or_moid}'"}
        orgs = org_api_instance.get_organization_organization_list(**odata)
        if orgs.results:
            moid = orgs.results[0].moid
            _ORG_MOID_CACHE[name_or_moid] = moid
            return moid
    except Exception as e:
        logging.error(f"Error resolving organization '{name_or_moid}' to moid: {e}")
    logging.error(f"No organization found with name '{name_or_moid}'")
    return None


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
    """Load the active config JSON (config.json by default, or the path set via set_config_file()).

    `api_key_id` and `api_private_key` may be overridden via the INTERSIGHT_API_KEY_ID and
    INTERSIGHT_API_PRIVATE_KEY environment variables, so real credentials never need to be
    committed to a tracked config.json — keep a placeholder there and set these env vars locally.
    """
    if not os.path.exists(_CONFIG_FILE):
        raise FileNotFoundError(
            f"config.json not found at {_CONFIG_FILE}. "
            "Copy it from the template and fill in your Intersight API credentials."
        )
    with open(_CONFIG_FILE, "r") as f:
        config = json.load(f)

    env_api_key_id = os.environ.get("INTERSIGHT_API_KEY_ID")
    if env_api_key_id:
        config["api_key_id"] = env_api_key_id
    env_api_private_key = os.environ.get("INTERSIGHT_API_PRIVATE_KEY")
    if env_api_private_key:
        config["api_private_key"] = env_api_private_key

    return config


def set_config_file(path: str) -> None:
    """Override the config file used by load_config() for the rest of this process.

    Relative paths are resolved against the current working directory first,
    falling back to the repo root if not found there (so both
    `-config chicago-config.json` from the repo root and from elsewhere work).
    """
    global _CONFIG_FILE
    if not os.path.isabs(path):
        candidate = os.path.abspath(path)
        if not os.path.exists(candidate):
            candidate = os.path.join(_REPO_DIR, path)
        path = candidate
    _CONFIG_FILE = path
    logging.info(f"Using config file: {_CONFIG_FILE}")


def get_config_file() -> str:
    """Return the path of the config file currently in use."""
    return _CONFIG_FILE


class IntersightBase(iAuthentication):
    """Base class for all Intersight classes."""

    def __init__(self, deployment=None, endpoint=None):
        config = load_config()
        self.endpoint = endpoint or config.get("endpoint", "https://intersight.com")

        # Resolve secret key path relative to the active config file's directory if not absolute
        secret_key = config.get("api_private_key", "").strip()
        if secret_key and not os.path.isabs(secret_key):
            secret_key = os.path.join(os.path.dirname(_CONFIG_FILE), secret_key)

        proxy_cfg = config.get("proxy", {})
        proxy = proxy_cfg.get("https_proxy") or proxy_cfg.get("http_proxy") or None

        # Resolve inventory output directory relative to the active config file's directory
        inventory_output_path = config.get("inventory_output_path", "./inventory").strip() or "./inventory"
        if not os.path.isabs(inventory_output_path):
            inventory_output_path = os.path.normpath(os.path.join(os.path.dirname(_CONFIG_FILE), inventory_output_path))
        self.inventory_dir = inventory_output_path

        super().__init__(
            api_key=config["api_key_id"],
            api_secret=secret_key,
            endpoint=self.endpoint,
            verify_ssl=config.get("validate_certs", True),
            proxy=proxy,
        )
        self.asbuilt_data = {}  # placeholder so deploy __call__ methods don't crash
        logging.info(f"Initialized {self.__class__.__name__}")

    def _save_to_file(self, data, filename):
        """Save data to JSON in this instance's inventory_dir (config.json's inventory_output_path)."""
        os.makedirs(self.inventory_dir, exist_ok=True)
        file_path = os.path.join(self.inventory_dir, filename)
        with open(file_path, "w") as f:
            json.dump(data, f, indent=4, default=self._default_serializer)
        logging.debug(f"Saved {file_path}")

    def _load_from_file(self, filename):
        """Load JSON from this instance's inventory_dir (config.json's inventory_output_path)."""
        file_path = os.path.join(self.inventory_dir, filename)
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
                    logging.info(traceback.print_exc())
                    continue
                else:
                    logging.error(f"API call failed after {retries + 1} attempts ({elapsed:.2f}s): {e}")
                    raise
