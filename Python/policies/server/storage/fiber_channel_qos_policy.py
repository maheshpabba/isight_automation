import intersight
import logging

from intersight.api import vnic_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.vnic_fc_qos_policy import VnicFcQosPolicy


class FCQoSPolicy:
    def __init__(self, api_client):
        self.api_instance = vnic_api.VnicApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)

    def get_organization(self, organization_name='default', moid=None):
        from Python.intersight_base import resolve_org_moid
        resolved_moid = resolve_org_moid(self.organization_instance, moid or organization_name)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=resolved_moid)

    def get_fc_qos_policy_default_values(self):
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'fiberchannelqospolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for FCQoSPolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_fc_qos_policy(self, policy_dict):
        defaults = self.get_fc_qos_policy_default_values()
        others = policy_dict.get('others', {})
        for k in defaults:
            if k not in others or others[k] is None:
                others[k] = defaults[k]
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()

        policy = VnicFcQosPolicy(
            name=policy_dict["name"],
            description=policy_dict.get("description", ""),
            organization=organization,
            cos=others.get("cos", 3),
            burst=others.get("burst", 10240),
            rate_limit=others.get("rate_limit", 0),
            max_data_field_size=others.get("max_data_field_size", 2112)
        )
        try:
            resp = self.api_instance.create_vnic_fc_qos_policy(policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->create_vnic_fc_qos_policy: {e}")
            return e.body

    def get_fc_qos_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_vnic_fc_qos_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "cos": getattr(p, 'cos', None),
                    "burst": getattr(p, 'burst', None),
                    "rate_limit": getattr(p, 'rate_limit', None),
                    "max_data_field_size": getattr(p, 'max_data_field_size', None)
                }
            }
        else:
            logging.error("No Fibre Channel QoS Policy was found with given name")
            return None

    def get_all_fc_qos_policies(self):
        try:
            policies = self.api_instance.get_vnic_fc_qos_policy_list()
            out = []
            for p in (policies.results or []):
                out.append({
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "cos": getattr(p, 'cos', None),
                        "burst": getattr(p, 'burst', None),
                        "rate_limit": getattr(p, 'rate_limit', None),
                        "max_data_field_size": getattr(p, 'max_data_field_size', None)
                    }
                })
            return out
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->get_vnic_fc_qos_policy_list: {e}")
            return []
