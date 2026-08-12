#____________________________________________________________
#
# Outputs
#____________________________________________________________

# Pools
output "ip_pool_moids" {
  description = "MOIDs of created IP pools."
  value       = { for k, v in intersight_ippool_pool.ip_pool : k => v.moid }
}

output "mac_pool_moids" {
  description = "MOIDs of created MAC pools."
  value       = { for k, v in intersight_macpool_pool.mac_pool : k => v.moid }
}

output "uuid_pool_moids" {
  description = "MOIDs of created UUID pools."
  value       = { for k, v in intersight_uuidpool_pool.uuid_pool : k => v.moid }
}

# Chassis Policies
output "power_policy_moids" {
  description = "MOIDs of created Power policies."
  value       = { for k, v in intersight_power_policy.power : k => v.moid }
}

output "thermal_policy_moids" {
  description = "MOIDs of created Thermal policies."
  value       = { for k, v in intersight_thermal_policy.thermal : k => v.moid }
}

# Server Compute Policies
output "bios_policy_moids" {
  description = "MOIDs of created BIOS policies."
  value       = { for k, v in intersight_bios_policy.bios : k => v.moid }
}

output "boot_order_policy_moids" {
  description = "MOIDs of created Boot Order policies."
  value       = { for k, v in intersight_boot_precision_policy.boot_order : k => v.moid }
}

output "virtual_media_policy_moids" {
  description = "MOIDs of created Virtual Media policies."
  value       = { for k, v in intersight_vmedia_policy.vmedia : k => v.moid }
}

# Server Management Policies
output "kvm_policy_moids" {
  description = "MOIDs of created KVM policies."
  value       = { for k, v in intersight_kvm_policy.kvm : k => v.moid }
}

output "imc_access_policy_moids" {
  description = "MOIDs of created IMC Access policies."
  value       = { for k, v in intersight_access_policy.imc_access : k => v.moid }
}

output "local_user_policy_moids" {
  description = "MOIDs of created Local User policies."
  value       = { for k, v in intersight_iam_end_point_user_policy.local_user : k => v.moid }
}

# Server Network Policies
output "ethernet_adapter_policy_moids" {
  description = "MOIDs of created Ethernet Adapter policies."
  value       = { for k, v in intersight_vnic_eth_adapter_policy.ethernet_adapter : k => v.moid }
}

output "ethernet_network_group_policy_moids" {
  description = "MOIDs of created Ethernet Network Group policies."
  value       = { for k, v in intersight_fabric_eth_network_group_policy.ethernet_network_group : k => v.moid }
}

output "ethernet_network_policy_moids" {
  description = "MOIDs of created Ethernet Network policies."
  value       = { for k, v in intersight_vnic_eth_network_policy.ethernet_network : k => v.moid }
}

output "ethernet_network_control_policy_moids" {
  description = "MOIDs of created Ethernet Network Control policies."
  value       = { for k, v in intersight_fabric_eth_network_control_policy.ethernet_network_control : k => v.moid }
}

output "ethernet_qos_policy_moids" {
  description = "MOIDs of created Ethernet QoS policies."
  value       = { for k, v in intersight_vnic_eth_qos_policy.ethernet_qos : k => v.moid }
}

output "lan_connectivity_policy_moids" {
  description = "MOIDs of created LAN Connectivity policies."
  value       = { for k, v in intersight_vnic_lan_connectivity_policy.lan_connectivity : k => v.moid }
}

output "vnic_moids" {
  description = "MOIDs of created vNIC interfaces."
  value       = { for k, v in intersight_vnic_eth_if.vnic : k => v.moid }
}

# Server Storage Policies
output "storage_policy_moids" {
  description = "MOIDs of created Storage policies."
  value       = { for k, v in intersight_storage_storage_policy.storage : k => v.moid }
}

# Domain Policies
output "multicast_policy_moids" {
  description = "MOIDs of created Multicast policies."
  value       = { for k, v in intersight_fabric_multicast_policy.multicast : k => v.moid }
}

output "vlan_policy_moids" {
  description = "MOIDs of created VLAN policies."
  value       = { for k, v in intersight_fabric_eth_network_policy.vlan_policy : k => v.moid }
}

# Profiles
output "server_profile_moids" {
  description = "MOIDs of created Server profiles."
  value       = { for k, v in intersight_server_profile.server : k => v.moid }
}

output "chassis_profile_moids" {
  description = "MOIDs of created Chassis profiles."
  value       = { for k, v in intersight_chassis_profile.chassis : k => v.moid }
}

output "domain_profile_moids" {
  description = "MOIDs of created Domain profiles."
  value       = { for k, v in intersight_fabric_switch_cluster_profile.domain : k => v.moid }
}

# Templates
output "server_template_moids" {
  description = "MOIDs of created Server Profile Templates."
  value       = { for k, v in intersight_server_profile_template.server : k => v.moid }
}
