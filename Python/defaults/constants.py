base_fields = [
        {
            "name": "name",
            "label": "Name",
            "type": "Input",
            "required": True,
            "description": "Name of the policy.",
            
        },
        {
            "name": "description",
            "label": "Description",
            "type": "Input",
            "required": False,
            "description": "Description of the policy."
        },
        {
            "name": "organization",
            "label": "Organization",
            "type": "Select",
            "required": True,
            "description": "Organization for the policy.",
            "data_source": {
                "api": "/intersight/fetch-data",
                "file": "inventory.json",
                "key": "organizations"
            }
        },
        {
            "name": "others",
            "label": "Others",
            "type": "TextArea",
            "required": False,
            "description": "JSON for advanced options",
            "data_source": {
                "api": "fetch-defaults",
                "category": "policies",
                "component": ""
            }
        }
    ]

class_to_field = {
        "Power_Policy": {
            "name": "Power_Policy",
            "type": "Select",
            "label": "Power Policy",
            "description": "Enables the management of power for FI-attached servers and chassis. This policy allows you to set the power profiling, power priority of the server, and the power restore state of the system.",
            "required": True,
            "data_source": {
                "tableStateKey": "Power Policy",
                "optionLabel": "name"
            }
        },
        "Thermal_Policy": {
            "name": "Thermal_Policy",
            "type": "Select",
            "label": "Thermal Policy",
            "description": "This policy enables controlling the speed of the chassis fan.",
            "required": True,
            "data_source": {
                "tableStateKey": "Thermal Policy",
                "optionLabel": "name"
            }
        },
        "MulticastPolicy": {
            "name": "multicast_policy",
            "type": "Select",
            "label": "Multicast Policy",
            "description":"Configures Internet Group Management Protocol (IGMP) snooping and IGMP querier. IGMP Snooping dynamically determines hosts in a VLAN that should be included in multicast transmissions.",
            "required": True,
            "data_source": {
                "tableStateKey": "Multicast Policy",
                "optionLabel": "name"
            }
        },
        "VlanPolicy": {
            "name": "Vlan Policy",
            "type": "Select",
            "label": "VLAN Policy",
            "description": "Creates a connection to a specific external LAN.",
            "required": True,
            "data_source": {
                "tableStateKey": "VLAN Policy",
                "optionLabel": "name"
            }
        },
        "Vlans": {
            "name": "vlans",
            "type": "Select",
            "label": "VLAN",
            "description":"This section let's you add the vlans.",
            "required": True,
            "data_source": {
                "tableStateKey": "VLAN",
                "optionLabel": "name"
            },
            "dependencies": [
                {
                    "name": "multicast_policy",
                    "type": "Select",
                    "label": "Multicast Policy",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "Multicast Policy",
                        "optionLabel": "name"
                    }
                },
                {
                    "name": "VlanPolicy",
                    "type": "Select",
                    "label": "Vlan Policy",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "VLAN Policy",
                        "optionLabel": "name"
                    }
                }
            ]
        },
        "Bios_Policy": {
            "name": "bios_policy",
            "type": "Select",
            "label": "BIOS Policy",
            "description":"Automates the configuration of BIOS settings on the managed devices. You can create one or more BIOS policies which contain a specific grouping of BIOS settings.",
            "required": True,
            "data_source": {
                "tableStateKey": "BIOS Policy",
                "optionLabel": "name"
            }
        },
        "Boot_Policy": {
            "name": "boot_policy",
            "type": "Select",
            "label": "Boot Policy",
            "description": "Configures the linear ordering of devices and enables you to change the boot order and boot mode. You can also add multiple devices under various device types, rearrange the boot order, and set parameters for each boot device type.",
            "required": True,
            "data_source": {
                "tableStateKey": "Boot Policy",
                "optionLabel": "name"
            }
        },
        "Vmedia_Policy": {
            "name": "vmedia_policy",
            "type": "Select",
            "label": "vMedia Policy",
            "description":"Enables you to install an Operating System on the server using the KVM console and virtual media, mount files to the host from a remote file share, and enable virtual media encryption.",
            "required": True,
            "data_source": {
                "tableStateKey": "vMedia Policy",
                "optionLabel": "name"
            }
        },
        "IMCAccessPolicy": {
            "name": "imc_access_policy",
            "type": "Select",
            "label": "IMC Access Policy",
            "description":"Enables to manage and configure your network through mapping of IP pools to the server profile. This policy allows you to configure a VLAN and associate it with an IP address through the IP pool address.",
            "required": True,
            "data_source": {
                "tableStateKey": "IMC Access Policy",
                "optionLabel": "name"
            },
            "dependencies": [
                {
                    "name": "inband_vlan",
                    "type": "Select",
                    "label": "Inband VLAN",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "VLAN",
                        "optionLabel": "vlan_id"
                    }
                },
                {
                    "name": "inband_ippool_moid",
                    "type": "Select",
                    "label": "Inband IP Pool",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "IP Pools",
                        "optionLabel": "name"
                    }
                },
                # {
                #     "name": "out_of_band_vlan",
                #     "type": "Select",
                #     "label": "Out of Band VLAN",
                #     "required": False,
                #     "data_source": {
                #         "tableStateKey": "VLAN",
                #         "optionLabel": "vlan_id"
                #     }
                # },
                {
                    "name": "oob_ippool_moid",
                    "type": "Select",
                    "label": "Out Of Band IP Pool",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "IP Pools",
                        "optionLabel": "name"
                    }
                }
            ]
        },
        "LocalUserPolicy": {
            "name": "local_user_policy",
            "type": "Select",
            "label": "Local User Policy",
            "description":"Automates the configuration of local user preferences. You can create one or more Local User policies which contain a list of local users that need to be configured.",
            "required": True,
            "data_source": {
                "tableStateKey": "Local User Policy",
                "optionLabel": "name"
            }
        },
        "KVMPolicy": {
            "name": "kvm_policy",
            "type": "Select",
            "label": "KVM Policy",
            "description":"Enables specific grouping of virtual KVM properties. This policy allows you specify the number of allowed concurrent KVM sessions, port information, and video encryption options.",
            "required": True,
            "data_source": {
                "tableStateKey": "KVM Policy",
                "optionLabel": "name"
            }
        },
        "EthernetNetworkControlPolicy": {
            "name": "ethernet_network_control_policy",
            "type": "Select",
            "label": "Ethernet Network Control Policy",
            "description":"Configures the network control settings for the appliance ports, appliance port channels, or vNICs.",
            "required": True,
            "data_source": {
                "tableStateKey": "Ethernet Network Control Policy",
                "optionLabel": "name"
            },
        },
        "EthernetAdapterPolicy": {
            "name": "ethernet_adapter_policy",
            "type": "Select",
            "label": "Ethernet Adapter Policy",
            "description":"Governs the host-side behavior of the adapter, including how the adapter handles traffic. For each VIC Virtual Ethernet Interface, you can configure various features such as VXLAN, NVGRE, ARFS, Interrupt settings, and TCP Offload settings.",
            "required": True,
            "data_source": {
                "tableStateKey": "Ethernet Adapter Policy",
                "optionLabel": "name"
            }
        },
        "EthernetNetworkPolicy": {
            "name": "ethernet_network_policy",
            "type": "Select",
            "label": "Ethernet Network Policy",
            "description":"Allows to define the port to carry single VLAN(Access) or multiple VLANs(Trunk) traffic. You can configure the Default VLAN and QinQ VLAN settings for vNICs. You can specify the VLAN to be associated with an Ethernet packet if no tag is found.",
            "required": True,
            "data_source": {
                "tableStateKey": "Ethernet Network Policy",
                "optionLabel": "name"
            }
        },
        "EthernetQoSPolicy": {
            "name": "ethernet_qos_policy",
            "type": "Select",
            "label": "Ethernet QoS Policy",
            "description":"Assigns a system class to the outgoing traffic for a vNIC. This system class determines the quality of service for the outgoing traffic. For certain adapters, you can also specify additional controls like burst and rate on the outgoing traffic.",
            "required": True,
            "data_source": {
                "tableStateKey": "Ethernet QoS Policy",
                "optionLabel": "name"
            }
        },
        "LanConnectivityPolicy": {
            "name": "lan_connectivity_policy",
            "type": "Select",
            "label": "LAN Connectivity Policy",
            "description":"Determines the connections and the network communication resources between the server and the LAN on the network. You must create the Ethernet Adapter, Ethernet QoS, and Ethernet Network policies as part of the LAN connectivity policy.",
            "required": True,
            "data_source": {
                "tableStateKey": "LAN Connectivity Policy",
                "optionLabel": "name"
            }
        },
        "EthernetNetworkGroupPolicy": {
            "name": "ethernet_network_group_policy",
            "type": "Select",
            "label": "Ethernet Network Group Policy",
            "description":"Configures the VLAN settings that include Native VLAN and QinQ VLAN for appliance ports, appliance port channels, or vNICs.",
            "required": True,
            "data_source": {
                "tableStateKey": "Ethernet Network Group Policy",
                "optionLabel": "name"
            }
        },
        "VnicPolicy":{
            "name": "vnic_policy",
            "type": "MultiSelect",
            "label": "Vnic Policy",
            "description": "Create NIC Interface",
            "required": True,
            "data_source": {
                "tableStateKey": "Vnic Policy",
                "optionLabel": "name"
            },
            "dependencies": [
                {
                    "name": "ethernet_network_group_policy",
                    "type": "Select",
                    "label": "Ethernet Network Group Policy",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "Ethernet Network Group Policy",
                        "optionLabel": "name"
                    }
                },
                {
                    "name": "ethernet_qos_policy",
                    "type": "Select",
                    "label": "Ethernet QoS Policy",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "Ethernet QoS Policy",
                        "optionLabel": "name"
                    }
                },
                {
                    "name": "ethernet_adapter_policy",
                    "type": "Select",
                    "label": "Ethernet Adapter Policy",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "Ethernet Adapter Policy",
                        "optionLabel": "name"
                    }
                },
                {
                    "name": "ethernet_network_control_policy",
                    "type": "Select",
                    "label": "Ethernet Network Control Policy",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "Ethernet Network Control Policy",
                        "optionLabel": "name"
                    }
                },
                {
                    "name": "ethernet_network_policy",
                    "type": "Select",
                    "label": "Ethernet Network Policy",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "Ethernet Network Policy",
                        "optionLabel": "name"
                    }
                },
                {
                    "name": "mac_pool",
                    "type": "Select",
                    "label": "MAC Pool",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "MAC Pools",
                        "optionLabel": "name"
                    }
                },
                {
                    "name": "lan_connectivity_policy",
                    "type": "Select",
                    "label": "LAN Connectivity Policy",
                    "required": False,
                    "data_source": {
                        "tableStateKey": "LAN Connectivity Policy",
                        "optionLabel": "name"
                    }
                },
                {
                    "name": "switch_id",
                    "type": "SwitchSelect",
                    "label": "Fabric Interconnect",
                    "required": True,
                    "description": "Select which Fabric Interconnect this vNIC should connect to",
                    "availableSwitches": ["A", "B"]
                },
                {
                    "name": "failover_enabled",
                    "type": "Toggle",
                    "label": "Failover Enabled",
                    "required": False,
                    "description": "Enable failover for this vNIC interface"
                }
                
            ]
        },
        "StoragePolicy": {
            "name": "storage_policy",
            "type": "Select",
            "label": "Storage Policy",
            "description": "Configures the storage controller and drives to provide the operational storage for a server. This policy enables you to configure drives, virtual drives, and controller properties.",
            "required": True,
            "data_source": {
                "tableStateKey": "Storage Policy",
                "optionLabel": "name"
            },
            # "dependencies": [
            #     {
            #         "name": "default_drive_mode",
            #         "type": "Select",
            #         "label": "Default Drive Mode",
            #         "required": False,
            #         "options": ["RAID0", "RAID1", "RAID5", "RAID6", "RAID10", "JBOD"],
            #         "default": "RAID0"
            #     },
            #     {
            #         "name": "unused_disks_state",
            #         "type": "Select",
            #         "label": "Unused Disks State",
            #         "required": False,
            #         "options": ["UnconfiguredGood", "Jbod"],
            #         "default": "UnconfiguredGood"
            #     },
            #     {
            #         "name": "use_jbod_for_vd_creation",
            #         "type": "Checkbox",
            #         "label": "Use JBOD for VD Creation",
            #         "required": False,
            #         "default": False
            #     },
            #     {
            #         "name": "global_hot_spares",
            #         "type": "Input",
            #         "label": "Global Hot Spares",
            #         "required": False,
            #         "description": "Number of global hot spare drives"
            #     },
            #     {
            #         "name": "secure_jbods",
            #         "type": "Checkbox",
            #         "label": "Secure JBODs",
            #         "required": False,
            #         "default": False
            #     }
            # ]
        }
    }