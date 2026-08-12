import intersight
import logging
from intersight.api import fabric_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.fabric_switch_cluster_profile_template import FabricSwitchClusterProfileTemplate
from intersight.model.fabric_switch_profile_template import FabricSwitchProfileTemplate
from intersight.model.fabric_switch_profile_template_relationship import FabricSwitchProfileTemplateRelationship
from intersight.model.fabric_switch_cluster_profile_template_relationship import FabricSwitchClusterProfileTemplateRelationship
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship

class DomainProfileTemplateManager:
    def __init__(self, client):
        self.client = client
        self.api_instance = fabric_api.FabricApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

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

    def get_domain_profile_template_list(self, name=None):
        try:
            if name:
                odata = {"filter": f"Name eq '{name}'"}
                response = self.api_instance.get_fabric_switch_profile_list(**odata)
            else:
                response = self.api_instance.get_fabric_switch_profile_list()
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
            logging.error(f"Error fetching domain profile templates: {e}")
            return []

    def get_domain_profile_template_by_moid(self, moid):
        try:
            obj = self.api_instance.get_fabric_switch_profile_by_moid(moid)
            return obj.to_dict() if hasattr(obj, 'to_dict') else obj
        except intersight.ApiException as e:
            logging.error(f"Error fetching domain profile template by MoID: {e}")
            return None

    def create_domain_profile_template(self, template_data):
        """
        Create a domain profile template from asbuilt.json data.
        
        Args:
            template_data (dict): Template data from asbuilt.json containing:
                - name: Template name
                - description: Template description
                - organization: Organization name or MOID
                - multicast_policy: Multicast policy name (optional)
                - Vlan Policy/vlan_policy: VLAN policy name (optional)
                - ethernet_network_policy: Ethernet network policy name (optional)
        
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

            # Get organization reference
            organization_moid = template_data.get("organization")
            if organization_moid:
                organization = OrganizationOrganizationRelationship(
                    class_id="mo.MoRef",
                    object_type="organization.Organization", 
                    moid=organization_moid
                )
            else:
                organization = self.get_organization()
            
            if not organization:
                error_msg = f"Failed to get organization reference"
                logging.error(error_msg)
                return {"error": error_msg}
            
            # Step 1: Create the domain cluster profile template first (without switch templates)
            domain_template_config = {
                "name": name,
                "description": template_data.get("description", ""),
                "class_id": "fabric.SwitchClusterProfileTemplate",
                "object_type": "fabric.SwitchClusterProfileTemplate",
                "organization": organization
            }
            
            # Create the domain cluster profile template
            domain_template = FabricSwitchClusterProfileTemplate(**domain_template_config)
            cluster_response = self.api_instance.create_fabric_switch_cluster_profile_template(domain_template)
            
            logging.info(f"Successfully created Domain Cluster Profile Template: {name}")
            logging.debug(f"Cluster Template Response: {cluster_response}")
            
            # Step 2: Create individual switch profile templates that reference the cluster template
            switch_template_references = []
            
            # Create cluster template relationship for switch templates
            cluster_relationship = FabricSwitchClusterProfileTemplateRelationship(
                class_id="mo.MoRef",
                object_type="fabric.SwitchClusterProfileTemplate",
                moid=cluster_response.moid
            )
            
            # Create switch profile templates for both switches (A and B)
            for switch_id in ['A', 'B']:
                switch_template_name = f"{name}_Switch_{switch_id}"
                switch_template = self._create_switch_profile_template(
                    switch_template_name, 
                    template_data, 
                    organization, 
                    switch_id,
                    cluster_relationship
                )
                
                if isinstance(switch_template, dict) and 'error' in switch_template:
                    # If switch template creation fails, we should clean up the cluster template
                    try:
                        self.api_instance.delete_fabric_switch_cluster_profile_template(cluster_response.moid)
                    except Exception as cleanup_error:
                        logging.error(f"Failed to cleanup cluster template after switch template error: {cleanup_error}")
                    return switch_template  # Return error from switch template creation
                
                if switch_template:
                    switch_template_references.append(FabricSwitchProfileTemplateRelationship(
                        class_id="mo.MoRef",
                        object_type="fabric.SwitchProfileTemplate", 
                        moid=switch_template.moid
                    ))
            
            # Step 3: Update the cluster template to include the switch template references
            if switch_template_references:
                # Create a new cluster template object with only writable properties for the update
                update_cluster_config = {
                    "class_id": "fabric.SwitchClusterProfileTemplate",
                    "object_type": "fabric.SwitchClusterProfileTemplate",
                    "name": cluster_response.name,
                    "description": cluster_response.description,
                    "organization": cluster_response.organization,
                    "switch_profile_templates": switch_template_references
                }
                
                # Copy other writable properties if they exist
                if hasattr(cluster_response, 'tags') and cluster_response.tags:
                    update_cluster_config["tags"] = cluster_response.tags
                if hasattr(cluster_response, 'version_context') and cluster_response.version_context:
                    update_cluster_config["version_context"] = cluster_response.version_context
                
                update_cluster_template = FabricSwitchClusterProfileTemplate(**update_cluster_config)
                updated_cluster = self.api_instance.update_fabric_switch_cluster_profile_template(
                    cluster_response.moid, 
                    update_cluster_template
                )
                logging.info(f"Updated Domain Cluster Profile Template with switch templates: {name}")
                logging.debug(f"Updated Cluster Response: {updated_cluster}")
            
            logging.info(f"Successfully created complete Domain Profile Template: {name}")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error creating Domain Profile Template '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error creating Domain Profile Template '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def delete_domain_profile_template(self, moid):
        try:
            self.api_instance.delete_fabric_switch_profile(moid)
            logging.debug(f"Deleted Domain Profile Template with Moid: {moid}")
            return True
        except intersight.ApiException as e:
            logging.error(f"Error deleting Domain Profile Template: {e}")
            return False

    def update_domain_profile_template(self, moid, **kwargs):
        try:
            obj = self.api_instance.get_fabric_switch_profile_by_moid(moid)
            for key, value in kwargs.items():
                setattr(obj, key, value)
            updated = self.api_instance.update_fabric_switch_profile(moid, obj)
            logging.debug(f"Domain Profile Template '{moid}' updated successfully.")
            return updated.to_dict() if hasattr(updated, 'to_dict') else updated
        except intersight.ApiException as e:
            logging.error(f"Error updating Domain Profile Template: {e}")
            return None

    def _is_moid(self, value):
        """Check if a value looks like a MOID (24 character hex string)."""
        return isinstance(value, str) and len(value) == 24 and all(c in '0123456789abcdef' for c in value.lower())

    def resolve_policy_reference(self, policy_name, policy_type):
        """Resolve a policy name to its MOID using direct API queries."""
        try:
            # If it's already a MOID, return it
            if self._is_moid(policy_name):
                return policy_name
            
            # Map policy types to their corresponding API modules
            from intersight.api import fabric_api, vnic_api
            
            api_mapping = {
                'multicast_policy': (fabric_api.FabricApi, 'get_fabric_multicast_policy_list'),
                'vlan_policy': (fabric_api.FabricApi, 'get_fabric_eth_network_policy_list'),
                'ethernet_network_policy': (vnic_api.VnicApi, 'get_vnic_eth_network_policy_list')
            }
            
            if policy_type in api_mapping:
                api_class, method_name = api_mapping[policy_type]
                api_instance = api_class(self.client)
                method = getattr(api_instance, method_name)
                
                # Query for policies with matching name
                odata = {"filter": f"Name eq '{policy_name}'"}
                response = method(**odata)
                
                if response.results and len(response.results) > 0:
                    moid = response.results[0].moid
                    logging.debug(f"Found policy '{policy_name}' with MOID: {moid}")
                    return moid
            
            logging.warning(f"Policy '{policy_name}' not found or unsupported policy type: {policy_type}")
            return None
            
        except Exception as e:
            logging.error(f"Error resolving policy reference for '{policy_name}': {e}")
            return None

    def _create_switch_profile_template(self, switch_template_name, template_data, organization, switch_id, cluster_relationship=None):
        """
        Create an individual switch profile template with policies attached.
        
        Args:
            switch_template_name (str): Name for the switch template
            template_data (dict): Original template data containing policy references
            organization: Organization relationship object
            switch_id (str): Switch ID ('A' or 'B')
            cluster_relationship: FabricSwitchClusterProfileTemplateRelationship object (optional)
        
        Returns:
            FabricSwitchProfileTemplate object or error dict
        """
        try:
            # Build switch profile template configuration
            switch_config = {
                "name": switch_template_name,
                "description": f"Switch {switch_id} template for {template_data.get('name', 'domain template')}",
                "class_id": "fabric.SwitchProfileTemplate",
                "object_type": "fabric.SwitchProfileTemplate",
                "switch_id": switch_id
            }
            
            # Handle policy references - collect them into policy_bucket
            policy_references = []
            
            # Add multicast_policy if provided
            multicast_policy = template_data.get("multicast_policy")
            if multicast_policy:
                policy_moid = self.resolve_policy_reference(multicast_policy, "multicast_policy")
                if policy_moid:
                    policy_references.append(PolicyAbstractPolicyRelationship(
                        moid=policy_moid,
                        object_type="fabric.MulticastPolicy",
                        class_id="mo.MoRef"
                    ))
                    logging.debug(f"Resolved multicast_policy '{multicast_policy}' to MOID: {policy_moid}")
            
            # Add vlan policy if provided  
            vlan_policy = template_data.get("Vlan Policy") or template_data.get("vlan_policy")
            if vlan_policy:
                policy_moid = self.resolve_policy_reference(vlan_policy, "vlan_policy")
                if policy_moid:
                    policy_references.append(PolicyAbstractPolicyRelationship(
                        moid=policy_moid,
                        object_type="fabric.EthNetworkPolicy",
                        class_id="mo.MoRef"
                    ))
                    logging.debug(f"Resolved vlan_policy '{vlan_policy}' to MOID: {policy_moid}")
            
            # Add ethernet network policy if provided
            ethernet_network_policy = template_data.get("ethernet_network_policy")
            if ethernet_network_policy:
                policy_moid = self.resolve_policy_reference(ethernet_network_policy, "ethernet_network_policy")
                if policy_moid:
                    policy_references.append(PolicyAbstractPolicyRelationship(
                        moid=policy_moid,
                        object_type="vnic.EthNetworkPolicy",
                        class_id="mo.MoRef"
                    ))
                    logging.debug(f"Resolved ethernet_network_policy '{ethernet_network_policy}' to MOID: {policy_moid}")
            
            # Add policy bucket to switch template
            if policy_references:
                switch_config["policy_bucket"] = policy_references
            
            # Add cluster template reference if provided
            if cluster_relationship:
                switch_config["switch_cluster_profile_template"] = cluster_relationship
            
            # Create the switch profile template
            switch_template = FabricSwitchProfileTemplate(**switch_config)
            api_response = self.api_instance.create_fabric_switch_profile_template(switch_template)
            
            logging.info(f"Successfully created Switch Profile Template: {switch_template_name}")
            return api_response
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error creating Switch Profile Template '{switch_template_name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg}
        except Exception as e:
            error_msg = f"Unexpected error creating Switch Profile Template '{switch_template_name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg}

    # NOTE: Template cluster profile creation method removed - using FabricSwitchClusterProfileTemplate instead
