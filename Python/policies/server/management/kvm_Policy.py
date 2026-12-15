from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.kvm_policy import KvmPolicy
from intersight.api import kvm_api, organization_api
from ....defaults import DefaultsLoader
import intersight
import logging

class KVMPolicy:
    def __init__(self,client):
        self.api_instance = kvm_api.KvmApi(client)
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
    def get_kvm_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'kvmpolicy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_kvm_policy(self,policy_dict):

        defaults= self.get_kvm_policy_default_values()
        name = policy_dict.get("name", "Orbis_KVM_Policy")
        description = policy_dict.get("description", "Orbis KVM Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})
        # KvmPolicy | The 'kvm.Policy' resource to create.
        kvm_policy = KvmPolicy()

        # Setting all the attributes for kvm_policy instance.
        kvm_policy.name = name
        kvm_policy.description = description
        kvm_policy.organization = organization
        kvm_policy.maximum_sessions = others.get('maximum_sessions', defaults.get('maximum_sessions', 3))
        kvm_policy.remote_port = others.get('remote_port', defaults.get('remote_port', 33333))
        kvm_policy.enabled = others.get('enabled', defaults.get('enabled', True))
        kvm_policy.enable_video_encryption = others.get('enable_video_encryption', defaults.get('enable_video_encryption', True))
        kvm_policy.enable_local_server_video = others.get('enable_local_server_video', defaults.get('enable_local_server_video', True))
        kvm_policy.tunneled_kvm_enabled = others.get('tunneled_kvm_enabled', defaults.get('tunneled_kvm_enabled', False))

        # Example passing only required values which don't have defaults set
        try:
            # Create a 'kvm.Policy' resource.
            resp_kvm_policy = self.api_instance.create_kvm_policy(kvm_policy)
            # logging.debug(resp_kvm_policy)
            return resp_kvm_policy
        except intersight.ApiException as e:
            logging.error(f"Exception when calling KvmApi->create_kvm_policy: {e}")

    def get_kvm_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_kvm_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "maximum_sessions": getattr(p, 'maximum_sessions', None),
                    "remote_port": getattr(p, 'remote_port', None),
                    "enabled": getattr(p, 'enabled', None),
                    "enable_video_encryption": getattr(p, 'enable_video_encryption', None),
                    "enable_local_server_video": getattr(p, 'enable_local_server_video', None),
                    "tunneled_kvm_enabled": getattr(p, 'tunneled_kvm_enabled', None)
                }
            }
        else:
            logging.error("No KVM Policy was found with given name")
            return None

    def get_all_kvm_policies(self):
        try:
            policies = self.api_instance.get_kvm_policy_list()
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
                            "maximum_sessions": getattr(p, 'maximum_sessions', None),
                            "remote_port": getattr(p, 'remote_port', None),
                            "enabled": getattr(p, 'enabled', None),
                            "enable_video_encryption": getattr(p, 'enable_video_encryption', None),
                            "enable_local_server_video": getattr(p, 'enable_local_server_video', None),
                            "tunneled_kvm_enabled": getattr(p, 'tunneled_kvm_enabled', None)
                        }
                    })
                return out
            else:
                logging.info("No KVM Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling KvmApi->get_kvm_policy_list: {e}")
            return []
