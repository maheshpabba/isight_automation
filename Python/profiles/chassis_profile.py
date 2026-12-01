import logging
import intersight
from intersight.api import chassis_api, power_api, snmp_api, thermal_api, organization_api, equipment_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.chassis_profile import ChassisProfile
from intersight.model.power_policy import PowerPolicy
from intersight.model.snmp_policy import SnmpPolicy
from intersight.model.thermal_policy import ThermalPolicy
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship
from intersight.model.equipment_chassis_relationship import EquipmentChassisRelationship


class ChassisProfileManager:
    def __init__(self, api_client):
        self.api_client = api_client
        self.api_instance = chassis_api.ChassisApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)

    def get_organization(self, organization_name='default', moid=None):
        from Python.intersight_base import resolve_org_moid
        resolved_moid = resolve_org_moid(self.organization_instance, moid or organization_name)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=resolved_moid)

    def create_policy_reference(self, policy_moid, obj_type):
        return PolicyAbstractPolicyRelationship(moid=policy_moid,
                                                object_type=obj_type,
                                                class_id="mo.MoRef")

    def _is_moid(self, value):
        """Check if a value looks like a MOID (24 character hex string)."""
        return isinstance(value, str) and len(value) == 24 and all(c in '0123456789abcdef' for c in value.lower())

    def resolve_policy_reference(self, policy_name, policy_type):
        """Resolve a chassis policy name to (moid, object_type). Pass-through if already a moid."""
        api_mapping = {
            'power_policy':   (power_api.PowerApi,     'get_power_policy_list',   'power.Policy'),
            'thermal_policy': (thermal_api.ThermalApi, 'get_thermal_policy_list', 'thermal.Policy'),
        }
        if policy_type not in api_mapping:
            logging.warning(f"Unsupported chassis policy type: {policy_type}")
            return None, None
        api_class, method_name, object_type = api_mapping[policy_type]
        if self._is_moid(policy_name):
            return policy_name, object_type
        try:
            api_instance = api_class(self.api_client)
            response = getattr(api_instance, method_name)(filter=f"Name eq '{policy_name}'")
            if response.results:
                return response.results[0].moid, object_type
        except intersight.ApiException as e:
            logging.error(f"Error resolving {policy_type} '{policy_name}': {e}")
        return None, object_type

    def create_power_policy(self, name="sample_power_policy", organization_name='default'):
        api_instance = power_api.PowerApi(self.api_client)
        organization = self.get_organization(organization_name)
        power_policy = PowerPolicy(name=name, organization=organization)
        api_response = api_instance.create_power_policy(power_policy)
        return PolicyAbstractPolicyRelationship(class_id="mo.MoRef",
                                                object_type=api_response.object_type,
                                                moid=api_response.moid)

    def create_snmp_policy(self, name="sample_snmp_policy", organization_name='default'):
        api_instance = snmp_api.SnmpApi(self.api_client)
        organization = self.get_organization(organization_name)
        snmp_policy = SnmpPolicy(name=name, organization=organization)
        api_response = api_instance.create_snmp_policy(snmp_policy)
        return PolicyAbstractPolicyRelationship(class_id="mo.MoRef",
                                                object_type=api_response.object_type,
                                                moid=api_response.moid)

    def create_thermal_policy(self, name="sample_thermal_policy", organization_name='default'):
        api_instance = thermal_api.ThermalApi(self.api_client)
        organization = self.get_organization(organization_name)
        thermal_policy = ThermalPolicy(name=name, organization=organization)
        api_response = api_instance.create_thermal_policy(thermal_policy)
        return PolicyAbstractPolicyRelationship(class_id="mo.MoRef",
                                                object_type=api_response.object_type,
                                                moid=api_response.moid)

    def create_chassis_profile(self, profile_data):
        """Create a chassis profile from a config dict: name, description, organization, power_policy, thermal_policy."""
        name = profile_data.get('name', 'sample_chassis_profile_1')
        description = profile_data.get('description', '')
        organization = self.get_organization(profile_data.get('organization', 'default'))

        policy_refs = []
        for field in ('power_policy', 'thermal_policy'):
            policy_name = profile_data.get(field)
            if not policy_name:
                continue
            moid, object_type = self.resolve_policy_reference(policy_name, field)
            if moid:
                policy_refs.append(self.create_policy_reference(moid, object_type))
            else:
                logging.warning(f"Could not resolve {field}: {policy_name}")

        chassis_profile = ChassisProfile(name=name,
                                         description=description,
                                         organization=organization,
                                         policy_bucket=policy_refs)
        try:
            self.api_instance.create_chassis_profile(chassis_profile)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling ChassisApi->create_chassis_profile: {e}")
            return e.body

    def get_chassis_profiles(self, name=None):
        try:
            if name:
                odata = {"filter": f"Name eq '{name}'"}
                response = self.api_instance.get_chassis_profile_list(**odata)
            else:
                response = self.api_instance.get_chassis_profile_list()
            result = []
            for item in (response.results if hasattr(response, 'results') else []):
                d = item.to_dict() if hasattr(item, 'to_dict') else item
                result.append({
                    'name': d.get('name'),
                    'moid': d.get('moid'),
                    'organization': d.get('organization', {}).get('name') if isinstance(d.get('organization'), dict) else d.get('organization'),
                    'description': d.get('description'),
                    'others': {'policy_bucket': d.get('policy_bucket')} if 'policy_bucket' in d else {}
                })
            return result
        except intersight.ApiException as e:
            logging.error(f"Error fetching chassis profiles: {e}")
            return []

    def _resolve_chassis_reference(self, identifier):
        """Resolve a physical chassis name/serial/moid to its MOID."""
        if self._is_moid(identifier):
            return identifier
        try:
            equipment_instance = equipment_api.EquipmentApi(self.api_client)
            for field in ("Name", "Serial"):
                odata = {"filter": f"{field} eq '{identifier}'"}
                response = equipment_instance.get_equipment_chassis_list(**odata)
                if response.results:
                    return response.results[0].moid
            logging.warning(f"Chassis '{identifier}' not found by name or serial")
            return None
        except Exception as e:
            logging.error(f"Error resolving chassis '{identifier}': {e}")
            return None

    def attach_chassis_to_profile(self, chassis_profile_moid, chassis_identifier):
        """Attach a physical chassis to an existing chassis profile."""
        try:
            chassis_moid = self._resolve_chassis_reference(chassis_identifier)
            if not chassis_moid:
                return {"error": f"Chassis '{chassis_identifier}' not found"}

            chassis_profile = ChassisProfile()
            chassis_profile.assigned_chassis = EquipmentChassisRelationship(
                class_id="mo.MoRef",
                object_type="equipment.Chassis",
                moid=chassis_moid
            )
            self.api_instance.patch_chassis_profile(
                moid=chassis_profile_moid,
                chassis_profile=chassis_profile
            )
            logging.info(f"Successfully attached chassis {chassis_moid} to Chassis Profile: {chassis_profile_moid}")
            return True
        except intersight.ApiException as e:
            error_msg = f"Intersight API error attaching chassis to Chassis Profile '{chassis_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error attaching chassis to Chassis Profile '{chassis_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def deploy_chassis_profile(self, chassis_profile_moid):
        """Deploy a chassis profile (triggers configuration application)."""
        try:
            chassis_profile = ChassisProfile()
            chassis_profile.action = "Deploy"
            self.api_instance.patch_chassis_profile(
                moid=chassis_profile_moid,
                chassis_profile=chassis_profile
            )
            logging.info(f"Successfully initiated deployment of Chassis Profile: {chassis_profile_moid}")
            return True
        except intersight.ApiException as e:
            error_msg = f"Intersight API error deploying Chassis Profile '{chassis_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error deploying Chassis Profile '{chassis_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}