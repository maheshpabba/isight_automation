import logging
import intersight
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship
from intersight.model.vmedia_policy import VmediaPolicy
from intersight.model.vmedia_mapping import VmediaMapping
from intersight.api import vmedia_api, organization_api
from ....defaults import DefaultsLoader

class Vmedia_Policy:
    def __init__(self, client):
        self.api_instance = vmedia_api.VmediaApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

    def create_vmedia_policy_reference(self, vmedia_policy_moid):
        return PolicyAbstractPolicyRelationship(
            class_id="mo.MoRef",
            moid=vmedia_policy_moid,
            object_type="vmedia.Policy"
        )

    def vmedia_mapping_to_dict(self, mapping):
        if hasattr(mapping, 'to_dict'):
            return mapping.to_dict()
        d = {}
        for attr in [
            'authentication_protocol', 'device_type', 'file_location', 'host_name',
            'mount_protocol', 'volume_name', 'remote_file']:
            if hasattr(mapping, attr):
                d[attr] = getattr(mapping, attr)
        return d

    def get_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'vmedia_policy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)


    def get_organization(self,organization_name = 'default',moid=None):
        if moid:
            return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                        object_type="organization.Organization",
                                                        moid=moid)
        odata = {"filter":f"Name eq {organization_name}"}
        organizations = self.organization_instance.get_organization_organization_list(**odata)
        if organizations.results and len(organizations.results) > 0:
            moid = organizations.results[0].moid
        else:
            logging.error("No organization was found with given name")
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=moid)

    def create_vmedia_policy(self, policy_dict):
        defaults = self.get_default_values()
        name = policy_dict.get("name", None)
        description = policy_dict.get("description", None)
        others = policy_dict.get("others", {})
        if name is None:
            name = defaults.get("name", "AutoVmediaPolicy")
        vmedia_policy = VmediaPolicy()
        vmedia_policy.name = name
        vmedia_policy.description = description
        vmedia_policy.low_power_usb = others.get("low_power_usb", defaults.get("low_power_usb", True))
        vmedia_policy.enabled = others.get("enabled", defaults.get("enabled", True))
        vmedia_policy.encryption = others.get("encryption", defaults.get("encryption", False))
        vmedia_policy.mappings = others.get("mappings", defaults.get("mappings", []))
        vmedia_policy.organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        try:
            resp = self.api_instance.create_vmedia_policy(vmedia_policy)
            # logging.info(f"vMedia Policy '{vmedia_policy.name}' created successfully.")
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VmediaApi->create_vmedia_policy: {e}")
            return e.body

    def get_vmedia_policy(self, policy_name):
        try:
            odata = {"filter": f"Name eq '{policy_name}'"}
            policies = self.api_instance.get_vmedia_policy_list(**odata)
            if policies.results and len(policies.results) > 0:
                p = policies.results[0]
                return {
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "low_power_usb": getattr(p, 'low_power_usb', None),
                        "enabled": getattr(p, 'enabled', None),
                        "encryption": getattr(p, 'encryption', None),
                        "mappings": [self.vmedia_mapping_to_dict(m) for m in getattr(p, 'mappings', [])]
                    }
                }
            else:
                logging.error(f"No vMedia Policy found with name '{policy_name}'")
                return None
        except Exception as e:
            logging.error(f"Error fetching vMedia Policy: {e}")
            return None

    def get_all_vmedia_policies(self):
        try:
            policies = self.api_instance.get_vmedia_policy_list()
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
                            "low_power_usb": getattr(p, 'low_power_usb', None),
                            "enabled": getattr(p, 'enabled', None),
                            "encryption": getattr(p, 'encryption', None),
                            "mappings": [self.vmedia_mapping_to_dict(m) for m in getattr(p, 'mappings', [])]
                        }
                    })
                return out
            else:
                logging.info("No vMedia Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VmediaApi->get_vmedia_policy_list: {e}")
            return []

    def update_vmedia_policy(self, policy_name, **kwargs):
        policy = self.get_vmedia_policy(policy_name)
        if policy:
            moid = policy["moid"]
            obj = self.api_instance.get_vmedia_policy_by_moid(moid)
            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_vmedia_policy(moid, obj)
                logging.info(f"vMedia Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VmediaApi->update_vmedia_policy: {e}")
                return None
        else:
            logging.error(f"vMedia Policy '{policy_name}' not found.")
            return None

    def delete_vmedia_policy(self, policy_name):
        policy = self.get_vmedia_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_vmedia_policy(policy["moid"])
                logging.info(f"vMedia Policy '{policy_name}' deleted successfully.")
                return True
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VmediaApi->delete_vmedia_policy: {e}")
                return False
        else:
            logging.error(f"vMedia Policy '{policy_name}' not found.")
            return False

    def test_create_vmedia_policy(self, policy_name=None):
        name = policy_name or "TestAutomationVmediaPolicy"
        if self.get_vmedia_policy(name):
            logging.info(f"vMedia Policy '{name}' already exists.")
            return True
        resp = self.create_vmedia_policy(name=name)
        return resp is not None

    def test_delete_vmedia_policy(self, policy_name=None):
        name = policy_name or "TestAutomationVmediaPolicy"
        if not self.get_vmedia_policy(name):
            logging.info(f"vMedia Policy '{name}' does not exist.")
            return True
        return self.delete_vmedia_policy(name)