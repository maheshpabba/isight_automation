"""
Standalone deploy script.

Run from the Python/ directory or from the repo root:
    python Python/deploy.py
    python -m Python.deploy -config chicago-config.json

Reads config.json (or the file passed via -config/--config) for credentials and deploy toggles.
Set the deploy_* flags to true/false to control what gets deployed.
"""
import argparse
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

from Python.intersight_base import load_config, set_config_file
from Python.isight_pools import IntersightPools
from Python.isight_policies import IntersightPolicies
from Python.isight_templates import IntersightTemplates
from Python.isight_profiles import IntersightProfiles


def main(config_path=None):
    if config_path is None:
        parser = argparse.ArgumentParser(description="Deploy pools/policies/templates/profiles to Intersight.")
        parser.add_argument("-config", "--config", dest="config", default=None,
                            help="Path to the config JSON file (default: config.json in the repo root)")
        args = parser.parse_args()
        config_path = args.config
    if config_path:
        set_config_file(config_path)

    config = load_config()
    log_level = getattr(logging, config.get("log_level", "INFO").upper(), logging.INFO)
    logging.getLogger().setLevel(log_level)

    if config.get("deploy_pools", False):
        logging.info("=== Deploying Pools ===")
        IntersightPools()()
    else:
        logging.info("deploy_pools is false — skipping.")

    if any(config.get(f, False) for f in ("deploy_chassis_policies", "deploy_domain_policies", "deploy_server_policies")):
        logging.info("=== Deploying Policies ===")
        IntersightPolicies()()
    else:
        logging.info("deploy_chassis_policies / deploy_domain_policies / deploy_server_policies are all false — skipping.")

    if any(config.get(f, False) for f in ("deploy_chassis_templates", "deploy_domain_templates", "deploy_server_templates")):
        logging.info("=== Deploying Templates ===")
        IntersightTemplates()()
    else:
        logging.info("deploy_chassis_templates / deploy_domain_templates / deploy_server_templates are all false — skipping.")

    if any(config.get(f, False) for f in ("deploy_chassis_profiles", "deploy_domain_profiles", "deploy_server_profiles")):
        logging.info("=== Deploying Profiles ===")
        IntersightProfiles()()
    else:
        logging.info("deploy_chassis_profiles / deploy_domain_profiles / deploy_server_profiles are all false — skipping.")

    logging.info("Deploy run complete.")


if __name__ == "__main__":
    main()
