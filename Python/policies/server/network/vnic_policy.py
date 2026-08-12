import intersight
import sys
import logging

from intersight.api import vnic_api, organization_api, fabric_api, macpool_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.vnic_eth_if import VnicEthIf
from intersight.model.vnic_placement_settings import VnicPlacementSettings
from intersight.model.mo_mo_ref import MoMoRef
from intersight.model.fabric_eth_network_group_policy_relationship import FabricEthNetworkGroupPolicyRelationship
from intersight.model.vnic_cdn import VnicCdn

class VnicPolicy:
    def __init__(self, api_client):
        self.api_instance = vnic_api.VnicApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)
        self.fabric_instance = fabric_api.FabricApi(api_client)
        self.macpool_instance = macpool_api.MacpoolApi(api_client)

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

    def get_vnic_policy_default_values(self):
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'vnicpolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for VnicPolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}
    
    def get_policy_moid_by_name(self, policy_name, policy_type):
        """
        Resolve policy name to MOID based on policy type
        """
        try:
            if not policy_name:
                return None
                
            odata = {"filter": f"Name eq '{policy_name}'"}
            
            if policy_type == 'ethernet_adapter_policy':
                policies = self.api_instance.get_vnic_eth_adapter_policy_list(**odata)
            elif policy_type == 'ethernet_network_policy':
                policies = self.api_instance.get_vnic_eth_network_policy_list(**odata)
            elif policy_type == 'ethernet_qos_policy':
                policies = self.api_instance.get_vnic_eth_qos_policy_list(**odata)
            elif policy_type == 'ethernet_network_control_policy':
                policies = self.fabric_instance.get_fabric_eth_network_control_policy_list(**odata)
            elif policy_type == 'ethernet_network_group_policy':
                policies = self.fabric_instance.get_fabric_eth_network_group_policy_list(**odata)
            elif policy_type == 'mac_pool':
                policies = self.macpool_instance.get_macpool_pool_list(**odata)
            elif policy_type == 'lan_connectivity_policy':
                policies = self.api_instance.get_vnic_lan_connectivity_policy_list(**odata)
            else:
                logging.error(f"Unknown policy type: {policy_type}")
                return None
            
            if policies.results and len(policies.results) > 0:
                moid = policies.results[0].moid
                logging.debug(f"Found {policy_type} '{policy_name}' with MOID: {moid}")
                return moid
            else:
                logging.error(f"No {policy_type} found with name '{policy_name}'")
                return None
                
        except intersight.ApiException as e:
            logging.error(f"Error fetching {policy_type} by name '{policy_name}': {e}")
            return None
        except Exception as e:
            logging.error(f"Unexpected error fetching {policy_type} '{policy_name}': {e}")
            return None

    def resolve_policy_reference(self, policy_name_or_moid, policy_type):
        """
        Resolve policy reference - if it's a name, convert to MOID
        """
        if not policy_name_or_moid:
            return None
            
        # Check if it's already a MOID (hexadecimal string, typically 24 chars)
        if len(policy_name_or_moid) == 24 and all(c in '0123456789abcdef' for c in policy_name_or_moid.lower()):
            return policy_name_or_moid
        
        # It's a name, resolve to MOID
        return self.get_policy_moid_by_name(policy_name_or_moid, policy_type)

    def create_vnic_policy(self, policy_dict):
        """
        Create a VNIC Ethernet Interface with all dependencies
        """
        try:
            defaults = self.get_vnic_policy_default_values()
            organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
            
            # Debug: Log the input policy_dict
            logging.debug(f"Creating VNIC policy with input: {policy_dict}")
            
            # Build the VNIC configuration
            vnic_config = {
                'name': policy_dict["name"],
                # 'description': policy_dict.get("description", ""),
                # 'organization': organization,
                'class_id': 'vnic.EthIf',
                'object_type': 'vnic.EthIf'
            }
            
            # Extract data from others section and merge with top-level fields
            others = policy_dict.get('others', {})
            
            # Handle MAC address configuration with proper precedence: top-level > others
            mac_address_type = policy_dict.get('mac_address_type')
            if mac_address_type is None:
                mac_address_type = others.get('mac_address_type')
            if mac_address_type:
                vnic_config['mac_address_type'] = mac_address_type
            
            static_mac_address = policy_dict.get('static_mac_address')
            if static_mac_address is None:
                static_mac_address = others.get('static_mac_address')
            if static_mac_address:
                vnic_config['static_mac_address'] = static_mac_address
            
            # Handle placement settings - CRITICAL: switch_id is mandatory for VNIC placement
            placement_data = policy_dict.get('placement') or others.get('placement')
            
            # Get order with proper precedence: top-level > others
            order = policy_dict.get('order')
            if order is None:
                order = others.get('order')
            
            # Get switch_id with proper precedence: top-level > others > placement_data
            switch_id = policy_dict.get('switch_id')
            if switch_id is None:
                switch_id = others.get('switch_id')
            
            # Create placement settings object
            placement = VnicPlacementSettings()
            
            # Set order if provided
            if order:
                placement.order = int(order)
            
            # Handle placement data if provided
            if placement_data:
                # Handle automatic placement settings
                if 'auto_pci_link' in placement_data:
                    placement.auto_pci_link = placement_data['auto_pci_link']
                    logging.debug(f"Setting auto_pci_link for VNIC '{policy_dict['name']}': {placement_data['auto_pci_link']}")
                
                if 'auto_slot_id' in placement_data:
                    placement.auto_slot_id = placement_data['auto_slot_id']
                    logging.debug(f"Setting auto_slot_id for VNIC '{policy_dict['name']}': {placement_data['auto_slot_id']}")
                
                # Handle manual placement settings (only if auto settings are not enabled)
                if not placement_data.get('auto_slot_id', False) and 'id' in placement_data:
                    placement.id = placement_data.get('id', '')
                    logging.debug(f"Setting manual slot ID for VNIC '{policy_dict['name']}': {placement_data['id']}")
                
                if not placement_data.get('auto_pci_link', False) and 'pci_link' in placement_data:
                    placement.pci_link = placement_data.get('pci_link', 0)
                    logging.debug(f"Setting manual PCI link for VNIC '{policy_dict['name']}': {placement_data['pci_link']}")
                
                # Handle PCI link assignment mode if provided
                if 'pci_link_assignment_mode' in placement_data:
                    placement.pci_link_assignment_mode = placement_data['pci_link_assignment_mode']
                    logging.debug(f"Setting PCI link assignment mode for VNIC '{policy_dict['name']}': {placement_data['pci_link_assignment_mode']}")
                
                # Only use switch_id from placement_data if not specified at higher levels
                if switch_id is None and 'switch_id' in placement_data:
                    switch_id = placement_data['switch_id']
                    logging.debug(f"Using switch_id from placement_data for VNIC '{policy_dict['name']}': {switch_id}")
            
            # Set switch_id - this is MANDATORY for VNIC to be placed on Fabric Interconnect
            if switch_id:
                placement.switch_id = switch_id
                logging.debug(f"Setting switch_id for VNIC '{policy_dict['name']}': {switch_id}")
            else:
                # Default to switch A if not specified to prevent the error
                default_switch_id = "A"
                placement.switch_id = default_switch_id
                logging.warning(f"No switch_id specified for VNIC '{policy_dict['name']}', defaulting to switch '{default_switch_id}'")
            
            # Always add placement settings to ensure switch_id is set
            vnic_config['placement'] = placement
            
            # Handle CDN (Consistent Device Naming) with proper precedence: top-level > others
            cdn_value = policy_dict.get('cdn')
            if cdn_value is None:
                cdn_value = others.get('cdn')
            if cdn_value:
                if isinstance(cdn_value, str):
                    vnic_config['cdn'] = VnicCdn(value=cdn_value)
                else:
                    vnic_config['cdn'] = cdn_value
            
            # Handle failover settings with proper precedence: top-level > others
            failover_enabled = policy_dict.get('failover_enabled')
            if failover_enabled is None:
                failover_enabled = others.get('failover_enabled')
            if failover_enabled is not None:
                vnic_config['failover_enabled'] = failover_enabled
                logging.debug(f"Setting failover_enabled for VNIC '{policy_dict['name']}': {failover_enabled}")
            
            # Handle pin group name with proper precedence: top-level > others
            pin_group_name = policy_dict.get('pin_group_name')
            if pin_group_name is None:
                pin_group_name = others.get('pin_group_name')
            if pin_group_name:
                vnic_config['pin_group_name'] = pin_group_name
            
            # Handle policy dependencies - create MoMoRef relationships with proper MOID resolution
            policy_relationships = {
                'eth_adapter_policy': 'ethernet_adapter_policy',
                'eth_network_policy': 'ethernet_network_policy', 
                'eth_qos_policy': 'ethernet_qos_policy',
                'fabric_eth_network_control_policy': 'ethernet_network_control_policy',
                'mac_pool': 'mac_pool',
                'lan_connectivity_policy': 'lan_connectivity_policy'
            }
            
            for vnic_attr, policy_key in policy_relationships.items():
                policy_name_or_moid = policy_dict.get(policy_key)
                if policy_name_or_moid:
                    resolved_moid = self.resolve_policy_reference(policy_name_or_moid, policy_key)
                    if resolved_moid:
                        vnic_config[vnic_attr] = MoMoRef(
                            class_id="mo.MoRef",
                            object_type=self._get_object_type_for_policy(policy_key),
                            moid=resolved_moid
                        )
                        logging.debug(f"Added {vnic_attr} with MOID: {resolved_moid}")
                    else:
                        logging.warning(f"Could not resolve {policy_key}: {policy_name_or_moid}")
                else:
                    # Log which mandatory policies are missing
                    if policy_key == 'ethernet_network_policy':
                        logging.error(f"Mandatory {policy_key} is missing from policy_dict")
                    else:
                        logging.debug(f"Optional {policy_key} not provided")
            
            # Handle fabric_eth_network_group_policy separately as it requires a list
            network_group_policies = policy_dict.get('fabric_eth_network_group_policy') or policy_dict.get('ethernet_network_group_policy')
            if network_group_policies:
                if isinstance(network_group_policies, str):
                    network_group_policies = [network_group_policies]
                
                fabric_eth_network_group_policy_list = []
                for policy_name_or_moid in network_group_policies:
                    resolved_moid = self.resolve_policy_reference(policy_name_or_moid, 'ethernet_network_group_policy')
                    if resolved_moid:
                        fabric_eth_network_group_policy_list.append(
                            FabricEthNetworkGroupPolicyRelationship(
                                class_id="mo.MoRef",
                                object_type="fabric.EthNetworkGroupPolicy",
                                moid=resolved_moid
                            )
                        )
                    else:
                        logging.warning(f"Could not resolve ethernet_network_group_policy: {policy_name_or_moid}")
                
                if fabric_eth_network_group_policy_list:
                    vnic_config['fabric_eth_network_group_policy'] = fabric_eth_network_group_policy_list
            
            # Apply defaults if available, but exclude placement-related properties
            if defaults:
                # Properties that should NOT be applied directly to vnic_config
                placement_properties = {'switch_id', 'order', 'placement'}
                for key, value in defaults.items():
                    if key not in vnic_config and key not in placement_properties:
                        vnic_config[key] = value
                        logging.debug(f"Applied default value for '{key}': {value}")
                    elif key in placement_properties:
                        logging.debug(f"Skipped applying default for placement property '{key}': {value}")
            
            # Debug: Log the final vnic_config before creating the VNIC
            logging.debug(f"Final VNIC config before creation: {vnic_config}")
            
            # Validate that no placement-specific properties are in vnic_config
            placement_properties = {'switch_id', 'order'}
            invalid_properties = [prop for prop in placement_properties if prop in vnic_config]
            if invalid_properties:
                logging.error(f"Invalid properties found in vnic_config: {invalid_properties}")
                for prop in invalid_properties:
                    logging.error(f"Removing invalid property '{prop}' from vnic_config")
                    del vnic_config[prop]
            
            # Create the VNIC Ethernet Interface
            new_vnic = VnicEthIf(**vnic_config)
            
            # Call the API to create the VNIC
            response = self.api_instance.create_vnic_eth_if(new_vnic)
            # logging.info(f"Successfully created VNIC policy: {policy_dict['name']}")
            return True
            
        except intersight.ApiException as e:
            logging.error(f"Error creating VNIC policy {policy_dict.get('name', 'Unknown')}: {e}")
            return e.body
        except Exception as e:
            logging.error(f"Unexpected error creating VNIC policy: {e}")
            return str(e)
    
    def _get_object_type_for_policy(self, policy_key):
        """
        Map policy keys to their Intersight object types
        """
        object_type_map = {
            'ethernet_adapter_policy': 'vnic.EthAdapterPolicy',
            'ethernet_network_policy': 'vnic.EthNetworkPolicy',
            'ethernet_qos_policy': 'vnic.EthQosPolicy',
            'ethernet_network_control_policy': 'fabric.EthNetworkControlPolicy',
            'ethernet_network_group_policy': 'fabric.EthNetworkGroupPolicy',
            'mac_pool': 'macpool.Pool',
            'lan_connectivity_policy': 'vnic.LanConnectivityPolicy'
        }
        return object_type_map.get(policy_key, 'mo.BaseMo')
    
    def get_vnic_policy_by_name(self, name, organization_moid=None):
        """
        Get a specific VNIC policy by name
        """
        try:
            filter_params = {"filter": f"Name eq '{name}'"}
            if organization_moid:
                filter_params["filter"] += f" and Organization.Moid eq '{organization_moid}'"
            
            response = self.api_instance.get_vnic_eth_if_list(**filter_params)
            if response.results and len(response.results) > 0:
                return response.results[0]
            else:
                logging.warning(f"No VNIC policy found with name: {name}")
                return None
                
        except intersight.ApiException as e:
            logging.error(f"Error fetching VNIC policy by name {name}: {e}")
            return e.body
    
    def get_vnic_policy_by_moid(self, moid):
        """
        Get a specific VNIC policy by MOID
        """
        try:
            response = self.api_instance.get_vnic_eth_if_by_moid(moid)
            return response
        except intersight.ApiException as e:
            logging.error(f"Error fetching VNIC policy by MOID {moid}: {e}")
            return e.body


    def get_all_a_vnic_policies(self):
        """
        Get all VNIC Ethernet Interfaces formatted for inventory
        """
        try:
            response = self.api_instance.get_vnic_eth_if_list()
            if response.results and len(response.results) > 0:
                out = []
                for p in response.results:
                    # Handle organization safely
                    organization = None
                    if hasattr(p, 'organization') and p.organization:
                        organization = self.get_org_name_by_moid(p.organization.moid)
                    
                    out.append({
                        "name": p.name,
                        "moid": p.moid,
                        "description": getattr(p, 'description', '') or "",
                        "organization": organization,
                        "organization_moid": p.organization.moid if (hasattr(p, 'organization') and p.organization) else None,
                        "others": {}  # Add empty others field for UI consistency
                    })
                return out
            else:
                logging.info("No VNIC policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->get_vnic_eth_if_list: {e}")
            return []

    def get_all_vnic_eth_if_list_raw(self, organization_moid=None):
        """
        Get all VNIC Ethernet Interfaces, optionally filtered by organization
        """
        try:
            filter_params = {}
            if organization_moid:
                filter_params["filter"] = f"Organization.Moid eq '{organization_moid}'"
            
            response = self.api_instance.get_vnic_eth_if_list(**filter_params)
            return response.results
        except intersight.ApiException as e:
            logging.error(f"Error fetching VNIC Ethernet Interfaces: {e}")
            return e.body
    
    def update_vnic_policy(self, moid, policy_dict):
        """
        Update an existing VNIC policy
        """
        try:
            # Get the existing policy first
            existing_policy = self.get_vnic_policy_by_moid(moid)
            if not existing_policy:
                logging.error(f"VNIC policy with MOID {moid} not found")
                return None
            
            # Update the policy with new values
            update_data = {}
            
            # Basic fields
            if 'name' in policy_dict:
                update_data['name'] = policy_dict['name']
            if 'description' in policy_dict:
                update_data['description'] = policy_dict['description']
            
            # MAC address configuration
            if 'mac_address_type' in policy_dict:
                update_data['mac_address_type'] = policy_dict['mac_address_type']
            if 'static_mac_address' in policy_dict:
                update_data['static_mac_address'] = policy_dict['static_mac_address']
            
            # Other configuration options
            if 'cdn' in policy_dict:
                update_data['cdn'] = policy_dict['cdn']
            if 'failover_enabled' in policy_dict:
                update_data['failover_enabled'] = policy_dict['failover_enabled']
            if 'pin_group_name' in policy_dict:
                update_data['pin_group_name'] = policy_dict['pin_group_name']
            
            # Handle placement settings
            if policy_dict.get('placement') or policy_dict.get('order'):
                placement = VnicPlacementSettings()
                if policy_dict.get('order'):
                    placement.order = int(policy_dict['order'])
                if policy_dict.get('placement'):
                    placement.id = policy_dict['placement'].get('id', '')
                    placement.pci_link = policy_dict['placement'].get('pci_link', 0)
                update_data['placement'] = placement
            
            # Handle policy dependencies
            policy_relationships = {
                'eth_adapter_policy': 'ethernet_adapter_policy',
                'eth_network_policy': 'ethernet_network_policy',
                'eth_qos_policy': 'ethernet_qos_policy',
                'fabric_eth_network_control_policy': 'ethernet_network_control_policy',
                'mac_pool': 'mac_pool',
                'lan_connectivity_policy': 'lan_connectivity_policy'
            }
            
            for vnic_attr, policy_key in policy_relationships.items():
                policy_name_or_moid = policy_dict.get(policy_key)
                if policy_name_or_moid:
                    resolved_moid = self.resolve_policy_reference(policy_name_or_moid, policy_key)
                    if resolved_moid:
                        update_data[vnic_attr] = MoMoRef(
                            class_id="mo.MoRef",
                            object_type=self._get_object_type_for_policy(policy_key),
                            moid=resolved_moid
                        )
                    else:
                        logging.warning(f"Could not resolve {policy_key}: {policy_name_or_moid}")
            
            # Handle fabric_eth_network_group_policy separately as it requires a list
            network_group_policies = policy_dict.get('fabric_eth_network_group_policy') or policy_dict.get('ethernet_network_group_policy')
            if network_group_policies:
                if isinstance(network_group_policies, str):
                    network_group_policies = [network_group_policies]
                
                fabric_eth_network_group_policy_list = []
                for policy_name_or_moid in network_group_policies:
                    resolved_moid = self.resolve_policy_reference(policy_name_or_moid, 'ethernet_network_group_policy')
                    if resolved_moid:
                        fabric_eth_network_group_policy_list.append(
                            FabricEthNetworkGroupPolicyRelationship(
                                class_id="mo.MoRef",
                                object_type="fabric.EthNetworkGroupPolicy",
                                moid=resolved_moid
                            )
                        )
                    else:
                        logging.warning(f"Could not resolve ethernet_network_group_policy: {policy_name_or_moid}")
                
                if fabric_eth_network_group_policy_list:
                    update_data['fabric_eth_network_group_policy'] = fabric_eth_network_group_policy_list
            
            # Create update object
            vnic_update = VnicEthIf(**update_data)
            
            # Call the API to update
            response = self.api_instance.update_vnic_eth_if(moid, vnic_update)
            logging.info(f"Successfully updated VNIC policy: {moid}")
            return response
            
        except intersight.ApiException as e:
            logging.error(f"Error updating VNIC policy {moid}: {e}")
            return e.body
        except Exception as e:
            logging.error(f"Unexpected error updating VNIC policy: {e}")
            return str(e)
    
    def delete_vnic_policy(self, moid):
        """
        Delete a VNIC policy by MOID
        """
        try:
            response = self.api_instance.delete_vnic_eth_if(moid)
            logging.info(f"Successfully deleted VNIC policy: {moid}")
            return response
        except intersight.ApiException as e:
            logging.error(f"Error deleting VNIC policy {moid}: {e}")
            return e.body