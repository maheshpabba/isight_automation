#____________________________________________________________
#
# Profiles - Server, Chassis, Domain
#____________________________________________________________

resource "intersight_server_profile" "server" {
  for_each = var.server_profiles

  action                 = each.value.action
  description            = each.value.description
  name                   = each.key
  server_assignment_mode = each.value.server_assignment_mode
  static_uuid_address    = each.value.static_uuid_address
  target_platform        = each.value.target_platform
  type                   = each.value.type
  uuid_address_type      = each.value.uuid_pool_moid != "" ? "POOL" : each.value.static_uuid_address != "" ? "STATIC" : "NONE"
  wait_for_completion    = each.value.wait_for_completion
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  dynamic "assigned_server" {
    for_each = each.value.assigned_server
    content {
      moid        = assigned_server.value.moid
      object_type = assigned_server.value.object_type
    }
  }
  dynamic "policy_bucket" {
    for_each = [for p in each.value.policy_bucket : p if p != null]
    content {
      moid        = policy_bucket.value.moid
      object_type = policy_bucket.value.object_type
    }
  }
  dynamic "src_template" {
    for_each = each.value.src_template
    content {
      moid = src_template.value
    }
  }
  dynamic "uuid_pool" {
    for_each = each.value.uuid_pool_moid != "" ? [each.value.uuid_pool_moid] : []
    content {
      moid        = uuid_pool.value
      object_type = "uuidpool.Pool"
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

resource "intersight_chassis_profile" "chassis" {
  for_each            = var.chassis_profiles
  action              = each.value.action
  description         = each.value.description
  name                = each.key
  target_platform     = each.value.target_platform
  type                = each.value.type
  wait_for_completion = each.value.wait_for_completion
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  dynamic "assigned_chassis" {
    for_each = each.value.assigned_chassis
    content {
      moid = assigned_chassis.value.moid
    }
  }
  dynamic "policy_bucket" {
    for_each = [for p in each.value.policy_bucket : p if p != null]
    content {
      moid        = policy_bucket.value.moid
      object_type = policy_bucket.value.object_type
    }
  }
  dynamic "src_template" {
    for_each = each.value.src_template
    content {
      moid = src_template.value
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

resource "intersight_fabric_switch_cluster_profile" "domain" {
  for_each    = var.domain_profiles
  description = each.value.description
  name        = each.key
  type        = each.value.domain_type
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  dynamic "src_template" {
    for_each = each.value.src_template
    content {
      moid = src_template.value.moid
    }
  }
  dynamic "switch_profiles" {
    for_each = each.value.switch_profiles
    content {
      moid = switch_profiles.value.moid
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
