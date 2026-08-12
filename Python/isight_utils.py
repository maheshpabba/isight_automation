"""
Intersight Utilities for Server Management

This module provides utility functions for managing Cisco UCS servers through
the Intersight API, including power operations and virtual media management.
"""

import sys
import logging
import os
import json
from typing import Optional, Dict, Any, List
import intersight
from intersight.api import compute_api, kvm_api
from intersight.model.compute_server_setting import ComputeServerSetting
from intersight.model.kvm_session import KvmSession
from intersight.model.kvm_policy import KvmPolicy
from .intersight_base import IntersightBase

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IntersightUtils(IntersightBase):
    """
    Utility class for Intersight server management operations
    """
    
    # Power state constants - based on actual ComputeServerSetting model
    POLICY = "Policy"
    POWER_ON = "PowerOn"
    POWER_OFF = "PowerOff"
    POWER_CYCLE = "PowerCycle"
    HARD_RESET = "HardReset"
    SHUTDOWN = "Shutdown"
    REBOOT = "Reboot"
    
    # Valid power states
    VALID_POWER_STATES = [
        POLICY, POWER_ON, POWER_OFF, POWER_CYCLE, 
        HARD_RESET, SHUTDOWN, REBOOT
    ]
    
    # Additional server setting constants
    LED_STATE_ON = "On"
    LED_STATE_OFF = "Off"
    LED_STATE_NONE = "None"
    
    KVM_RESET = "Reset"
    KVM_READY = "Ready"
    
    CMOS_RESET = "Reset"
    CMOS_PENDING = "Pending"
    CMOS_READY = "Ready"
    
    CLEAR_SEL = "Clear"
    COLLECT_SEL = "Collect"
    SEL_READY = "Ready"
    
    TPM_CLEAR = "ClearTpm"
    TPM_NONE = "None"
    
    PANEL_LOCK = "Lock"
    PANEL_UNLOCK = "Unlock"
    PANEL_NONE = "None"
    
    def __init__(self, deployment=None, proxy=None, endpoint="https://intersight.com"):
        """
        Initialize IntersightUtils with deployment-based authentication
        
        Args:
            deployment: Deployment name to load configuration from
            proxy: Optional proxy server URL (deprecated - now uses centralized proxy management)
            endpoint: Intersight API endpoint (deprecated - uses default endpoint)
        """
        # Initialize the base class with deployment name for centralized proxy management
        if proxy:
            logging.warning("proxy parameter is deprecated. Using centralized proxy management from deployment config.")
        if endpoint != "https://intersight.com":
            logging.warning("endpoint parameter is deprecated. Using default Intersight endpoint.")
        
        super().__init__(deployment)

        # Initialize API clients using the client from IntersightBase
        self.api_client = self.client
        self.compute_api = compute_api.ComputeApi(self.client)
        self.kvm_api = kvm_api.KvmApi(self.client)
        
    def get_server_by_name(self, server_name: str) -> Optional[Dict[str, Any]]:
        """
        Get server details by name
        
        Args:
            server_name: Name of the server to find
            
        Returns:
            Server details if found, None otherwise
        """
        try:
            filter_query = f"Name eq '{server_name}'"
            api_response = self.compute_api.get_compute_server_setting_list(filter=filter_query)
            
            if len(api_response.results) == 0:
                logger.warning(f"No servers found with name: {server_name}")
                return None
            elif len(api_response.results) > 1:
                logger.warning(f"Multiple servers found with name: {server_name}, using first one")
                
            return api_response.results[0]
            
        except intersight.ApiException as e:
            logger.error(f"Exception when getting server by name: {e}")
            return None
    
    def get_server_by_serial(self, serial_number: str) -> Optional[Dict[str, Any]]:
        """
        Get server details by serial number
        
        Args:
            serial_number: Serial number of the server to find
            
        Returns:
            Server details if found, None otherwise
        """
        try:
            filter_query = f"Serial eq '{serial_number}'"
            api_response = self.compute_api.get_compute_physical_summary_list(filter=filter_query)
            
            if len(api_response.results) == 0:
                logger.warning(f"No servers found with serial: {serial_number}")
                return None
                
            return api_response.results[0]
            
        except intersight.ApiException as e:
            logger.error(f"Exception when getting server by serial: {e}")
            return None
    
    def get_server_by_moid(self, moid: str) -> Optional[Dict[str, Any]]:
        """
        Get server details by MOID
        
        Args:
            moid: MOID of the server to find
            
        Returns:
            Server details if found, None otherwise
        """
        try:
            # Use a filter query to find the server by MOID
            filter_query = f"Moid eq '{moid}'"
            api_response = self.compute_api.get_compute_server_setting_list(filter=filter_query)
            
            if len(api_response.results) == 0:
                logger.warning(f"No servers found with MOID: {moid}")
                return None
                
            return api_response.results[0]
            
        except intersight.ApiException as e:
            logger.error(f"Exception when getting server by MOID {moid}: {e}")
            return None
    
    def _get_server_name_by_moid_fallback(self, moid: str) -> Optional[str]:
        """
        Get server name from asbuilt.json by MOID as fallback when MOID lookup fails
        
        Args:
            moid: MOID to look up
            
        Returns:
            Server name if found in asbuilt.json, None otherwise
        """
        try:
            if hasattr(self, 'asbuilt_data') and self.asbuilt_data:
                selected_hardware = self.asbuilt_data.get("selected_hardware", [])
                for server in selected_hardware:
                    if server.get("server_moid") == moid:
                        server_name = server.get("server_name", "")
                        if server_name:
                            logger.info(f"Found server name '{server_name}' for MOID '{moid}' in asbuilt.json")
                            return server_name
                
                logger.warning(f"MOID '{moid}' not found in asbuilt.json selected_hardware")
                return None
            else:
                logger.warning("No asbuilt data available for MOID fallback lookup")
                return None
                
        except Exception as e:
            logger.error(f"Error in MOID fallback lookup: {e}")
            return None
    
    def set_server_power_state(self, server_identifier: str, power_state: str, 
                              by_serial: bool = False, by_moid: bool = False) -> bool:
        """
        Set server power state
        
        Args:
            server_identifier: Server name, serial number, or MOID
            power_state: Desired power state (use class constants)
            by_serial: If True, search by serial number
            by_moid: If True, search by MOID
            
        Returns:
            True if successful, False otherwise
        """
        if power_state not in self.VALID_POWER_STATES:
            logger.error(f"Invalid power state: {power_state}. Valid states: {self.VALID_POWER_STATES}")
            return False
            
        try:
            # Get server details
            server = None
            
            if by_moid:
                server = self.get_server_by_moid(server_identifier)
                # If MOID lookup fails, try to find by name as fallback
                if not server:
                    logger.warning(f"MOID lookup failed for {server_identifier}, trying name-based lookup as fallback")
                    # Try to match server name from asbuilt.json if available
                    fallback_name = self._get_server_name_by_moid_fallback(server_identifier)
                    if fallback_name:
                        logger.info(f"Found server name {fallback_name} for MOID {server_identifier}, using name lookup")
                        server = self.get_server_by_name(fallback_name)
            elif by_serial:
                server = self.get_server_by_serial(server_identifier)
                # For power operations, we need to get the server setting, not physical summary
                if server:
                    # Get server setting using the server's name
                    server = self.get_server_by_name(server.name)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Update server power state
            server_setting = ComputeServerSetting(admin_power_state=power_state)
            api_response = self.compute_api.update_compute_server_setting(
                server.moid, server_setting
            )
            
            logger.info(f"Successfully set power state '{power_state}' for server '{server_identifier}'")
            return True
            
        except intersight.ApiException as e:
            logger.error(f"Exception when setting power state: {e}")
            return False
    
    def power_on_server(self, server_identifier: str, by_serial: bool = False, by_moid: bool = False) -> bool:
        """
        Power on a server
        
        Args:
            server_identifier: Server name, serial number, or MOID
            by_serial: If True, search by serial number
            by_moid: If True, search by MOID
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_server_power_state(server_identifier, self.POWER_ON, by_serial, by_moid)
    
    def power_off_server(self, server_identifier: str, by_serial: bool = False, by_moid: bool = False) -> bool:
        """
        Power off a server (hard power off)
        
        Args:
            server_identifier: Server name, serial number, or MOID
            by_serial: If True, search by serial number
            by_moid: If True, search by MOID
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_server_power_state(server_identifier, self.POWER_OFF, by_serial, by_moid)
    
    def power_cycle_server(self, server_identifier: str, by_serial: bool = False, by_moid: bool = False) -> bool:
        """
        Power cycle a server (hard restart)
        
        Args:
            server_identifier: Server name, serial number, or MOID
            by_serial: If True, search by serial number
            by_moid: If True, search by MOID
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_server_power_state(server_identifier, self.POWER_CYCLE, by_serial, by_moid)
    
    def graceful_shutdown_server(self, server_identifier: str, by_serial: bool = False, by_moid: bool = False) -> bool:
        """
        Gracefully shutdown a server
        
        Args:
            server_identifier: Server name, serial number, or MOID
            by_serial: If True, search by serial number
            by_moid: If True, search by MOID
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_server_power_state(server_identifier, self.SHUTDOWN, by_serial, by_moid)
    
    def graceful_restart_server(self, server_identifier: str, by_serial: bool = False, by_moid: bool = False) -> bool:
        """
        Gracefully restart a server (reboot)
        
        Args:
            server_identifier: Server name, serial number, or MOID
            by_serial: If True, search by serial number
            by_moid: If True, search by MOID
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_server_power_state(server_identifier, self.REBOOT, by_serial, by_moid)
    
    def hard_reset_server(self, server_identifier: str, by_serial: bool = False, by_moid: bool = False) -> bool:
        """
        Hard reset a server
        
        Args:
            server_identifier: Server name, serial number, or MOID
            by_serial: If True, search by serial number
            by_moid: If True, search by MOID
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_server_power_state(server_identifier, self.HARD_RESET, by_serial, by_moid)
    
    def get_server_power_state(self, server_identifier: str, by_serial: bool = False) -> Optional[str]:
        """
        Get current server power state
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            Current power state if found, None otherwise
        """
        try:
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
                if server:
                    server = self.get_server_by_name(server.name)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return None
                
            # Get current power state from server details
            power_state = getattr(server, 'admin_power_state', None)
            if not power_state:
                power_state = getattr(server, 'oper_power_state', 'Unknown')
                
            return power_state
            
        except intersight.ApiException as e:
            logger.error(f"Exception when getting power state: {e}")
            return None
    
    def get_virtual_media_policies(self, organization_name: str = None) -> List[Dict[str, Any]]:
        """
        Get virtual media policies
        
        Args:
            organization_name: Filter by organization name (optional)
            
        Returns:
            List of virtual media policies
        """
        try:
            # Import the virtual media API
            from intersight.api import vmedia_api
            vmedia_api_instance = vmedia_api.VmediaApi(self.client)
            
            filter_query = None
            if organization_name:
                filter_query = f"Organization.Name eq '{organization_name}'"
                
            api_response = vmedia_api_instance.get_vmedia_policy_list(filter=filter_query)
            return api_response.results
            
        except intersight.ApiException as e:
            logger.error(f"Exception when getting virtual media policies: {e}")
            return []
        except ImportError:
            logger.error("Virtual media API not available in this version of Intersight SDK")
            return []
    
    def eject_virtual_media(self, server_identifier: str, media_type: str = "iso", 
                           by_serial: bool = False) -> bool:
        """
        Eject virtual media from a server
        
        Args:
            server_identifier: Server name or serial number
            media_type: Type of media to eject (iso, img, etc.)
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get server details first
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Import the virtual media API
            from intersight.api import vmedia_api
            from intersight.model.vmedia_mapping import VmediaMapping
            
            vmedia_api_instance = vmedia_api.VmediaApi(self.client)
            
            # Get virtual media mappings for the server
            filter_query = f"RegisteredDevice.Moid eq '{server.registered_device.moid}'"
            api_response = vmedia_api_instance.get_vmedia_mapping_list(filter=filter_query)
            
            if not api_response.results:
                logger.warning(f"No virtual media mappings found for server: {server_identifier}")
                return False
            
            # Find and eject the specified media type
            for mapping in api_response.results:
                if media_type.lower() in mapping.device_type.lower():
                    # Create mapping object for ejection
                    eject_mapping = VmediaMapping(
                        device_type=mapping.device_type,
                        mount_options="",  # Empty mount options effectively ejects
                        file_location="",  # Empty file location
                        mount_protocol="nfs",  # Default protocol
                        authentication_protocol="none"
                    )
                    
                    # Update the mapping to eject
                    vmedia_api_instance.update_vmedia_mapping(mapping.moid, eject_mapping)
                    logger.info(f"Successfully ejected {media_type} from server '{server_identifier}'")
                    return True
            
            logger.warning(f"No {media_type} media found to eject for server: {server_identifier}")
            return False
            
        except intersight.ApiException as e:
            logger.error(f"Exception when ejecting virtual media: {e}")
            return False
        except ImportError:
            logger.error("Virtual media API not available in this version of Intersight SDK")
            return False
    
    def mount_virtual_media(self, server_identifier: str, file_location: str, 
                           device_type: str = "cdd", mount_protocol: str = "nfs",
                           by_serial: bool = False) -> bool:
        """
        Mount virtual media to a server
        
        Args:
            server_identifier: Server name or serial number
            file_location: Path to the media file (ISO, IMG, etc.)
            device_type: Type of virtual device (cdd for CD/DVD, hdd for disk)
            mount_protocol: Protocol to use (nfs, cifs, http, https)
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get server details first
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Import the virtual media API
            from intersight.api import vmedia_api
            from intersight.model.vmedia_mapping import VmediaMapping
            
            vmedia_api_instance = vmedia_api.VmediaApi(self.client)
            
            # Create virtual media mapping
            vmedia_mapping = VmediaMapping(
                device_type=device_type,
                file_location=file_location,
                mount_protocol=mount_protocol,
                mount_options="ro",  # Read-only mount
                authentication_protocol="none"
            )
            
            # Create the mapping
            api_response = vmedia_api_instance.create_vmedia_mapping(vmedia_mapping)
            logger.info(f"Successfully mounted {file_location} to server '{server_identifier}'")
            return True
            
        except intersight.ApiException as e:
            logger.error(f"Exception when mounting virtual media: {e}")
            return False
        except ImportError:
            logger.error("Virtual media API not available in this version of Intersight SDK")
            return False
    
    def get_server_status(self, server_identifier: str, by_serial: bool = False) -> Optional[Dict[str, Any]]:
        """
        Get comprehensive server status information
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            Dictionary containing server status information
        """
        try:
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
                if server:
                    server_setting = self.get_server_by_name(server.name)
            else:
                server_setting = self.get_server_by_name(server_identifier)
                server = None
                
            if not server_setting:
                logger.error(f"Server not found: {server_identifier}")
                return None
            
            status_info = {
                "name": getattr(server_setting, 'name', 'Unknown'),
                "moid": getattr(server_setting, 'moid', 'Unknown'),
                "admin_power_state": getattr(server_setting, 'admin_power_state', 'Unknown'),
                "oper_power_state": getattr(server_setting, 'oper_power_state', 'Unknown'),
                "management_mode": getattr(server_setting, 'management_mode', 'Unknown'),
                "server_id": getattr(server_setting, 'server_id', 'Unknown'),
            }
            
            # Add additional info if available from physical summary
            if server:
                status_info.update({
                    "model": getattr(server, 'model', 'Unknown'),
                    "serial": getattr(server, 'serial', 'Unknown'),
                    "connection_status": getattr(server, 'connection_status', 'Unknown'),
                    "platform_type": getattr(server, 'platform_type', 'Unknown'),
                })
            
            return status_info
            
        except intersight.ApiException as e:
            logger.error(f"Exception when getting server status: {e}")
            return None
        
    def set_locator_led(self, server_identifier: str, led_state: str, 
                       by_serial: bool = False) -> bool:
        """
        Set server locator LED state
        
        Args:
            server_identifier: Server name or serial number
            led_state: LED state (On, Off, None)
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        valid_states = [self.LED_STATE_ON, self.LED_STATE_OFF, self.LED_STATE_NONE]
        if led_state not in valid_states:
            logger.error(f"Invalid LED state: {led_state}. Valid states: {valid_states}")
            return False
            
        try:
            # Get server details
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
                if server:
                    server = self.get_server_by_name(server.name)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Update locator LED state
            server_setting = ComputeServerSetting(admin_locator_led_state=led_state)
            api_response = self.compute_api.update_compute_server_setting(
                server.moid, server_setting
            )
            
            logger.info(f"Successfully set locator LED '{led_state}' for server '{server_identifier}'")
            return True
            
        except intersight.ApiException as e:
            logger.error(f"Exception when setting locator LED: {e}")
            return False
    
    def turn_on_locator_led(self, server_identifier: str, by_serial: bool = False) -> bool:
        """
        Turn on server locator LED
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_locator_led(server_identifier, self.LED_STATE_ON, by_serial)
    
    def turn_off_locator_led(self, server_identifier: str, by_serial: bool = False) -> bool:
        """
        Turn off server locator LED
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_locator_led(server_identifier, self.LED_STATE_OFF, by_serial)
    
    def reset_kvm(self, server_identifier: str, by_serial: bool = False) -> bool:
        """
        Reset KVM for a server
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get server details
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
                if server:
                    server = self.get_server_by_name(server.name)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Reset KVM
            server_setting = ComputeServerSetting(kvm_reset=self.KVM_RESET)
            api_response = self.compute_api.update_compute_server_setting(
                server.moid, server_setting
            )
            
            logger.info(f"Successfully reset KVM for server '{server_identifier}'")
            return True
            
        except intersight.ApiException as e:
            logger.error(f"Exception when resetting KVM: {e}")
            return False
    
    def reset_cmos(self, server_identifier: str, by_serial: bool = False) -> bool:
        """
        Reset CMOS for a server
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get server details
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
                if server:
                    server = self.get_server_by_name(server.name)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Reset CMOS
            server_setting = ComputeServerSetting(cmos_reset=self.CMOS_RESET)
            api_response = self.compute_api.update_compute_server_setting(
                server.moid, server_setting
            )
            
            logger.info(f"Successfully reset CMOS for server '{server_identifier}'")
            return True
            
        except intersight.ApiException as e:
            logger.error(f"Exception when resetting CMOS: {e}")
            return False
    
    def clear_sel_logs(self, server_identifier: str, by_serial: bool = False) -> bool:
        """
        Clear SEL (System Event Log) for a server
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get server details
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
                if server:
                    server = self.get_server_by_name(server.name)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Clear SEL logs
            server_setting = ComputeServerSetting(clear_sel=self.CLEAR_SEL)
            api_response = self.compute_api.update_compute_server_setting(
                server.moid, server_setting
            )
            
            logger.info(f"Successfully cleared SEL logs for server '{server_identifier}'")
            return True
            
        except intersight.ApiException as e:
            logger.error(f"Exception when clearing SEL logs: {e}")
            return False
    
    def collect_sel_logs(self, server_identifier: str, by_serial: bool = False) -> bool:
        """
        Collect SEL (System Event Log) for a server
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get server details
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
                if server:
                    server = self.get_server_by_name(server.name)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Collect SEL logs
            server_setting = ComputeServerSetting(collect_sel=self.COLLECT_SEL)
            api_response = self.compute_api.update_compute_server_setting(
                server.moid, server_setting
            )
            
            logger.info(f"Successfully initiated SEL log collection for server '{server_identifier}'")
            return True
            
        except intersight.ApiException as e:
            logger.error(f"Exception when collecting SEL logs: {e}")
            return False
    
    def clear_tpm(self, server_identifier: str, by_serial: bool = False) -> bool:
        """
        Clear TPM (Trusted Platform Module) for a server
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Get server details
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
                if server:
                    server = self.get_server_by_name(server.name)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Clear TPM
            server_setting = ComputeServerSetting(tpm_reset=self.TPM_CLEAR)
            api_response = self.compute_api.update_compute_server_setting(
                server.moid, server_setting
            )
            
            logger.info(f"Successfully cleared TPM for server '{server_identifier}'")
            return True
            
        except intersight.ApiException as e:
            logger.error(f"Exception when clearing TPM: {e}")
            return False
    
    def set_front_panel_lock(self, server_identifier: str, lock_state: str, 
                            by_serial: bool = False) -> bool:
        """
        Set front panel lock state for a server
        
        Args:
            server_identifier: Server name or serial number
            lock_state: Lock state (Lock, Unlock, None)
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        valid_states = [self.PANEL_LOCK, self.PANEL_UNLOCK, self.PANEL_NONE]
        if lock_state not in valid_states:
            logger.error(f"Invalid lock state: {lock_state}. Valid states: {valid_states}")
            return False
            
        try:
            # Get server details
            if by_serial:
                server = self.get_server_by_serial(server_identifier)
                if server:
                    server = self.get_server_by_name(server.name)
            else:
                server = self.get_server_by_name(server_identifier)
                
            if not server:
                logger.error(f"Server not found: {server_identifier}")
                return False
            
            # Set front panel lock state
            server_setting = ComputeServerSetting(front_panel_lock_state=lock_state)
            api_response = self.compute_api.update_compute_server_setting(
                server.moid, server_setting
            )
            
            logger.info(f"Successfully set front panel lock '{lock_state}' for server '{server_identifier}'")
            return True
            
        except intersight.ApiException as e:
            logger.error(f"Exception when setting front panel lock: {e}")
            return False
    
    def lock_front_panel(self, server_identifier: str, by_serial: bool = False) -> bool:
        """
        Lock front panel of a server
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_front_panel_lock(server_identifier, self.PANEL_LOCK, by_serial)
    
    def unlock_front_panel(self, server_identifier: str, by_serial: bool = False) -> bool:
        """
        Unlock front panel of a server
        
        Args:
            server_identifier: Server name or serial number
            by_serial: If True, search by serial number, otherwise by name
            
        Returns:
            True if successful, False otherwise
        """
        return self.set_front_panel_lock(server_identifier, self.PANEL_UNLOCK, by_serial)
    

# Example usage
if __name__ == "__main__":
    # Example configuration
    DEPLOYMENT_NAME = "GES-HCI-LAB"  # or your deployment name
    
    try:
        # Create utils instance with deployment-based authentication
        utils = IntersightUtils(deployment=DEPLOYMENT_NAME)
        
        # Example operations
        server_name = "your_server_name"
        
        # Get server status
        status = utils.get_server_status(server_name)
        if status:
            print(f"Server Status: {status}")
        
        # Power operations examples
        # utils.power_on_server(server_name)
        # utils.graceful_restart_server(server_name)  # Uses 'Reboot'
        # utils.power_cycle_server(server_name)       # Uses 'PowerCycle'
        # utils.graceful_shutdown_server(server_name) # Uses 'Shutdown'
        # utils.hard_reset_server(server_name)        # Uses 'HardReset'
        
        # LED and hardware operations
        # utils.turn_on_locator_led(server_name)
        # utils.turn_off_locator_led(server_name)
        # utils.reset_kvm(server_name)
        # utils.reset_cmos(server_name)
        # utils.clear_sel_logs(server_name)
        # utils.clear_tpm(server_name)
        # utils.lock_front_panel(server_name)
        # utils.unlock_front_panel(server_name)
        
        # Virtual media operations
        # utils.mount_virtual_media(server_name, "/path/to/rhel.iso")
        # utils.eject_virtual_media(server_name, "iso")
        
    except Exception as e:
        logger.error(f"Error in example: {e}")
        sys.exit(1)
