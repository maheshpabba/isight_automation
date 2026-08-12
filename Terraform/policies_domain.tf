#____________________________________________________________
#
# Domain Policies - Multicast, VLAN
#____________________________________________________________

resource "intersight_fabric_multicast_policy" "multicast" {
  for_each                = var.multicast_policies
  description             = each.value.description
  name                    = each.key
  querier_ip_address      = each.value.querier_ip_address
  querier_ip_address_peer = each.value.querier_ip_address_peer
  querier_state           = each.value.querier_state
  snooping_state          = each.value.snooping_state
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

resource "intersight_fabric_eth_network_policy" "vlan_policy" {
  for_each    = var.vlan_policies
  description = each.value.description
  name        = each.key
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

resource "intersight_fabric_vlan" "vlan" {
  for_each = merge([
    for policy_key, policy in var.vlan_policies : {
      for vlan_key, vlan in policy.vlans :
      "${policy_key}/${vlan_key}" => merge(vlan, { policy_key = policy_key })
    }
  ]...)

  auto_allow_on_uplinks = each.value.auto_allow_on_uplinks
  is_native             = each.value.is_native
  name                  = each.value.name != "" ? each.value.name : each.key
  vlan_id               = each.value.vlan_id
  eth_network_policy {
    moid = intersight_fabric_eth_network_policy.vlan_policy[each.value.policy_key].moid
  }
  dynamic "multicast_policy" {
    for_each = each.value.multicast_policy_moid != "" ? [each.value.multicast_policy_moid] : []
    content {
      moid = multicast_policy.value
    }
  }
}
