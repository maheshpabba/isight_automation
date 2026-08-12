#____________________________________________________________
#
# Server Management Policies - KVM, IMC Access, Local User
#____________________________________________________________

resource "intersight_kvm_policy" "kvm" {
  for_each                  = var.kvm_policies
  description               = each.value.description
  enable_local_server_video = each.value.enable_local_server_video
  enable_video_encryption   = each.value.enable_video_encryption
  enabled                   = each.value.enable_virtual_kvm
  maximum_sessions          = each.value.maximum_sessions
  name                      = each.key
  remote_port               = each.value.remote_port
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

resource "intersight_access_policy" "imc_access" {
  for_each    = var.imc_access_policies
  description = each.value.description
  inband_vlan = each.value.inband_vlan_id
  name        = each.key
  address_type {
    enable_ip_v4 = each.value.enable_ipv4
    enable_ip_v6 = each.value.enable_ipv6
    object_type  = "access.AddressType"
  }
  inband_ip_pool {
    moid        = each.value.inband_ip_pool
    object_type = "ippool.Pool"
  }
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

resource "intersight_iam_end_point_user_policy" "local_user" {
  for_each    = var.local_user_policies
  description = each.value.description
  name        = each.key
  password_properties {
    enable_password_expiry   = each.value.enable_password_expiry
    enforce_strong_password  = each.value.enforce_strong_password
    force_send_password      = each.value.always_send_user_password
    grace_period             = each.value.grace_period
    notification_period      = each.value.notification_period
    password_expiry_duration = each.value.password_expiry_duration
    password_history         = each.value.password_history
  }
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
