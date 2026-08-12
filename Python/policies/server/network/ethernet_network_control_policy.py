import intersight
import logging
from intersight.api import fabric_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.fabric_eth_network_control_policy import FabricEthNetworkControlPolicy
from intersight.model.fabric_lldp_settings import FabricLldpSettings

class EthernetNetworkControlPolicy:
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

    def get_eth_network_control_policy_default_values(self):
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'ethernetnetworkcontrolpolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for EthernetNetworkControlPolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_eth_network_control_policy(self, policy_dict):
        defaults = self.get_eth_network_control_policy_default_values()
        for k in defaults:
            if k not in policy_dict or policy_dict[k] is None:
                policy_dict[k] = defaults[k]
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        lldp_settings = FabricLldpSettings(**policy_dict.get('lldp_settings', {})) if policy_dict.get('lldp_settings') else None
        policy = FabricEthNetworkControlPolicy(
            name=policy_dict["name"],
            description=policy_dict.get("description", ""),
            organization=organization,
            forge_mac=policy_dict.get("forge_mac", "allow"),
            mac_registration_mode=policy_dict.get("mac_registration_mode", "nativeVlanOnly"),
            cdp_enabled=policy_dict.get("cdp_enabled", True),
            uplink_fail_action=policy_dict.get("uplink_fail_action", "linkDown"),
            lldp_settings=lldp_settings
        )
        try:
            resp = self.api_instance.create_fabric_eth_network_control_policy(policy)
            # logging.debug(resp)
            return resp
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FabricApi->create_fabric_eth_network_control_policy: {e}")
            return None

    def get_eth_network_control_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_fabric_eth_network_control_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "cdp_enabled": getattr(p, 'cdp_enabled', None),
                    "mac_registration_mode": getattr(p, 'mac_registration_mode', None),
                    "forge_mac": getattr(p, 'forge_mac', None),
                    "uplink_fail_action": getattr(p, 'uplink_fail_action', None),
                    "lldp_settings": getattr(p, 'lldp_settings', None),
                    "network_policy": getattr(p, 'network_policy', None)
                }
            }
        else:
            logging.error("No Ethernet Network Control Policy was found with given name")
            return None

    def get_all_eth_network_control_policies(self):
        try:
            policies = self.api_instance.get_fabric_eth_network_control_policy_list()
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
                            "cdp_enabled": getattr(p, 'cdp_enabled', None),
                            "mac_registration_mode": getattr(p, 'mac_registration_mode', None),
                            "forge_mac": getattr(p, 'forge_mac', None),
                            "uplink_fail_action": getattr(p, 'uplink_fail_action', None),
                            "lldp_settings": getattr(p, 'lldp_settings', None),
                            "network_policy": getattr(p, 'network_policy', None)
                        }
                    })
                return out
            else:
                logging.info("No Ethernet Network Control Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling EthernetNetworkControlPolicyApi->get_ethernet_network_control_policy_list: {e}")
            return []

    def update_eth_network_control_policy(self, policy_name, **kwargs):
        policy = self.get_eth_network_control_policy(policy_name)
        if policy:
            moid = policy["moid"]
            obj = self.api_instance.get_ethernet_network_control_policy_by_moid(moid)
            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_ethernet_network_control_policy(moid, obj)
                logging.info(f"Ethernet Network Control Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling FabricApi->update_ethernet_network_control_policy: {e}")
        else:
            logging.error(f"Ethernet Network Control Policy '{policy_name}' not found.")
            return None

    def delete_eth_network_control_policy(self, policy_name):
        policy = self.get_eth_network_control_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_ethernet_network_control_policy(policy["moid"])
                logging.info(f"Ethernet Network Control Policy '{policy_name}' deleted successfully.")
            except intersight.ApiException as e:
                logging.error(f"Exception when calling FabricApi->delete_ethernet_network_control_policy: {e}")
        else:
            logging.error(f"Ethernet Network Control Policy '{policy_name}' not found.")
            return None



