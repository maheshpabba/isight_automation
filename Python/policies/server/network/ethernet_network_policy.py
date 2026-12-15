import intersight

import logging
from intersight.api import vnic_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.vnic_eth_network_policy import VnicEthNetworkPolicy
from intersight.model.vnic_vlan_settings import VnicVlanSettings


class EthernetNetworkPolicy:
    def __init__(self, api_client):
        self.api_instance = vnic_api.VnicApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)


    def get_organization(self, organization_name='default', moid=None):
        from Python.intersight_base import resolve_org_moid
        resolved_moid = resolve_org_moid(self.organization_instance, moid or organization_name)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=resolved_moid)
    def get_ethernet_network_policy_default_values(self):
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'ethernetnetworkpolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for EthernetNetworkPolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_ethernet_network_policy(self, policy_dict):
        defaults = self.get_ethernet_network_policy_default_values()
        others = policy_dict.get('others', {})
        for k in defaults:
            if k not in others or others[k] is None:
                others[k] = defaults[k]
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        vlan_settings = VnicVlanSettings(**others.get('vlan_settings', {})) if others.get('vlan_settings') else None
        policy = VnicEthNetworkPolicy(
            name=policy_dict["name"],
            description=policy_dict.get("description", ""),
            organization=organization,
            vlan_settings=vlan_settings,
            target_platform=others.get("target_platform", "Standalone")
        )
        try:
            resp = self.api_instance.create_vnic_eth_network_policy(policy)
            # logging.debug(resp)
            return resp
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->create_vnic_eth_network_policy: {e}")
            return None

    def get_ethernet_network_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_vnic_eth_network_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "vlan_settings": {
                        "default_vlan": getattr(p.vlan_settings, 'default_vlan', None),
                        "mode": getattr(p.vlan_settings, 'mode', None),
                        "allowed_vlans": getattr(p.vlan_settings, 'allowed_vlans', None)
                    } if getattr(p, 'vlan_settings', None) else None,
                    "target_platform": getattr(p, 'target_platform', None)
                }
            }
        else:
            logging.error("No Ethernet Network Policy was found with given name")
            return None

    def get_all_ethernet_network_policies(self):
        try:
            policies = self.api_instance.get_vnic_eth_network_policy_list()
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
                            "vlan_settings": {
                                "default_vlan": getattr(p.vlan_settings, 'default_vlan', None),
                                "mode": getattr(p.vlan_settings, 'mode', None),
                                "allowed_vlans": getattr(p.vlan_settings, 'allowed_vlans', None)
                            } if getattr(p, 'vlan_settings', None) else None,
                            "target_platform": getattr(p, 'target_platform', None)
                        }
                    })
                return out
            else:
                logging.info("No Ethernet Network Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling EthernetNetworkPolicyApi->get_ethernet_network_policy_list: {e}")
            return []

    def update_ethernet_network_policy(self, policy_name, **kwargs):
        policy = self.get_ethernet_network_policy(policy_name)
        if policy:
            moid = policy["moid"]
            obj = self.api_instance.get_vnic_eth_network_policy_by_moid(moid)
            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_vnic_eth_network_policy(moid, obj)
                logging.info(f"Ethernet Network Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VnicApi->update_vnic_eth_network_policy: {e}")
        else:
            logging.error(f"Ethernet Network Policy '{policy_name}' not found.")
            return None

    def delete_ethernet_network_policy(self, policy_name):
        policy = self.get_ethernet_network_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_vnic_eth_network_policy(policy["moid"])
                logging.info(f"Ethernet Network Policy '{policy_name}' deleted successfully.")
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VnicApi->delete_vnic_eth_network_policy: {e}")
        else:
            logging.error(f"Ethernet Network Policy '{policy_name}' not found.")
            return None


