#____________________________________________________________
#
# Intersight Pools - IP, MAC, UUID
#____________________________________________________________

resource "intersight_ippool_pool" "ip_pool" {
  for_each         = var.ip_pools
  assignment_order = each.value.assignment_order
  description      = each.value.description
  name             = each.key
  organization {
    object_type = "organization.Organization"
    moid        = var.org_moid
  }
  dynamic "ip_v4_blocks" {
    for_each = each.value.ipv4_blocks
    content {
      from = ip_v4_blocks.value.from
      size = ip_v4_blocks.value.size != null ? ip_v4_blocks.value.size : null
      to   = ip_v4_blocks.value.to != null ? ip_v4_blocks.value.to : null
    }
  }
  dynamic "ip_v4_config" {
    for_each = each.value.ipv4_config
    content {
      gateway       = ip_v4_config.value.gateway
      netmask       = ip_v4_config.value.netmask
      primary_dns   = ip_v4_config.value.primary_dns != null ? ip_v4_config.value.primary_dns : null
      secondary_dns = ip_v4_config.value.secondary_dns != null ? ip_v4_config.value.secondary_dns : null
    }
  }
  dynamic "ip_v6_blocks" {
    for_each = each.value.ipv6_blocks
    content {
      from = ip_v6_blocks.value.from
      size = ip_v6_blocks.value.size != null ? tonumber(ip_v6_blocks.value.size) : null
      to   = ip_v6_blocks.value.to != null ? ip_v6_blocks.value.to : null
    }
  }
  dynamic "ip_v6_config" {
    for_each = each.value.ipv6_config
    content {
      gateway       = ip_v6_config.value.gateway
      prefix        = ip_v6_config.value.prefix
      primary_dns   = ip_v6_config.value.primary_dns != null ? ip_v6_config.value.primary_dns : "::"
      secondary_dns = ip_v6_config.value.secondary_dns != null ? ip_v6_config.value.secondary_dns : "::"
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

resource "intersight_macpool_pool" "mac_pool" {
  for_each         = var.mac_pools
  assignment_order = each.value.assignment_order
  description      = each.value.description
  name             = each.key
  organization {
    object_type = "organization.Organization"
    moid        = var.org_moid
  }
  dynamic "mac_blocks" {
    for_each = each.value.mac_blocks
    content {
      object_type = "macpool.Block"
      from        = mac_blocks.value.from
      size        = mac_blocks.value.size != null ? tonumber(mac_blocks.value.size) : null
      to          = mac_blocks.value.to != null ? mac_blocks.value.to : null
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

resource "intersight_uuidpool_pool" "uuid_pool" {
  for_each         = var.uuid_pools
  assignment_order = each.value.assignment_order
  description      = each.value.description
  name             = each.key
  prefix           = each.value.prefix
  organization {
    object_type = "organization.Organization"
    moid        = var.org_moid
  }
  dynamic "uuid_suffix_blocks" {
    for_each = each.value.uuid_blocks
    content {
      object_type = "uuidpool.UuidBlock"
      from        = uuid_suffix_blocks.value.from
      size        = uuid_suffix_blocks.value.size != null ? uuid_suffix_blocks.value.size : null
      to          = uuid_suffix_blocks.value.to != null ? uuid_suffix_blocks.value.to : null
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
