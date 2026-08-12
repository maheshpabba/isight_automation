#____________________________________________________________
#
# Chassis Policies - Power, Thermal
#____________________________________________________________

resource "intersight_power_policy" "power" {
  for_each            = var.power_policies
  allocated_budget    = each.value.allocated_budget
  description         = each.value.description
  name                = each.key
  power_profiling     = each.value.power_profiling
  power_restore_state = each.value.power_restore_state
  redundancy_mode     = each.value.redundancy_mode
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

resource "intersight_thermal_policy" "thermal" {
  for_each         = var.thermal_policies
  description      = each.value.description
  fan_control_mode = each.value.fan_control_mode
  name             = each.key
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
