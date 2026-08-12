#_______________________________________________________________________
#
# All input variables for the Intersight Terraform configuration.
# Each resource type uses a map(object(...)) so you can declare any
# number of instances in terraform.tfvars without changing this file.
#_______________________________________________________________________

#____________________________________________________
# Provider / Global
#____________________________________________________

variable "api_key_id" {
  description = "Intersight API key ID."
  type        = string
}

variable "api_private_key" {
  description = "Path to the Intersight API private key file."
  type        = string
}

variable "endpoint" {
  description = "Intersight API endpoint URL."
  type        = string
  default     = "https://intersight.com"
}

variable "org_moid" {
  description = "Default Intersight Organization MOID applied to every resource."
  type        = string
}

variable "tags" {
  description = "Default tags applied to all resources."
  type        = list(map(string))
  default     = []
}

#____________________________________________________
# Pools
#____________________________________________________

variable "ip_pools" {
  description = "Map of IP pools to create. The map key becomes the pool name."
  type = map(object({
    description      = optional(string, "")
    assignment_order = optional(string, "default")
    tags             = optional(list(map(string)), [])
    ipv4_blocks = optional(map(object({
      from = string
      size = optional(number)
      to   = optional(string)
    })), {})
    ipv4_config = optional(map(object({
      gateway       = string
      netmask       = string
      primary_dns   = optional(string)
      secondary_dns = optional(string)
    })), {})
    ipv6_blocks = optional(map(object({
      from = string
      size = optional(number)
      to   = optional(string)
    })), {})
    ipv6_config = optional(map(object({
      gateway       = string
      prefix        = number
      primary_dns   = optional(string)
      secondary_dns = optional(string)
    })), {})
  }))
  default = {}
}

variable "mac_pools" {
  description = "Map of MAC pools to create. The map key becomes the pool name."
  type = map(object({
    description      = optional(string, "")
    assignment_order = optional(string, "default")
    tags             = optional(list(map(string)), [])
    mac_blocks = optional(map(object({
      from = string
      size = optional(number)
      to   = optional(string)
    })), {})
  }))
  default = {}
}

variable "uuid_pools" {
  description = "Map of UUID pools to create. The map key becomes the pool name."
  type = map(object({
    description      = optional(string, "")
    assignment_order = optional(string, "default")
    prefix           = optional(string, "000025B5-0000-0000")
    tags             = optional(list(map(string)), [])
    uuid_blocks = optional(map(object({
      from = string
      size = optional(number)
      to   = optional(string)
    })), {})
  }))
  default = {}
}

#____________________________________________________
# Chassis Policies
#____________________________________________________

variable "power_policies" {
  description = "Map of Power policies to create. The map key becomes the policy name."
  type = map(object({
    description         = optional(string, "")
    tags                = optional(list(map(string)), [])
    allocated_budget    = optional(number, 0)
    power_profiling     = optional(string, "Enabled")
    power_restore_state = optional(string, "LastState")
    redundancy_mode     = optional(string, "Grid")
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

variable "thermal_policies" {
  description = "Map of Thermal policies to create. The map key becomes the policy name."
  type = map(object({
    description      = optional(string, "")
    tags             = optional(list(map(string)), [])
    fan_control_mode = optional(string, "Balanced")
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

#____________________________________________________
# Server Compute Policies
#____________________________________________________

variable "bios_policies" {
  description = "Map of BIOS policies to create. The map key becomes the policy name."
  type = map(object({
    description = optional(string, "")
    tags        = optional(list(map(string)), [])
    # Processor
    work_load_config                = optional(string, "Balanced")
    cpu_power_management            = optional(string, "energy-efficient")
    intel_hyper_threading_tech      = optional(string, "enabled")
    intel_virtualization_technology = optional(string, "enabled")
    intel_turbo_boost_tech          = optional(string, "enabled")
    cpu_performance                 = optional(string, "High_Throughput")
    core_multi_processing           = optional(string, "all")
    processor_c1e                   = optional(string, "disabled")
    processor_c3report              = optional(string, "disabled")
    processor_c6report              = optional(string, "enabled")
    processor_cstate                = optional(string, "enabled")
    enhanced_intel_speed_step_tech  = optional(string, "enabled")
    execute_disable_bit             = optional(string, "enabled")
    # Memory
    numa_optimized     = optional(string, "enabled")
    memory_inter_leave = optional(string, "1-way")
    # Server Management
    cdn_enable             = optional(string, "enabled")
    console_redirection    = optional(string, "serial-port-a")
    out_of_band_mgmt_port  = optional(string, "enabled")
    baud_rate              = optional(string, "115200")
    terminal_type          = optional(string, "vt100")
    frb2enable             = optional(string, "enabled")
    os_boot_watchdog_timer = optional(string, "enabled")
    # USB
    legacy_usb_support = optional(string, "enabled")
    # Trusted Platform
    tpm_control = optional(string, "enabled")
    txt_support = optional(string, "disabled")
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

variable "boot_order_policies" {
  description = "Map of Boot Order policies to create. The map key becomes the policy name."
  type = map(object({
    description        = optional(string, "")
    tags               = optional(list(map(string)), [])
    boot_mode          = optional(string, "Uefi")
    enable_secure_boot = optional(bool, false)
    boot_devices = optional(map(object({
      additional_properties = optional(string, "")
      enabled               = optional(bool, true)
      object_type           = string
      name                  = string
    })), {})
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

variable "virtual_media_policies" {
  description = "Map of Virtual Media policies to create. The map key becomes the policy name."
  type = map(object({
    description                     = optional(string, "")
    tags                            = optional(list(map(string)), [])
    enable_virtual_media            = optional(bool, true)
    enable_virtual_media_encryption = optional(bool, true)
    enable_low_power_usb            = optional(bool, false)
    vmedia_mounts = optional(map(object({
      authentication_protocol = optional(string, "none")
      device_type             = optional(string, "cdd")
      file_location           = string
      mount_options           = optional(string, "")
      protocol                = optional(string, "nfs")
      username                = optional(string, "")
    })), {})
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

#____________________________________________________
# Server Management Policies
#____________________________________________________

variable "kvm_policies" {
  description = "Map of Virtual KVM policies to create. The map key becomes the policy name."
  type = map(object({
    description               = optional(string, "")
    tags                      = optional(list(map(string)), [])
    enable_virtual_kvm        = optional(bool, true)
    enable_local_server_video = optional(bool, true)
    enable_video_encryption   = optional(bool, true)
    maximum_sessions          = optional(number, 4)
    remote_port               = optional(number, 2068)
    tunneled_kvm_enabled      = optional(bool, false)
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

variable "imc_access_policies" {
  description = "Map of IMC Access policies to create. The map key becomes the policy name."
  type = map(object({
    description    = optional(string, "")
    tags           = optional(list(map(string)), [])
    inband_vlan_id = optional(number, 1)
    enable_ipv4    = optional(bool, true)
    enable_ipv6    = optional(bool, false)
    inband_ip_pool = optional(string, "")
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

variable "local_user_policies" {
  description = "Map of Local User policies to create. The map key becomes the policy name."
  type = map(object({
    description               = optional(string, "")
    tags                      = optional(list(map(string)), [])
    enable_password_expiry    = optional(bool, false)
    enforce_strong_password   = optional(bool, false)
    always_send_user_password = optional(bool, false)
    grace_period              = optional(number, 0)
    notification_period       = optional(number, 15)
    password_expiry_duration  = optional(number, 90)
    password_history          = optional(number, 5)
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

#____________________________________________________
# Server Network Policies
#____________________________________________________

variable "ethernet_adapter_policies" {
  description = "Map of Ethernet Adapter policies to create. The map key becomes the policy name."
  type = map(object({
    description                              = optional(string, "")
    tags                                     = optional(list(map(string)), [])
    enable_advanced_filter                   = optional(bool, false)
    enable_geneve_offload                    = optional(bool, false)
    enable_interrupt_scaling                 = optional(bool, false)
    receive_side_scaling_enable              = optional(bool, true)
    uplink_failback_timeout                  = optional(number, 5)
    enable_accelerated_receive_flow_steering = optional(bool, false)
    completion_queue_count                   = optional(number, 5)
    completion_ring_size                     = optional(number, 1)
    interrupt_timer                          = optional(number, 125)
    interrupt_coalescing_type                = optional(string, "MIN")
    interrupts                               = optional(number, 8)
    interrupt_mode                           = optional(string, "MSIx")
    enable_nvgre_offload                     = optional(bool, false)
    roce_enable                              = optional(bool, false)
    roce_cos                                 = optional(number, 5)
    roce_memory_regions                      = optional(number, 131072)
    roce_queue_pairs                         = optional(number, 256)
    roce_resource_groups                     = optional(number, 4)
    roce_version                             = optional(number, 1)
    rss_enable_ipv4_hash                     = optional(bool, true)
    rss_enable_ipv6_extensions_hash          = optional(bool, false)
    rss_enable_ipv6_hash                     = optional(bool, true)
    rss_enable_tcp_and_ipv4_hash             = optional(bool, true)
    rss_enable_tcp_and_ipv6_extensions_hash  = optional(bool, false)
    rss_enable_tcp_and_ipv6_hash             = optional(bool, true)
    rss_enable_udp_and_ipv4_hash             = optional(bool, false)
    rss_enable_udp_and_ipv6_hash             = optional(bool, false)
    receive_queue_count                      = optional(number, 4)
    receive_ring_size                        = optional(number, 512)
    tcp_offload_large_recieve                = optional(bool, true)
    tcp_offload_large_send                   = optional(bool, true)
    tcp_offload_rx_checksum                  = optional(bool, true)
    tcp_offload_tx_checksum                  = optional(bool, true)
    transmit_queue_count                     = optional(number, 1)
    transmit_ring_size                       = optional(number, 256)
    enable_vxlan_offload                     = optional(bool, false)
  }))
  default = {}
}

variable "ethernet_network_group_policies" {
  description = "Map of Ethernet Network Group policies to create. The map key becomes the policy name."
  type = map(object({
    description   = optional(string, "")
    tags          = optional(list(map(string)), [])
    native_vlan   = optional(number, 1)
    allowed_vlans = optional(string, "")
  }))
  default = {}
}

variable "ethernet_network_policies" {
  description = "Map of Ethernet Network policies to create. The map key becomes the policy name."
  type = map(object({
    description  = optional(string, "")
    tags         = optional(list(map(string)), [])
    default_vlan = optional(number, 0)
    vlan_mode    = optional(string, "ACCESS")
  }))
  default = {}
}

variable "ethernet_network_control_policies" {
  description = "Map of Ethernet Network Control policies to create. The map key becomes the policy name."
  type = map(object({
    description           = optional(string, "")
    tags                  = optional(list(map(string)), [])
    cdp_enable            = optional(bool, false)
    mac_security_forge    = optional(string, "allow")
    mac_register_mode     = optional(string, "nativeVlanOnly")
    action_on_uplink_fail = optional(string, "linkDown")
    lldp_enable_receive   = optional(bool, false)
    lldp_enable_transmit  = optional(bool, false)
  }))
  default = {}
}

variable "ethernet_qos_policies" {
  description = "Map of Ethernet QoS policies to create. The map key becomes the policy name."
  type = map(object({
    description           = optional(string, "")
    tags                  = optional(list(map(string)), [])
    burst                 = optional(number, 1024)
    cos                   = optional(number, 0)
    mtu                   = optional(number, 1500)
    priority              = optional(string, "Best Effort")
    rate_limit            = optional(number, 0)
    enable_trust_host_cos = optional(bool, false)
  }))
  default = {}
}

variable "lan_connectivity_policies" {
  description = "Map of LAN Connectivity policies to create. The map key becomes the policy name."
  type = map(object({
    description         = optional(string, "")
    tags                = optional(list(map(string)), [])
    iqn_allocation_type = optional(string, "None")
    placement_mode      = optional(string, "custom")
    target_platform     = optional(string, "FIAttached")
    azure_qos_enabled   = optional(bool, false)
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

variable "vnics" {
  description = "Map of vNIC interfaces to add to LAN Connectivity policies. The map key becomes the vNIC name."
  type = map(object({
    tags                            = optional(list(map(string)), [])
    enable_failover                 = optional(bool, false)
    mac_address_allocation_type     = optional(string, "POOL")
    placement_pci_order             = optional(number, 0)
    static_mac_address              = optional(string, "")
    cdn_value                       = optional(string, "")
    cdn_source                      = optional(string, "vnic")
    eth_adapter_policy_moid         = string
    eth_qos_policy_moid             = string
    eth_network_control_policy_moid = string
    lan_connectivity_policy_moid    = string
    placement_slot_id               = optional(string, "MLOM")
    placement_pci_link              = optional(number, 0)
    placement_switch_id             = optional(string, "A")
    placement_uplink_port           = optional(number, 0)
    mac_address_pool_moid           = optional(list(string), [])
    eth_network_policy_moid         = optional(list(string), [])
    eth_network_group_policy_moid   = optional(list(string), [])
  }))
  default = {}
}

#____________________________________________________
# Server Storage Policies
#____________________________________________________

variable "storage_policies" {
  description = "Map of Storage policies to create. The map key becomes the policy name."
  type = map(object({
    description              = optional(string, "")
    tags                     = optional(list(map(string)), [])
    global_hot_spares        = optional(string, "")
    unused_disks_state       = optional(string, "NoChange")
    use_jbod_for_vd_creation = optional(bool, false)
    m2_configuration = optional(map(object({
      controller_slot = string
      enable          = bool
    })), {})
    raid0_drive = optional(map(object({
      drive_slots   = string
      enable        = bool
      access_policy = optional(string, "Default")
      drive_cache   = optional(string, "NoChange")
      read_policy   = optional(string, "Default")
      size          = optional(number, 0)
      strip_size    = optional(number, 65536)
      write_policy  = optional(string, "Default")
    })), {})
    profiles = optional(map(object({
      moid        = string
      object_type = string
    })), {})
  }))
  default = {}
}

#____________________________________________________
# Domain Policies
#____________________________________________________

variable "multicast_policies" {
  description = "Map of Multicast policies to create. The map key becomes the policy name."
  type = map(object({
    description             = optional(string, "")
    tags                    = optional(list(map(string)), [])
    querier_ip_address      = optional(string, "")
    querier_ip_address_peer = optional(string, "")
    querier_state           = optional(string, "Disabled")
    snooping_state          = optional(string, "Enabled")
  }))
  default = {}
}

variable "vlan_policies" {
  description = "Map of VLAN policies to create. The map key becomes the policy name."
  type = map(object({
    description = optional(string, "")
    tags        = optional(list(map(string)), [])
    vlans = optional(map(object({
      vlan_id                = number
      name                   = optional(string, "")
      auto_allow_on_uplinks  = optional(bool, true)
      is_native              = optional(bool, false)
      multicast_policy_moid  = optional(string, "")
    })), {})
  }))
  default = {}
}

#____________________________________________________
# Profiles
#____________________________________________________

variable "server_profiles" {
  description = "Map of Server profiles to create. The map key becomes the profile name."
  type = map(object({
    description            = optional(string, "")
    tags                   = optional(list(map(string)), [])
    action                 = optional(string, "No-op")
    server_assignment_mode = optional(string, "None")
    static_uuid_address    = optional(string, "")
    target_platform        = optional(string, "FIAttached")
    type                   = optional(string, "instance")
    wait_for_completion    = optional(bool, false)
    assigned_server = optional(map(object({
      moid        = string
      object_type = string
    })), {})
    policy_bucket = optional(list(object({
      moid        = string
      object_type = string
    })), [])
    src_template      = optional(list(string), [])
    uuid_pool_moid    = optional(string, "")
  }))
  default = {}
}

variable "chassis_profiles" {
  description = "Map of Chassis profiles to create. The map key becomes the profile name."
  type = map(object({
    description         = optional(string, "")
    tags                = optional(list(map(string)), [])
    action              = optional(string, "No-op")
    target_platform     = optional(string, "FIAttached")
    type                = optional(string, "instance")
    wait_for_completion = optional(bool, false)
    assigned_chassis = optional(map(object({
      moid = string
    })), {})
    policy_bucket = optional(list(object({
      moid        = string
      object_type = string
    })), [])
    src_template = optional(list(string), [])
  }))
  default = {}
}

variable "domain_profiles" {
  description = "Map of Domain profiles to create. The map key becomes the profile name."
  type = map(object({
    description  = optional(string, "")
    tags         = optional(list(map(string)), [])
    domain_type  = optional(string, "instance")
    src_template = optional(map(object({ moid = string })), {})
    switch_profiles = optional(map(object({ moid = string })), {})
  }))
  default = {}
}

#____________________________________________________
# Templates
#____________________________________________________

variable "server_templates" {
  description = "Map of Server Profile Templates to create. The map key becomes the template name."
  type = map(object({
    description     = optional(string, "")
    tags            = optional(list(map(string)), [])
    action          = optional(string, "No-op")
    target_platform = optional(string, "FIAttached")
    uuid_pool_moid  = optional(string, "")
    policy_bucket = optional(list(object({
      moid        = string
      object_type = string
    })), [])
  }))
  default = {}
}
