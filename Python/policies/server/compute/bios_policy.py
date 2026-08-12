import logging
import intersight
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship
from intersight.model.bios_policy import BiosPolicy
from intersight.api import bios_api, organization_api
from ....defaults import DefaultsLoader

class Bios_Policy:
    def __init__(self, client):
        self.api_instance = bios_api.BiosApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

    def create_bios_policy_reference(self, bios_policy_moid):
        return PolicyAbstractPolicyRelationship(
            class_id="mo.MoRef",
            moid=bios_policy_moid,
            object_type="bios.BiosPolicy"
        )

    def get_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'bios_policy')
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

    def create_bios_policy(self, policy_dict):
        defaults = self.get_default_values()
        name = policy_dict.get("name", None)
        if name is None:
            name = "Orbis-Auto-BiosPolicy"
        description = policy_dict.get("description", "Orbis BIOS Policy")
        organization_name = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})
        bios_policy = BiosPolicy()
        bios_policy.name = name
        bios_policy.description = description
        bios_policy.organization = organization_name
        bios_policy.cdn_enable = others.get("cdn_enable", defaults.get("cdn_enable"))
        bios_policy.processor_c6report = others.get("processor_c6report", defaults.get("processor_c6report"))
        bios_policy.work_load_config = others.get("work_load_config", defaults.get("work_load_config"))
        bios_policy.cpu_power_management = others.get("cpu_power_management", defaults.get("cpu_power_management"))
        bios_policy.enhanced_intel_speed_step_tech = others.get("enhanced_intel_speed_step_tech", defaults.get("enhanced_intel_speed_step_tech"))
        bios_policy.hardware_prefetch = others.get("hardware_prefetch", defaults.get("hardware_prefetch"))
        bios_policy.energy_efficient_turbo = others.get("energy_efficient_turbo", defaults.get("energy_efficient_turbo"))
        bios_policy.cpu_performance = others.get("cpu_performance", defaults.get("cpu_performance"))
        bios_policy.package_cstate_limit = others.get("package_cstate_limit", defaults.get("package_cstate_limit"))
        bios_policy.processor_c1e = others.get("processor_c1e", defaults.get("processor_c1e"))
        bios_policy.intel_speed_select = others.get("intel_speed_select", defaults.get("intel_speed_select"))
        bios_policy.intel_turbo_boost_tech = others.get("intel_turbo_boost_tech", defaults.get("intel_turbo_boost_tech"))
        bios_policy.intel_dynamic_speed_select = others.get("intel_dynamic_speed_select", defaults.get("intel_dynamic_speed_select"))
        bios_policy.intel_hyper_threading_tech = others.get("intel_hyper_threading_tech", defaults.get("intel_hyper_threading_tech"))
        bios_policy.intel_virtualization_technology = others.get("intel_virtualization_technology", defaults.get("intel_virtualization_technology"))
        
        try:
            resp = self.api_instance.create_bios_policy(bios_policy)
            # logging.info(f"BIOS Policy '{bios_policy.name}' created successfully.")
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling BiosApi->create_bios_policy: {e}")
            return e.body

    def get_bios_policy(self, policy_name):
        try:
            odata = {"filter": f"Name eq '{policy_name}'"}
            policies = self.api_instance.get_bios_policy_list(**odata)
            if policies.results and len(policies.results) > 0:
                p = policies.results[0]
                return {
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "cdn_enable": getattr(p, 'cdn_enable', None),
                        "processor_c6report": getattr(p, 'processor_c6report', None),
                        "work_load_config": getattr(p, 'work_load_config', None),
                        "cpu_power_management": getattr(p, 'cpu_power_management', None),
                        "enhanced_intel_speed_step_tech": getattr(p, 'enhanced_intel_speed_step_tech', None),
                        "hardware_prefetch": getattr(p, 'hardware_prefetch', None),
                        "energy_efficient_turbo": getattr(p, 'energy_efficient_turbo', None),
                        "cpu_performance": getattr(p, 'cpu_performance', None),
                        "package_cstate_limit": getattr(p, 'package_cstate_limit', None),
                        "processor_c1e": getattr(p, 'processor_c1e', None),
                        "intel_speed_select": getattr(p, 'intel_speed_select', None),
                        "intel_turbo_boost_tech": getattr(p, 'intel_turbo_boost_tech', None),
                        "intel_dynamic_speed_select": getattr(p, 'intel_dynamic_speed_select', None),
                        "intel_hyper_threading_tech": getattr(p, 'intel_hyper_threading_tech', None),
                        "intel_virtualization_technology": getattr(p, 'intel_virtualization_technology', None)
                    }
                }
            else:
                logging.error(f"No BIOS Policy found with name '{policy_name}'")
                return None
        except Exception as e:
            logging.error(f"Error fetching BIOS Policy: {e}")
            return None

    def get_all_bios_policies(self):
        try:
            policies = self.api_instance.get_bios_policy_list()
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
                            "cdn_enable": getattr(p, 'cdn_enable', None),
                            "processor_c6report": getattr(p, 'processor_c6report', None),
                            "work_load_config": getattr(p, 'work_load_config', None),
                            "cpu_power_management": getattr(p, 'cpu_power_management', None),
                            "enhanced_intel_speed_step_tech": getattr(p, 'enhanced_intel_speed_step_tech', None),
                            "hardware_prefetch": getattr(p, 'hardware_prefetch', None),
                            "energy_efficient_turbo": getattr(p, 'energy_efficient_turbo', None),
                            "cpu_performance": getattr(p, 'cpu_performance', None),
                            "package_cstate_limit": getattr(p, 'package_cstate_limit', None),
                            "processor_c1e": getattr(p, 'processor_c1e', None),
                            "intel_speed_select": getattr(p, 'intel_speed_select', None),
                            "intel_turbo_boost_tech": getattr(p, 'intel_turbo_boost_tech', None),
                            "intel_dynamic_speed_select": getattr(p, 'intel_dynamic_speed_select', None),
                            "intel_hyper_threading_tech": getattr(p, 'intel_hyper_threading_tech', None),
                            "intel_virtualization_technology": getattr(p, 'intel_virtualization_technology', None)
                        }
                    })
                return out
            else:
                logging.info("No BIOS Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling BiosApi->get_bios_policy_list: {e}")
            return []

    def update_bios_policy(self, policy_name, **kwargs):
        policy = self.get_bios_policy(policy_name)
        if policy:
            moid = policy.moid
            obj = self.api_instance.get_bios_policy_by_moid(moid)
            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_bios_policy(moid, obj)
                logging.info(f"BIOS Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling BiosApi->update_bios_policy: {e}")
                return None
        else:
            logging.error(f"BIOS Policy '{policy_name}' not found.")
            return None

    def delete_bios_policy(self, policy_name):
        policy = self.get_bios_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_bios_policy(policy["moid"])
                logging.info(f"BIOS Policy '{policy_name}' deleted successfully.")
                return True
            except intersight.ApiException as e:
                logging.error(f"Exception when calling BiosApi->delete_bios_policy: {e}")
                return False
        else:
            logging.error(f"BIOS Policy '{policy_name}' not found.")
            return False

    def test_create_bios_policy(self, policy_name=None):
        name = policy_name or "TestAutomationBiosPolicy"
        if self.get_bios_policy(name):
            logging.info(f"BIOS Policy '{name}' already exists.")
            return True
        resp = self.create_bios_policy(name=name)
        return resp is not None

    def test_delete_bios_policy(self, policy_name=None):
        name = policy_name or "TestAutomationBiosPolicy"
        if not self.get_bios_policy(name):
            logging.info(f"BIOS Policy '{name}' does not exist.")
            return True
        return self.delete_bios_policy(name)