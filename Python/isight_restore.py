"""
Restore Intersight resources from a previously captured inventory.json snapshot.

Usage:
    python -m Python.isight_restore [--dry-run]

Restores only resources that are recorded in inventory.json but are no longer
present in Intersight (existence confirmed via live API).  Existing resources
are never modified.  Defaults are NOT applied during restore — the goal is
to recreate what existed, not to enforce enterprise settings.
"""

import argparse
import json
import logging
import os
import sys

from .intersight_base import IntersightBase, load_config

_PKG_DIR = os.path.dirname(os.path.abspath(__file__))
_INVENTORY_PATH = os.path.join(_PKG_DIR, "inventory", "inventory.json")

logging.basicConfig(level=logging.DEBUG, format="%(levelname)s %(message)s")


def _load_inventory() -> dict:
    if not os.path.exists(_INVENTORY_PATH):
        raise FileNotFoundError(f"inventory.json not found at {_INVENTORY_PATH}. "
                                "Run 'python -m Python.gather_details' first.")
    with open(_INVENTORY_PATH) as f:
        return json.load(f)


class IntersightRestore(IntersightBase):
    """Re-creates Intersight resources that are in inventory.json but missing from Intersight."""

    def __init__(self):
        super().__init__()

    # ------------------------------------------------------------------ pools

    def restore_pools(self, inventory: dict, dry_run: bool = False):
        from .pools import IPPool, MACPool, UUIDPool

        pool_map = {
            "ip_pools":   (IPPool,   "get_ip_pool",   "create_ip_pool"),
            "mac_pools":  (MACPool,  "get_mac_pool",  "create_mac_pool"),
            "uuid_pools": (UUIDPool, "get_uuid_pool", "create_uuid_pool"),
        }
        pools_section = inventory.get("pools", {})
        for section_key, (Cls, check_method, create_method) in pool_map.items():
            for item in pools_section.get(section_key, []):
                name = item.get("name", "Unknown")
                instance = Cls(self.client)
                exists = bool(getattr(instance, check_method)(name))
                if exists:
                    logging.info(f"[SKIP]   Pool '{name}' already in Intersight.")
                    continue
                logging.info(f"[RESTORE] Pool '{name}' — recreating.")
                if not dry_run:
                    result = getattr(instance, create_method)(item)
                    if result is True:
                        logging.info(f"[OK]     Pool '{name}' restored.")
                    else:
                        logging.error(f"[FAIL]   Pool '{name}': {result}")

    # --------------------------------------------------------------- policies

    def restore_policies(self, inventory: dict, dry_run: bool = False):
        from .isight_policies import IntersightPolicies
        deployer = IntersightPolicies()

        server_policies = inventory.get("policies", {}).get("server", {})
        # Flatten all sub-sections (compute / management / network / storage)
        for subsection in server_policies.values():
            if not isinstance(subsection, dict):
                continue
            for policy_list in subsection.values():
                for item in (policy_list if isinstance(policy_list, list) else []):
                    self._restore_policy(deployer, item, dry_run)

        # Chassis and domain policies (flat lists)
        for section_key in ("chassis", "domain"):
            section = inventory.get("policies", {}).get(section_key, {})
            for policy_list in section.values():
                for item in (policy_list if isinstance(policy_list, list) else []):
                    self._restore_policy(deployer, item, dry_run)

    def _restore_policy(self, deployer, item: dict, dry_run: bool):
        name = item.get("name", "Unknown")
        # Derive a policy_type from the item's class metadata if present,
        # otherwise fall back to a generic key so policy_exists can check it.
        policy_type = item.get("_policy_type", item.get("object_type", ""))
        if not policy_type:
            logging.warning(f"[WARN]   Cannot determine policy_type for '{name}' — skipping.")
            return
        if deployer.policy_exists(policy_type, name):
            logging.info(f"[SKIP]   Policy '{name}' already in Intersight.")
            return
        logging.info(f"[RESTORE] Policy '{name}' ({policy_type}) — recreating.")
        if not dry_run:
            try:
                deployer.create_policy(policy_type, item)
                logging.info(f"[OK]     Policy '{name}' restored.")
            except Exception as e:
                logging.error(f"[FAIL]   Policy '{name}': {e}")

    # --------------------------------------------------------------- templates

    def restore_templates(self, inventory: dict, dry_run: bool = False):
        from .templates.server_profile_template import ServerProfileTemplateManager
        from .templates.domain_profile_template import DomainProfileTemplateManager
        from .templates.chassis_profile_template import ChassisProfileTemplateManager
        from .isight_templates import IntersightTemplates

        deployer = IntersightTemplates()
        template_map = {
            "server":  (ServerProfileTemplateManager,  "get_server_profile_template_list",  "server template"),
            "domain":  (DomainProfileTemplateManager,  "get_domain_profile_template_list",  "domain template"),
            "chassis": (ChassisProfileTemplateManager, "get_chassis_profile_template_list", "chassis template"),
        }
        for section_key, (Cls, list_method, template_type) in template_map.items():
            for item in inventory.get("templates", {}).get(section_key, []):
                name = item.get("name", "Unknown")
                existing = getattr(Cls(self.client), list_method)(name=name)
                if existing:
                    logging.info(f"[SKIP]   Template '{name}' already in Intersight.")
                    continue
                logging.info(f"[RESTORE] Template '{name}' — recreating.")
                if not dry_run:
                    try:
                        deployer.create_template(template_type, item)
                        logging.info(f"[OK]     Template '{name}' restored.")
                    except Exception as e:
                        logging.error(f"[FAIL]   Template '{name}': {e}")

    # --------------------------------------------------------------- profiles

    def restore_profiles(self, inventory: dict, dry_run: bool = False):
        from .profiles.server_profile import ServerProfileManager
        from .profiles.domain_profile import DomainProfileManager
        from .profiles.chassis_profile import ChassisProfileManager
        from .isight_profiles import IntersightProfiles

        deployer = IntersightProfiles()
        profile_map = {
            "server":  (ServerProfileManager,  "get_server_profiles",  "server profile"),
            "domain":  (DomainProfileManager,  "get_domain_profiles",  "domain profile"),
            "chassis": (ChassisProfileManager, "get_chassis_profiles", "chassis profile"),
        }
        for section_key, (Cls, list_method, profile_type) in profile_map.items():
            for item in inventory.get("profiles", {}).get(section_key, []):
                name = item.get("name", "Unknown")
                existing = getattr(Cls(self.client), list_method)(name=name)
                if existing:
                    logging.info(f"[SKIP]   Profile '{name}' already in Intersight.")
                    continue
                logging.info(f"[RESTORE] Profile '{name}' — recreating.")
                if not dry_run:
                    try:
                        deployer.create_profile(profile_type, item)
                        logging.info(f"[OK]     Profile '{name}' restored.")
                    except Exception as e:
                        logging.error(f"[FAIL]   Profile '{name}': {e}")

    # --------------------------------------------------------------- entry point

    def run(self, dry_run: bool = False):
        config = load_config()
        inventory = _load_inventory()

        if dry_run:
            logging.info("DRY RUN — no changes will be made.")

        if config.get("restore_pools", True):
            logging.info("=== Restoring pools ===")
            self.restore_pools(inventory, dry_run)
        else:
            logging.info("restore_pools is false in config.json — skipping.")

        if config.get("restore_policies", True):
            logging.info("=== Restoring policies ===")
            self.restore_policies(inventory, dry_run)
        else:
            logging.info("restore_policies is false in config.json — skipping.")

        if config.get("restore_templates", True):
            logging.info("=== Restoring templates ===")
            self.restore_templates(inventory, dry_run)
        else:
            logging.info("restore_templates is false in config.json — skipping.")

        if config.get("restore_profiles", True):
            logging.info("=== Restoring profiles ===")
            self.restore_profiles(inventory, dry_run)
        else:
            logging.info("restore_profiles is false in config.json — skipping.")

        logging.info("Restore complete.")


def main():
    parser = argparse.ArgumentParser(
        description="Restore Intersight resources from inventory.json snapshot."
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Check what would be restored without making any changes."
    )
    args = parser.parse_args()
    try:
        from .intersight_base import load_config
        _cfg = load_config()
        logging.getLogger().setLevel(
            getattr(logging, _cfg.get("log_level", "INFO").upper(), logging.INFO)
        )
        IntersightRestore().run(dry_run=args.dry_run)
    except FileNotFoundError as e:
        logging.error(str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
