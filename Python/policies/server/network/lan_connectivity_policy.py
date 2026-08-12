import intersight
import sys
import logging

from intersight.api import vnic_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.vnic_lan_connectivity_policy import VnicLanConnectivityPolicy
from intersight.model.vnic_eth_if_relationship import VnicEthIfRelationship


class LanConnectivityPolicy:
    def __init__(self, api_client):
        self.api_instance = vnic_api.VnicApi(api_client)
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


    def get_lan_connectivity_policy_default_values(self):
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'lanconnectivitypolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for LanConnectivityPolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_lan_connectivity_policy(self, policy_dict):
        defaults = self.get_lan_connectivity_policy_default_values()
        for k in defaults:
            if k not in policy_dict or policy_dict[k] is None:
                policy_dict[k] = defaults[k]
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        eth_ifs = [VnicEthIfRelationship(class_id="mo.MoRef", object_type="vnic.EthIf", moid=moid) for moid in policy_dict.get('eth_ifs', [])] if policy_dict.get('eth_ifs') else []
        policy = VnicLanConnectivityPolicy(
            name=policy_dict["name"],
            description=policy_dict.get("description", ""),
            organization=organization,
            iqn_allocation_type=policy_dict.get("iqn_allocation_type", "None"),
            placement_mode=policy_dict.get("placement_mode", "custom"),
            target_platform=policy_dict.get("target_platform", "Standalone"),
            azure_qos_enabled=policy_dict.get("azure_qos_enabled", True),
            eth_ifs=eth_ifs
        )
        try:
            resp = self.api_instance.create_vnic_lan_connectivity_policy(policy)
            # logging.debug(resp)
            return resp
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->create_vnic_lan_connectivity_policy: {e}")
            return None

    def get_lan_connectivity_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_lan_connectivity_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "iqn_allocation_type": getattr(p, 'iqn_allocation_type', None),
                    "placement_mode": getattr(p, 'placement_mode', None),
                    "target_platform": getattr(p, 'target_platform', None),
                    "azure_qos_enabled": getattr(p, 'azure_qos_enabled', None),
                    "eth_ifs": getattr(p, 'eth_ifs', None)
                }
            }
        else:
            logging.error("No LAN Connectivity Policy was found with given name")
            return None

    def get_all_lan_connectivity_policies(self):
        try:
            policies = self.api_instance.get_vnic_lan_connectivity_policy_list()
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
                            "iqn_allocation_type": getattr(p, 'iqn_allocation_type', None),
                            "placement_mode": getattr(p, 'placement_mode', None),
                            "target_platform": getattr(p, 'target_platform', None),
                            "azure_qos_enabled": getattr(p, 'azure_qos_enabled', None),
                            "eth_ifs": getattr(p, 'eth_ifs', None)
                        }
                    })
                # logging.debug(out)
                return out
            else:
                logging.info("No LAN Connectivity Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling LanConnectivityPolicyApi->get_lan_connectivity_policy_list: {e}")
            return []

    def update_lan_connectivity_policy(self, policy_name, **kwargs):
        policy = self.get_lan_connectivity_policy(policy_name)
        if policy:
            moid = policy["moid"]
            obj = self.api_instance.get_lan_connectivity_policy_by_moid(moid)
            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_lan_connectivity_policy(moid, obj)
                logging.info(f"LAN Connectivity Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VnicApi->update_vnic_lan_connectivity_policy: {e}")
        else:
            logging.error(f"LAN Connectivity Policy '{policy_name}' not found.")
            return None

    def delete_lan_connectivity_policy(self, policy_name):
        policy = self.get_lan_connectivity_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_lan_connectivity_policy(policy["moid"])
                logging.info(f"LAN Connectivity Policy '{policy_name}' deleted successfully.")
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VnicApi->delete_lan_connectivity_policy: {e}")
        else:
            logging.error(f"LAN Connectivity Policy '{policy_name}' not found.")
            return None

