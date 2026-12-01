"""
Standalone deploy script.

Run from the Python/ directory or from the repo root:
    python Python/deploy.py

Reads Python/config.json for credentials and deploy toggles.
Set the deploy_* flags to true/false to control what gets deployed.
"""
import logging
import os
import sys

# Allow running as a standalone script from any directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(
    level=logging.DEBUG,  # effective level is set in main() from config.json
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

from Python.intersight_base import load_config
from Python.isight_pools import IntersightPools
from Python.isight_policies import IntersightPolicies
from Python.isight_templates import IntersightTemplates
from Python.isight_profiles import IntersightProfiles


def main():
    config = load_config()
    log_level = getattr(logging, config.get("log_level", "INFO").upper(), logging.INFO)
    logging.getLogger().setLevel(log_level)

    if config.get("deploy_pools", False):
        logging.info("=== Deploying Pools ===")
        IntersightPools()()
    else:
        logging.info("deploy_pools is false — skipping.")

    if config.get("deploy_server_policies", False):
        logging.info("=== Deploying Server Policies ===")
        IntersightPolicies()()
    else:
        logging.info("deploy_server_policies is false — skipping.")

    if config.get("deploy_templates", False):
        logging.info("=== Deploying Templates ===")
        IntersightTemplates()()
    else:
        logging.info("deploy_templates is false — skipping.")

    if config.get("deploy_profiles", False):
        logging.info("=== Deploying Profiles ===")
        IntersightProfiles()()
    else:
        logging.info("deploy_profiles is false — skipping.")

    logging.info("Deploy run complete.")


if __name__ == "__main__":
    main()
