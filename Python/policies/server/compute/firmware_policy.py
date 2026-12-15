import intersight
import logging

from intersight.api import firmware_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.firmware_policy import FirmwarePolicy


class Firmware_Policy:
    def __init__(self, client):
        self.api_instance = firmware_api.FirmwareApi(client)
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

    def get_firmware_policy_default_values(self):
        defaults = None
        try:
            from ...defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'firmwarepolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for FirmwarePolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_firmware_policy(self, policy_dict):
        defaults = self.get_firmware_policy_default_values()
        others = policy_dict.get('others', {})
        for k in defaults:
            if k not in others or others[k] is None:
                others[k] = defaults[k]
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()

        policy_kwargs = dict(
            name=policy_dict["name"],
            description=policy_dict.get("description", ""),
            organization=organization,
            target_platform=others.get("target_platform", "FIAttached")
        )
        model_bundle_combo = others.get("model_bundle_combo", [])
        if model_bundle_combo:
            policy_kwargs["model_bundle_combo"] = model_bundle_combo
        exclude_component_list = others.get("exclude_component_list", [])
        if exclude_component_list:
            policy_kwargs["exclude_component_list"] = exclude_component_list

        policy = FirmwarePolicy(**policy_kwargs)
        try:
            resp = self.api_instance.create_firmware_policy(policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FirmwareApi->create_firmware_policy: {e}")
            return e.body

    def get_firmware_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_firmware_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "target_platform": getattr(p, 'target_platform', None),
                    "model_bundle_combo": getattr(p, 'model_bundle_combo', None),
                    "exclude_component_list": getattr(p, 'exclude_component_list', None)
                }
            }
        else:
            logging.error("No Firmware Policy was found with given name")
            return None

    def get_all_firmware_policies(self):
        try:
            policies = self.api_instance.get_firmware_policy_list()
            out = []
            for p in (policies.results or []):
                out.append({
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "target_platform": getattr(p, 'target_platform', None),
                        "model_bundle_combo": getattr(p, 'model_bundle_combo', None),
                        "exclude_component_list": getattr(p, 'exclude_component_list', None)
                    }
                })
            return out
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FirmwareApi->get_firmware_policy_list: {e}")
            return []
