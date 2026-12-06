from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.ssh_policy import SshPolicy
from intersight.api import ssh_api, organization_api
from ....defaults import DefaultsLoader
import intersight
import logging

class SSHPolicy:
    def __init__(self, client):
        self.api_instance = ssh_api.SshApi(client)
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

    def get_ssh_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'sshpolicy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_ssh_policy(self, policy_dict):
        defaults = self.get_ssh_policy_default_values()
        name = policy_dict.get("name", "Orbis_SSH_Policy")
        description = policy_dict.get("description", "Orbis SSH Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})

        ssh_policy = SshPolicy()
        ssh_policy.name = name
        ssh_policy.description = description
        ssh_policy.organization = organization
        ssh_policy.enabled = others.get('enabled', defaults.get('enabled', True))
        ssh_policy.port = others.get('port', defaults.get('port', 22))
        ssh_policy.timeout = others.get('timeout', defaults.get('timeout', 1800))

        try:
            resp = self.api_instance.create_ssh_policy(ssh_policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling SshApi->create_ssh_policy: {e}")
            return e.body

    def get_ssh_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_ssh_policy_list(**odata)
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
                    "port": getattr(p, 'port', None),
                    "timeout": getattr(p, 'timeout', None)
                }
            }
        else:
            logging.error("No SSH Policy was found with given name")
            return None

    def get_all_ssh_policies(self):
        try:
            policies = self.api_instance.get_ssh_policy_list()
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
                        "port": getattr(p, 'port', None),
                        "timeout": getattr(p, 'timeout', None)
                    }
                })
            return out
        except intersight.ApiException as e:
            logging.error(f"Exception when calling SshApi->get_ssh_policy_list: {e}")
            return []
