from intersight.model.power_policy import PowerPolicy
from intersight.api import power_api, organization_api
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
import intersight
import logging
from ...defaults import DefaultsLoader

class Power_Policy:
    def __init__(self,client):
        self.api_instance = power_api.PowerApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)
        self.power_policy = PowerPolicy()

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


    def get_power_policy(self, power_policy_name):
        odata = {"filter": f"Name eq '{power_policy_name}'"}
        power_policies = self.api_instance.get_power_policy_list(**odata)
        if power_policies.results and len(power_policies.results) > 0:
            p = power_policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "power_profiling": p.power_profiling,
                    "power_priority": p.power_priority,
                    "power_restore_state": p.power_restore_state,
                    "redundancy_mode": p.redundancy_mode,
                    "processor_package_power_limit": p.processor_package_power_limit,
                    "dynamic_rebalancing": p.dynamic_rebalancing,
                    "extended_power_capacity": p.extended_power_capacity,
                    "power_save_mode": p.power_save_mode
                }
            }
        else:
            logging.error("No power policy was found with given name")
            return None

    def create_power_policy_reference(self, power_policy_moid):
        return PolicyAbstractPolicyRelationship(class_id="mo.MoRef",
                                                moid=power_policy_moid,
                                                object_type="power.PowerPolicy")

    
    def get_power_policy_default_values(self):
        # Use DefaultsLoader to fetch from values.yaml
        defaults = DefaultsLoader.get_defaults("policies", "power_policy")
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def create_power_policy(self, policy_dict):
        name= policy_dict.get("name", None)
        if not name:
            name = 'Orbis-Auto-Power'
        self.power_policy = PowerPolicy()  # Re-instantiate to avoid attribute errors
        self.power_policy.name = name
        self.power_policy.description = policy_dict.get("description", "Orbis Power Policy")
        self.power_policy.organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})
        defaults = self.get_power_policy_default_values()
        self.power_profiling = others.get("power_profiling", defaults.get("power_profiling", None))
        self.power_priority = others.get("power_priority", defaults.get("power_priority", None))
        self.power_restore_state = others.get("power_restore_state", defaults.get("power_restore_state", None))
        self.redundancy_mode = others.get("redundancy_mode", defaults.get("redundancy_mode", None))
        self.processor_package_power_limit = others.get("processor_package_power_limit", defaults.get("processor_package_power_limit", None))
        self.dynamic_rebalancing = others.get("dynamic_rebalancing", defaults.get("dynamic_rebalancing", None))
        self.extended_power_capacity = others.get("extended_power_capacity", defaults.get("extended_power_capacity", None))
        self.power_save_mode = others.get("power_save_mode", defaults.get("power_save_mode", None))
       
        try:
            self.api_instance.create_power_policy(self.power_policy)
            return True
        except intersight.ApiException as e:
            logging.error("Exception when calling PowerApi->create_power_policy: %s\n" % e)
            return e.body


    def delete_power_policy(self, power_policy_name):
        policy = self.get_power_policy(power_policy_name)
        if policy:
            try:
                moid = policy["moid"]
                self.api_instance.delete_power_policy(moid)
                logging.info(f"Power policy '{power_policy_name}' deleted successfully.")
                return True
            except intersight.ApiException as e:
                logging.error(f"Exception when calling PowerApi->delete_power_policy: {e}")
                return False
        else:
            logging.error(f"Power policy '{power_policy_name}' not found.")
            return False


    def update_power_policy(self, power_policy_name, new_name=None, new_description=None, **kwargs):
        power_policy = self.get_power_policy(power_policy_name)
        if power_policy:
            moid = power_policy["moid"]
            # Fetch the full object for update
            obj = self.api_instance.get_power_power_policy_by_moid(moid)
            if new_name and new_name != obj.name:
                obj.name = new_name
            if new_description and new_description != obj.description:
                obj.description = new_description
            if isinstance(kwargs, dict) and len(kwargs) > 0:
                for k, v in kwargs.items():
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_power_power_policy(moid, obj)
                logging.info(f"Power policy '{power_policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling PowerApi->update_power_policy: {e}")
        else:
            logging.error(f"Power policy '{power_policy_name}' not found.")
            return None

    def get_all_power_policies(self):
        try:
            power_policies = self.api_instance.get_power_policy_list()
            if power_policies.results and len(power_policies.results) > 0:
                pp=[]
                for policy in power_policies.results:
                    pp.append({
                        "name": policy.name,
                        "moid": policy.moid,
                        "description": policy.description,
                        "organization": self.get_org_name_by_moid(policy.organization.moid) if policy.organization else None,
                        "organization_moid": policy.organization.moid if policy.organization else None,
                        "others": {
                            "power_profiling": policy.power_profiling,
                            "power_priority": policy.power_priority,
                            "power_restore_state": policy.power_restore_state,
                            "redundancy_mode": policy.redundancy_mode,
                            "processor_package_power_limit": policy.processor_package_power_limit,
                            "dynamic_rebalancing": policy.dynamic_rebalancing,
                            "extended_power_capacity": policy.extended_power_capacity,
                            "power_save_mode": policy.power_save_mode
                        }
                    })
                return pp
            else:
                logging.info("No power policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling PowerApi->get_power_policy_list: {e}")
            return []

    def test_create_power_policy(self):
        defaults = self.get_power_policy_default_values()
        name = "TestAutomationPowerPolicy"
        description = "Test Power Policy for Automation"
        organization = "default"
        result = self.create_power_policy(
            organization_name=organization,
            name=name,
            description=description,
            power_profiling=defaults.get("power_profiling"),
            power_priority=defaults.get("power_priority"),
            power_restore_state=defaults.get("power_restore_state"),
            redundancy_mode=defaults.get("redundancy_mode"),
            processor_package_power_limit=defaults.get("processor_package_power_limit"),
            dynamic_rebalancing=defaults.get("dynamic_rebalancing"),
            extended_power_capacity=defaults.get("extended_power_capacity"),
            power_save_mode=defaults.get("power_save_mode")
        )
        return result is not None

    def test_delete_power_policy(self, policy_name="TestAutomationPowerPolicy"):
        policy = self.get_power_policy(policy_name)
        if policy:
            return self.delete_power_policy(policy_name)
        else:
            return False