import intersight
import logging

from intersight.api import vnic_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.vnic_fc_adapter_policy import VnicFcAdapterPolicy


class FCAdapterPolicy:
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

    def get_fc_adapter_policy_default_values(self):
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'fiberchanneladapterpolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for FCAdapterPolicy: {e}")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_fc_adapter_policy(self, policy_dict):
        defaults = self.get_fc_adapter_policy_default_values()
        others = policy_dict.get('others', {})
        for k in defaults:
            if k not in others or others[k] is None:
                others[k] = defaults[k]
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()

        policy_kwargs = dict(
            name=policy_dict["name"],
            description=policy_dict.get("description", ""),
            organization=organization,
            error_detection_timeout=others.get("error_detection_timeout", 2000),
            io_throttle_count=others.get("io_throttle_count", 256),
            lun_count=others.get("lun_count", 1024),
            lun_queue_depth=others.get("lun_queue_depth", 20),
            resource_allocation_timeout=others.get("resource_allocation_timeout", 10000)
        )
        for settings_field in ('flogi_settings', 'plogi_settings', 'error_recovery_settings',
                               'interrupt_settings', 'rx_queue_settings', 'tx_queue_settings', 'scsi_queue_settings'):
            if others.get(settings_field):
                policy_kwargs[settings_field] = others[settings_field]

        policy = VnicFcAdapterPolicy(**policy_kwargs)
        try:
            resp = self.api_instance.create_vnic_fc_adapter_policy(policy)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->create_vnic_fc_adapter_policy: {e}")
            return e.body

    def get_fc_adapter_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_vnic_fc_adapter_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "error_detection_timeout": getattr(p, 'error_detection_timeout', None),
                    "io_throttle_count": getattr(p, 'io_throttle_count', None),
                    "lun_count": getattr(p, 'lun_count', None),
                    "lun_queue_depth": getattr(p, 'lun_queue_depth', None),
                    "resource_allocation_timeout": getattr(p, 'resource_allocation_timeout', None),
                    "flogi_settings": getattr(p, 'flogi_settings', None),
                    "plogi_settings": getattr(p, 'plogi_settings', None),
                    "error_recovery_settings": getattr(p, 'error_recovery_settings', None),
                    "interrupt_settings": getattr(p, 'interrupt_settings', None),
                    "rx_queue_settings": getattr(p, 'rx_queue_settings', None),
                    "tx_queue_settings": getattr(p, 'tx_queue_settings', None),
                    "scsi_queue_settings": getattr(p, 'scsi_queue_settings', None)
                }
            }
        else:
            logging.error("No Fibre Channel Adapter Policy was found with given name")
            return None

    def get_all_fc_adapter_policies(self):
        try:
            policies = self.api_instance.get_vnic_fc_adapter_policy_list()
            out = []
            for p in (policies.results or []):
                out.append({
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "error_detection_timeout": getattr(p, 'error_detection_timeout', None),
                        "io_throttle_count": getattr(p, 'io_throttle_count', None),
                        "lun_count": getattr(p, 'lun_count', None),
                        "lun_queue_depth": getattr(p, 'lun_queue_depth', None),
                        "resource_allocation_timeout": getattr(p, 'resource_allocation_timeout', None),
                        "flogi_settings": getattr(p, 'flogi_settings', None),
                        "plogi_settings": getattr(p, 'plogi_settings', None),
                        "error_recovery_settings": getattr(p, 'error_recovery_settings', None),
                        "interrupt_settings": getattr(p, 'interrupt_settings', None),
                        "rx_queue_settings": getattr(p, 'rx_queue_settings', None),
                        "tx_queue_settings": getattr(p, 'tx_queue_settings', None),
                        "scsi_queue_settings": getattr(p, 'scsi_queue_settings', None)
                    }
                })
            return out
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->get_vnic_fc_adapter_policy_list: {e}")
            return []
