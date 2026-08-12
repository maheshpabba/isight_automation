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


class IntersightProfiles(IntersightBase):
    def __init__(self, deployment=None, endpoint=None):
        super().__init__(deployment, endpoint)

    def __call__(self, queue=None):
        config = load_config()
        if not config.get("deploy_profiles", False):
            logging.info("deploy_profiles is false in config.json — skipping profile deployment.")
            return

        profiles_config = config.get("intersight_profiles", {})
        if not profiles_config:
            logging.info("No intersight_profiles section found in config.json.")
            return

        logging.info("Starting profile deployment...")
        for profile_type, profile_list in profiles_config.items():
            for profile_data in profile_list:
                profile_name = profile_data.get("name", "Unknown")
                pt = _profile_key(profile_type)
                try:
                    if "domain" in pt:
                        existing = DomainProfileManager(self.client).get_domain_profiles(name=profile_name)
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
                    self.create_profile(profile_type, profile_data)
                except Exception as e:
                    logging.error(f"Error creating {profile_type} '{profile_name}': {e}")
        logging.info("Profile deployment completed.")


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

    def get_all_profiles(self):
        """
        Retrieve all profiles from the Intersight API.
        """
        try:
            profiles = {
                "chassis": ChassisProfileManager(self.client).get_chassis_profiles(),
                "domain": DomainProfileManager(self.client).get_domain_profiles(),
                "server": ServerProfileManager(self.client).get_server_profiles(),
            }
            return profiles
        except Exception as e:
            logging.error(f"Error retrieving profiles: {e}")
            logging.error(traceback.format_exc())
            return None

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
