from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.iam_ldap_policy import IamLdapPolicy
from intersight.model.iam_ldap_base_properties import IamLdapBaseProperties
from intersight.api import iam_api, organization_api
from ....defaults import DefaultsLoader
from ....intersight_base import normalize_sdk_result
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
            p = normalize_sdk_result(policies.results[0])
            organization = p.get('organization') or {}
            return {
                "name": p.get('name'),
                "moid": p.get('moid'),
                "description": p.get('description'),
                "organization": self.get_org_name_by_moid(organization.get('moid')) if organization.get('moid') else None,
                "organization_moid": organization.get('moid'),
                "others": {
                    "enabled": p.get('enabled'),
                    "enable_dns": p.get('enable_dns'),
                    "base_properties": p.get('base_properties')
                }
            }
        else:
            logging.error("No LDAP Policy was found with given name")
            return None

    def get_all_ldap_policies(self):
        try:
            policies = self.api_instance.get_iam_ldap_policy_list(_check_return_type=False)
            out = []
            for raw in (policies.results or []):
                p = normalize_sdk_result(raw)
                organization = p.get('organization') or {}
                out.append({
                    "name": p.get('name'),
                    "moid": p.get('moid'),
                    "description": p.get('description'),
                    "organization": self.get_org_name_by_moid(organization.get('moid')) if organization.get('moid') else None,
                    "organization_moid": organization.get('moid'),
                    "others": {
                        "enabled": p.get('enabled'),
                        "enable_dns": p.get('enable_dns'),
                        "base_properties": p.get('base_properties'),
                        "providers": p.get('providers')
                    }
                })
            return out
        except Exception as e:
            logging.error(f"Exception when calling IamApi->get_iam_ldap_policy_list: {e}")
            return []
