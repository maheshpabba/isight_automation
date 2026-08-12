from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.fabric_vlan import FabricVlan
from intersight.model.fabric_eth_network_policy_relationship import FabricEthNetworkPolicyRelationship
from intersight.model.fabric_multicast_policy_relationship import FabricMulticastPolicyRelationship
from intersight.api import fabric_api, organization_api
import intersight
import logging
from ...defaults import DefaultsLoader

class Vlans:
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

    def get_vlan_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'vlan_policy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_multicast_policy_reference(self, multicast_policy_name, multicast_policy_moid=None):
        if multicast_policy_moid:
            return FabricMulticastPolicyRelationship(
            class_id="mo.MoRef",
            moid=multicast_policy_moid,
            object_type="fabric.MulticastPolicy"
            )
        else:
            odata = {"filter": f"Name eq '{multicast_policy_name}'"}
            policies=self.api_instance.get_fabric_multicast_policy_list(**odata)
            if policies.results and len(policies.results) > 0:
                policy = policies.results[0]
                return FabricMulticastPolicyRelationship(
                    class_id="mo.MoRef",
                    moid=policy.moid,
                    object_type="fabric.MulticastPolicy"
                )

    def create_eth_network_policy_reference(self,eth_network_policy_name, eth_network_policy_moid=None):
        if eth_network_policy_moid:
            return FabricEthNetworkPolicyRelationship(
                class_id="mo.MoRef",
                moid=eth_network_policy_moid,
                object_type="fabric.EthNetworkPolicy"
            )
        else:
            odata = {"filter": f"Name eq '{eth_network_policy_name}'"}
            policies = self.api_instance.get_fabric_eth_network_policy_list(**odata)
            if policies.results and len(policies.results) > 0:
                policy = policies.results[0]
                return FabricEthNetworkPolicyRelationship(
                    class_id="mo.MoRef",
                    moid=policy.moid,
                    object_type="fabric.EthNetworkPolicy"
                )

    def create_vlan(self, policy_dict):
        defaults = self.get_vlan_default_values()
        name = policy_dict.get("name", None)
        description = policy_dict.get("description",  "Orbis VLAN Policy")
        if not name:
            name = "Orbis-Auto-VLAN"
        vlan = FabricVlan()
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get('others', {})
        logging.debug
        eth_network_policy_moid = policy_dict.get('VlanPolicy')
        multicast_policy_moid = policy_dict.get('multicast_policy')
        vlan.name = name
        # vlan.description = description
        # vlan.organization = organization
        vlan.vlan_id = others.get("vlan_id", defaults.get("vlan_id", 1))
        vlan.auto_allow_on_uplinks = others.get("auto_allow_on_uplinks", defaults.get("auto_allow_on_uplinks", False))
        vlan.is_native = others.get("is_native", defaults.get("is_native", False))
        logging.debug(f"eth_network_policy_moid: {eth_network_policy_moid}, multicast_policy_moid: {multicast_policy_moid}")
        if eth_network_policy_moid:
            vlan.eth_network_policy = self.create_eth_network_policy_reference(eth_network_policy_name=eth_network_policy_moid)
        if multicast_policy_moid:
            vlan.multicast_policy = self.create_multicast_policy_reference(multicast_policy_name=multicast_policy_moid)
        try:
            response = self.api_instance.create_fabric_vlan(vlan)
            # logging.debug(f"Create VLAN Response: {response}")
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FabricApi->create_fabric_vlan: {e}")
            return e.body

    def get_vlan(self, vlan_name):
        try:
            odata = {"filter": f"Name eq '{vlan_name}'"}
            vlans = self.api_instance.get_fabric_vlan_list(**odata)
            if vlans.results and len(vlans.results) > 0:
                v = vlans.results[0]
                return {
                    "name": v.name,
                    "moid": v.moid,
                    "vlan_id": v.vlan_id,
                    "auto_allow_on_uplinks": v.auto_allow_on_uplinks,
                    "is_native": v.is_native
                }
            else:
                logging.info("No VLAN was found with given name")
                return None
        except Exception as e:
            logging.error(f"Error fetching VLAN: {e}")
            return None

    def update_vlan(self, vlan_name, new_name=None, **kwargs):
        vlan = self.get_vlan(vlan_name)
        if vlan:
            moid = vlan["moid"]
            obj = self.api_instance.get_fabric_vlan_by_moid(moid)
            if new_name and new_name != obj.name:
                obj.name = new_name
            if isinstance(kwargs, dict) and len(kwargs) > 0:
                for k, v in kwargs.items():
                    setattr(obj, k, v)
            try:
                updated_vlan = self.api_instance.update_fabric_vlan(moid, obj)
                logging.info(f"VLAN '{vlan_name}' updated successfully.")
                return updated_vlan
            except intersight.ApiException as e:
                logging.error(f"Exception when calling FabricApi->update_fabric_vlan: {e}")
                return None
        else:
            logging.info(f"VLAN '{vlan_name}' not found.")
            return None

    def delete_vlan(self, vlan_name):
        vlan = self.get_vlan(vlan_name)
        if vlan:
            try:
                self.api_instance.delete_fabric_vlan(vlan["moid"])
                logging.info(f"VLAN '{vlan_name}' deleted successfully.")
                return True
            except intersight.ApiException as e:
                logging.error(f"Exception when calling FabricApi->delete_fabric_vlan: {e}")
                return False
        else:
            logging.info(f"VLAN '{vlan_name}' not found.")
            return False

    def get_all_vlans(self):
        try:
            vlans = self.api_instance.get_fabric_vlan_list()
            if vlans.results and len(vlans.results) > 0:
                out = []
                for v in vlans.results:
                    # Handle organization safely
                    organization = None
                    if hasattr(v, 'organization') and v.organization:
                        organization = self.get_org_name_by_moid(v.organization.moid)
                    
                    out.append({
                        "name": v.name,
                        "moid": v.moid,
                        "description": getattr(v, 'description', '') or "",
                        "organization": organization,
                        "organization_moid": v.organization.moid if (hasattr(v, 'organization') and v.organization) else None,
                        "others": {
                            "vlan_id": getattr(v, 'vlan_id', None),
                            "auto_allow_on_uplinks": getattr(v, 'auto_allow_on_uplinks', False),
                            "is_native": getattr(v, 'is_native', False),
                        }
                    })
                return out
            else:
                logging.info("No VLANs found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FabricApi->get_fabric_vlan_list: {e}")
            return []

    def test_create_vlan(self):
        defaults = self.get_vlan_default_values()
        name = "TestAutomationVLAN"
        organization = "default"
        vlan_id = defaults["vlan_id"]
        result = self.create_vlan(
            organization_name=organization,
            name=name,
            vlan_id=vlan_id
        )
        return result is not None

    def test_create_multiple_vlans(self, multicast_policy_moid, eth_network_policy_moid):
        vlan_names = ["TestAutomationVLAN1", "TestAutomationVLAN2"]
        results = []
        for idx, name in enumerate(vlan_names, start=1):
            vlan_id = 2220 + idx
            result = self.create_vlan(
                name=name,
                vlan_id=vlan_id,
                multicast_policy_moid=multicast_policy_moid,
                eth_network_policy_moid=eth_network_policy_moid
            )
            results.append(result)
        return results

    def test_delete_vlan(self, vlan_name="TestAutomationVLAN"):
        vlan = self.get_vlan(vlan_name)
        if vlan:
            return self.delete_vlan(vlan_name)
        else:
            return False
