import intersight
import logging

from intersight.api import vnic_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.vnic_eth_qos_policy import VnicEthQosPolicy


class EthernetQoSPolicy:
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


    def get_ethernet_qos_policy_default_values(self):
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'ethernetqospolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for EthernetQoSPolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_ethernet_qos_policy(self, policy_dict):
        defaults = self.get_ethernet_qos_policy_default_values()
        for k in defaults:
            if k not in policy_dict or policy_dict[k] is None:
                policy_dict[k] = defaults[k]
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        policy = VnicEthQosPolicy(
            name=policy_dict["name"],
            description=policy_dict.get("description", ""),
            organization=organization,
            priority=policy_dict.get("priority", "Best Effort"),
            burst=policy_dict.get("burst", 1024),
            mtu=policy_dict.get("mtu", 1500),
            trust_host_cos=policy_dict.get("trust_host_cos", True)
        )
        try:
            resp = self.api_instance.create_vnic_eth_qos_policy(policy)
            # logging.debug(resp)
            return resp
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->create_vnic_eth_qos_policy: {e}")
            return None

    def get_ethernet_qos_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_vnic_eth_qos_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "priority": getattr(p, 'priority', None),
                    "burst": getattr(p, 'burst', None),
                    "mtu": getattr(p, 'mtu', None),
                    "trust_host_cos": getattr(p, 'trust_host_cos', None)
                }
            }
        else:
            logging.error("No Ethernet QoS Policy was found with given name")
            return None

    def get_all_ethernet_qos_policies(self):
        try:
            policies = self.api_instance.get_vnic_eth_qos_policy_list()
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
                            "priority": getattr(p, 'priority', None),
                            "burst": getattr(p, 'burst', None),
                            "mtu": getattr(p, 'mtu', None),
                            "trust_host_cos": getattr(p, 'trust_host_cos', None)
                        }
                    })
                return out
            else:
                logging.info("No Ethernet QoS Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling EthernetQosPolicyApi->get_ethernet_qos_policy_list: {e}")
            return []

    def update_ethernet_qos_policy(self, policy_name, **kwargs):
        policy = self.get_ethernet_qos_policy(policy_name)
        if policy:
            moid = policy["moid"]
            obj = self.api_instance.get_ethernet_qos_policy_by_moid(moid)
            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_ethernet_qos_policy(moid, obj)
                logging.info(f"Ethernet QoS Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VnicApi->update_vnic_eth_qos_policy: {e}")
        else:
            logging.error(f"Ethernet QoS Policy '{policy_name}' not found.")
            return None

    def delete_ethernet_qos_policy(self, policy_name):
        policy = self.get_ethernet_qos_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_ethernet_qos_policy(policy["moid"])
                logging.info(f"Ethernet QoS Policy '{policy_name}' deleted successfully.")
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VnicApi->delete_ethernet_qos_policy: {e}")
        else:
            logging.error(f"Ethernet QoS Policy '{policy_name}' not found.")
            return None


