import intersight
import sys
import logging
from intersight.api import vnic_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.vnic_eth_adapter_policy import VnicEthAdapterPolicy
from intersight.model.vnic_arfs_settings import VnicArfsSettings
from intersight.model.vnic_completion_queue_settings import VnicCompletionQueueSettings
from intersight.model.vnic_eth_interrupt_settings import VnicEthInterruptSettings
from intersight.model.vnic_nvgre_settings import VnicNvgreSettings
from intersight.model.vnic_ptp_settings import VnicPtpSettings
from intersight.model.vnic_roce_settings import VnicRoceSettings
from intersight.model.vnic_rss_hash_settings import VnicRssHashSettings
from intersight.model.vnic_eth_rx_queue_settings import VnicEthRxQueueSettings
from intersight.model.vnic_tcp_offload_settings import VnicTcpOffloadSettings
from intersight.model.vnic_eth_tx_queue_settings import VnicEthTxQueueSettings
from intersight.model.vnic_vxlan_settings import VnicVxlanSettings

class EthernetAdapterPolicy:
    def __init__(self, api_client):
        self.api_instance = vnic_api.VnicApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)

    def get_organization(self, organization_name='default', moid=None):
        from Python.intersight_base import resolve_org_moid
        resolved_moid = resolve_org_moid(self.organization_instance, moid or organization_name)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=resolved_moid)
    def get_ethernet_adapter_policy_default_values(self):
        """Load default values for Ethernet Adapter Policy"""
        defaults = None
        try:
            from ....defaults import DefaultsLoader
            defaults = DefaultsLoader.get_defaults('policies', 'ethernetadapterpolicy')
        except Exception as e:
            logging.error(f"Error loading defaults for EthernetAdapterPolicy: {e}")
        
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    def get_ethernet_adapter_policy(self, policy_name):
        """Get a specific Ethernet Adapter Policy by name"""
        odata = {"filter": f"Name eq '{policy_name}'"}
        try:
            policies = self.api_instance.get_vnic_eth_adapter_policy_list(**odata)
            if policies.results and len(policies.results) > 0:
                p = policies.results[0]
                return {
                    "name": p.name,
                    "moid": p.moid,
                    "description": p.description,
                    "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                    "organization_moid": p.organization.moid if p.organization else None,
                    "others": {
                        "advanced_filter": getattr(p, 'advanced_filter', None),
                        "arfs_settings": getattr(p, 'arfs_settings', None),
                        "completion_queue_settings": getattr(p, 'completion_queue_settings', None),
                        "geneve_enabled": getattr(p, 'geneve_enabled', None),
                        "interrupt_scaling": getattr(p, 'interrupt_scaling', None),
                        "interrupt_settings": getattr(p, 'interrupt_settings', None),
                        "nvgre_settings": getattr(p, 'nvgre_settings', None),
                        "ptp_settings": getattr(p, 'ptp_settings', None),
                        "roce_settings": getattr(p, 'roce_settings', None),
                        "rss_hash_settings": getattr(p, 'rss_hash_settings', None),
                        "rss_settings": getattr(p, 'rss_settings', None),
                        "rx_queue_settings": getattr(p, 'rx_queue_settings', None),
                        "tcp_offload_settings": getattr(p, 'tcp_offload_settings', None),
                        "tx_queue_settings": getattr(p, 'tx_queue_settings', None),
                        "uplink_failback_timeout": getattr(p, 'uplink_failback_timeout', None),
                        "vxlan_settings": getattr(p, 'vxlan_settings', None)
                    }
                }
            else:
                logging.error("No Ethernet Adapter Policy was found with given name")
                return None
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->get_vnic_eth_adapter_policy_list: {e}")
            return None

    def get_all_ethernet_adapter_policies(self):
        """Get all Ethernet Adapter Policies"""
        try:
            policies = self.api_instance.get_vnic_eth_adapter_policy_list()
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
                            "advanced_filter": getattr(p, 'advanced_filter', None),
                            "arfs_settings": getattr(p, 'arfs_settings', None),
                            "completion_queue_settings": getattr(p, 'completion_queue_settings', None),
                            "geneve_enabled": getattr(p, 'geneve_enabled', None),
                            "interrupt_scaling": getattr(p, 'interrupt_scaling', None),
                            "interrupt_settings": getattr(p, 'interrupt_settings', None),
                            "nvgre_settings": getattr(p, 'nvgre_settings', None),
                            "ptp_settings": getattr(p, 'ptp_settings', None),
                            "roce_settings": getattr(p, 'roce_settings', None),
                            "rss_hash_settings": getattr(p, 'rss_hash_settings', None),
                            "rss_settings": getattr(p, 'rss_settings', None),
                            "rx_queue_settings": getattr(p, 'rx_queue_settings', None),
                            "tcp_offload_settings": getattr(p, 'tcp_offload_settings', None),
                            "tx_queue_settings": getattr(p, 'tx_queue_settings', None),
                            "uplink_failback_timeout": getattr(p, 'uplink_failback_timeout', None),
                            "vxlan_settings": getattr(p, 'vxlan_settings', None)
                        }
                    })
                return out
            else:
                logging.info("No Ethernet Adapter Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->get_vnic_eth_adapter_policy_list: {e}")
            return []

    def create_ethernet_adapter_policy(self, policy_dict):
        """Create Ethernet Adapter Policy following Cisco sample patterns"""
        try:
            # Get defaults and merge with provided data
            defaults = self.get_ethernet_adapter_policy_default_values()
            
            # Extract parameters from 'others' structure to top level for API compatibility
            others = policy_dict.get("others", {})
            merged_dict = policy_dict.copy()
            merged_dict.update(others)
            
            # Apply defaults for missing values
            for k in defaults:
                if k not in merged_dict or merged_dict[k] is None:
                    merged_dict[k] = defaults[k]
            
            # Get organization
            organization = self.get_organization(moid=merged_dict.get('organization')) if merged_dict.get('organization') else self.get_organization()
            if not organization:
                logging.error("Failed to get organization")
                return None
            
            # Handle RoCE/NVGRE conflict: Cannot enable both simultaneously (per Cisco best practices)
            roce_settings_data = merged_dict.get("roce_settings", {})
            nvgre_settings_data = merged_dict.get("nvgre_settings", {})
            
            if (isinstance(roce_settings_data, dict) and roce_settings_data.get("enabled", False) and
                isinstance(nvgre_settings_data, dict) and nvgre_settings_data.get("enabled", False)):
                # Disable NVGRE to avoid conflict (business rule: prefer RoCE)
                nvgre_settings_data["enabled"] = False
                merged_dict["nvgre_settings"] = nvgre_settings_data
                logging.info("Disabled NVGRE to avoid conflict with RoCE")
            
            # Create settings objects following Cisco sample pattern
            arfs_settings = VnicArfsSettings(
                enabled=merged_dict.get("arfs_settings", {}).get("enabled", True)
            ) if merged_dict.get("arfs_settings") else None
            
            completion_queue_settings = VnicCompletionQueueSettings(
                count=merged_dict.get("completion_queue_settings", {}).get("count", 5),
                ring_size=merged_dict.get("completion_queue_settings", {}).get("ring_size", 1)
            ) if merged_dict.get("completion_queue_settings") else None
            
            interrupt_settings = VnicEthInterruptSettings(
                coalescing_time=merged_dict.get("interrupt_settings", {}).get("coalescing_time", 125),
                coalescing_type=merged_dict.get("interrupt_settings", {}).get("coalescing_type", "MIN"),
                mode=merged_dict.get("interrupt_settings", {}).get("mode", "MSIx"),
                count=merged_dict.get("interrupt_settings", {}).get("count", 8)
            ) if merged_dict.get("interrupt_settings") else None
            
            nvgre_settings = VnicNvgreSettings(
                enabled=nvgre_settings_data.get("enabled", True)
            ) if nvgre_settings_data else None
            
            ptp_settings = VnicPtpSettings(
                enabled=merged_dict.get("ptp_settings", {}).get("enabled", True)
            ) if merged_dict.get("ptp_settings") else None
            
            roce_settings = VnicRoceSettings(
                class_of_service=roce_settings_data.get("class_of_service", 5),
                enabled=roce_settings_data.get("enabled", True),
                memory_regions=roce_settings_data.get("memory_regions", 131072),
                queue_pairs=roce_settings_data.get("queue_pairs", 256),
                resource_groups=roce_settings_data.get("resource_groups", 4),
                version=roce_settings_data.get("version", 1)
            ) if roce_settings_data else None
            
            rss_hash_settings = VnicRssHashSettings(
                ipv4_hash=merged_dict.get("rss_hash_settings", {}).get("ipv4_hash", True),
                ipv6_hash=merged_dict.get("rss_hash_settings", {}).get("ipv6_hash", True),
                ipv6_ext_hash=merged_dict.get("rss_hash_settings", {}).get("ipv6_ext_hash", False),
                tcp_ipv4_hash=merged_dict.get("rss_hash_settings", {}).get("tcp_ipv4_hash", True),
                tcp_ipv6_hash=merged_dict.get("rss_hash_settings", {}).get("tcp_ipv6_hash", True),
                tcp_ipv6_ext_hash=merged_dict.get("rss_hash_settings", {}).get("tcp_ipv6_ext_hash", False),
                udp_ipv4_hash=merged_dict.get("rss_hash_settings", {}).get("udp_ipv4_hash", False),
                udp_ipv6_hash=merged_dict.get("rss_hash_settings", {}).get("udp_ipv6_hash", False)
            ) if merged_dict.get("rss_hash_settings") else None
            
            rx_queue_settings = VnicEthRxQueueSettings(
                count=merged_dict.get("rx_queue_settings", {}).get("count", 4),
                ring_size=merged_dict.get("rx_queue_settings", {}).get("ring_size", 512)
            ) if merged_dict.get("rx_queue_settings") else None
            
            tcp_offload_settings = VnicTcpOffloadSettings(
                large_receive=merged_dict.get("tcp_offload_settings", {}).get("large_receive", True),
                large_send=merged_dict.get("tcp_offload_settings", {}).get("large_send", True),
                rx_checksum=merged_dict.get("tcp_offload_settings", {}).get("rx_checksum", True),
                tx_checksum=merged_dict.get("tcp_offload_settings", {}).get("tx_checksum", True)
            ) if merged_dict.get("tcp_offload_settings") else None
            
            tx_queue_settings = VnicEthTxQueueSettings(
                count=merged_dict.get("tx_queue_settings", {}).get("count", 1),
                ring_size=merged_dict.get("tx_queue_settings", {}).get("ring_size", 256)
            ) if merged_dict.get("tx_queue_settings") else None
            
            vxlan_settings = VnicVxlanSettings(
                enabled=merged_dict.get("vxlan_settings", {}).get("enabled", True)
            ) if merged_dict.get("vxlan_settings") else None
            
            # Create the VnicEthAdapterPolicy following Cisco sample pattern
            policy = VnicEthAdapterPolicy(
                name=merged_dict["name"],
                description=merged_dict.get("description", ""),
                organization=organization,
                advanced_filter=merged_dict.get("advanced_filter", True),
                arfs_settings=arfs_settings,
                completion_queue_settings=completion_queue_settings,
                geneve_enabled=merged_dict.get("geneve_enabled", False),
                interrupt_scaling=merged_dict.get("interrupt_scaling", True),
                interrupt_settings=interrupt_settings,
                nvgre_settings=nvgre_settings,
                ptp_settings=ptp_settings,
                roce_settings=roce_settings,
                rss_hash_settings=rss_hash_settings,
                rss_settings=merged_dict.get("rss_settings", True),
                rx_queue_settings=rx_queue_settings,
                tcp_offload_settings=tcp_offload_settings,
                tx_queue_settings=tx_queue_settings,
                uplink_failback_timeout=merged_dict.get("uplink_failback_timeout", 5),
                vxlan_settings=vxlan_settings
            )
            
            # Create a 'VnicEthAdapter.Policy' resource
            response = self.api_instance.create_vnic_eth_adapter_policy(policy)
            # logging.debug(response)
            return True
            
        except intersight.ApiException as e:
            logging.error(f"Exception when calling VnicApi->create_vnic_eth_adapter_policy: {e}")
            return e.body
        except Exception as e:
            logging.error(f"Unexpected error creating Ethernet Adapter Policy: {e}")
            return None

    def update_ethernet_adapter_policy(self, policy_name, **kwargs):
        """Update an existing Ethernet Adapter Policy"""
        policy = self.get_ethernet_adapter_policy(policy_name)
        if policy:
            moid = policy["moid"]
            try:
                obj = self.api_instance.get_vnic_eth_adapter_policy_by_moid(moid)
                for k, v in kwargs.items():
                    if hasattr(obj, k):
                        setattr(obj, k, v)
                
                updated_policy = self.api_instance.update_vnic_eth_adapter_policy(moid, obj)
                logging.info(f"Ethernet Adapter Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VnicApi->update_vnic_eth_adapter_policy: {e}")
                return None
        else:
            logging.error(f"Ethernet Adapter Policy '{policy_name}' not found.")
            return None

    def delete_ethernet_adapter_policy(self, policy_name):
        """Delete an Ethernet Adapter Policy"""
        policy = self.get_ethernet_adapter_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_vnic_eth_adapter_policy(policy["moid"])
                logging.info(f"Ethernet Adapter Policy '{policy_name}' deleted successfully.")
                return True
            except intersight.ApiException as e:
                logging.error(f"Exception when calling VnicApi->delete_vnic_eth_adapter_policy: {e}")
                return None
        else:
            logging.error(f"Ethernet Adapter Policy '{policy_name}' not found.")
            return None
