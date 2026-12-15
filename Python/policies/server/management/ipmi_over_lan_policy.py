from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.ipmioverlan_policy import IpmioverlanPolicy
from intersight.api import ipmioverlan_api, organization_api
from ....defaults import DefaultsLoader
import intersight
import logging

class IPMIOverLANPolicy:
    def __init__(self, client):
        self.api_instance = ipmioverlan_api.IpmioverlanApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)

    def get_organization(self, organization_name='default', moid=None):
        from Python.intersight_base import resolve_org_moid
        resolved_moid = resolve_org_moid(self.organization_instance, moid or organization_name)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=resolved_moid)

    def get_ipmi_over_lan_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'ipmioverlanpolicy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_ipmi_over_lan_policy(self, policy_dict):
        defaults = self.get_ipmi_over_lan_policy_default_values()
        name = policy_dict.get("name", "Orbis_IPMIOverLAN_Policy")
        description = policy_dict.get("description", "Orbis IPMI Over LAN Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})

        ipmi_policy = IpmioverlanPolicy()
        ipmi_policy.name = name
        ipmi_policy.description = description
        ipmi_policy.organization = organization
        ipmi_policy.enabled = others.get('enabled', defaults.get('enabled', True))
        ipmi_policy.privilege = others.get('privilege', defaults.get('privilege', 'admin'))
        ipmi_policy.encryption_key = others.get('encryption_key', defaults.get('encryption_key', ''))

        try:
            resp = self.api_instance.create_ipmioverlan_policy(ipmi_policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling IpmioverlanApi->create_ipmioverlan_policy: {e}")
            return e.body

    def get_ipmi_over_lan_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_ipmioverlan_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "enabled": getattr(p, 'enabled', None),
                    "privilege": getattr(p, 'privilege', None),
                    "encryption_key": getattr(p, 'encryption_key', None)
                }
            }
        else:
            logging.error("No IPMI Over LAN Policy was found with given name")
            return None

    def get_all_ipmi_over_lan_policies(self):
        try:
            policies = self.api_instance.get_ipmioverlan_policy_list()
            out = []
            for p in (policies.results or []):
                out.append({
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "enabled": getattr(p, 'enabled', None),
                        "privilege": getattr(p, 'privilege', None),
                        "encryption_key": getattr(p, 'encryption_key', None)
                    }
                })
            return out
        except intersight.ApiException as e:
            logging.error(f"Exception when calling IpmioverlanApi->get_ipmioverlan_policy_list: {e}")
            return []
