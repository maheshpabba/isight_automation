import intersight
import logging
from intersight.api import server_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.server_profile_template import ServerProfileTemplate
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship
from intersight.model.uuidpool_pool_relationship import UuidpoolPoolRelationship


class ServerProfileTemplateManager:
    def __init__(self, client):
        self.client = client
        self.api_instance = server_api.ServerApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

    def resolve_policy_reference(self, policy_name, policy_type_mapping):
        """Resolve a policy name to its MOID using direct API queries."""
        try:
            # If it's already a MOID, return it
            if self._is_moid(policy_name):
                return policy_name
            
            # Map policy types to their corresponding API modules
            from intersight.api import (
                bios_api, boot_api, vmedia_api, access_api, 
                iam_api, vnic_api, storage_api, kvm_api, power_api, thermal_api,
                ipmioverlan_api, sol_api, snmp_api, ssh_api, syslog_api, firmware_api
            )
            
            api_mapping = {
                'bios_policy': (bios_api.BiosApi, 'get_bios_policy_list'),
                'boot_policy': (boot_api.BootApi, 'get_boot_precision_policy_list'),
                'vmedia_policy': (vmedia_api.VmediaApi, 'get_vmedia_policy_list'),
                'imc_access_policy': (access_api.AccessApi, 'get_access_policy_list'),
                'local_user_policy': (iam_api.IamApi, 'get_iam_end_point_user_policy_list'),
                'lan_connectivity_policy': (vnic_api.VnicApi, 'get_vnic_lan_connectivity_policy_list'),
                'san_connectivity_policy': (vnic_api.VnicApi, 'get_vnic_san_connectivity_policy_list'),
                'storage_policy': (storage_api.StorageApi, 'get_storage_storage_policy_list'),
                'kvm_policy': (kvm_api.KvmApi, 'get_kvm_policy_list'),
                'power_policy': (power_api.PowerApi, 'get_power_policy_list'),
                'thermal_policy': (thermal_api.ThermalApi, 'get_thermal_policy_list'),
                'ipmi_over_lan_policy': (ipmioverlan_api.IpmioverlanApi, 'get_ipmioverlan_policy_list'),
                'ldap_policy': (iam_api.IamApi, 'get_iam_ldap_policy_list'),
                'sol_policy': (sol_api.SolApi, 'get_sol_policy_list'),
                'snmp_policy': (snmp_api.SnmpApi, 'get_snmp_policy_list'),
                'ssh_policy': (ssh_api.SshApi, 'get_ssh_policy_list'),
                'syslog_policy': (syslog_api.SyslogApi, 'get_syslog_policy_list'),
                'firmware_policy': (firmware_api.FirmwareApi, 'get_firmware_policy_list')
            }
            
            if policy_type_mapping in api_mapping:
                api_class, method_name = api_mapping[policy_type_mapping]
                api_instance = api_class(self.client)
                method = getattr(api_instance, method_name)
                
                # Query for policies with matching name
                odata = {"filter": f"Name eq '{policy_name}'"}
                response = method(**odata)
                
                if response.results and len(response.results) > 0:
                    moid = response.results[0].moid
                    logging.debug(f"Found policy '{policy_name}' with MOID: {moid}")
                    return moid
            
            logging.warning(f"Policy '{policy_name}' not found or unsupported policy type: {policy_type_mapping}")
            return None
            
        except Exception as e:
            logging.error(f"Error resolving policy reference for '{policy_name}': {e}")
            return None

    def resolve_uuid_pool_reference(self, pool_name):
        """Resolve a UUID pool name to its MOID using direct API queries."""
        try:
            # If it's already a MOID, return it
            if self._is_moid(pool_name):
                return pool_name
                
            from intersight.api import uuidpool_api
            
            api_instance = uuidpool_api.UuidpoolApi(self.client)
            # Query for UUID pools with matching name
            odata = {"filter": f"Name eq '{pool_name}'"}
            response = api_instance.get_uuidpool_pool_list(**odata)
            
            if response.results and len(response.results) > 0:
                moid = response.results[0].moid
                logging.debug(f"Found UUID pool '{pool_name}' with MOID: {moid}")
                return moid
            
            logging.warning(f"UUID Pool '{pool_name}' not found")
            return None
            
        except Exception as e:
            logging.error(f"Error resolving UUID pool reference for '{pool_name}': {e}")
            return None

    def get_organization(self, organization_name='default'):
        """Get organization reference by name or MOID."""
        try:
            # If it looks like a MOID, use it directly
            if self._is_moid(organization_name):
                return OrganizationOrganizationRelationship(
                    class_id="mo.MoRef",
                    object_type="organization.Organization",
                    moid=organization_name
                )
            
            # Otherwise, look up by name
            odata = {"filter": f"Name eq '{organization_name}'"}
            organizations = self.organization_instance.get_organization_organization_list(**odata)
            if organizations.results and len(organizations.results) > 0:
                moid = organizations.results[0].moid
                return OrganizationOrganizationRelationship(
                    class_id="mo.MoRef",
                    object_type="organization.Organization",
                    moid=moid
                )
            else:
                logging.error(f"No organization found with name: {organization_name}")
                return None
        except Exception as e:
            logging.error(f"Error getting organization '{organization_name}': {e}")
            return None

    def get_server_profile_template_list(self, name=None):
        """Get all server profile templates, or filter by name."""
        try:
            if name:
                odata = {"filter": f"Name eq '{name}'"}
                response = self.api_instance.get_server_profile_template_list(**odata)
            else:
                response = self.api_instance.get_server_profile_template_list()
            # Only return name, description, org, and policy_bucket in others
            result = []
            for item in (response.results if hasattr(response, 'results') else []):
                d = item.to_dict() if hasattr(item, 'to_dict') else item
                result.append({
                    'name': d.get('name'),
                    'description': d.get('description'),
                    'org': d.get('organization', {}).get('name') if isinstance(d.get('organization'), dict) else d.get('organization'),
                    'others': {
                        'policy_bucket': d.get('policy_bucket')
                    }
                })
            return result
        except intersight.ApiException as e:
            logging.error(f"Error fetching server profile templates: {e}")
            return []

    def get_server_profile_template_by_moid(self, moid):
        """Get a server profile template by its MoID."""
        try:
            obj = self.api_instance.get_server_profile_template_by_moid(moid)
            return obj.to_dict() if hasattr(obj, 'to_dict') else obj
        except intersight.ApiException as e:
            logging.error(f"Error fetching server profile template by MoID: {e}")
            return None

    def create_server_profile_template(self, template_data):
        """
        Create a new server profile template from asbuilt.json data.
        
        Args:
            template_data (dict): Template data from asbuilt.json containing:
                - name: Template name
                - description: Template description
                - organization: Organization name or MOID
                - uuid_pool: UUID pool name (optional)
                - Various policy names that will be resolved to MOIDs
        
        Returns:
            bool or dict: True if successful, error response if failed
        """
        try:
            # Validate required fields
            if not isinstance(template_data, dict):
                error_msg = f"Invalid template_data type: expected dict, got {type(template_data)}"
                logging.error(error_msg)
                return {"error": error_msg}

            name = template_data.get('name')
            if not name:
                error_msg = "Template name is required"
                logging.error(error_msg)
                return {"error": error_msg}

            # Get organization
            organization_name = template_data.get('organization', 'default')
            organization = self.get_organization(organization_name)
            if not organization:
                error_msg = f"Failed to get organization: {organization_name}"
                logging.error(error_msg)
                return {"error": error_msg}

            # Prepare template parameters
            template_params = {
                'name': name,
                'organization': organization,
                'description': template_data.get('description', ''),
            }

            # Resolve UUID pool if provided
            uuid_pool = template_data.get('uuid_pool')
            if uuid_pool:
                uuid_pool_moid = self.resolve_uuid_pool_reference(uuid_pool)
                if uuid_pool_moid:
                    uuid_pool_ref = self.create_uuid_pool_reference(uuid_pool_moid)
                    if uuid_pool_ref:
                        template_params['uuid_pool'] = uuid_pool_ref
                        logging.debug(f"Resolved UUID Pool '{uuid_pool}' to MOID: {uuid_pool_moid}")
                    else:
                        logging.warning(f"Failed to create UUID pool reference for: {uuid_pool}")
                else:
                    logging.warning(f"UUID Pool '{uuid_pool}' not found, continuing without it")

            # Policy references to resolve
            policy_references = []
            policy_fields = [
                'bios_policy', 'boot_policy', 'vmedia_policy', 'imc_access_policy',
                'local_user_policy', 'lan_connectivity_policy', 'san_connectivity_policy', 'storage_policy',
                'kvm_policy', 'power_policy', 'thermal_policy',
                'ipmi_over_lan_policy', 'ldap_policy', 'sol_policy', 'snmp_policy',
                'ssh_policy', 'syslog_policy', 'firmware_policy'
            ]
            
            for policy_field in policy_fields:
                policy_name = template_data.get(policy_field)
                if policy_name:
                    # Skip if it's already a MOID (contains hex characters)
                    if self._is_moid(policy_name):
                        policy_moid = policy_name
                    else:
                        policy_moid = self.resolve_policy_reference(policy_name, policy_field)
                    
                    if policy_moid:
                        policy_references.append(PolicyAbstractPolicyRelationship(
                            moid=policy_moid,
                            object_type=self._get_policy_object_type(policy_field),
                            class_id="mo.MoRef"
                        ))
                        logging.debug(f"Resolved {policy_field} '{policy_name}' to MOID: {policy_moid}")
                    else:
                        logging.warning(f"Could not resolve {policy_field}: {policy_name}")

            if policy_references:
                template_params['policy_bucket'] = policy_references

            # Create the server profile template
            ser_pro = ServerProfileTemplate(**template_params)
            api_response = self.api_instance.create_server_profile_template(ser_pro)
            
            logging.info(f"Successfully created Server Profile Template: {name}")
            logging.debug(f"Api Response: {api_response}")
            return True

        except intersight.ApiException as e:
            error_msg = f"Intersight API error creating Server Profile Template '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error creating Server Profile Template '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def _is_moid(self, value):
        """Check if a value looks like a MOID (24 character hex string)."""
        return isinstance(value, str) and len(value) == 24 and all(c in '0123456789abcdef' for c in value.lower())

    def _get_policy_object_type(self, policy_field):
        """Get the correct object type for a policy field."""
        policy_type_mapping = {
            'bios_policy': 'bios.Policy',
            'boot_policy': 'boot.PrecisionPolicy',
            'vmedia_policy': 'vmedia.Policy',
            'imc_access_policy': 'access.Policy',
            'local_user_policy': 'iam.EndPointUserPolicy',
            'lan_connectivity_policy': 'vnic.LanConnectivityPolicy',
            'san_connectivity_policy': 'vnic.SanConnectivityPolicy',
            'storage_policy': 'storage.StoragePolicy',
            'kvm_policy': 'kvm.Policy',
            'power_policy': 'power.Policy',
            'thermal_policy': 'thermal.Policy',
            'ipmi_over_lan_policy': 'ipmioverlan.Policy',
            'ldap_policy': 'iam.LdapPolicy',
            'sol_policy': 'sol.Policy',
            'snmp_policy': 'snmp.Policy',
            'ssh_policy': 'ssh.Policy',
            'syslog_policy': 'syslog.Policy',
            'firmware_policy': 'firmware.Policy'
        }
        return policy_type_mapping.get(policy_field, 'policy.AbstractPolicy')

    def create_server_profile_template_legacy(self, name, organization_name='default', policy_bucket=None, uuid_pool=None, **kwargs):
        """
        Legacy method for backwards compatibility.
        Creates a server profile template with direct parameters.
        """
        logging.warning("Using deprecated create_server_profile_template_legacy method. Consider using dict-based create_server_profile_template instead.")
        
        organization = self.get_organization(organization_name)
        if not organization:
            return {"error": f"Failed to get organization: {organization_name}"}
        
        # If uuid_pool is provided, we need to get the UUID pool MOID and include it in the template
        if uuid_pool:
            uuid_pool_moid = self.resolve_uuid_pool_reference(uuid_pool)
            if uuid_pool_moid:
                uuid_pool_ref = self.create_uuid_pool_reference(uuid_pool_moid)
                if uuid_pool_ref:
                    kwargs['uuid_pool'] = uuid_pool_ref
                    logging.debug(f"Assigned UUID Pool: {uuid_pool} (MOID: {uuid_pool_moid})")
                else:
                    logging.warning(f"Failed to create UUID pool reference for: {uuid_pool}")
            else:
                logging.warning(f"UUID Pool '{uuid_pool}' not found. Template will be created without UUID pool assignment.")
        
        ser_pro = ServerProfileTemplate(name=name, organization=organization, policy_bucket=policy_bucket, **kwargs)
        try:
            api_response = self.api_instance.create_server_profile_template(ser_pro)
            logging.debug(f"Api Response: {api_response}")
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling ServerApi->create_server_profile_template: {e}")
            return e.body

    def delete_server_profile_template(self, moid):
        """Delete a server profile template by its MoID."""
        try:
            self.api_instance.delete_server_profile_template(moid)
            logging.debug(f"Deleted Server Profile Template with Moid: {moid}")
            return True
        except intersight.ApiException as e:
            logging.error(f"Error deleting Server Profile Template: {e}")
            return False

    def update_server_profile_template(self, moid, **kwargs):
        """Update a server profile template by its MoID. kwargs can include any updatable fields."""
        try:
            obj = self.api_instance.get_server_profile_template_by_moid(moid)
            for key, value in kwargs.items():
                setattr(obj, key, value)
            updated = self.api_instance.update_server_profile_template(moid, obj)
            logging.debug(f"Server Profile Template '{moid}' updated successfully.")
            return updated.to_dict() if hasattr(updated, 'to_dict') else updated
        except intersight.ApiException as e:
            logging.error(f"Error updating Server Profile Template: {e}")
            return None

    def create_uuid_pool_reference(self, uuid_pool_moid):
        """Create a UuidpoolPoolRelationship object from a MOID."""
        if not uuid_pool_moid:
            return None
        
        # Extra validation: ensure the MOID is actually a valid MOID format
        if not self._is_moid(uuid_pool_moid):
            logging.error(f"Invalid MOID format for UUID pool: '{uuid_pool_moid}'. Expected 24-character hex string.")
            return None
            
        return UuidpoolPoolRelationship(
            class_id="mo.MoRef",
            moid=uuid_pool_moid,
            object_type="uuidpool.Pool"
        )
