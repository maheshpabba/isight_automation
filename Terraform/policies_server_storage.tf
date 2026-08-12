#____________________________________________________________
#
# Server Storage Policy
#____________________________________________________________

resource "intersight_storage_storage_policy" "storage" {
  for_each                 = var.storage_policies
  description              = each.value.description
  global_hot_spares        = each.value.global_hot_spares
  name                     = each.key
  unused_disks_state       = each.value.unused_disks_state
  use_jbod_for_vd_creation = each.value.use_jbod_for_vd_creation
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  dynamic "m2_virtual_drive" {
    for_each = each.value.m2_configuration
    content {
      controller_slot = m2_virtual_drive.value.controller_slot
      enable          = m2_virtual_drive.value.enable
    }
  }
  dynamic "raid0_drive" {
    for_each = each.value.raid0_drive
    content {
      drive_slots = raid0_drive.value.drive_slots
      enable      = raid0_drive.value.enable
      object_type = "storage.R0Drive"
      virtual_drive_policy {
        access_policy = raid0_drive.value.access_policy
        drive_cache   = raid0_drive.value.drive_cache
        read_policy   = raid0_drive.value.read_policy
        size          = raid0_drive.value.size
        strip_size    = raid0_drive.value.strip_size
        write_policy  = raid0_drive.value.write_policy
      }
    }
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
