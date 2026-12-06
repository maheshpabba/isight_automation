import os
import importlib
import inspect  
import logging
import pkgutil
import sys


def import_all_modules_from_package(package_path, package_name):
    for root, dirs, files in os.walk(package_path):
        rel_path = os.path.relpath(root, package_path)
        if rel_path == ".":
            rel_package = package_name
        else:
            rel_package = package_name + "." + rel_path.replace(os.sep, ".")
        for filename in files:
            if filename.endswith(".py") and filename != "__init__.py":
                module_name = filename[:-3]
                full_module_name = f"{rel_package}.{module_name}"
                try:
                    module = importlib.import_module(full_module_name)
                    for name, obj in module.__dict__.items():
                        if (inspect.isclass(obj) or inspect.isfunction(obj)) and obj.__module__ == module.__name__:
                            globals()[name] = obj
                    # logging.debug(f"Successfully imported {full_module_name}")
                except ImportError as e:
                    logging.error(f"Error importing {full_module_name}: {e}")
                except Exception as e:
                    logging.error(f"Error processing {full_module_name}: {e}")

# Call the recursive import for this package
import_all_modules_from_package(os.path.dirname(__file__), __package__)

# Dynamic import of all Policy classes in this package and submodules
__all__ = []

# Get the current package name
package = __name__

for finder, name, ispkg in pkgutil.walk_packages(__path__, package + "."):
    try:
        module = importlib.import_module(name)
        for attr_name, attr_value in inspect.getmembers(module, inspect.isclass):
            # Only import classes defined in this module and ending with 'Policy'
            if attr_value.__module__ == name and attr_name.endswith("Policy"):
                globals()[attr_name] = attr_value
                __all__.append(attr_name)
    except Exception as e:
        # Optionally log or print errors for debugging
        # print(f"Failed to import {name}: {e}")
        pass

from .chassis.power_policy import Power_Policy
from .chassis.thermal_policy import Thermal_Policy
from .domain.multicast_policy import MulticastPolicy
from .domain.vlan_policy import VlanPolicy
from .domain.vlans import Vlans

from .server.compute.bios_policy import Bios_Policy
from .server.compute.boot_policy import Boot_Policy
from .server.compute.vmedia_policy import Vmedia_Policy
from .server.compute.firmware_policy import Firmware_Policy
from .server.network.ethernet_adapter_policy import EthernetAdapterPolicy
from .server.network.ethernet_network_policy import EthernetNetworkPolicy
from .server.network.ethernet_network_control_policy import EthernetNetworkControlPolicy
from .server.network.ethernet_qos_policy import EthernetQoSPolicy
from .server.network.lan_connectivity_policy import LanConnectivityPolicy
from .server.network.vnic_policy import VnicPolicy
from .server.network.ethernet_network_group_policy import EthernetNetworkGroupPolicy
from .server.network.san_connectivity_policy import SanConnectivityPolicy
from .server.storage.storage_policy import StoragePolicy
from .server.storage.fiber_channel_adapter_policy import FCAdapterPolicy
from .server.storage.fiber_channel_network_policy import FCNetworkPolicy
from .server.storage.fiber_channel_qos_policy import FCQoSPolicy
from .server.management.ipmi_over_lan_policy import IPMIOverLANPolicy
from .server.management.ldap_policy import LDAPPolicy
from .server.management.serial_over_lan_policy import SOLPolicy
from .server.management.snmp_policy import SNMPPolicy
from .server.management.ssh_policy import SSHPolicy
from .server.management.syslog_policy import SyslogPolicy
