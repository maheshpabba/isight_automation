#____________________________________________________________
#
# Server Compute Policies - BIOS, Boot Order, Virtual Media
#____________________________________________________________

resource "intersight_bios_policy" "bios" {
  for_each    = var.bios_policies
  description = each.value.description
  name        = each.key

  # Processor
  work_load_config                = each.value.work_load_config
  cpu_power_management            = each.value.cpu_power_management
  intel_hyper_threading_tech      = each.value.intel_hyper_threading_tech
  intel_virtualization_technology = each.value.intel_virtualization_technology
  intel_turbo_boost_tech          = each.value.intel_turbo_boost_tech
  cpu_performance                 = each.value.cpu_performance
  core_multi_processing           = each.value.core_multi_processing
  processor_c1e                   = each.value.processor_c1e
  processor_c3report              = each.value.processor_c3report
  processor_c6report              = each.value.processor_c6report
  processor_cstate                = each.value.processor_cstate
  enhanced_intel_speed_step_tech  = each.value.enhanced_intel_speed_step_tech
  execute_disable_bit             = each.value.execute_disable_bit

  # Memory
  numa_optimized     = each.value.numa_optimized
  memory_inter_leave = each.value.memory_inter_leave

  # Server Management
  cdn_enable             = each.value.cdn_enable
  console_redirection    = each.value.console_redirection
  out_of_band_mgmt_port  = each.value.out_of_band_mgmt_port
  baud_rate              = each.value.baud_rate
  terminal_type          = each.value.terminal_type
  frb2enable             = each.value.frb2enable
  os_boot_watchdog_timer = each.value.os_boot_watchdog_timer

  # USB
  legacy_usb_support = each.value.legacy_usb_support

  # Trusted Platform
  tpm_control = each.value.tpm_control
  txt_support = each.value.txt_support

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

resource "intersight_boot_precision_policy" "boot_order" {
  for_each                 = var.boot_order_policies
  configured_boot_mode     = each.value.boot_mode
  description              = each.value.description
  enforce_uefi_secure_boot = each.value.enable_secure_boot
  name                     = each.key
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  dynamic "boot_devices" {
    for_each = each.value.boot_devices
    content {
      additional_properties = boot_devices.value.additional_properties
      enabled               = boot_devices.value.enabled
      object_type           = boot_devices.value.object_type
      name                  = boot_devices.value.name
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

resource "intersight_vmedia_policy" "vmedia" {
  for_each      = var.virtual_media_policies
  description   = each.value.description
  enabled       = each.value.enable_virtual_media
  encryption    = each.value.enable_virtual_media_encryption
  low_power_usb = each.value.enable_low_power_usb
  name          = each.key
  organization {
    moid        = var.org_moid
    object_type = "organization.Organization"
  }
  dynamic "mappings" {
    for_each = each.value.vmedia_mounts
    content {
      additional_properties   = ""
      authentication_protocol = mappings.value.authentication_protocol
      class_id                = "vmedia.Mapping"
      device_type             = mappings.value.device_type
      file_location           = mappings.value.file_location
      host_name               = ""
      is_password_set         = false
      mount_options           = mappings.value.mount_options
      mount_protocol          = mappings.value.protocol
      object_type             = "vmedia.Mapping"
      password                = ""
      remote_file             = ""
      remote_path             = ""
      username                = mappings.value.username
      volume_name             = mappings.key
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
