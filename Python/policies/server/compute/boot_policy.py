import logging
import intersight
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.boot_precision_policy import BootPrecisionPolicy
from intersight.model.boot_device_base import BootDeviceBase
from intersight.model.boot_virtual_media import BootVirtualMedia
from intersight.api import boot_api, organization_api
from ....defaults import DefaultsLoader

class Boot_Policy:
    def __init__(self, client):
        self.api_instance = boot_api.BootApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

    def boot_device_to_dict(self, device):
        # Converts a BootDeviceBase or BootVirtualMedia object to a serializable dict
        if hasattr(device, 'to_dict'):
            return device.to_dict()
        # Fallback for manual dict conversion
        d = {}
        for attr in ['class_id', 'object_type', 'name', 'subtype', 'slot', 'enabled']:
            if hasattr(device, attr):
                d[attr] = getattr(device, attr)
        return d

    def get_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'boot_policy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)


    def get_organization(self, organization_name='default', moid=None):
        from Python.intersight_base import resolve_org_moid
        resolved_moid = resolve_org_moid(self.organization_instance, moid or organization_name)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=resolved_moid)
    def create_boot_local_cdd(self):
        return BootVirtualMedia(class_id="boot.VirtualMedia", object_type="boot.VirtualMedia", name="KVM-Mapped-ISO", subtype="kvm-mapped-dvd", enabled=True)

    def create_boot_local_disk(self):
        return BootDeviceBase(class_id="boot.LocalDisk", object_type="boot.LocalDisk", name="MStorBootVd",slot="MSTOR-RAID", enabled=True)

    def create_boot_vmedia(self):
        return BootVirtualMedia(class_id="boot.VirtualMedia", object_type="boot.VirtualMedia", name="CIMC-Mapped-ISO", subtype="cimc-mapped-dvd", enabled=True)

    def create_boot_san(self, name, interface_name, wwpn, lun=0, slot=None, bootloader=None):
        # SAN boot target: interface_name is the vHBA name defined in the SAN Connectivity Policy
        device = BootDeviceBase(class_id="boot.San", object_type="boot.San", name=name,
                                 interface_name=interface_name, wwpn=wwpn, lun=lun, enabled=True)
        if slot is not None:
            device.slot = slot
        if bootloader is not None:
            device.bootloader = bootloader
        return device

    def create_boot_policy(self, policy_dict):
        defaults = self.get_default_values()
        name = policy_dict.get("name", None)
        description = policy_dict.get("description", None)
        if name is None:
            name = "Orbis-Auto-BootPolicy"
        
        boot_policy = BootPrecisionPolicy()
        boot_policy.name = name
        boot_policy.description = description
        organization_name = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get('others', {})
        boot_policy.organization = organization_name
        boot_policy.boot_devices=others.get('boot_devices', defaults.get('boot_devices', []))
        try:
            resp = self.api_instance.create_boot_precision_policy(boot_policy)
            # logging.info(f"Boot Policy '{boot_policy.name}' created successfully.")
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling BootApi->create_boot_precision_policy: {e}")
            return False

    def dict_to_boot_device(self, d):
        # Convert a dict to the appropriate boot device model object
        if d.get('object_type') == 'boot.VirtualMedia':
            return BootVirtualMedia(**{k: v for k, v in d.items() if v is not None})
        elif d.get('object_type') == 'boot.LocalDisk':
            return BootDeviceBase(**{k: v for k, v in d.items() if v is not None})
        else:
            return BootDeviceBase(**{k: v for k, v in d.items() if v is not None})

    def get_boot_policy(self, policy_name):
        try:
            odata = {"filter": f"Name eq '{policy_name}'"}
            policies = self.api_instance.get_boot_precision_policy_list(**odata)
            if policies.results and len(policies.results) > 0:
                p = policies.results[0]
                return {
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "boot_devices": [self.boot_device_to_dict(dev) for dev in getattr(p, 'boot_devices', [])]
                    }
                }
            else:
                logging.error(f"No Boot Policy found with name '{policy_name}'")
                return None
        except Exception as e:
            logging.error(f"Error fetching Boot Policy: {e}")
            return None

    def get_all_boot_policies(self):
        try:
            policies = self.api_instance.get_boot_precision_policy_list()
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
                            "boot_devices": [self.boot_device_to_dict(dev) for dev in getattr(p, 'boot_devices', [])]
                        }
                    })
                return out
            else:
                logging.info("No Boot Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling BootApi->get_boot_precision_policy_list: {e}")
            return []

    def update_boot_policy(self, policy_name, **kwargs):
        policy = self.get_boot_policy(policy_name)
        if policy:
            moid = policy.moid
            obj = self.api_instance.get_boot_precision_policy_by_moid(moid)
            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_boot_precision_policy(moid, obj)
                logging.info(f"Boot Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling BootApi->update_boot_precision_policy: {e}")
                return None
        else:
            logging.error(f"Boot Policy '{policy_name}' not found.")
            return None

    def delete_boot_policy(self, policy_name):
        policy = self.get_boot_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_boot_precision_policy(policy["moid"])
                logging.info(f"Boot Policy '{policy_name}' deleted successfully.")
                return True
            except intersight.ApiException as e:
                logging.error(f"Exception when calling BootApi->delete_boot_precision_policy: {e}")
                return False
        else:
            logging.error(f"Boot Policy '{policy_name}' not found.")
            return False

    def test_create_boot_policy(self, policy_name=None):
        name = policy_name or "TestAutomationBootPolicy"
        if self.get_boot_policy(name):
            logging.info(f"Boot Policy '{name}' already exists.")
            return True
        resp = self.create_boot_policy(name=name)
        return resp is not None

    def test_delete_boot_policy(self, policy_name=None):
        name = policy_name or "TestAutomationBootPolicy"
        if not self.get_boot_policy(name):
            logging.info(f"Boot Policy '{name}' does not exist.")
            return True
        return self.delete_boot_policy(name)