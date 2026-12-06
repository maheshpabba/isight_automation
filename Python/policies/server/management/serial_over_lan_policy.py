from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.sol_policy import SolPolicy
from intersight.api import sol_api, organization_api
from ....defaults import DefaultsLoader
import intersight
import logging

class SOLPolicy:
    def __init__(self, client):
        self.api_instance = sol_api.SolApi(client)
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

    def get_sol_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'serialoverlanpolicy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_sol_policy(self, policy_dict):
        defaults = self.get_sol_policy_default_values()
        name = policy_dict.get("name", "Orbis_SerialOverLAN_Policy")
        description = policy_dict.get("description", "Orbis Serial Over LAN Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})

        sol_policy = SolPolicy()
        sol_policy.name = name
        sol_policy.description = description
        sol_policy.organization = organization
        sol_policy.enabled = others.get('enabled', defaults.get('enabled', True))
        sol_policy.baud_rate = others.get('baud_rate', defaults.get('baud_rate', 115200))
        sol_policy.com_port = others.get('com_port', defaults.get('com_port', 'com0'))
        sol_policy.ssh_port = others.get('ssh_port', defaults.get('ssh_port', 2400))

        try:
            resp = self.api_instance.create_sol_policy(sol_policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling SolApi->create_sol_policy: {e}")
            return e.body

    def get_sol_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_sol_policy_list(**odata)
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
                    "baud_rate": getattr(p, 'baud_rate', None),
                    "com_port": getattr(p, 'com_port', None),
                    "ssh_port": getattr(p, 'ssh_port', None)
                }
            }
        else:
            logging.error("No Serial Over LAN Policy was found with given name")
            return None

    def get_all_sol_policies(self):
        try:
            policies = self.api_instance.get_sol_policy_list()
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
                        "baud_rate": getattr(p, 'baud_rate', None),
                        "com_port": getattr(p, 'com_port', None),
                        "ssh_port": getattr(p, 'ssh_port', None)
                    }
                })
            return out
        except intersight.ApiException as e:
            logging.error(f"Exception when calling SolApi->get_sol_policy_list: {e}")
            return []
