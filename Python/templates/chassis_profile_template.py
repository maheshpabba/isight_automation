import intersight
import logging
from intersight.api import chassis_api, power_api, thermal_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.chassis_profile import ChassisProfile
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship

class ChassisProfileTemplateManager:
    def __init__(self, client):
        self.client = client
        self.api_instance = chassis_api.ChassisApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

    def get_organization(self, organization_name='default', moid=None):
        from Python.intersight_base import resolve_org_moid
        resolved_moid = resolve_org_moid(self.organization_instance, moid or organization_name)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=resolved_moid)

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
            api_instance = api_class(self.client)
            response = getattr(api_instance, method_name)(filter=f"Name eq '{policy_name}'")
            if response.results:
                return response.results[0].moid, object_type
        except intersight.ApiException as e:
            logging.error(f"Error resolving {policy_type} '{policy_name}': {e}")
        return None, object_type

    def get_chassis_profile_template_list(self, name=None):
        try:
            if name:
                odata = {"filter": f"Name eq '{name}'"}
                response = self.api_instance.get_chassis_profile_list(**odata)
            else:
                response = self.api_instance.get_chassis_profile_list()
            # Only return name, description, org, and policy_bucket in others
            result = []
            for item in (response.results if hasattr(response, 'results') else []):
                d = item.to_dict() if hasattr(item, 'to_dict') else item
                result.append({
                    'name': d.get('name'),
                    'description': d.get('description'),
                    'org': d.get('organization', {}).get('name') if isinstance(d.get('organization'), dict) else d.get('organization'),
                    'others': {
                        'policy_bucket': d.get('policy_bucket')
                    }
                })
            return result
        except intersight.ApiException as e:
            logging.error(f"Error fetching chassis profile templates: {e}")
            return []

    def get_chassis_profile_template_by_moid(self, moid):
        try:
            obj = self.api_instance.get_chassis_profile_by_moid(moid)
            return obj.to_dict() if hasattr(obj, 'to_dict') else obj
        except intersight.ApiException as e:
            logging.error(f"Error fetching chassis profile template by MoID: {e}")
            return None

    def create_chassis_profile_template(self, template_data):
        """Create a chassis profile template from a config dict: name, description, organization, power_policy, thermal_policy."""
        name = template_data.get('name', 'sample_chassis_profile_template_1')
        description = template_data.get('description', '')
        organization = self.get_organization(template_data.get('organization', 'default'))

        policy_refs = []
        for field in ('power_policy', 'thermal_policy'):
            policy_name = template_data.get(field)
            if not policy_name:
                continue
            moid, object_type = self.resolve_policy_reference(policy_name, field)
            if moid:
                policy_refs.append(PolicyAbstractPolicyRelationship(moid=moid, object_type=object_type, class_id="mo.MoRef"))
            else:
                logging.warning(f"Could not resolve {field}: {policy_name}")

        chassis_profile = ChassisProfile(name=name, description=description, organization=organization, policy_bucket=policy_refs)
        try:
            self.api_instance.create_chassis_profile(chassis_profile)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling ChassisApi->create_chassis_profile: {e}")
            return e.body

    def delete_chassis_profile_template(self, moid):
        try:
            self.api_instance.delete_chassis_profile(moid)
            logging.debug(f"Deleted Chassis Profile Template with Moid: {moid}")
            return True
        except intersight.ApiException as e:
            logging.error(f"Error deleting Chassis Profile Template: {e}")
            return False

    def update_chassis_profile_template(self, moid, **kwargs):
        try:
            obj = self.api_instance.get_chassis_profile_by_moid(moid)
            for key, value in kwargs.items():
                setattr(obj, key, value)
            updated = self.api_instance.update_chassis_profile(moid, obj)
            logging.debug(f"Chassis Profile Template '{moid}' updated successfully.")
            return updated.to_dict() if hasattr(updated, 'to_dict') else updated
        except intersight.ApiException as e:
            logging.error(f"Error updating Chassis Profile Template: {e}")
            return None
