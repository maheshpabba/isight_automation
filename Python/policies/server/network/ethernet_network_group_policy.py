import intersight

import logging
from intersight.api import fabric_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.fabric_eth_network_group_policy import FabricEthNetworkGroupPolicy
from intersight.model.fabric_vlan_settings import FabricVlanSettings

class EthernetNetworkGroupPolicy:
    def __init__(self, api_client):
        self.api_instance = fabric_api.FabricApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)
    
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


    def create_ethernet_network_group_policy(self, policy_dict):
        # Extract organization and other data from policy_dict
        name = policy_dict.get("name", "sample_fabricEthNetorkPolicy")
        description = policy_dict.get("description", "Ethernet Network Group Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        
        # Extract vlan_settings from others section, based on Cisco sample code
        others = policy_dict.get("others", {})
        vlan_settings_data = others.get("vlan_settings", {})
        native_vlan = vlan_settings_data.get("native_vlan", 1)
        allowed_vlans = vlan_settings_data.get("allowed_vlans", "11,12,13")
        
        # Create instance of FabricVlanSettings - based on Cisco sample code
        vlan_settings = FabricVlanSettings(native_vlan=native_vlan, allowed_vlans=allowed_vlans)

        # FabricEthNetworkGroupPolicy | The 'FabricEthNetworkGroup.Policy' resource to create.
        fabric_eth_network_group_policy = FabricEthNetworkGroupPolicy(name=name,
                                                                    description=description,
                                                                    organization=organization,
                                                                    vlan_settings=vlan_settings)
        try:
            # Create a 'FabricEthNetworkGroup.Policy' resource.
            api_response = self.api_instance.create_fabric_eth_network_group_policy(fabric_eth_network_group_policy)
            # logging.debug(api_response)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FabricApi->create_fabric_eth_network_group_policy: {e}")
            return e.body

    def get_ethernet_network_group_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_fabric_eth_network_group_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "vlan_settings": getattr(p, 'vlan_settings', None)
                }
            }
        else:
            logging.error("No Ethernet Network Group Policy was found with given name")
            return None

    def get_all_eth_network_group_policies(self):
        try:
            policies = self.api_instance.get_fabric_eth_network_group_policy_list()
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
                            "vlan_settings": getattr(p, 'vlan_settings', None)
                        }
                    })
                return out
            else:
                logging.info("No Ethernet Network Group Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling EthernetNetworkGroupPolicyApi->get_ethernet_network_group_policy_list: {e}")
            return []
