import logging
import sys
import intersight
from intersight.api import chassis_api, power_api, snmp_api, thermal_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.chassis_profile import ChassisProfile
from intersight.model.power_policy import PowerPolicy
from intersight.model.snmp_policy import SnmpPolicy
from intersight.model.thermal_policy import ThermalPolicy
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship
from ..defaults import DefaultsLoader 


class ChassisProfileManager:
    def __init__(self, api_client):
        self.api_client = api_client
        self.api_instance = chassis_api.ChassisApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)

    def get_organization(self, organization_name='default'):
        odata = {"filter": f"Name eq '{organization_name}'"}
        organizations = self.organization_instance.get_organization_organization_list(**odata)
        if organizations.results and len(organizations.results) > 0:
            moid = organizations.results[0].moid
        else:
            logging.error("No organization was found with the given name")
            sys.exit(1)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=moid)

    def create_policy_reference(self, policy_moid, obj_type):
        return PolicyAbstractPolicyRelationship(moid=policy_moid,
                                                object_type=obj_type,
                                                class_id="mo.MoRef")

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

    def create_chassis_profile(self, name="sample_chassis_profile_1", organization_name='default'):
        # Fetch policy names from values.yaml
        defaults = DefaultsLoader.get_defaults("profiles", "chassis_profile")
        default_policy_names = defaults.get("policy_bucket", []) if defaults else []
        policy_refs = []
        for policy_name in default_policy_names:
            if policy_name == "Power Policy":
                policy_refs.append(self.create_power_policy(organization_name=organization_name))
            elif policy_name == "SNMP Policy":
                policy_refs.append(self.create_snmp_policy(organization_name=organization_name))
            elif policy_name == "Thermal Policy":
                policy_refs.append(self.create_thermal_policy(organization_name=organization_name))
            # Add more elifs for other policy types as needed
        chassis_profile = ChassisProfile(name=name,
                                         organization=self.get_organization(organization_name),
                                         policy_bucket=policy_refs)
        try:
            api_response = self.api_instance.create_chassis_profile(chassis_profile)
            logging.debug(api_response)
            return api_response
        except intersight.ApiException as e:
            logging.error(f"Exception when calling ChassisApi->create_chassis_profile: {e}")
            return None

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
                    'organization': d.get('organization', {}).get('name') if isinstance(d.get('organization'), dict) else d.get('organization'),
                    'description': d.get('description'),
                    'others': {'policy_bucket': d.get('policy_bucket')} if 'policy_bucket' in d else {}
                })
            return result
        except intersight.ApiException as e:
            logging.error(f"Error fetching chassis profiles: {e}")
            return []