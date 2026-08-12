#____________________________________________________________
#
# Server Network Policies
# Ethernet Adapter, Network Group, Network, Network Control,
# QoS, LAN Connectivity, vNIC
#____________________________________________________________

resource "intersight_vnic_eth_adapter_policy" "ethernet_adapter" {
  for_each                = var.ethernet_adapter_policies
  advanced_filter         = each.value.enable_advanced_filter
  description             = each.value.description
  geneve_enabled          = each.value.enable_geneve_offload
  interrupt_scaling       = each.value.enable_interrupt_scaling
  name                    = each.key
  rss_settings            = each.value.receive_side_scaling_enable
  uplink_failback_timeout = each.value.uplink_failback_timeout
  arfs_settings {
    enabled = each.value.enable_accelerated_receive_flow_steering
  }
  completion_queue_settings {
    nr_count  = each.value.completion_queue_count
    ring_size = each.value.completion_ring_size
  }
  interrupt_settings {
    coalescing_time = each.value.interrupt_timer
    coalescing_type = each.value.interrupt_coalescing_type
    nr_count        = each.value.interrupts
    mode            = each.value.interrupt_mode
  }
  nvgre_settings {
    enabled = each.value.enable_nvgre_offload
  }
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  roce_settings {
    class_of_service = each.value.roce_cos
    enabled          = each.value.roce_enable
    memory_regions   = each.value.roce_memory_regions
    queue_pairs      = each.value.roce_queue_pairs
    resource_groups  = each.value.roce_resource_groups
    nr_version       = each.value.roce_version
  }
  rss_hash_settings {
    ipv4_hash         = each.value.rss_enable_ipv4_hash
    ipv6_ext_hash     = each.value.rss_enable_ipv6_extensions_hash
    ipv6_hash         = each.value.rss_enable_ipv6_hash
    tcp_ipv4_hash     = each.value.rss_enable_tcp_and_ipv4_hash
    tcp_ipv6_ext_hash = each.value.rss_enable_tcp_and_ipv6_extensions_hash
    tcp_ipv6_hash     = each.value.rss_enable_tcp_and_ipv6_hash
    udp_ipv4_hash     = each.value.rss_enable_udp_and_ipv4_hash
    udp_ipv6_hash     = each.value.rss_enable_udp_and_ipv6_hash
  }
  rx_queue_settings {
    nr_count  = each.value.receive_queue_count
    ring_size = each.value.receive_ring_size
  }
  tcp_offload_settings {
    large_receive = each.value.tcp_offload_large_recieve
    large_send    = each.value.tcp_offload_large_send
    rx_checksum   = each.value.tcp_offload_rx_checksum
    tx_checksum   = each.value.tcp_offload_tx_checksum
  }
  tx_queue_settings {
    nr_count  = each.value.transmit_queue_count
    ring_size = each.value.transmit_ring_size
  }
  vxlan_settings {
    enabled = each.value.enable_vxlan_offload
  }
  dynamic "tags" {
    for_each = length(each.value.tags) > 0 ? each.value.tags : var.tags
    content {
      key   = tags.value.key
      value = tags.value.value
    }
  }
}

resource "intersight_fabric_eth_network_group_policy" "ethernet_network_group" {
  for_each    = var.ethernet_network_group_policies
  description = each.value.description
  name        = each.key
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  vlan_settings {
    native_vlan   = each.value.native_vlan
    allowed_vlans = each.value.allowed_vlans
  }
  dynamic "tags" {
    for_each = length(each.value.tags) > 0 ? each.value.tags : var.tags
    content {
      key   = tags.value.key
      value = tags.value.value
    }
  }
}

resource "intersight_vnic_eth_network_policy" "ethernet_network" {
  for_each    = var.ethernet_network_policies
  description = each.value.description
  name        = each.key
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  vlan_settings {
    allowed_vlans = ""
    default_vlan  = each.value.default_vlan
    mode          = each.value.vlan_mode
    object_type   = "vnic.VlanSettings"
  }
  dynamic "tags" {
    for_each = length(each.value.tags) > 0 ? each.value.tags : var.tags
    content {
      key   = tags.value.key
      value = tags.value.value
    }
  }
}

resource "intersight_fabric_eth_network_control_policy" "ethernet_network_control" {
  for_each              = var.ethernet_network_control_policies
  cdp_enabled           = each.value.cdp_enable
  description           = each.value.description
  forge_mac             = each.value.mac_security_forge
  mac_registration_mode = each.value.mac_register_mode
  name                  = each.key
  uplink_fail_action    = each.value.action_on_uplink_fail
  lldp_settings {
    object_type      = "fabric.LldpSettings"
    receive_enabled  = each.value.lldp_enable_receive
    transmit_enabled = each.value.lldp_enable_transmit
  }
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  dynamic "tags" {
    for_each = length(each.value.tags) > 0 ? each.value.tags : var.tags
    content {
      key   = tags.value.key
      value = tags.value.value
    }
  }
}

resource "intersight_vnic_eth_qos_policy" "ethernet_qos" {
  for_each       = var.ethernet_qos_policies
  description    = each.value.description
  name           = each.key
  burst          = each.value.burst
  cos            = each.value.cos
  mtu            = each.value.mtu
  priority       = each.value.priority
  rate_limit     = each.value.rate_limit
  trust_host_cos = each.value.enable_trust_host_cos
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  dynamic "tags" {
    for_each = length(each.value.tags) > 0 ? each.value.tags : var.tags
    content {
      key   = tags.value.key
      value = tags.value.value
    }
  }
}

resource "intersight_vnic_lan_connectivity_policy" "lan_connectivity" {
  for_each            = var.lan_connectivity_policies
  description         = each.value.description
  iqn_allocation_type = each.value.iqn_allocation_type
  name                = each.key
  placement_mode      = each.value.placement_mode
  target_platform     = each.value.target_platform
  azure_qos_enabled   = each.value.azure_qos_enabled
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  dynamic "profiles" {
    for_each = each.value.profiles
    content {
      moid        = profiles.value.moid
      object_type = profiles.value.object_type
    }
  }
  dynamic "tags" {
    for_each = length(each.value.tags) > 0 ? each.value.tags : var.tags
    content {
      key   = tags.value.key
      value = tags.value.value
    }
  }
}

resource "intersight_vnic_eth_if" "vnic" {
  for_each           = var.vnics
  failover_enabled   = each.value.enable_failover
  mac_address_type   = each.value.mac_address_allocation_type
  name               = each.key
  order              = each.value.placement_pci_order
  static_mac_address = each.value.static_mac_address
  cdn {
    value     = each.value.cdn_value
    nr_source = each.value.cdn_source
  }
  eth_adapter_policy {
    moid = each.value.eth_adapter_policy_moid
  }
  eth_qos_policy {
    moid = each.value.eth_qos_policy_moid
  }
  fabric_eth_network_control_policy {
    moid = each.value.eth_network_control_policy_moid
  }
  lan_connectivity_policy {
    moid = each.value.lan_connectivity_policy_moid
  }
  placement {
    id        = each.value.placement_slot_id
    pci_link  = each.value.placement_pci_link
    switch_id = each.value.placement_switch_id
    uplink    = each.value.placement_uplink_port
  }
  dynamic "eth_network_policy" {
    for_each = each.value.eth_network_policy_moid
    content {
      moid = eth_network_policy.value
    }
  }
  dynamic "fabric_eth_network_group_policy" {
    for_each = each.value.eth_network_group_policy_moid
    content {
      moid = fabric_eth_network_group_policy.value
    }
  }
  dynamic "mac_pool" {
    for_each = each.value.mac_address_pool_moid
    content {
      moid = mac_pool.value
    }
  }
  dynamic "tags" {
    for_each = length(each.value.tags) > 0 ? each.value.tags : var.tags
    content {
      key   = tags.value.key
      value = tags.value.value
    }
  }
}
