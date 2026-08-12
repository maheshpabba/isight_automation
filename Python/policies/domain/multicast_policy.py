from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.fabric_multicast_policy import FabricMulticastPolicy
from intersight.model.fabric_multicast_policy_relationship import FabricMulticastPolicyRelationship
from intersight.api import fabric_api, organization_api
from ...defaults import DefaultsLoader
import intersight
import logging

class MulticastPolicy:
    def __init__(self,client):
        self.api_instance = fabric_api.FabricApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)
        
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

    def get_multicast_policy(self, policy_name):
        try:
            odata = {"filter": f"Name eq '{policy_name}'"}
            policies = self.api_instance.get_fabric_multicast_policy_list(**odata)
            if policies.results and len(policies.results) > 0:
                p = policies.results[0]
                return {
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "snooping_state": p.snooping_state,
                        "querier_state": p.querier_state,
                        "querier_ip_address": p.querier_ip_address,
                        "querier_ip_address_peer": p.querier_ip_address_peer,
                        "src_ip_proxy": p.src_ip_proxy
                    }
                }
            else:
                logging.error("No multicast policy was found with given name")
                return None
        except Exception as e:
            logging.error(f"Error fetching multicast policy: {e}")
            return None

    def create_multicast_policy(self, policy_dict):
        defaults = self.get_multicast_policy_default_values()
        name = policy_dict.get("name", None)
        if not name:
            name = 'Orbis-Auto-Multicast'
        description = policy_dict.get("description", "Orbis Multicast Policy")
        organization_name = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get("others", {})
        multicast_policy = FabricMulticastPolicy()
        multicast_policy.name = name
        multicast_policy.description = description
        multicast_policy.organization = organization_name
        multicast_policy.snooping_state = others.get("snooping_state", defaults.get("snooping_state", "Enabled"))
        multicast_policy.querier_state = others.get("querier_state", defaults.get("querier_state", "Disabled"))
        multicast_policy.querier_ip_address = others.get("querier_ip_address", defaults.get("querier_ip_address","" ))
        multicast_policy.querier_ip_address_peer = others.get("querier_ip_address_peer", defaults.get("querier_ip_address_peer",""))
        multicast_policy.src_ip_proxy = others.get("src_ip_proxy", defaults.get("src_ip_proxy",""))
        try:
            response = self.api_instance.create_fabric_multicast_policy(multicast_policy)
            # logging.debug(f"Multicast policy created: {response}")
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FabricApi->create_multicast_policy: {e}")
            return e.body

    def update_multicast_policy(self, policy_name, new_name=None, new_description=None, **kwargs):
        policy = self.get_multicast_policy(policy_name)
        if policy:
            moid = policy["moid"]
            obj = self.api_instance.get_fabric_multicast_policy_by_moid(moid)
            if new_name and new_name != obj.name:
                obj.name = new_name
            if new_description and new_description != obj.description:
                obj.description = new_description
            if isinstance(kwargs, dict) and len(kwargs) > 0:
                for k, v in kwargs.items():
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_fabric_multicast_policy(moid, obj)
                logging.info(f"Multicast policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling FabricApi->update_multicast_policy: {e}")
        else:
            logging.error(f"Multicast policy '{policy_name}' not found.")
            return None

    def delete_multicast_policy(self, policy_name):
        policy = self.get_multicast_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_fabric_multicast_policy(policy["moid"])
                logging.info(f"Multicast policy '{policy_name}' deleted successfully.")
            except intersight.ApiException as e:
                logging.error(f"Exception when calling FabricApi->delete_multicast_policy: {e}")
        else:
            logging.error(f"Multicast policy '{policy_name}' not found.")

    def get_multicast_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'multicast_policy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def get_all_multicast_policies(self):
        try:
            policies = self.api_instance.get_fabric_multicast_policy_list()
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
                            "snooping_state": p.snooping_state,
                            "querier_state": p.querier_state,
                            "querier_ip_address": p.querier_ip_address,
                            "querier_ip_address_peer": p.querier_ip_address_peer,
                            "src_ip_proxy": p.src_ip_proxy
                        }
                    })
                return out
            else:
                logging.info("No multicast policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FabricApi->get_fabric_multicast_policy_list: {e}")
            return []

    def test_create_multicast_policy(self):
        defaults = self.get_multicast_policy_default_values()
        name = "TestAutomationMulticastPolicy"
        description = "Test Multicast Policy for Automation"
        organization = "default"
        result = self.create_multicast_policy(
            organization_name=organization,
            name=name,
            description=description,
            snooping_state=defaults.get("snooping_state"),
            querier_state=defaults.get("querier_state"),
            querier_ip_address=defaults.get("querier_ip_address"),
            querier_ip_address_peer=defaults.get("querier_ip_address_peer"),
            src_ip_proxy=defaults.get("src_ip_proxy")
        )
        return result is not None

    def test_delete_multicast_policy(self, policy_name="TestAutomationMulticastPolicy"):
        policy = self.get_multicast_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_fabric_multicast_policy(policy["moid"])
                logging.info(f"Multicast policy '{policy_name}' deleted successfully.")
                return True
            except intersight.ApiException as e:
                logging.error(f"Exception when calling FabricApi->delete_multicast_policy: {e}")
                return False
        else:
            logging.info(f"Multicast policy '{policy_name}' not found.")
            return False

