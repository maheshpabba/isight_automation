from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.fabric_eth_network_policy import FabricEthNetworkPolicy
from intersight.model.fabric_vlan import FabricVlan
from intersight.api import fabric_api, organization_api
from ...defaults import DefaultsLoader
import intersight
import logging

class VlanPolicy:
    def __init__(self, client):
        self.api_instance = fabric_api.FabricApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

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

    def get_eth_network_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'eth_network_policy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_eth_network_policy(self, policy_dict):
        name = policy_dict.get("name", None)
        if not name:
            name = "Orbis-Auto-VlanPolicy"
        description = policy_dict.get("description", "Orbis Vlan Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        
        eth_policy = FabricEthNetworkPolicy()
        eth_policy.name = name 
        eth_policy.description = description 
        eth_policy.organization = organization
        
        # Handle VLANs if provided
        vlans = policy_dict.get("vlans", [])
        if vlans:
            vlan_objects = []
            for vlan in vlans:
                if isinstance(vlan, dict):
                    vlan_obj = FabricVlan(**vlan)
                else:
                    vlan_obj = vlan
                vlan_objects.append(vlan_obj)
            eth_policy.vlans = vlan_objects
        
        # Handle any other attributes from policy_dict
        others = policy_dict.get("others", {})
        if isinstance(others, dict):
            for key, value in others.items():
                if hasattr(eth_policy, key):
                    setattr(eth_policy, key, value)
        
        try:
            resp_policy = self.api_instance.create_fabric_eth_network_policy(eth_policy)
            # logging.debug(resp_policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FabricApi->create_fabric_eth_network_policy: {e}")
            return e.body

    def get_vlans_for_policy(self, policy_moid):
        """Get all VLANs associated with a specific VLAN policy"""
        try:
            # Get all VLANs that reference this policy
            odata = {"filter": f"EthNetworkPolicy.Moid eq '{policy_moid}'"}
            vlans_response = self.api_instance.get_fabric_vlan_list(**odata)
            
            vlans_list = []
            if vlans_response.results:
                for vlan in vlans_response.results:
                    vlan_info = {
                        "name": getattr(vlan, 'name', ''),
                        "vlan_id": getattr(vlan, 'vlan_id', ''),
                        "auto_allow_on_uplinks": getattr(vlan, 'auto_allow_on_uplinks', False),
                        "is_native": getattr(vlan, 'is_native', False),
                        "sharing_type": getattr(vlan, 'sharing_type', ''),
                        "moid": getattr(vlan, 'moid', '')
                    }
                    vlans_list.append(vlan_info)
            
            return vlans_list
        except Exception as e:
            logging.error(f"Error fetching VLANs for policy {policy_moid}: {e}")
            return []

    def get_eth_network_policy(self, policy_name):
        try:
            odata = {"filter": f"Name eq '{policy_name}'"}
            policies = self.api_instance.get_fabric_eth_network_policy_list(**odata)
            if policies.results and len(policies.results) > 0:
                p = policies.results[0]
                
                # Get VLANs associated with this policy
                vlans_list = self.get_vlans_for_policy(p.moid)
                
                # Include VLANs in the others field
                others = {
                    "vlans": vlans_list
                }
                
                return {
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": others
                }
            else:
                logging.info("No Eth Network Policy was found with given name")
                return None
        except Exception as e:
            logging.error(f"Error fetching Eth Network Policy: {e}")
            return None

    def update_eth_network_policy(self, policy_name, new_name=None, new_description=None, vlans=None, **kwargs):
        policy = self.get_eth_network_policy(policy_name)
        if policy:
            moid = policy["moid"]
            obj = self.api_instance.get_fabric_eth_network_policy_by_moid(moid)
            if new_name and new_name != obj.name:
                obj.name = new_name
            if new_description and new_description != obj.description:
                obj.description = new_description
            if vlans is not None:
                obj.vlans = [FabricVlan(**v) if isinstance(v, dict) else v for v in vlans]
            if isinstance(kwargs, dict) and len(kwargs) > 0:
                for k, v in kwargs.items():
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_fabric_eth_network_policy(moid, obj)
                logging.info(f"Eth Network Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling FabricApi->update_fabric_eth_network_policy: {e}")
                return None
        else:
            logging.info(f"Eth Network Policy '{policy_name}' not found.")
            return None

    def delete_eth_network_policy(self, policy_name):
        policy = self.get_eth_network_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_fabric_eth_network_policy(policy["moid"])
                logging.info(f"Eth Network Policy '{policy_name}' deleted successfully.")
                return True
            except intersight.ApiException as e:
                logging.error(f"Exception when calling FabricApi->delete_fabric_eth_network_policy: {e}")
                return False
        else:
            logging.info(f"Eth Network Policy '{policy_name}' not found.")
            return False

    def get_all_eth_network_policies(self):
        try:
            policies = self.api_instance.get_fabric_eth_network_policy_list()
            if policies.results and len(policies.results) > 0:
                out = []
                for p in policies.results:
                    # Get VLANs associated with this policy
                    vlans_list = self.get_vlans_for_policy(p.moid)
                    
                    # Include VLANs in the others field
                    others = {
                        "vlans": vlans_list
                    }
                    
                    out.append({
                        "name": p.name,
                        "moid": p.moid,
                        "description": p.description,
                        "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                        "organization_moid": p.organization.moid if p.organization else None,
                        "others": others
                    })
                return out
            else:
                logging.info("No Eth Network Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FabricApi->get_fabric_eth_network_policy_list: {e}")
            return []

    def test_create_eth_network_policy(self):
        defaults = self.get_eth_network_policy_default_values()
        name = "TestAutomationEthNetworkPolicy"
        description = "Test Eth Network Policy for Automation"
        organization = "default"
        result = self.create_eth_network_policy(
            organization_name=organization,
            name=name,
            description=description
        )
        return result is not None

    def test_delete_eth_network_policy(self, policy_name="TestAutomationEthNetworkPolicy"):
        policy = self.get_eth_network_policy(policy_name)
        if policy:
            return self.delete_eth_network_policy(policy_name)
        else:
            return False
