from intersight.model.thermal_policy import ThermalPolicy
from intersight.api import thermal_api, organization_api
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
import intersight
import logging
from ...defaults import DefaultsLoader


class Thermal_Policy:
    def __init__(self, client):
        self.api_instance = thermal_api.ThermalApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)
        self.thermal_policy = ThermalPolicy()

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

    def get_thermal_policy(self, thermal_policy_name):
        odata = {"filter": f"Name eq '{thermal_policy_name}'"}
        thermal_policies = self.api_instance.get_thermal_policy_list(**odata)
        if thermal_policies.results and len(thermal_policies.results) > 0:
            tp = thermal_policies.results[0]
            return {
                "name": tp.name,
                "moid": tp.moid,
                "description": tp.description,
                "organization": self.get_org_name_by_moid(tp.organization.moid) if tp.organization else None,
                "organization_moid": tp.organization.moid if tp.organization else None,
                "others": {
                    "fan_control_mode": tp.fan_control_mode
                }
            }
        else:
            logging.error("No thermal policy was found with given name")
            return None

    def create_thermal_policy_reference(self, thermal_policy_moid):
        return PolicyAbstractPolicyRelationship(class_id="mo.MoRef",
                                                moid=thermal_policy_moid,
                                                object_type="thermal.ThermalPolicy")

    def get_thermal_policy_default_values(self):
        # Fetch defaults from values.yaml using DefaultsLoader
        defaults = DefaultsLoader.get_defaults('policies', 'thermal_policy')
        return defaults.get('others', {}) if defaults else {}

    def create_thermal_policy(self, policy_dict):
        name = policy_dict.get('name')
        if not name:
            name = 'Orbis-Auto-Thermal'
        self.thermal_policy = ThermalPolicy()
        self.thermal_policy.name = name
        self.thermal_policy.description = policy_dict.get('description', 'Orbis Thermal Policy')
        self.thermal_policy.organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        defaults = self.get_thermal_policy_default_values()
        others = policy_dict.get('others', {})
        self.thermal_policy.fan_control_mode = others.get('fan_control_mode', defaults.get('fan_control_mode', 'Auto'))
        try:
            self.api_instance.create_thermal_policy(self.thermal_policy)
            return True
        except intersight.ApiException as e:
            logging.error("Exception when calling ThermalApi->create_thermal_policy: %s\n" % e)
            return e.body

    def delete_thermal_policy(self, thermal_policy_name):
        policy = self.get_thermal_policy(thermal_policy_name)
        if policy:
            try:
                moid = policy["moid"]
                self.api_instance.delete_thermal_policy(moid)
                logging.info(f"Thermal policy '{thermal_policy_name}' deleted successfully.")
                return True
            except intersight.ApiException as e:
                logging.error(f"Exception when calling ThermalApi->delete_thermal_policy: {e}")
                return False
        else:
            logging.error(f"Thermal policy '{thermal_policy_name}' not found.")
            return False

    def update_thermal_policy(self, thermal_policy_name, new_name=None, new_description=None, **kwargs):
        thermal_policy = self.get_thermal_policy(thermal_policy_name)
        if thermal_policy:
            moid = thermal_policy["moid"]
            # Fetch the full object for update
            obj = self.api_instance.get_thermal_thermal_policy_by_moid(moid)
            if new_name and new_name != obj.name:
                obj.name = new_name
            if new_description and new_description != obj.description:
                obj.description = new_description
            if isinstance(kwargs, dict) and len(kwargs) > 0:
                for k, v in kwargs.items():
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_thermal_thermal_policy(moid, obj)
                logging.info(f"Thermal policy '{thermal_policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling ThermalApi->update_thermal_policy: {e}")
        else:
            logging.error(f"Thermal policy '{thermal_policy_name}' not found.")
            return None

    def get_all_thermal_policies(self):
        try:
            thermal_policies = self.api_instance.get_thermal_policy_list()
            if thermal_policies.results and len(thermal_policies.results) > 0:
                tp = []
                for policy in thermal_policies.results:
                    tp.append({
                        "name": policy.name,
                        "moid": policy.moid,
                        "description": policy.description,
                        "organization": self.get_org_name_by_moid(policy.organization.moid) if policy.organization else None,
                        "organization_moid": policy.organization.moid if policy.organization else None,
                        "others": {
                            "fan_control_mode": policy.fan_control_mode
                        }
                    })
                return tp
            else:
                logging.info("No thermal policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling ThermalApi->get_thermal_policy_list: {e}")
            return []

    def test_create_thermal_policy(self):
        defaults = self.get_thermal_policy_default_values()
        name = "TestAutomationThermalPolicy"
        description = "Test Thermal Policy for Automation"
        organization = "default"
        fan_control_mode = defaults.get("fan_control_mode")
        result = self.create_thermal_policy(
            organization_name=organization,
            name=name,
            description=description,
            fan_control_mode=fan_control_mode
        )
        return result is not None

    def test_delete_thermal_policy(self, policy_name="TestAutomationThermalPolicy"):
        policy = self.get_thermal_policy(policy_name)
        if policy:
            return self.delete_thermal_policy(policy_name)
        else:
            return False