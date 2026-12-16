from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.iam_ldap_policy import IamLdapPolicy
from intersight.model.iam_ldap_base_properties import IamLdapBaseProperties
from intersight.api import iam_api, organization_api
from ....defaults import DefaultsLoader
import intersight
import logging

class LDAPPolicy:
    def __init__(self, client):
        self.api_instance = iam_api.IamApi(client)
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

    def get_ldap_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'ldappolicy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_ldap_policy(self, policy_dict):
        defaults = self.get_ldap_policy_default_values()
        name = policy_dict.get("name", "Orbis_LDAP_Policy")
        description = policy_dict.get("description", "Orbis LDAP Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})

        base_props_data = others.get('base_properties', defaults.get('base_properties', {}))
        base_properties = IamLdapBaseProperties(**base_props_data) if base_props_data else None

        ldap_policy = IamLdapPolicy()
        ldap_policy.name = name
        ldap_policy.description = description
        ldap_policy.organization = organization
        ldap_policy.enabled = others.get('enabled', defaults.get('enabled', False))
        if base_properties:
            ldap_policy.base_properties = base_properties
        ldap_policy.enable_dns = others.get('enable_dns', defaults.get('enable_dns', False))
        providers = others.get('providers', defaults.get('providers', []))
        if providers:
            ldap_policy.providers = providers

        try:
            resp = self.api_instance.create_iam_ldap_policy(ldap_policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling IamApi->create_iam_ldap_policy: {e}")
            return e.body

    def get_ldap_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        # _check_return_type=False: some live LDAP policies (e.g. built-in org defaults) return
        # values like nested_group_search_depth=0 that the SDK's generated model rejects (>= 1),
        # which otherwise raises ApiValueError during response deserialization of the whole list.
        try:
            policies = self.api_instance.get_iam_ldap_policy_list(_check_return_type=False, **odata)
        except Exception as e:
            logging.error(f"Exception when calling IamApi->get_iam_ldap_policy_list: {e}")
            return None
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
                    "enable_dns": getattr(p, 'enable_dns', None),
                    "base_properties": getattr(p, 'base_properties', None)
                }
            }
        else:
            logging.error("No LDAP Policy was found with given name")
            return None

    def get_all_ldap_policies(self):
        try:
            policies = self.api_instance.get_iam_ldap_policy_list(_check_return_type=False)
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
                        "enable_dns": getattr(p, 'enable_dns', None),
                        "base_properties": getattr(p, 'base_properties', None),
                        "providers": getattr(p, 'providers', None)
                    }
                })
            return out
        except Exception as e:
            logging.error(f"Exception when calling IamApi->get_iam_ldap_policy_list: {e}")
            return []
