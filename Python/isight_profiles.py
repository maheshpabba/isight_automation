from .intersight_base import IntersightBase, load_config, build_payload
from .profiles.chassis_profile import ChassisProfileManager
from .profiles.server_profile import ServerProfileManager
from .profiles.domain_profile import DomainProfileManager
import logging
import re
import traceback
import time


def _profile_key(k):
    """'ServerProfile' → 'server profile', 'server_profile' → 'server profile'."""
    spaced = re.sub(r'(?<!^)(?=[A-Z])', ' ', k).lower().replace('_', ' ')
    return spaced.strip()


_PROFILE_CATEGORY_DEPLOY_FLAG = {
    "chassis": "deploy_chassis_profiles",
    "domain": "deploy_domain_profiles",
    "server": "deploy_server_profiles",
}


def _get_profile_category(profile_type):
    pt = _profile_key(profile_type)
    if "domain" in pt:
        return "domain"
    if "chassis" in pt:
        return "chassis"
    return "server"


class IntersightProfiles(IntersightBase):
    def __init__(self, deployment=None, endpoint=None):
        super().__init__(deployment, endpoint)

    def __call__(self, queue=None):
        config = load_config()
        if not any(config.get(flag, False) for flag in _PROFILE_CATEGORY_DEPLOY_FLAG.values()):
            logging.info("All deploy_*_profiles flags are false in config.json — skipping profile deployment.")
            return

        profiles_config = config.get("intersight_profiles", {})
        if not profiles_config:
            logging.info("No intersight_profiles section found in config.json.")
            return

        assign = config.get("assign", False)
        deploy = config.get("deploy", False)

        # Reverse-lookup: server profile name -> server identifier (name/serial/moid),
        # sourced from node_profile_mapping so config.json doesn't need a duplicate field.
        server_by_profile_name = {}
        for node in config.get("node_profile_mapping", {}).values():
            profile_ref = node.get("profile")
            server_ref = node.get("server")
            if profile_ref and server_ref:
                server_by_profile_name[profile_ref] = server_ref

        logging.info("Starting profile deployment...")
        for profile_type, profile_list in profiles_config.items():
            category = _get_profile_category(profile_type)
            deploy_flag = _PROFILE_CATEGORY_DEPLOY_FLAG[category]
            if not config.get(deploy_flag, False):
                logging.info(f"{deploy_flag} is false — skipping {profile_type} ({category} profile).")
                continue
            for profile_data in profile_list:
                profile_name = profile_data.get("name", "Unknown")
                pt = _profile_key(profile_type)
                try:
                    if "domain" in pt:
                        # A domain profile creates two switch profiles named "<name>_A"/"<name>_B"
                        existing = DomainProfileManager(self.client).get_domain_profiles(name=f"{profile_name}_A")
                    elif "chassis" in pt:
                        existing = ChassisProfileManager(self.client).get_chassis_profiles(name=profile_name)
                    else:
                        existing = ServerProfileManager(self.client).get_server_profiles(name=profile_name)
                    if existing:
                        logging.info(f"Profile '{profile_name}' already exists — skipping.")
                        continue
                except Exception as e:
                    logging.debug(f"Profile existence check failed for '{profile_name}': {e} — proceeding with create")

                profile_data = build_payload(profile_data, "profiles", profile_type)
                logging.info(f"Creating {profile_type}: {profile_name}")
                try:
                    response = self.create_profile(profile_type, profile_data)
                    if response is True and (assign or deploy):
                        self._assign_and_deploy(pt, profile_name, profile_data, server_by_profile_name, assign, deploy)
                except Exception as e:
                    logging.error(f"Error creating {profile_type} '{profile_name}': {e}")
        logging.info("Profile deployment completed.")

    def _assign_and_deploy(self, pt, profile_name, profile_data, server_by_profile_name, assign, deploy):
        """Attach physical hardware (if assign) and trigger the Deploy action (if deploy)
        for a profile that was just created. Never touches pre-existing profiles."""
        try:
            if "domain" in pt:
                domain_manager = DomainProfileManager(self.client)
                for suffix, identifier_key in (("_A", "select_switch_a"), ("_B", "select_switch_b")):
                    switches = domain_manager.get_domain_profiles(name=f"{profile_name}{suffix}")
                    if not switches or not switches[0].get("moid"):
                        logging.warning(f"Could not resolve MOID for switch profile '{profile_name}{suffix}' — skipping assign/deploy.")
                        continue
                    switch_moid = switches[0]["moid"]
                    identifier = profile_data.get(identifier_key)
                    if assign and identifier:
                        result = domain_manager.attach_switch_to_profile(switch_moid, identifier)
                        logging.info(f"Assign switch '{identifier}' to '{profile_name}{suffix}': {result}")
                    if deploy:
                        result = domain_manager.deploy_domain_profile(switch_moid)
                        logging.info(f"Deploy '{profile_name}{suffix}': {result}")

            elif "chassis" in pt:
                chassis_manager = ChassisProfileManager(self.client)
                profiles = chassis_manager.get_chassis_profiles(name=profile_name)
                if not profiles or not profiles[0].get("moid"):
                    logging.warning(f"Could not resolve MOID for chassis profile '{profile_name}' — skipping assign/deploy.")
                    return
                moid = profiles[0]["moid"]
                identifier = profile_data.get("select_chassis")
                if assign and identifier:
                    result = chassis_manager.attach_chassis_to_profile(moid, identifier)
                    logging.info(f"Assign chassis '{identifier}' to '{profile_name}': {result}")
                if deploy:
                    result = chassis_manager.deploy_chassis_profile(moid)
                    logging.info(f"Deploy '{profile_name}': {result}")

            else:
                server_manager = ServerProfileManager(self.client)
                profiles = server_manager.get_server_profiles(name=profile_name)
                if not profiles or not profiles[0].get("moid"):
                    logging.warning(f"Could not resolve MOID for server profile '{profile_name}' — skipping assign/deploy.")
                    return
                moid = profiles[0]["moid"]
                identifier = profile_data.get("select_server") or server_by_profile_name.get(profile_name)
                if assign and identifier:
                    result = server_manager.attach_server_to_profile(moid, identifier)
                    logging.info(f"Assign server '{identifier}' to '{profile_name}': {result}")
                if deploy:
                    result = server_manager.deploy_server_profile(moid)
                    logging.info(f"Deploy '{profile_name}': {result}")
        except Exception as e:
            logging.error(f"Error during assign/deploy for profile '{profile_name}': {e}")


    def save_created_profiles(self, created_profiles):
        """
        Log created profiles information. Profile data is already stored in asbuilt.json as the single source of truth.
        """
        try:
            total_profiles = (
                len(created_profiles["server_profiles"]) + 
                len(created_profiles["domain_profiles"]) + 
                len(created_profiles["chassis_profiles"])
            )
            
            logging.info(f"Profile counts - Server: {len(created_profiles['server_profiles'])}, Domain: {len(created_profiles['domain_profiles'])}, Chassis: {len(created_profiles['chassis_profiles'])}")
            
            logging.info(f"📊 Processed {total_profiles} profiles (data stored in asbuilt.json)")
            
            # Log each profile for debugging
            for profile in created_profiles["server_profiles"]:
                logging.debug(f"Server profile created: {profile}")
            for profile in created_profiles["domain_profiles"]:
                logging.debug(f"Domain profile created: {profile}")
            for profile in created_profiles["chassis_profiles"]:
                logging.debug(f"Chassis profile created: {profile}")
                
        except Exception as e:
            logging.error(f"Error logging created profiles: {e}")
            logging.error(f"❌ Error logging created profiles: {e}")

    def get_all_profiles(self, section=None):
        """
        Retrieve all profiles from the Intersight API.
        If `section` is given ('chassis', 'domain', or 'server'), only that category is fetched.
        Each category is isolated so a failure in one (e.g. an SDK/API deserialization mismatch)
        doesn't lose data already fetched for the others, and this never returns None.
        """
        profiles = {}
        if not section or section == "chassis":
            try:
                profiles["chassis"] = ChassisProfileManager(self.client).get_chassis_profiles()
            except Exception as e:
                logging.error(f"Error retrieving chassis profiles: {e}")
                logging.error(traceback.format_exc())
                profiles["chassis"] = []
        if not section or section == "domain":
            try:
                profiles["domain"] = DomainProfileManager(self.client).get_domain_profiles()
            except Exception as e:
                logging.error(f"Error retrieving domain profiles: {e}")
                logging.error(traceback.format_exc())
                profiles["domain"] = []
        if not section or section == "server":
            try:
                profiles["server"] = ServerProfileManager(self.client).get_server_profiles()
            except Exception as e:
                logging.error(f"Error retrieving server profiles: {e}")
                logging.error(traceback.format_exc())
                profiles["server"] = []
        return profiles

    def create_profile(self, profile_type, profile_data):
        pt = _profile_key(profile_type)  # e.g. "ServerProfile" → "server profile"
        logging.info(f"Creating profile type '{profile_type}'...")

        try:
            if "domain" in pt and "profile" in pt:
                domain_profile_manager = DomainProfileManager(self.client)
                response = domain_profile_manager.create_domain_profile(profile_data)
                if response is True:
                    logging.info(f"Created Domain Profile: {profile_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"Failed to create Domain Profile: {profile_data.get('name', 'Unknown')} — {response}")
                return response
            elif "server" in pt and "profile" in pt:
                server_profile_manager = ServerProfileManager(self.client)
                response = server_profile_manager.create_server_profile(profile_data)
                if response is True:
                    logging.info(f"Created Server Profile: {profile_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"Failed to create Server Profile: {profile_data.get('name', 'Unknown')} — {response}")
                return response
            elif "chassis" in pt and "profile" in pt:
                chassis_profile_manager = ChassisProfileManager(self.client)
                response = chassis_profile_manager.create_chassis_profile(profile_data)
                if response is True:
                    logging.info(f"Created Chassis Profile: {profile_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"Failed to create Chassis Profile: {profile_data.get('name', 'Unknown')} — {response}")
                return response
            else:
                logging.error(f"Unsupported profile type: '{profile_type}' - no matching condition found")
                logging.error(f"❌ [ERROR] Unsupported profile type: {profile_type}")
                return None
        except Exception as e:
            logging.error(f"Error creating profile '{profile_type}': {e}")
            logging.error(f"❌ [ERROR] Exception creating {profile_type}: {e}")
            return None

    def delete_profile(self, profile_type, profile_name):
        # Implement delete logic for each profile type as needed
        logging.error(f"Delete not implemented for profile type: {profile_type}")
        return None
