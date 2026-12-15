import intersight
import logging

from intersight.api import vnic_api, fcpool_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.vnic_san_connectivity_policy import VnicSanConnectivityPolicy
from intersight.model.vnic_fc_if_relationship import VnicFcIfRelationship
from intersight.model.fcpool_pool_relationship import FcpoolPoolRelationship


class SanConnectivityPolicy:
    def __init__(self, api_client):
        self.api_instance = vnic_api.VnicApi(api_client)
        self.fcpool_instance = fcpool_api.FcpoolApi(api_client)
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

    def get_san_connectivity_policy_default_values(self):
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'sanconnectivitypolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for SanConnectivityPolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def resolve_wwnn_pool_reference(self, pool_name):
        """Resolve a WWNN pool name to its MOID."""
        try:
            if len(pool_name) == 24 and all(c in '0123456789abcdef' for c in pool_name.lower()):
                return pool_name
            odata = {"filter": f"Name eq '{pool_name}'"}
            response = self.fcpool_instance.get_fcpool_pool_list(**odata)
            if response.results:
                return response.results[0].moid
            logging.warning(f"WWNN Pool '{pool_name}' not found")
            return None
        except Exception as e:
            logging.error(f"Error resolving WWNN pool reference for '{pool_name}': {e}")
            return None

    def create_san_connectivity_policy(self, policy_dict):
        defaults = self.get_san_connectivity_policy_default_values()
        others = policy_dict.get('others', {})
        for k in defaults:
            if k not in others or others[k] is None:
                others[k] = defaults[k]
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()

        fc_ifs = [VnicFcIfRelationship(class_id="mo.MoRef", object_type="vnic.FcIf", moid=moid) for moid in others.get('fc_ifs', [])] if others.get('fc_ifs') else []

        wwnn_pool_ref = None
        wwnn_pool_name = policy_dict.get('wwnn_pool') or others.get('wwnn_pool')
        if wwnn_pool_name:
            wwnn_pool_moid = self.resolve_wwnn_pool_reference(wwnn_pool_name)
            if wwnn_pool_moid:
                wwnn_pool_ref = FcpoolPoolRelationship(class_id="mo.MoRef", object_type="fcpool.Pool", moid=wwnn_pool_moid)

        policy_kwargs = dict(
            name=policy_dict["name"],
            description=policy_dict.get("description", ""),
            organization=organization,
            placement_mode=others.get("placement_mode", "custom"),
            target_platform=others.get("target_platform", "FIAttached"),
            wwnn_address_type=others.get("wwnn_address_type", "POOL" if wwnn_pool_ref else "NONE"),
            fc_ifs=fc_ifs
        )
        if wwnn_pool_ref:
            policy_kwargs["wwnn_pool"] = wwnn_pool_ref
        static_wwnn = others.get("static_wwnn_address")
        if static_wwnn:
            policy_kwargs["static_wwnn_address"] = static_wwnn

        policy = VnicSanConnectivityPolicy(**policy_kwargs)
        try:
            resp = self.api_instance.create_vnic_san_connectivity_policy(policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->create_vnic_san_connectivity_policy: {e}")
            return e.body

    def get_san_connectivity_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_vnic_san_connectivity_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "placement_mode": getattr(p, 'placement_mode', None),
                    "target_platform": getattr(p, 'target_platform', None),
                    "wwnn_address_type": getattr(p, 'wwnn_address_type', None),
                    "wwnn_pool": getattr(p.wwnn_pool, 'moid', None) if getattr(p, 'wwnn_pool', None) else None,
                    "static_wwnn_address": getattr(p, 'static_wwnn_address', None),
                    "fc_ifs": [getattr(f, 'moid', None) for f in getattr(p, 'fc_ifs', [])] if getattr(p, 'fc_ifs', None) else []
                }
            }
        else:
            logging.error("No SAN Connectivity Policy was found with given name")
            return None

    def get_all_san_connectivity_policies(self):
        try:
            policies = self.api_instance.get_vnic_san_connectivity_policy_list()
            out = []
            for p in (policies.results or []):
                out.append({
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "placement_mode": getattr(p, 'placement_mode', None),
                        "target_platform": getattr(p, 'target_platform', None),
                        "wwnn_address_type": getattr(p, 'wwnn_address_type', None),
                        "wwnn_pool": getattr(p.wwnn_pool, 'moid', None) if getattr(p, 'wwnn_pool', None) else None,
                        "static_wwnn_address": getattr(p, 'static_wwnn_address', None),
                        "fc_ifs": [getattr(f, 'moid', None) for f in getattr(p, 'fc_ifs', [])] if getattr(p, 'fc_ifs', None) else []
                    }
                })
            return out
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->get_vnic_san_connectivity_policy_list: {e}")
            return []
