from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.access_policy import AccessPolicy
from intersight.model.ippool_pool import IppoolPool
from intersight.model.ippool_ip_v4_block import IppoolIpV4Block
from intersight.model.ippool_ip_v4_config import IppoolIpV4Config
from intersight.model.ippool_pool_relationship import IppoolPoolRelationship
from intersight.model.access_address_type import AccessAddressType
from intersight.model.access_configuration_type import AccessConfigurationType
from intersight.api import access_api, ippool_api, organization_api, fabric_api
from ....defaults import DefaultsLoader
import intersight
import logging


class IMCAccessPolicy:
    def __init__(self, client):
        self.api_instance = access_api.AccessApi(client)
        self.ippool_instance = ippool_api.IppoolApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)
        self.fabric_instance = fabric_api.FabricApi(client)

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)


    def get_organization(self,organization_name = 'default',moid=None):
        if moid:
            return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                        object_type="organization.Organization",
                                                        moid=moid)
        odata = {"filter":f"Name eq {organization_name}"}
        organizations = self.organization_instance.get_organization_organization_list(**odata)
        if organizations.results and len(organizations.results) > 0:
            moid = organizations.results[0].moid
        else:
            logging.error("No organization was found with given name")
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=moid)


    def get_imc_access_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'imcaccesspolicy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_address_type(self):
        return AccessAddressType(enable_ip_v4=True, enable_ip_v6=False)

    def create_access_configuration_type(self):
        return AccessConfigurationType(configure_inband=True, configure_out_of_band=False)

    def create_ippool_pool_reference(self, ippool_pool_moid):
        if not ippool_pool_moid:
            return None
        
        # Extra validation: ensure the MOID is actually a valid MOID format
        if not self._is_moid(ippool_pool_moid):
            logging.error(f"Invalid MOID format for IP pool: '{ippool_pool_moid}'. Expected 24-character hex string.")
            return None
            
        return IppoolPoolRelationship(class_id="mo.MoRef", moid=ippool_pool_moid, object_type="ippool.Pool")

    def create_imc_access_policy(self, policy_dict):
        """
        Create an IMC Access Policy from dict data.
        
        Args:
            policy_dict (dict): Policy data containing name, description, organization, and configuration details
            
        Returns:
            bool or dict: True if successful, error dict if failed
        """
        try:
            defaults = self.get_imc_access_policy_default_values()
            name = policy_dict.get("name", "Orbis_IMC_Access_Policy")
            description = policy_dict.get("description", "Orbis IMC Access Policy")
            others = policy_dict.get("others", {})
            
            # Validate required fields
            if not isinstance(policy_dict, dict):
                error_msg = f"Invalid policy_dict type: expected dict, got {type(policy_dict)}"
                logging.error(error_msg)
                return {"error": error_msg}
            
            # Handle address_type - check for both 'access_type' and 'address_type' keys
            access_type_data = others.get("access_type", others.get("address_type", defaults.get("address_type", {})))
            if isinstance(access_type_data, dict):
                address_type = AccessAddressType(
                    enable_ip_v4=access_type_data.get("enable_ip_v4", True),
                    enable_ip_v6=access_type_data.get("enable_ip_v6", False)
                )
            else:
                address_type = self.create_address_type()
            
            # Handle configuration_type - check for both 'access_configuration_type' and 'configuration_type' keys
            config_type_data = others.get("access_configuration_type", others.get("configuration_type", defaults.get("configuration_type", {})))
            if isinstance(config_type_data, dict):
                configuration_type = AccessConfigurationType(
                    configure_inband=config_type_data.get("configure_inband", True),
                    configure_out_of_band=config_type_data.get("configure_out_of_band", False)
                )
            else:
                configuration_type = self.create_access_configuration_type()
                
            organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
            if not organization:
                error_msg = f"Failed to get organization for IMC Access Policy: {name}"
                logging.error(error_msg)
                return {"error": error_msg}
                
            access_policy = AccessPolicy()
            access_policy.name = name
            access_policy.description = description
            access_policy.organization = organization
            
            # Based on Cisco sample code:
            # Only set inband_vlan if configure_inband is True AND we have a valid integer value
            configure_inband = configuration_type.configure_inband if hasattr(configuration_type, 'configure_inband') else False
            inband_vlan_input = policy_dict.get("inband_vlan")
            
            # Handle inband_vlan - can be either a string (VLAN name) or integer (VLAN ID)
            if configure_inband and inband_vlan_input is not None:
                if isinstance(inband_vlan_input, str):
                    # VLAN name - resolve to VLAN ID
                    inband_vlan = self.get_vlan_id_by_name(inband_vlan_input)
                elif isinstance(inband_vlan_input, int):
                    # Already a VLAN ID - validate range
                    inband_vlan = inband_vlan_input if 4 <= inband_vlan_input <= 4093 else None
                else:
                    inband_vlan = None
                    
                if inband_vlan is not None:
                    access_policy.inband_vlan = inband_vlan
                    # Resolve IP pool name to MOID
                    inband_ippool_name = policy_dict.get("inband_ippool_moid", defaults.get("inband_ippool_moid", None))
                    if inband_ippool_name:
                        inband_ippool_moid = self.resolve_ippool_reference(inband_ippool_name)
                        if inband_ippool_moid:  # Only create reference if resolution succeeded
                            inband_pool_ref = self.create_ippool_pool_reference(inband_ippool_moid)
                            if inband_pool_ref:  # Only set if reference creation succeeded
                                access_policy.inband_ip_pool = inband_pool_ref
                            else:
                                logging.warning(f"Failed to create IP pool reference for inband pool: {inband_ippool_name}")
                        else:
                            logging.warning(f"Failed to resolve inband IP pool: {inband_ippool_name}")
            
            # Only set out_of_band settings if configure_out_of_band is True
            configure_out_of_band = configuration_type.configure_out_of_band if hasattr(configuration_type, 'configure_out_of_band') else False
            if configure_out_of_band:
                # Resolve IP pool name to MOID
                oob_ippool_name = policy_dict.get("out_of_band_ippool_moid", policy_dict.get("oob_ippool_moid", defaults.get("out_of_band_ippool_moid", None)))
                if oob_ippool_name:
                    oob_ippool_moid = self.resolve_ippool_reference(oob_ippool_name)
                    if oob_ippool_moid:  # Only create reference if resolution succeeded
                        oob_pool_ref = self.create_ippool_pool_reference(oob_ippool_moid)
                        if oob_pool_ref:  # Only set if reference creation succeeded
                            access_policy.out_of_band_ip_pool = oob_pool_ref
                        else:
                            logging.warning(f"Failed to create IP pool reference for out-of-band pool: {oob_ippool_name}")
                    else:
                        logging.warning(f"Failed to resolve out-of-band IP pool: {oob_ippool_name}")
                else:
                    logging.info("Out-of-band is configured but no IP pool specified")
            else:
                logging.debug("Out-of-band access not configured, skipping out-of-band IP pool setup")
                        
            access_policy.address_type = address_type
            access_policy.configuration_type = configuration_type
            
            # Log configuration summary for debugging
            logging.info(f"IMC Access Policy '{name}' configuration:")
            logging.info(f"  - Inband configured: {configure_inband}")
            logging.info(f"  - Out-of-band configured: {configure_out_of_band}")
            if configure_inband and hasattr(access_policy, 'inband_vlan'):
                logging.info(f"  - Inband VLAN: {access_policy.inband_vlan}")
            if configure_inband and hasattr(access_policy, 'inband_ip_pool'):
                logging.info(f"  - Inband IP Pool: {access_policy.inband_ip_pool.moid if access_policy.inband_ip_pool else 'None'}")
            if configure_out_of_band and hasattr(access_policy, 'out_of_band_ip_pool'):
                logging.info(f"  - Out-of-band IP Pool: {access_policy.out_of_band_ip_pool.moid if access_policy.out_of_band_ip_pool else 'None'}")
            
            # Validate configuration
            if not configure_inband and not configure_out_of_band:
                error_msg = f"IMC Access Policy '{name}' must have either inband or out-of-band access configured"
                logging.error(error_msg)
                return {"error": error_msg}
            
            logging.debug(address_type.to_dict())
            logging.debug(configuration_type.to_dict())
            logging.debug(access_policy.to_dict())
            
            resp_access_policy = self.api_instance.create_access_policy(access_policy)
            logging.info(f"Successfully created IMC Access Policy: {name}")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error creating IMC Access Policy '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error creating IMC Access Policy '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def get_imc_access_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_access_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "inband_vlan": getattr(p, 'inband_vlan', None),
                    "address_type": getattr(p, 'address_type', None),
                    "configuration_type": getattr(p, 'configuration_type', None),
                    "inband_ip_pool": getattr(p, 'inband_ip_pool', None)
                }
            }
        else:
            logging.error("No IMC Access Policy was found with given name")
            return None

    def get_all_imc_access_policies(self):
        try:
            policies = self.api_instance.get_access_policy_list()
            logging.debug(f"Retrieved {len(policies.results)} IMC Access Policies.")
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
                            "inband_vlan": getattr(p, 'inband_vlan', None),
                            "address_type": getattr(p, 'address_type', None),
                            "configuration_type": getattr(p, 'configuration_type', None),
                            "inband_ip_pool": getattr(p, 'inband_ip_pool', None)
                        }
                    })
                return out
            else:
                logging.info("No IMC Access Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling AccessApi->get_access_policy_list: {e}")
            return []

    def update_imc_access_policy(self, policy_name, **kwargs):
        policy = self.get_imc_access_policy(policy_name)
        if policy:
            moid = policy["moid"]
            obj = self.api_instance.get_access_policy_by_moid(moid)
            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_access_policy(moid, obj)
                logging.info(f"IMC Access Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling AccessApi->update_access_policy: {e}")
        else:
            logging.error(f"IMC Access Policy '{policy_name}' not found.")
            return None

    def delete_imc_access_policy(self, policy_name):
        policy = self.get_imc_access_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_access_policy(policy["moid"])
                logging.info(f"IMC Access Policy '{policy_name}' deleted successfully.")
            except intersight.ApiException as e:
                logging.error(f"Exception when calling AccessApi->delete_access_policy: {e}")
        else:
            logging.error(f"IMC Access Policy '{policy_name}' not found.")

    def get_vlan_id_by_name(self, vlan_name):
        """Get VLAN ID by VLAN name or MOID for inband configuration"""
        try:
            if not vlan_name:
                return None
            
            # Check if vlan_name is actually a MOID (24-character hex string)
            if self._is_moid(vlan_name):
                # If it's a MOID, get VLAN by MOID
                try:
                    vlan = self.fabric_instance.get_fabric_vlan_by_moid(vlan_name)
                    if vlan and hasattr(vlan, 'vlan_id'):
                        vlan_id = vlan.vlan_id
                        # Validate VLAN ID is in valid range for inband access
                        if 4 <= vlan_id <= 4093:
                            logging.debug(f"Found VLAN with MOID '{vlan_name}' and ID: {vlan_id}")
                            return vlan_id  # Return the VLAN ID (int), not the name (str)
                        else:
                            logging.error(f"VLAN with MOID '{vlan_name}' has invalid ID {vlan_id}. Inband VLAN ID must be between 4 and 4093.")
                            return None
                    else:
                        logging.error(f"No VLAN found with MOID '{vlan_name}'")
                        return None
                except intersight.ApiException as e:
                    logging.error(f"Error fetching VLAN by MOID '{vlan_name}': {e}")
                    return None
            else:
                # If it's a name, search by name
                odata = {"filter": f"Name eq '{vlan_name}'"}
                vlans = self.fabric_instance.get_fabric_vlan_list(**odata)
                
                if vlans.results and len(vlans.results) > 0:
                    vlan = vlans.results[0]
                    vlan_id = vlan.vlan_id
                    
                    # Validate VLAN ID is in valid range for inband access
                    if 4 <= vlan_id <= 4093:
                        logging.debug(f"Found VLAN '{vlan_name}' with ID: {vlan_id}")
                        return vlan_id
                    else:
                        logging.error(f"VLAN '{vlan_name}' has invalid ID {vlan_id}. Inband VLAN ID must be between 4 and 4093.")
                        return None
                else:
                    logging.error(f"No VLAN found with name '{vlan_name}'")
                    return None
                
        except intersight.ApiException as e:
            logging.error(f"Error fetching VLAN by name/MOID '{vlan_name}': {e}")
            return None
        except Exception as e:
            logging.error(f"Unexpected error fetching VLAN '{vlan_name}': {e}")
            return None

    def _is_moid(self, value):
        """Check if a value looks like a MOID (24 character hex string)."""
        return isinstance(value, str) and len(value) == 24 and all(c in '0123456789abcdef' for c in value.lower())

    def resolve_ippool_reference(self, pool_name):
        """Resolve an IP pool name to its MOID using direct API queries."""
        try:
            # If it's already a MOID, return it
            if self._is_moid(pool_name):
                return pool_name
                
            # Query for IP pools with matching name
            odata = {"filter": f"Name eq '{pool_name}'"}
            response = self.ippool_instance.get_ippool_pool_list(**odata)
            
            if response.results and len(response.results) > 0:
                moid = response.results[0].moid
                logging.debug(f"Found IP pool '{pool_name}' with MOID: {moid}")
                return moid
            
            logging.warning(f"IP Pool '{pool_name}' not found")
            return None
            
        except Exception as e:
            logging.error(f"Error resolving IP pool reference for '{pool_name}': {e}")
            return None
