from .intersight_base import IntersightBase, load_config, build_payload
from .defaults.constants import base_fields, class_to_field
from .defaults import DefaultsLoader
from .policies import (Power_Policy,
                       Thermal_Policy,
                       MulticastPolicy,
                       VlanPolicy,
                       Vlans,
                       Bios_Policy,
                       Boot_Policy,
                       Vmedia_Policy,
                       Firmware_Policy,
                       IMCAccessPolicy,
                       LocalUserPolicy,
                       KVMPolicy,
                       IPMIOverLANPolicy,
                       LDAPPolicy,
                       SOLPolicy,
                       SNMPPolicy,
                       SSHPolicy,
                       SyslogPolicy,
                       EthernetAdapterPolicy, EthernetNetworkControlPolicy,
                       EthernetNetworkGroupPolicy, EthernetQoSPolicy,
                       EthernetNetworkPolicy, VnicPolicy,
                       LanConnectivityPolicy, SanConnectivityPolicy, StoragePolicy,
                       FCAdapterPolicy, FCNetworkPolicy, FCQoSPolicy)
import logging
import re


PROFILE_POLICY_MAP = {
    "chassis": [Power_Policy, Thermal_Policy],
    "domain": [MulticastPolicy, VlanPolicy, Vlans],
    "server": {
        "management": [IMCAccessPolicy, KVMPolicy, LocalUserPolicy, IPMIOverLANPolicy, LDAPPolicy, SOLPolicy, SNMPPolicy, SSHPolicy, SyslogPolicy],
        "compute": [Bios_Policy, Boot_Policy, Vmedia_Policy, Firmware_Policy],
        "network": [EthernetAdapterPolicy, EthernetNetworkControlPolicy, EthernetQoSPolicy,
                    EthernetNetworkGroupPolicy, EthernetNetworkPolicy, LanConnectivityPolicy, SanConnectivityPolicy, VnicPolicy],
        "storage": [StoragePolicy, FCAdapterPolicy, FCNetworkPolicy, FCQoSPolicy],
    },
}

# Maps normalized config key → creator callable
# Normalized = lowercase, no underscores, no spaces, no "policy" suffix
def _policy_key(k):
    return re.sub(r'policy$', '', k.lower().replace('_', '').replace(' ', ''))


_CATEGORY_DEPLOY_FLAG = {
    "chassis": "deploy_chassis_policies",
    "domain": "deploy_domain_policies",
    "server": "deploy_server_policies",
}


def _get_policy_category(policy_type):
    """Determine which category (chassis/domain/server) a config.json policy_type key belongs to,
    by matching its normalized name against the classes registered in PROFILE_POLICY_MAP."""
    key = _policy_key(policy_type)
    if key in {_policy_key(c.__name__) for c in PROFILE_POLICY_MAP["chassis"]}:
        return "chassis"
    if key in {_policy_key(c.__name__) for c in PROFILE_POLICY_MAP["domain"]}:
        return "domain"
    server_keys = set()
    for classes in PROFILE_POLICY_MAP["server"].values():
        server_keys.update(_policy_key(c.__name__) for c in classes)
    if key in server_keys:
        return "server"
    return "server"  # unknown policy types default to the server category


class IntersightPolicies(IntersightBase):
    def __init__(self, deployment=None, endpoint=None):
        super().__init__(deployment, endpoint)

    def __call__(self, queue=None):
        config = load_config()
        if not any(config.get(flag, False) for flag in _CATEGORY_DEPLOY_FLAG.values()):
            logging.info("All deploy_*_policies flags are false in config.json — skipping policy deployment.")
            return

        policies_config = config.get("intersight_server_policies", {})
        if not policies_config:
            logging.info("No intersight_server_policies section found in config.json.")
            return

        logging.info("Starting policy deployment...")
        for policy_type, policy_list in policies_config.items():
            category = _get_policy_category(policy_type)
            deploy_flag = _CATEGORY_DEPLOY_FLAG[category]
            if not config.get(deploy_flag, False):
                logging.info(f"{deploy_flag} is false — skipping {policy_type} ({category} policy).")
                continue
            for policy_data in policy_list:
                policy_name = policy_data.get("name", "Unknown")
                if self.policy_exists(policy_type, policy_name):
                    logging.info(f"Policy '{policy_name}' already exists — skipping.")
                    continue
                policy_data = build_payload(policy_data, "policies", policy_type)
                logging.info(f"Creating {policy_type}: {policy_name}")
                try:
                    self.create_policy(policy_type, policy_data)
                except Exception as e:
                    logging.error(f"Error creating {policy_type} '{policy_name}': {e}")
        logging.info("Policy deployment completed.")

    def get_all_policies(self, flatten_for_choose_table=False, section=None):
        policies = {}
        for profile_type, policy_classes in PROFILE_POLICY_MAP.items():
            if section and profile_type != section:
                continue
            
            # Handle nested structure for server policies
            if profile_type == "server" and isinstance(policy_classes, dict):
                policies[profile_type] = {}
                for subsection, subsection_policy_classes in policy_classes.items():
                    policies[profile_type][subsection] = {}
                    #logging.debug(f"Processing subsection: {subsection}")
                    for policy_cls in subsection_policy_classes:
                        class_name = policy_cls.__name__
                        #logging.debug(f"Processing policy class: {class_name}")
                        defaults = DefaultsLoader.get_defaults("policies", policy_cls.__name__.lower())
                        #logging.debug(defaults)
                        if defaults and "name" in defaults:
                            policy_name = defaults["name"]
                        else:
                            policy_name = policy_cls.__name__
                        #logging.debug(f"Processing policy: {policy_name} of class {class_name}")
                        # --- PATCH: Use tableStateKey from class_to_field for the key ---
                        table_key = class_to_field.get(class_name, {}).get("data_source", {}).get("tableStateKey", policy_name)
                        # Normalize: remove spaces, lowercase, and add 's' if not present
                        normalized_table_key = re.sub(r'\s+', '', table_key).lower()
                        if not normalized_table_key.endswith('s'):
                            normalized_table_key += 's'
                        instance = policy_cls(self.client)
                        method = None
                        for attr in dir(instance):
                            if attr.startswith("get_all_") and callable(getattr(instance, attr)):
                                method = getattr(instance, attr)
                                break
                        if method:
                            try:
                                result = method()
                            except Exception as e:
                                logging.error(f"Error calling method {method.__name__} for {policy_name}: {e}")
                                result = []
                                continue
                            if isinstance(result, list):
                                policies[profile_type][subsection][normalized_table_key] = list(result)
                            else:
                                policies[profile_type][subsection][normalized_table_key] = result
                        else:
                            policies[profile_type][subsection][normalized_table_key] = []
            else:
                # Handle flat structure for chassis and domain policies
                policies[profile_type] = {}
                #logging.debug(policy_classes)
                for policy_cls in policy_classes:
                    class_name = policy_cls.__name__
                    #logging.debug(f"Processing policy class: {class_name}")
                    defaults = DefaultsLoader.get_defaults("policies", policy_cls.__name__.lower())
                    #logging.debug(defaults)
                    if defaults and "name" in defaults:
                        policy_name = defaults["name"]
                    else:
                        policy_name = policy_cls.__name__
                    #logging.debug(f"Processing policy: {policy_name} of class {class_name}")
                    # --- PATCH: Use tableStateKey from class_to_field for the key ---
                    table_key = class_to_field.get(class_name, {}).get("data_source", {}).get("tableStateKey", policy_name)
                    # Normalize: remove spaces, lowercase, and add 's' if not present
                    normalized_table_key = re.sub(r'\s+', '', table_key).lower()
                    if not normalized_table_key.endswith('s'):
                        normalized_table_key += 's'
                    instance = policy_cls(self.client)
                    method = None
                    for attr in dir(instance):
                        if attr.startswith("get_all_") and callable(getattr(instance, attr)):
                            method = getattr(instance, attr)
                            break
                    if method:
                        try:
                            result = method()
                        except Exception as e:
                            logging.error(f"Error calling method {method.__name__} for {policy_name}: {e}")
                            result = []
                            continue
                        if isinstance(result, list):
                            policies[profile_type][normalized_table_key] = list(result)
                        else:
                            policies[profile_type][normalized_table_key] = result
                    else:
                        policies[profile_type][normalized_table_key] = []

        if flatten_for_choose_table:
            flat = []
            for pt in policies.values():
                if isinstance(pt, dict):
                    for subsection_or_arr in pt.values():
                        if isinstance(subsection_or_arr, dict):
                            # This is a subsection (like server.management)
                            for arr in subsection_or_arr.values():
                                if isinstance(arr, list):
                                    flat.extend(arr)
                        elif isinstance(subsection_or_arr, list):
                            # This is a direct array (like chassis or domain)
                            flat.extend(subsection_or_arr)
            return flat
        return policies

    def policy_exists(self, policy_type: str, name: str) -> bool:
        """Return True if a policy with this name already exists in Intersight."""
        pt = re.sub(r'(?<!^)(?=[A-Z])', ' ', policy_type).lower().replace('_', ' ').strip()
        odata = {"filter": f"Name eq '{name}'"}
        try:
            if "power" in pt:
                r = Power_Policy(self.client).api_instance.get_power_policy_list(**odata)
            elif "thermal" in pt:
                r = Thermal_Policy(self.client).api_instance.get_thermal_policy_list(**odata)
            elif "multicast" in pt:
                r = MulticastPolicy(self.client).api_instance.get_fabric_multicast_policy_list(**odata)
            elif "bios" in pt:
                r = Bios_Policy(self.client).api_instance.get_bios_policy_list(**odata)
            elif "boot" in pt:
                r = Boot_Policy(self.client).api_instance.get_boot_precision_policy_list(**odata)
            elif "vmedia" in pt:
                r = Vmedia_Policy(self.client).api_instance.get_vmedia_policy_list(**odata)
            elif "imc" in pt and "access" in pt:
                r = IMCAccessPolicy(self.client).api_instance.get_access_policy_list(**odata)
            elif "local" in pt and "user" in pt:
                r = LocalUserPolicy(self.client).api_instance.get_iam_end_point_user_policy_list(**odata)
            elif "kvm" in pt:
                r = KVMPolicy(self.client).api_instance.get_kvm_policy_list(**odata)
            elif "storage" in pt:
                r = StoragePolicy(self.client).api_instance.get_storage_storage_policy_list(**odata)
            elif "vnic" in pt:
                r = VnicPolicy(self.client).api_instance.get_vnic_eth_if_list(**odata)
            elif "lan" in pt and "connectivity" in pt:
                r = LanConnectivityPolicy(self.client).api_instance.get_vnic_lan_connectivity_policy_list(**odata)
            elif "ethernet" in pt and "adapter" in pt:
                r = EthernetAdapterPolicy(self.client).api_instance.get_vnic_eth_adapter_policy_list(**odata)
            elif "ethernet" in pt and "control" in pt:
                r = EthernetNetworkControlPolicy(self.client).api_instance.get_fabric_eth_network_control_policy_list(**odata)
            elif "ethernet" in pt and "group" in pt:
                r = EthernetNetworkGroupPolicy(self.client).api_instance.get_fabric_eth_network_group_policy_list(**odata)
            elif "ethernet" in pt and "qos" in pt:
                r = EthernetQoSPolicy(self.client).api_instance.get_vnic_eth_qos_policy_list(**odata)
            elif "ethernet" in pt and "network" in pt:
                r = EthernetNetworkPolicy(self.client).api_instance.get_vnic_eth_network_policy_list(**odata)
            elif "vlan" in pt and "policy" in pt:
                r = VlanPolicy(self.client).api_instance.get_fabric_eth_network_policy_list(**odata)
            elif "vlan" in pt:
                r = Vlans(self.client).api_instance.get_fabric_vlan_list(**odata)
            elif "ipmi" in pt:
                r = IPMIOverLANPolicy(self.client).api_instance.get_ipmioverlan_policy_list(**odata)
            elif "ldap" in pt:
                r = LDAPPolicy(self.client).api_instance.get_iam_ldap_policy_list(**odata)
            elif "serialoverlan" in pt or "sol" in pt:
                r = SOLPolicy(self.client).api_instance.get_sol_policy_list(**odata)
            elif "snmp" in pt:
                r = SNMPPolicy(self.client).api_instance.get_snmp_policy_list(**odata)
            elif "ssh" in pt:
                r = SSHPolicy(self.client).api_instance.get_ssh_policy_list(**odata)
            elif "syslog" in pt:
                r = SyslogPolicy(self.client).api_instance.get_syslog_policy_list(**odata)
            elif "sanconnectivity" in pt:
                r = SanConnectivityPolicy(self.client).api_instance.get_vnic_san_connectivity_policy_list(**odata)
            elif "fiberchanneladapter" in pt:
                r = FCAdapterPolicy(self.client).api_instance.get_vnic_fc_adapter_policy_list(**odata)
            elif "fiberchannelnetwork" in pt:
                r = FCNetworkPolicy(self.client).api_instance.get_vnic_fc_network_policy_list(**odata)
            elif "fiberchannelqos" in pt:
                r = FCQoSPolicy(self.client).api_instance.get_vnic_fc_qos_policy_list(**odata)
            elif "firmware" in pt:
                r = Firmware_Policy(self.client).api_instance.get_firmware_policy_list(**odata)
            else:
                logging.debug(f"policy_exists: no check defined for '{policy_type}' — assuming not found")
                return False
            return bool(getattr(r, "results", None))
        except Exception as e:
            logging.debug(f"policy_exists check failed for '{name}': {e} — assuming not found")
            return False

    def create_policy(self, policy_type, policy_data):
        # Normalize to lowercase with spaces so both "Imcaccesspolicy" and "IMC Access Policy" match
        pt = re.sub(r'(?<!^)(?=[A-Z])', ' ', policy_type).lower().replace('_', ' ').strip()

        logging.info(f"Creating policy type '{policy_type}'...")

        try:
            if "power" in pt:
                power_policy = Power_Policy(self.client)
                response = power_policy.create_power_policy(policy_dict=policy_data)
                if response == True:
                    logging.info(f"Created Power Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"Failed to create Power Policy: {policy_data.get('name', 'Unknown')} — {response}")
            elif "thermal" in pt:
                thermal_policy = Thermal_Policy(self.client)
                response = thermal_policy.create_thermal_policy(policy_dict=policy_data)
                #logging.debug(f"Response from create_thermal_policy: {response}")
                if response == True:
                    logging.info(f"✅ Created Thermal Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Thermal Policy: {policy_data.get('name', 'Unknown'),} Reason: {response}")
            elif "multicast" in pt:
                multicast_policy = MulticastPolicy(self.client)
                response=multicast_policy.create_multicast_policy(policy_dict=policy_data)
                #logging.debug(f"Response from multicast policy: {response}")
                if response == True:
                    logging.info(f"✅ Created Multicast Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create multicast Policy: {policy_data.get('name', 'Unknown'),} Reason: {response}")
            elif "vlan" in pt and "policy" in pt:
                eth_policy = VlanPolicy(self.client)
                response= eth_policy.create_eth_network_policy(policy_dict=policy_data)
                #logging.debug(f"Response from Vlan Policy: {response}")
                if response == True:
                    logging.info(f"✅ Created VLAN Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create VLAN Policy: {policy_data.get('name', 'Unknown'),} Reason: {response}")
            elif "vlan" in pt:
                vlan_policy = Vlans(self.client)
                response = vlan_policy.create_vlan(policy_data)
                #logging.debug(f"Response from create vlans: {response}")
                if response == True:
                    logging.info(f"✅ Created VLANs: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create VLAN: {policy_data.get('name', 'Unknown'),} Reason: {response}")
            elif "bios" in pt:
                #logging.debug(f"Creating BIOS policy with data: {policy_data}")
                bios_policy = Bios_Policy(self.client)
                response =  bios_policy.create_bios_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created BIOS Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create BIOS Policy: {policy_data.get('name', 'Unknown'),} Reason: {response}")
            elif "boot" in pt:
                #logging.debug(f"Creating Boot policy with data: {policy_data}")
                boot_policy = Boot_Policy(self.client)
                response = boot_policy.create_boot_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created Boot Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Boot Policy: {policy_data.get('name', 'Unknown'),} Reason: {response}")
            elif "vmedia" in pt or "vmedia" in pt:
                #logging.debug(f"Creating Vmedia policy with data: {policy_data}")
                vmedia_policy = Vmedia_Policy(self.client)
                response = vmedia_policy.create_vmedia_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created VMedia Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create VMedia Policy: {policy_data.get('name', 'Unknown'),} Reason: {response}")
            elif "imc" in pt and "access" in pt or "imc" in pt and "access" in pt:
                #logging.debug(f"Creating IMC Access policy with data: {policy_data}")
                imc_access_policy = IMCAccessPolicy(self.client)
                response = imc_access_policy.create_imc_access_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created IMC Access Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create IMC Access Policy: {policy_data.get('name', 'Unknown'),} Reason: {response}")
            elif "local" in pt and "user" in pt or "local" in pt and "user" in pt:
                #logging.debug(f"Creating Local User policy with data: {policy_data}")
                local_user_policy = LocalUserPolicy(self.client)
                response = local_user_policy.create_end_point_user_role(policy_data)
                if response == True:
                    logging.info(f"✅ Created Local User Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Local User Policy: {policy_data.get('name', 'Unknown'),} Reason: {response}")
            elif "kvm" in pt or "kvm" in pt:
                #logging.debug(f"Creating KVM policy with data: {policy_data}")
                
                # Handle import path variations for KVM Policy
                try:
                    from .policies.server.management.kvm_Policy import KVMPolicy
                except ImportError:
                    from .policies.server.management.kvm_Policy import KVMPolicy
                
                kvm_policy = KVMPolicy(self.client)
                response = kvm_policy.create_kvm_policy(policy_data)
                
                # Check if response is a successful object (has moid) rather than just True
                is_success = (response is not None and 
                             (response == True or 
                              (hasattr(response, 'moid') and response.moid) or
                              (isinstance(response, dict) and 'moid' in response)))
                if is_success:
                    logging.info(f"✅ Created KVM Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create KVM Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "ethernet" in pt and "adapter" in pt or "ethernet" in pt and "adapter" in pt:
                #logging.debug(f"Creating Ethernet Adapter policy with data: {policy_data}")
                from .policies.server.network.ethernet_adapter_policy import EthernetAdapterPolicy
                eth_adapter_policy = EthernetAdapterPolicy(self.client)
                response = eth_adapter_policy.create_ethernet_adapter_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created Ethernet Adapter Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Ethernet Adapter Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "ethernet" in pt and "network" in pt and "control" in pt or "ethernet" in pt and "network" in pt and "control" in pt:
                #logging.debug(f"Creating Ethernet Network Control policy with data: {policy_data}")
                from .policies.server.network.ethernet_network_control_policy import EthernetNetworkControlPolicy
                eth_net_ctrl_policy = EthernetNetworkControlPolicy(self.client)
                response = eth_net_ctrl_policy.create_eth_network_control_policy(policy_data)
                
                # Check if response is a successful object (has moid) rather than just True
                is_success = (response is not None and 
                             (response == True or 
                              (hasattr(response, 'moid') and response.moid) or
                              (isinstance(response, dict) and 'moid' in response)))
                if is_success:
                    logging.info(f"✅ Created Ethernet Network Control Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Ethernet Network Control Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "ethernet" in pt and "network" in pt and "policy" in pt and "group" not in pt and "control" not in pt:
                #logging.debug(f"Creating Ethernet Network Policy with data: {policy_data}")
                from .policies.server.network.ethernet_network_policy import EthernetNetworkPolicy
                eth_net_policy = EthernetNetworkPolicy(self.client)
                response = eth_net_policy.create_ethernet_network_policy(policy_data)
                # Check if response is a successful object (has moid) rather than just True
                is_success = (response is not None and 
                              (hasattr(response, 'moid') or 
                              (isinstance(response, dict) and 'moid' in response)))
                if is_success:
                    logging.info(f"✅ Created Ethernet Network Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Ethernet Network Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "ethernet" in pt and "qos" in pt or "ethernet" in pt and "qos" in pt:
                #logging.debug(f"Creating Ethernet QoS Policy with data: {policy_data}")
                from .policies.server.network.ethernet_qos_policy import EthernetQoSPolicy
                eth_qos_policy = EthernetQoSPolicy(self.client)
                response = eth_qos_policy.create_ethernet_qos_policy(policy_data)
                # Check if response is a successful object (has moid) rather than just True
                is_success = (response is not None and 
                             (response == True or 
                              (hasattr(response, 'moid') and response.moid) or
                              (isinstance(response, dict) and 'moid' in response)))
                if is_success:
                    logging.info(f"✅ Created Ethernet QoS Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Ethernet QoS Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "lan" in pt and "connectivity" in pt or "lan" in pt and "connectivity" in pt:
                #logging.debug(f"Creating LAN Connectivity Policy with data: {policy_data}")
                from .policies.server.network.lan_connectivity_policy import LanConnectivityPolicy
                lan_conn_policy = LanConnectivityPolicy(self.client)
                response = lan_conn_policy.create_lan_connectivity_policy(policy_data)
                # Check if response is a successful object (has moid) rather than just True
                is_success = (response is not None and 
                             (response == True or 
                              (hasattr(response, 'moid') and response.moid) or
                              (isinstance(response, dict) and 'moid' in response)))
                if is_success:
                    logging.info(f"✅ Created LAN Connectivity Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create LAN Connectivity Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "ethernet" in pt and "network" in pt and "group" in pt or "ethernet" in pt and "network" in pt and "group" in pt:
                #logging.debug(f"Creating Ethernet Network Group Policy with data: {policy_data}")
                from .policies.server.network.ethernet_network_group_policy import EthernetNetworkGroupPolicy
                eth_net_group_policy = EthernetNetworkGroupPolicy(self.client)
                response = eth_net_group_policy.create_ethernet_network_group_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created Ethernet Network Group Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Ethernet Network Group Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "vnic" in pt or "vnic" in pt:
                #logging.debug(f"Creating VNIC Policy with data: {policy_data}")
                from .policies.server.network.vnic_policy import VnicPolicy
                
                # Fix data type issues for VNIC policy
                if 'ethernet_network_group_policy' in policy_data and isinstance(policy_data['ethernet_network_group_policy'], str):
                    # Convert string to list format if needed
                    policy_data['fabric_eth_network_group_policy'] = [policy_data['ethernet_network_group_policy']]
                    #logging.debug(f"Converted ethernet_network_group_policy to fabric_eth_network_group_policy list format")
                
                vnic_policy = VnicPolicy(self.client)
                response = vnic_policy.create_vnic_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created VNIC Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create VNIC Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "ipmi" in pt:
                from .policies.server.management.ipmi_over_lan_policy import IPMIOverLANPolicy
                ipmi_policy = IPMIOverLANPolicy(self.client)
                response = ipmi_policy.create_ipmi_over_lan_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created IPMI over LAN Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create IPMI over LAN Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "ldap" in pt:
                from .policies.server.management.ldap_policy import LDAPPolicy
                ldap_policy = LDAPPolicy(self.client)
                response = ldap_policy.create_ldap_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created LDAP Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create LDAP Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "serialoverlan" in pt or "sol" in pt:
                from .policies.server.management.serial_over_lan_policy import SOLPolicy
                sol_policy = SOLPolicy(self.client)
                response = sol_policy.create_sol_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created Serial over LAN Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Serial over LAN Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "snmp" in pt:
                from .policies.server.management.snmp_policy import SNMPPolicy
                snmp_policy = SNMPPolicy(self.client)
                response = snmp_policy.create_snmp_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created SNMP Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create SNMP Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "ssh" in pt:
                from .policies.server.management.ssh_policy import SSHPolicy
                ssh_policy = SSHPolicy(self.client)
                response = ssh_policy.create_ssh_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created SSH Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create SSH Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "syslog" in pt:
                from .policies.server.management.syslog_policy import SyslogPolicy
                syslog_policy = SyslogPolicy(self.client)
                response = syslog_policy.create_syslog_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created Syslog Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Syslog Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "sanconnectivity" in pt:
                from .policies.server.network.san_connectivity_policy import SanConnectivityPolicy
                san_policy = SanConnectivityPolicy(self.client)
                response = san_policy.create_san_connectivity_policy(policy_data)
                is_success = (response is not None and
                             (response == True or
                              (hasattr(response, 'moid') and response.moid) or
                              (isinstance(response, dict) and 'moid' in response)))
                if is_success:
                    logging.info(f"✅ Created SAN Connectivity Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create SAN Connectivity Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "fiberchanneladapter" in pt:
                from .policies.server.storage.fiber_channel_adapter_policy import FCAdapterPolicy
                fc_adapter_policy = FCAdapterPolicy(self.client)
                response = fc_adapter_policy.create_fc_adapter_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created Fibre Channel Adapter Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Fibre Channel Adapter Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "fiberchannelnetwork" in pt:
                from .policies.server.storage.fiber_channel_network_policy import FCNetworkPolicy
                fc_network_policy = FCNetworkPolicy(self.client)
                response = fc_network_policy.create_fc_network_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created Fibre Channel Network Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Fibre Channel Network Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "fiberchannelqos" in pt:
                from .policies.server.storage.fiber_channel_qos_policy import FCQoSPolicy
                fc_qos_policy = FCQoSPolicy(self.client)
                response = fc_qos_policy.create_fc_qos_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created Fibre Channel QoS Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Fibre Channel QoS Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "firmware" in pt:
                from .policies.server.compute.firmware_policy import Firmware_Policy
                firmware_policy = Firmware_Policy(self.client)
                response = firmware_policy.create_firmware_policy(policy_data)
                if response == True:
                    logging.info(f"✅ Created Firmware Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Firmware Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            elif "storage" in pt or "storage" in pt:
                #logging.debug(f"Creating Storage Policy with data: {policy_data}")
                from .policies.server.storage.storage_policy import StoragePolicy
                
                # Apply data type fixes for Storage policy based on official Cisco example
                if 'others' in policy_data:
                    others = policy_data['others']
                    
                    # Fix secure_jbods: convert boolean to proper string format
                    if 'secure_jbods' in others and isinstance(others['secure_jbods'], bool):
                        others['secure_jbods'] = "all" if others['secure_jbods'] else ""
                        #logging.debug(f"Converted secure_jbods from boolean to string: '{others['secure_jbods']}'")
                    
                    # Fix business logic: If default_drive_mode is RAID0, unused_disks_state must be "NoChange"
                    if others.get('default_drive_mode') == 'RAID0' and others.get('unused_disks_state') == 'UnconfiguredGood':
                        others['unused_disks_state'] = 'NoChange'
                        #logging.debug("Fixed business logic: Changed unused_disks_state from 'UnconfiguredGood' to 'NoChange' for RAID0 mode")
                
                storage_policy = StoragePolicy(self.client)
                response = storage_policy.create_storage_policy(policy_data)
                
                # Check if response is a successful object (has moid) rather than just True
                is_success = (response is not None and 
                             (response == True or 
                              (hasattr(response, 'moid') and response.moid) or
                              (isinstance(response, dict) and 'moid' in response)))
                if is_success:
                    logging.info(f"✅ Created Storage Policy: {policy_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"❌ [ERROR] Failed to create Storage Policy: {policy_data.get('name', 'Unknown')}, Reason: {response}")
            else:
                logging.error(f"Unsupported policy type: '{policy_type}' - no matching condition found")
                logging.error(f"❌ [ERROR] Unsupported policy type: {policy_type}")
                return None
        except Exception as e:
            logging.error(f"Error creating policy '{policy_type}': {e}")
            logging.error(f"❌ [ERROR] Exception creating {policy_type}: {e}")
            return None

    # def delete_policy(self, policy_type, policy_name):
    #     if policy_type == "power":
    #         power_policy = Power_Policy(self.client)
    #         return power_policy.delete_power_policy(policy_name)
    #     elif policy_type == "thermal":
    #         thermal_policy = Thermal_Policy(self.client)
    #         return thermal_policy.delete_thermal_policy(policy_name)
    #     elif policy_type == "multicast":
    #         multicast_policy = MulticastPolicy(self.client)
    #         return multicast_policy.delete_multicast_policy(policy_name)
    #     elif policy_type == "eth_network":
    #         eth_policy = EthernetNetworkPolicy(self.client)
    #         return eth_policy.delete_eth_network_policy(policy_name)
    #     elif policy_type == "vlan":
    #         vlan_policy = VlanPolicy(self.client)
    #         return vlan_policy.delete_vlan(policy_name)
    #     elif policy_type == "bios":
    #         bios_policy = Bios_Policy(self.client)
    #         return bios_policy.delete_bios_policy(policy_name)
    #     else:
    #         logging.error(f"Unsupported policy type: {policy_type}")
    #         return None

def get_policy_field_map():
    policy_field_map = {}
    for profile_type, policy_classes in PROFILE_POLICY_MAP.items():
        # #logging.debug(f"Policy classes for {profile_type}: {policy_classes}")
        
        # Handle nested structure for server policies
        if profile_type == "server" and isinstance(policy_classes, dict):
            # Flatten the nested server policy classes
            all_server_classes = []
            for subsection, subsection_classes in policy_classes.items():
                all_server_classes.extend(subsection_classes)
            policy_classes_to_process = all_server_classes
        else:
            # Handle flat structure for chassis and domain
            policy_classes_to_process = policy_classes
            
        for policy_cls in policy_classes_to_process:
            # #logging.debug(f"Processing policy class: {policy_cls.__name__}")
            class_name = policy_cls.__name__
            defaults = DefaultsLoader.get_defaults("policies", policy_cls.__name__.lower())
            # #logging.debug(f"Defaults for {class_name}: {defaults}")
            if defaults and "name" in defaults:
                policy_name = defaults["name"]
            else:
                policy_name = policy_cls.__name__
            if class_name in class_to_field:
                field_def = class_to_field[class_name].copy()
                if "dependencies" in field_def:
                    field_def["fields"] = field_def.pop("dependencies")
                policy_base_fields = []
                for f in base_fields:
                    f2 = f.copy()
                    if f["name"] == "others":
                        f2["data_source"] = dict(f2["data_source"])
                        f2["data_source"]["component"] = class_name.lower()
                    elif f["name"] in ["name", "description"]:
                        # Add data_source for default values
                        f2["data_source"] = {
                            "api": "fetch-defaults",
                            "category": "policies",
                            "component": class_name.lower()
                        }
                    policy_base_fields.append(f2)
                if "fields" in field_def:
                    field_def["fields"] = policy_base_fields + field_def["fields"]
                else:
                    field_def["fields"] = policy_base_fields
                policy_field_map[policy_name] = field_def
    return policy_field_map

def get_dynamic_policy_forms():
    policy_field_map = get_policy_field_map()
    # #logging.debug(f"Policy field map: {policy_field_map}")
    dynamic_policies = []
    for profile_type, policy_classes in PROFILE_POLICY_MAP.items():
        if profile_type == "server" and isinstance(policy_classes, dict):
            # Handle nested structure for server policies
            for subsection, subsection_policy_classes in policy_classes.items():
                section_policies = []
                for policy_cls in subsection_policy_classes:
                    class_name = policy_cls.__name__
                    from .defaults import DefaultsLoader
                    defaults = DefaultsLoader.get_defaults("policies", class_name.lower())
                    if defaults and "name" in defaults:
                        policy_name = defaults["name"]
                        if policy_name in policy_field_map:
                            field_def = policy_field_map[policy_name]
                            label = class_to_field.get(class_name, {}).get("label", policy_name)
                            description = class_to_field.get(class_name, {}).get("description", "")
                            section_policies.append({
                                "profile_type": f"{profile_type}.{subsection}",
                                "policy_name": label,  # internal name for data mapping
                                "label": label,              # friendly label for display
                                "description": description,  # description for display
                                "field": field_def           # form definition (uses internal names)
                            })
                if section_policies:
                    dynamic_policies.append({
                        "section": f"{profile_type}.{subsection}",
                        "policies": section_policies
                    })
        else:
            # Handle flat structure for chassis and domain
            section_policies = []
            for policy_cls in policy_classes:
                class_name = policy_cls.__name__
                from .defaults import DefaultsLoader
                defaults = DefaultsLoader.get_defaults("policies", class_name.lower())
                if defaults and "name" in defaults:
                    policy_name = defaults["name"]
                    if policy_name in policy_field_map:
                        field_def = policy_field_map[policy_name]
                        label = class_to_field.get(class_name, {}).get("label", policy_name)
                        description = class_to_field.get(class_name, {}).get("description", "")
                        section_policies.append({
                            "profile_type": profile_type,
                            "policy_name": label,  # internal name for data mapping
                            "label": label,              # friendly label for display
                            "description": description,  # description for display
                            "field": field_def           # form definition (uses internal names)
                        })
            if section_policies:
                dynamic_policies.append({
                    "section": profile_type,
                    "policies": section_policies
                })
    return dynamic_policies

