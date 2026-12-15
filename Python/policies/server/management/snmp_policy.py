from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.snmp_policy import SnmpPolicy
from intersight.api import snmp_api, organization_api
from ....defaults import DefaultsLoader
import intersight
import logging

class SNMPPolicy:
    def __init__(self, client):
        self.api_instance = snmp_api.SnmpApi(client)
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

    def get_snmp_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'snmppolicy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_snmp_policy(self, policy_dict):
        defaults = self.get_snmp_policy_default_values()
        name = policy_dict.get("name", "Orbis_SNMP_Policy")
        description = policy_dict.get("description", "Orbis SNMP Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})

        snmp_policy = SnmpPolicy()
        snmp_policy.name = name
        snmp_policy.description = description
        snmp_policy.organization = organization
        snmp_policy.enabled = others.get('enabled', defaults.get('enabled', True))
        snmp_policy.snmp_port = others.get('snmp_port', defaults.get('snmp_port', 161))
        snmp_policy.v2_enabled = others.get('v2_enabled', defaults.get('v2_enabled', False))
        snmp_policy.v3_enabled = others.get('v3_enabled', defaults.get('v3_enabled', False))
        snmp_policy.access_community_string = others.get('access_community_string', defaults.get('access_community_string', ''))
        snmp_policy.community_access = others.get('community_access', defaults.get('community_access', 'Disabled'))
        snmp_policy.trap_community = others.get('trap_community', defaults.get('trap_community', ''))
        snmp_policy.sys_contact = others.get('sys_contact', defaults.get('sys_contact', ''))
        snmp_policy.sys_location = others.get('sys_location', defaults.get('sys_location', ''))
        snmp_users = others.get('snmp_users', defaults.get('snmp_users', []))
        if snmp_users:
            snmp_policy.snmp_users = snmp_users
        snmp_traps = others.get('snmp_traps', defaults.get('snmp_traps', []))
        if snmp_traps:
            snmp_policy.snmp_traps = snmp_traps

        try:
            resp = self.api_instance.create_snmp_policy(snmp_policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling SnmpApi->create_snmp_policy: {e}")
            return e.body

    def get_snmp_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_snmp_policy_list(**odata)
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
                    "snmp_port": getattr(p, 'snmp_port', None),
                    "v2_enabled": getattr(p, 'v2_enabled', None),
                    "v3_enabled": getattr(p, 'v3_enabled', None),
                    "access_community_string": getattr(p, 'access_community_string', None),
                    "community_access": getattr(p, 'community_access', None),
                    "trap_community": getattr(p, 'trap_community', None),
                    "sys_contact": getattr(p, 'sys_contact', None),
                    "sys_location": getattr(p, 'sys_location', None),
                    "snmp_users": getattr(p, 'snmp_users', None),
                    "snmp_traps": getattr(p, 'snmp_traps', None)
                }
            }
        else:
            logging.error("No SNMP Policy was found with given name")
            return None

    def get_all_snmp_policies(self):
        try:
            policies = self.api_instance.get_snmp_policy_list()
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
                        "snmp_port": getattr(p, 'snmp_port', None),
                        "v2_enabled": getattr(p, 'v2_enabled', None),
                        "v3_enabled": getattr(p, 'v3_enabled', None),
                        "access_community_string": getattr(p, 'access_community_string', None),
                        "community_access": getattr(p, 'community_access', None),
                        "trap_community": getattr(p, 'trap_community', None),
                        "sys_contact": getattr(p, 'sys_contact', None),
                        "sys_location": getattr(p, 'sys_location', None),
                        "snmp_users": getattr(p, 'snmp_users', None),
                        "snmp_traps": getattr(p, 'snmp_traps', None)
                    }
                })
            return out
        except intersight.ApiException as e:
            logging.error(f"Exception when calling SnmpApi->get_snmp_policy_list: {e}")
            return []
