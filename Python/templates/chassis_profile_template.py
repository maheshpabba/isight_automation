import intersight
import logging
from intersight.api import chassis_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.chassis_profile import ChassisProfile
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship

class ChassisProfileTemplateManager:
    def __init__(self, client):
        self.client = client
        self.api_instance = chassis_api.ChassisApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

    def get_organization(self, organization_name='default'):
        odata = {"filter": f"Name eq '{organization_name}'"}
        organizations = self.organization_instance.get_organization_organization_list(**odata)
        if organizations.results and len(organizations.results) > 0:
            moid = organizations.results[0].moid
        else:
            logging.error("No organization was found with given name")
            return None
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=moid)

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

    def create_chassis_profile_template(self, name, organization_name='default', policy_bucket=None, **kwargs):
        organization = self.get_organization(organization_name)
        chassis_profile = ChassisProfile(name=name, organization=organization, policy_bucket=policy_bucket, **kwargs)
        try:
            api_response = self.api_instance.create_chassis_profile(chassis_profile)
            logging.debug(f"Api Response: {api_response}")
            return api_response.to_dict() if hasattr(api_response, 'to_dict') else api_response
        except intersight.ApiException as e:
            logging.error(f"Exception when calling ChassisApi->create_chassis_profile: {e}")
            return None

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
