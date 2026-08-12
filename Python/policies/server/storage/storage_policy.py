import intersight
import sys
import logging
from intersight.api import storage_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.storage_storage_policy import StorageStoragePolicy
from intersight.model.storage_m2_virtual_drive_config import StorageM2VirtualDriveConfig
from intersight.model.storage_r0_drive import StorageR0Drive
from intersight.model.storage_virtual_drive_policy import StorageVirtualDrivePolicy
from intersight.model.storage_drive_group import StorageDriveGroup

class StoragePolicy:
    def __init__(self, api_client):
        self.api_instance = storage_api.StorageApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)

    def get_organization(self, organization_name='default', moid=None):
        """
        Get organization relationship object by name or moid
        """
        if moid:
            return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                        object_type="organization.Organization",
                                                        moid=moid)
        odata = {"filter": f"Name eq '{organization_name}'"}
        organizations = self.organization_instance.get_organization_organization_list(**odata)
        if organizations.results and len(organizations.results) > 0:
            moid = organizations.results[0].moid
        else:
            logging.error("No organization was found with the given name")
            return None
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=moid)

    def get_storage_policy_default_values(self):
        """
        Get default values for storage policy from defaults loader
        """
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'storagepolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for StoragePolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_storage_policy(self, policy_dict):
        """
        Create a comprehensive storage policy with all configuration options
        """
        try:
            defaults = self.get_storage_policy_default_values()
            organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
            
            if not organization:
                raise Exception("Unable to determine organization for storage policy")
            
            # Build the storage policy configuration
            storage_config = {
                'name': policy_dict["name"],
                'description': policy_dict.get("description", ""),
                'organization': organization,
                'class_id': 'storage.StoragePolicy',
                'object_type': 'storage.StoragePolicy'
            }
            
            # Set default drive mode
            if policy_dict.get('default_drive_mode'):
                storage_config['default_drive_mode'] = policy_dict['default_drive_mode']
            elif defaults.get('default_drive_mode'):
                storage_config['default_drive_mode'] = defaults['default_drive_mode']
            else:
                storage_config['default_drive_mode'] = "RAID0"  # Default fallback
            
            # Configure M.2 Virtual Drive
            if policy_dict.get('m2_virtual_drive') or defaults.get('m2_virtual_drive'):
                m2_config = policy_dict.get('m2_virtual_drive', defaults.get('m2_virtual_drive', {}))
                m2_virtual_drive = StorageM2VirtualDriveConfig(
                    enable=m2_config.get('enable', True),
                    controller_slot=m2_config.get('controller_slot', "MSTOR-RAID-1")
                )
                storage_config['m2_virtual_drive'] = m2_virtual_drive
            
            # Configure RAID0 Drive
            if policy_dict.get('raid0_drive') or defaults.get('raid0_drive'):
                raid0_config = policy_dict.get('raid0_drive', defaults.get('raid0_drive', {}))
                
                # Configure virtual drive policy for RAID0
                vd_policy_config = raid0_config.get('virtual_drive_policy', {})
                virtual_drive_policy = StorageVirtualDrivePolicy(
                    drive_cache=vd_policy_config.get('drive_cache', "Default"),
                    read_policy=vd_policy_config.get('read_policy', "Default"),
                    strip_size=vd_policy_config.get('strip_size', 512),
                    access_policy=vd_policy_config.get('access_policy', "Default")
                )
                
                raid0_drive = StorageR0Drive(
                    enable=raid0_config.get('enable', True),
                    virtual_drive_policy=virtual_drive_policy
                )
                storage_config['raid0_drive'] = raid0_drive
            
            # Configure additional storage options
            storage_options = {
                'unused_disks_state': policy_dict.get('unused_disks_state', defaults.get('unused_disks_state')),
                'use_jbod_for_vd_creation': policy_dict.get('use_jbod_for_vd_creation', defaults.get('use_jbod_for_vd_creation')),
                'global_hot_spares': policy_dict.get('global_hot_spares', defaults.get('global_hot_spares')),
                'secure_jbods': policy_dict.get('secure_jbods', defaults.get('secure_jbods'))
            }
            
            # Add non-None options to config
            for key, value in storage_options.items():
                if value is not None:
                    storage_config[key] = value
            
            # Configure NVME slots if provided
            nvme_slots = {
                'controller_attached_nvme_slots': policy_dict.get('controller_attached_nvme_slots'),
                'direct_attached_nvme_slots': policy_dict.get('direct_attached_nvme_slots'),
                'raid_attached_nvme_slots': policy_dict.get('raid_attached_nvme_slots')
            }
            
            for key, value in nvme_slots.items():
                if value is not None:
                    storage_config[key] = value
            
            # Apply any additional defaults
            if defaults:
                for key, value in defaults.items():
                    if key not in storage_config and key != 'others':
                        storage_config[key] = value
            
            # Create the storage policy
            storage_policy = StorageStoragePolicy(**storage_config)
            
            # Call the API to create the policy
            response = self.api_instance.create_storage_storage_policy(storage_policy)
            logging.info(f"Successfully created storage policy: {policy_dict['name']}")
            return response
            
        except intersight.ApiException as e:
            logging.error(f"Error creating storage policy {policy_dict.get('name', 'Unknown')}: {e}")
            return e.body
        except Exception as e:
            logging.error(f"Unexpected error creating storage policy: {e}")
            return str(e)

    def get_storage_policy_by_name(self, name, organization_moid=None):
        """
        Get a specific storage policy by name
        """
        try:
            filter_params = {"filter": f"Name eq '{name}'"}
            if organization_moid:
                filter_params["filter"] += f" and Organization.Moid eq '{organization_moid}'"
            
            response = self.api_instance.get_storage_storage_policy_list(**filter_params)
            if response.results and len(response.results) > 0:
                return response.results[0]
            else:
                logging.warning(f"No storage policy found with name: {name}")
                return None
                
        except intersight.ApiException as e:
            logging.error(f"Error fetching storage policy by name {name}: {e}")
            return e.body
    
    def get_storage_policy_by_moid(self, moid):
        """
        Get a specific storage policy by MOID
        """
        try:
            response = self.api_instance.get_storage_storage_policy_by_moid(moid)
            return response
        except intersight.ApiException as e:
            logging.error(f"Error fetching storage policy by MOID {moid}: {e}")
            return e.body

    def get_storage_policy(self, policy_name):
        """
        Legacy method - Get storage policy and return formatted data
        """
        try:
            policy = self.get_storage_policy_by_name(policy_name)
            if policy:
                return {
                    "name": policy.name,
                    "moid": policy.moid,
                    "description": policy.description,
                    "organization": self.get_org_name_by_moid(policy.organization.moid) if policy.organization else None,
                    "organization_moid": policy.organization.moid if policy.organization else None,
                    "others": {
                        "default_drive_mode": getattr(policy, 'default_drive_mode', None),
                        "m2_virtual_drive": self._serialize_storage_object(getattr(policy, 'm2_virtual_drive', None)),
                        "raid0_drive": self._serialize_storage_object(getattr(policy, 'raid0_drive', None)),
                        "unused_disks_state": getattr(policy, 'unused_disks_state', None),
                        "use_jbod_for_vd_creation": getattr(policy, 'use_jbod_for_vd_creation', None),
                        "global_hot_spares": getattr(policy, 'global_hot_spares', None),
                        "secure_jbods": getattr(policy, 'secure_jbods', None),
                        "controller_attached_nvme_slots": getattr(policy, 'controller_attached_nvme_slots', None),
                        "direct_attached_nvme_slots": getattr(policy, 'direct_attached_nvme_slots', None),
                        "raid_attached_nvme_slots": getattr(policy, 'raid_attached_nvme_slots', None)
                    }
                }
            else:
                logging.error("No storage policy was found with given name")
                return None
        except Exception as e:
            logging.error(f"Error in get_storage_policy: {e}")
            return None
    
    def _serialize_storage_object(self, obj):
        """
        Helper method to serialize storage objects for JSON output
        """
        if obj is None:
            return None
        if hasattr(obj, 'to_dict'):
            return obj.to_dict()
        return str(obj)

    def get_all_storage_policies(self, organization_moid=None):
        """
        Get all storage policies, optionally filtered by organization
        """
        try:
            filter_params = {}
            if organization_moid:
                filter_params["filter"] = f"Organization.Moid eq '{organization_moid}'"
            
            policies = self.api_instance.get_storage_storage_policy_list(**filter_params)
            if policies.results and len(policies.results) > 0:
                out = []
                for p in policies.results:
                    out.append({
                        "name": p.name,
                        "moid": p.moid,
                        "description": p.description,
                        "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                        "organization_moid": p.organization.moid if p.organization else None,
                        "others": {
                            "default_drive_mode": getattr(p, 'default_drive_mode', None),
                            "m2_virtual_drive": self._serialize_storage_object(getattr(p, 'm2_virtual_drive', None)),
                            "raid0_drive": self._serialize_storage_object(getattr(p, 'raid0_drive', None)),
                            "unused_disks_state": getattr(p, 'unused_disks_state', None),
                            "use_jbod_for_vd_creation": getattr(p, 'use_jbod_for_vd_creation', None),
                            "global_hot_spares": getattr(p, 'global_hot_spares', None),
                            "secure_jbods": getattr(p, 'secure_jbods', None),
                            "controller_attached_nvme_slots": getattr(p, 'controller_attached_nvme_slots', None),
                            "direct_attached_nvme_slots": getattr(p, 'direct_attached_nvme_slots', None),
                            "raid_attached_nvme_slots": getattr(p, 'raid_attached_nvme_slots', None)
                        }
                    })
                return out
            else:
                logging.info("No Storage Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling StorageApi->get_storage_storage_policy_list: {e}")
            return []
    
    def update_storage_policy(self, moid, policy_dict):
        """
        Update an existing storage policy
        """
        try:
            # Get the existing policy first
            existing_policy = self.get_storage_policy_by_moid(moid)
            if not existing_policy:
                logging.error(f"Storage policy with MOID {moid} not found")
                return None
            
            # Update the policy with new values
            update_data = {}
            
            # Basic fields
            if 'name' in policy_dict:
                update_data['name'] = policy_dict['name']
            if 'description' in policy_dict:
                update_data['description'] = policy_dict['description']
            
            # Storage configuration
            if 'default_drive_mode' in policy_dict:
                update_data['default_drive_mode'] = policy_dict['default_drive_mode']
            
            # Handle M.2 Virtual Drive updates
            if 'm2_virtual_drive' in policy_dict:
                m2_config = policy_dict['m2_virtual_drive']
                m2_virtual_drive = StorageM2VirtualDriveConfig(
                    enable=m2_config.get('enable', True),
                    controller_slot=m2_config.get('controller_slot', "MSTOR-RAID-1")
                )
                update_data['m2_virtual_drive'] = m2_virtual_drive
            
            # Handle RAID0 Drive updates
            if 'raid0_drive' in policy_dict:
                raid0_config = policy_dict['raid0_drive']
                vd_policy_config = raid0_config.get('virtual_drive_policy', {})
                virtual_drive_policy = StorageVirtualDrivePolicy(
                    drive_cache=vd_policy_config.get('drive_cache', "Default"),
                    read_policy=vd_policy_config.get('read_policy', "Default"),
                    strip_size=vd_policy_config.get('strip_size', 512),
                    access_policy=vd_policy_config.get('access_policy', "Default")
                )
                raid0_drive = StorageR0Drive(
                    enable=raid0_config.get('enable', True),
                    virtual_drive_policy=virtual_drive_policy
                )
                update_data['raid0_drive'] = raid0_drive
            
            # Handle other storage options
            storage_options = [
                'unused_disks_state', 'use_jbod_for_vd_creation', 'global_hot_spares',
                'secure_jbods', 'controller_attached_nvme_slots', 'direct_attached_nvme_slots',
                'raid_attached_nvme_slots'
            ]
            
            for option in storage_options:
                if option in policy_dict:
                    update_data[option] = policy_dict[option]
            
            # Create update object
            storage_update = StorageStoragePolicy(**update_data)
            
            # Call the API to update
            response = self.api_instance.update_storage_storage_policy(moid, storage_update)
            logging.info(f"Successfully updated storage policy: {moid}")
            return response
            
        except intersight.ApiException as e:
            logging.error(f"Error updating storage policy {moid}: {e}")
            return e.body
        except Exception as e:
            logging.error(f"Unexpected error updating storage policy: {e}")
            return str(e)
    
    def delete_storage_policy(self, moid):
        """
        Delete a storage policy by MOID
        """
        try:
            response = self.api_instance.delete_storage_storage_policy(moid)
            logging.info(f"Successfully deleted storage policy: {moid}")
            return response
        except intersight.ApiException as e:
            logging.error(f"Error deleting storage policy {moid}: {e}")
            return e.body
