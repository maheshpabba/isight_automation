from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.syslog_policy import SyslogPolicy as SyslogPolicyModel
from intersight.model.syslog_local_file_logging_client import SyslogLocalFileLoggingClient
from intersight.model.syslog_remote_logging_client import SyslogRemoteLoggingClient
from intersight.api import syslog_api, organization_api
from ....defaults import DefaultsLoader
import intersight
import logging

class SyslogPolicy:
    def __init__(self, client):
        self.api_instance = syslog_api.SyslogApi(client)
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

    def get_syslog_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'syslogpolicy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_syslog_policy(self, policy_dict):
        defaults = self.get_syslog_policy_default_values()
        name = policy_dict.get("name", "Orbis_Syslog_Policy")
        description = policy_dict.get("description", "Orbis Syslog Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})

        syslog_policy = SyslogPolicyModel()
        syslog_policy.name = name
        syslog_policy.description = description
        syslog_policy.organization = organization
        local_clients = others.get('local_clients', defaults.get('local_clients', []))
        if local_clients:
            syslog_policy.local_clients = [SyslogLocalFileLoggingClient(**c) for c in local_clients]
        remote_clients = others.get('remote_clients', defaults.get('remote_clients', []))
        if remote_clients:
            syslog_policy.remote_clients = [SyslogRemoteLoggingClient(**c) for c in remote_clients]

        try:
            resp = self.api_instance.create_syslog_policy(syslog_policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling SyslogApi->create_syslog_policy: {e}")
            return e.body

    def get_syslog_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_syslog_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "local_clients": getattr(p, 'local_clients', None),
                    "remote_clients": getattr(p, 'remote_clients', None)
                }
            }
        else:
            logging.error("No Syslog Policy was found with given name")
            return None

    def get_all_syslog_policies(self):
        try:
            policies = self.api_instance.get_syslog_policy_list()
            out = []
            for p in (policies.results or []):
                out.append({
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "local_clients": getattr(p, 'local_clients', None),
                        "remote_clients": getattr(p, 'remote_clients', None)
                    }
                })
            return out
        except intersight.ApiException as e:
            logging.error(f"Exception when calling SyslogApi->get_syslog_policy_list: {e}")
            return []
