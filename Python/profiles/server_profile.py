from intersight.api import server_api
from intersight.model.server_profile import ServerProfile
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.compute_physical_relationship import ComputePhysicalRelationship
from intersight.api import organization_api
from ..intersight_base import normalize_sdk_result
import intersight
import sys
import logging
import time
import random


class ServerProfileManager:
    def __init__(self, api_client):
        self.api_client = api_client
        self.client = api_client  # Add alias for consistency
        self.api_instance = server_api.ServerApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)

    def _is_moid(self, value):
        """Check if a value looks like a MOID (24 character hex string)."""
        return isinstance(value, str) and len(value) == 24 and all(c in '0123456789abcdef' for c in value.lower())

    def resolve_server_template_reference(self, template_name):
        """Resolve a server template name to its MOID."""
        try:
            from ..templates.server_profile_template import ServerProfileTemplateManager
            template_manager = ServerProfileTemplateManager(self.client)
            templates = template_manager.get_server_profile_template_list(name=template_name)
            if templates and len(templates) > 0:
                # The get method returns a list of dicts, we need to get the actual template object
                template_list = template_manager.api_instance.get_server_profile_template_list(filter=f"Name eq '{template_name}'")
                if template_list.results and len(template_list.results) > 0:
                    return template_list.results[0].moid
            logging.warning(f"Server Template '{template_name}' not found")
            return None
        except Exception as e:
            logging.error(f"Error resolving server template reference for '{template_name}': {e}")
            return None

    def get_organization(self, organization_name='default'):
        """Get organization reference by name or MOID."""
        try:
            # If it looks like a MOID, use it directly
            if self._is_moid(organization_name):
                return OrganizationOrganizationRelationship(
                    class_id="mo.MoRef",
                    object_type="organization.Organization",
                    moid=organization_name
                )
            
            # Otherwise, look up by name
            odata = {"filter": f"Name eq '{organization_name}'"}
            organizations = self.organization_instance.get_organization_organization_list(**odata)
            if organizations.results and len(organizations.results) > 0:
                moid = organizations.results[0].moid
                return OrganizationOrganizationRelationship(
                    class_id="mo.MoRef",
                    object_type="organization.Organization",
                    moid=moid
                )
            else:
                logging.error(f"No organization found with name: {organization_name}")
                return None
        except Exception as e:
            logging.error(f"Error getting organization '{organization_name}': {e}")
            return None

    def create_policy_reference(self, policy_moid, obj_type):
        return PolicyAbstractPolicyRelationship(moid=policy_moid,
                                                object_type=obj_type,
                                                class_id="mo.MoRef")

    def create_server_profile(self, profile_data):
        """
        Create a new server profile from asbuilt.json data.
        
        This method creates a profile with template relationship and uses the policy bucket
        from the template to ensure proper policy inheritance.
        
        Args:
            profile_data (dict): Profile data from asbuilt.json containing:
                - name: Profile name
                - description: Profile description
                - organization: Organization name or MOID
                - server_template: Server template name (required for policy inheritance)
                - select_server: Server MOID to assign profile to (optional)
        
        Returns:
            bool or dict: True if successful, error response if failed
        """
        try:
            # Validate required fields
            if not isinstance(profile_data, dict):
                error_msg = f"Invalid profile_data type: expected dict, got {type(profile_data)}"
                logging.error(error_msg)
                return {"error": error_msg}

            name = profile_data.get('name')
            if not name:
                error_msg = "Profile name is required"
                logging.error(error_msg)
                return {"error": error_msg}

            # Check if profile already exists
            existing_profile_moid = self._get_profile_moid_by_name(name)
            if existing_profile_moid:
                logging.info(f"Server Profile '{name}' already exists with MOID: {existing_profile_moid}")
                
                # Check if it's ready for deployment
                readiness = self.validate_deployment_readiness(name)
                if readiness.get("ready"):
                    logging.info(f"Profile '{name}' is already ready for deployment")
                    return True
                else:
                    logging.warning(f"Profile '{name}' exists but is not ready: {readiness.get('reason')}")
                    # Try to fix it if possible, otherwise return the existing status
                    return {"info": f"Profile exists but not ready: {readiness.get('reason')}", "existing": True}

            # Get organization
            organization_name = profile_data.get('organization', 'default')
            organization = self.get_organization(organization_name)
            if not organization:
                error_msg = f"Failed to get organization: {organization_name}"
                logging.error(error_msg)
                return {"error": error_msg}

            # Get template and its policy bucket
            server_template = profile_data.get('server_template')
            if server_template:
                logging.info(f"Creating profile '{name}' with template relationship to '{server_template}'")
                return self._create_with_template_and_policies(name, server_template, organization, profile_data)
            else:
                # Fallback to explicit policy creation if no template
                logging.info(f"Creating Server Profile '{name}' with explicit policy attachment (no template)")
                return self._create_with_policies(name, organization, profile_data)

        except intersight.ApiException as e:
            error_msg = f"Intersight API error creating Server Profile '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error creating Server Profile '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def create_server_profile_legacy(self, name="sample_server_profile_1", organization_name='default', policy_bucket=None, server_template=None, **kwargs):
        """
        Legacy method for backwards compatibility.
        Creates a server profile with direct parameters.
        """
        logging.warning("Using deprecated create_server_profile_legacy method. Consider using dict-based create_server_profile instead.")
        
        organization = self.get_organization(organization_name)
        if not organization:
            return {"error": f"Failed to get organization: {organization_name}"}
        
        # If server_template is provided, get the template and inherit its UUID pool
        if server_template:
            template_moid = self.resolve_server_template_reference(server_template)
            if template_moid:
                kwargs['src_template'] = PolicyAbstractPolicyRelationship(
                    moid=template_moid,
                    object_type="server.ProfileTemplate",
                    class_id="mo.MoRef"
                )
                #logging.debug(f"Creating server profile from template: {server_template}")
            else:
                logging.warning(f"Server template '{server_template}' not found. Creating profile without template inheritance.")
        
        server_profile = ServerProfile(name=name, organization=organization, policy_bucket=policy_bucket, **kwargs)
        try:
            api_response = self.api_instance.create_server_profile(server_profile)
            #logging.debug(api_response)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling ServerApi->create_server_profile: {e}")
            return e.body

    def get_server_profiles(self, name=None):
        try:
            # _check_return_type=False: some live profiles return null for fields the SDK's
            # generated model declares as non-nullable (e.g. server_reservation), which otherwise
            # raises ApiTypeError/ApiValueError during response deserialization of the whole list.
            if name:
                odata = {"filter": f"Name eq '{name}'"}
                response = self.api_instance.get_server_profile_list(_check_return_type=False, **odata)
            else:
                response = self.api_instance.get_server_profile_list(_check_return_type=False)
            result = []
            for item in (response.results if hasattr(response, 'results') else []):
                d = normalize_sdk_result(item)
                org = d.get('organization', {})
                assigned = d.get('assigned_server') or {}
                result.append({
                    'name': d.get('name'),
                    'moid': d.get('moid'),
                    'organization': org.get('name') if isinstance(org, dict) else org,
                    'organization_moid': org.get('moid') if isinstance(org, dict) else None,
                    'description': d.get('description'),
                    'target_platform': d.get('target_platform'),
                    'assigned_server_moid': assigned.get('moid') if isinstance(assigned, dict) else None,
                    'others': {'policy_bucket': d.get('policy_bucket')} if 'policy_bucket' in d else {}
                })
            return result
        except Exception as e:
            logging.error(f"Error fetching server profiles: {e}")
            return []

    def attach_policies_to_profile(self, server_profile_moid, policy_mapping):
        """
        Attach policies to an existing server profile.
        
        Args:
            server_profile_moid (str): MOID of the server profile
            policy_mapping (dict): Dictionary with object_type as key and moid as value
                Example: {"ntp.Policy": "moid1", "bios.Policy": "moid2"}
        
        Returns:
            bool or dict: True if successful, error dict if failed
        """
        try:
            policy_bucket = []
            
            for obj_type, moid in policy_mapping.items():
                policy = self.create_policy_reference(moid, obj_type)
                policy_bucket.append(policy)
            
            # Create server profile instance for update
            server_profile = ServerProfile()
            server_profile.policy_bucket = policy_bucket
            
            # Patch the server profile with new policies
            api_response = self.api_instance.patch_server_profile(
                moid=server_profile_moid,
                server_profile=server_profile
            )
            
            logging.info(f"Successfully attached policies to Server Profile: {server_profile_moid}")
            #logging.debug(f"Attached policies: {list(policy_mapping.keys())}")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error attaching policies to Server Profile '{server_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error attaching policies to Server Profile '{server_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def attach_policies_to_profile_cisco_style(self, policy_mapping, server_profile_moid):
        """
        Attach policies to profile using Cisco sample code parameter order.
        This method matches the exact function signature from Cisco's ucs_server_profile.py sample.
        
        Args:
            policy_mapping (dict): Dictionary with object_type as key and moid as value  
            server_profile_moid (str): MOID of the server profile
        
        Returns:
            bool or dict: True if successful, error dict if failed
        """
        return self.attach_policies_to_profile(server_profile_moid, policy_mapping)

    def attach_server_to_profile(self, server_profile_moid, server_moid=None):
        """
        Attach a physical server to a server profile.
        
        Args:
            server_profile_moid (str): MOID of the server profile
            server_moid (str, optional): MOID of the server to attach. If None, picks first available.
        
        Returns:
            bool or dict: True if successful, error dict if failed
        """
        try:
            from intersight.api import compute_api
            from intersight.exceptions import NotFoundException
            
            # If no server MOID provided, find an available server
            if not server_moid:
                compute_api_instance = compute_api.ComputeApi(self.client)
                
                # Try to get rack units first
                compute_response = compute_api_instance.get_compute_rack_unit_list()
                
                if not compute_response.results:
                    # Try blade units if no rack units found
                    compute_response = compute_api_instance.get_compute_blade_list()
                    
                if not compute_response.results:
                    raise NotFoundException(
                        reason="No compute servers found. Please ensure servers are available before attaching."
                    )
                
                # Use the first available server
                server_moid = compute_response.results[0].moid
                logging.info(f"Auto-selected server {server_moid} for profile attachment")
            
            # Create server profile instance for update
            server_profile = ServerProfile()
            
            # Determine the object type based on server type
            from intersight.api import compute_api
            compute_api_instance = compute_api.ComputeApi(self.client)
            
            # Determine the correct object type for the server
            object_type = self._determine_server_object_type(server_moid)
            if not object_type:
                return {"error": f"Server with MOID {server_moid} not found or invalid type"}
            
            # Create compute physical relationship
            assigned_server = ComputePhysicalRelationship(
                class_id="mo.MoRef",
                object_type=object_type,
                moid=server_moid
            )
            server_profile.assigned_server = assigned_server
            
            # Patch the server profile with assigned server
            api_response = self.api_instance.patch_server_profile(
                moid=server_profile_moid,
                server_profile=server_profile
            )
            
            logging.info(f"Successfully attached server {server_moid} (type: {object_type}) to Server Profile: {server_profile_moid}")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error attaching server to Server Profile '{server_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error attaching server to Server Profile '{server_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def deploy_server_profile(self, server_profile_moid):
        """
        Deploy a server profile (triggers configuration application).
        
        Args:
            server_profile_moid (str): MOID of the server profile to deploy
        
        Returns:
            bool or dict: True if successful, error dict if failed
        """
        try:
            # Create server profile instance for update
            server_profile = ServerProfile()
            server_profile.action = "Deploy"
            
            # Patch the server profile to trigger deployment
            api_response = self.api_instance.patch_server_profile(
                moid=server_profile_moid,
                server_profile=server_profile
            )
            
            logging.info(f"Successfully initiated deployment of Server Profile: {server_profile_moid}")
            #logging.debug(f"Deployment response: {api_response}")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error deploying Server Profile '{server_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error deploying Server Profile '{server_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def unassign_server_from_profile(self, server_profile_moid):
        """
        Unassign a server from a server profile (remove the server assignment).
        
        Args:
            server_profile_moid (str): MOID of the server profile
        
        Returns:
            bool or dict: True if successful, error dict if failed
        """
        try:
            # Create server profile instance for update
            server_profile = ServerProfile()
            
            # Set assigned_server to None to unassign
            server_profile.assigned_server = None
            
            # Patch the server profile to remove server assignment
            api_response = self.api_instance.patch_server_profile(
                moid=server_profile_moid,
                server_profile=server_profile
            )
            
            logging.info(f"Successfully unassigned server from Server Profile: {server_profile_moid}")
            #logging.debug(f"Api Response: {api_response}")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error unassigning server from Server Profile '{server_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error unassigning server from Server Profile '{server_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def _determine_server_object_type(self, server_moid):
        """
        Determine the correct object type for a server MOID (compute.RackUnit or compute.Blade).
        
        Args:
            server_moid (str): MOID of the server
            
        Returns:
            str or None: The correct object type, or None if not found
        """
        try:
            from intersight.api import compute_api
            compute_api_instance = compute_api.ComputeApi(self.client)
            
            # Check if it's a rack unit
            try:
                rack_response = compute_api_instance.get_compute_rack_unit_list(filter=f"Moid eq '{server_moid}'")
                if rack_response.results:
                    return "compute.RackUnit"
            except Exception as e:
                logging.error(f"Error checking for rack unit {server_moid}: {e}")
            
            # Check if it's a blade
            try:
                blade_response = compute_api_instance.get_compute_blade_list(filter=f"Moid eq '{server_moid}'")
                if blade_response.results:
                    return "compute.Blade"
            except Exception as e:
                logging.error(f"Error checking for blade {server_moid}: {e}")
            
            logging.warning(f"Server with MOID {server_moid} not found in rack units or blades")
            return None
            
        except Exception as e:
            logging.error(f"Error determining server type for {server_moid}: {e}")
            # Default to rack unit as fallback
            return "compute.RackUnit"

    def _create_with_retry(self, server_profile, name, max_retries=3, base_delay=2):
        """
        Create server profile with retry logic for handling timeouts and transient errors.
        
        Args:
            server_profile: ServerProfile object to create
            name (str): Profile name for logging
            max_retries (int): Maximum number of retry attempts
            base_delay (int): Base delay in seconds between retries
            
        Returns:
            API response object
            
        Raises:
            intersight.ApiException: If all retries fail
        """
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    # Calculate delay with exponential backoff and jitter
                    delay = base_delay * (2 ** (attempt - 1)) + random.uniform(0, 1)
                    logging.info(f"Retrying server profile creation for '{name}' in {delay:.2f} seconds (attempt {attempt + 1}/{max_retries + 1})")
                    time.sleep(delay)
                
                api_response = self.api_instance.create_server_profile(server_profile)
                
                if attempt > 0:
                    logging.info(f"Server profile '{name}' created successfully on attempt {attempt + 1}")
                
                return api_response
                
            except intersight.ApiException as e:
                last_exception = e
                
                # Check if this is a retryable error
                if self._is_retryable_error(e):
                    if attempt < max_retries:
                        logging.warning(f"Retryable error creating server profile '{name}' (attempt {attempt + 1}/{max_retries + 1}): {e.status} - {e.reason}")
                        continue
                    else:
                        logging.error(f"All retry attempts failed for server profile '{name}'. Last error: {e.status} - {e.reason}")
                else:
                    # Non-retryable error, fail immediately
                    logging.error(f"Non-retryable error creating server profile '{name}': {e.status} - {e.reason}")
                    break
            except Exception as e:
                last_exception = e
                logging.error(f"Unexpected error creating server profile '{name}': {e}")
                break
        
        # If we get here, all retries failed
        raise last_exception

    def _is_retryable_error(self, api_exception):
        """
        Determine if an API exception is retryable.
        
        Args:
            api_exception (intersight.ApiException): The API exception to check
            
        Returns:
            bool: True if the error is retryable, False otherwise
        """
        retryable_status_codes = [
            502,  # Bad Gateway
            503,  # Service Unavailable  
            504,  # Gateway Timeout
            429,  # Too Many Requests (rate limiting)
        ]
        
        retryable_reasons = [
            "Gateway Timeout",
            "Bad Gateway", 
            "Service Unavailable",
            "Too Many Requests"
        ]
        
        return (
            api_exception.status in retryable_status_codes or
            any(reason.lower() in str(api_exception.reason).lower() for reason in retryable_reasons)
        )

    def _create_with_template_and_policies(self, profile_name, server_template, organization, profile_data):
        """
        Create a server profile with template relationship and extract policy bucket from template.
        
        Args:
            profile_name (str): Name for the new profile
            server_template (str): Template name or MOID
            organization: Organization relationship object
            profile_data (dict): Profile data including server assignment
        
        Returns:
            bool or dict: True if successful, error info if failed
        """
        try:
            # Resolve template MOID
            if self._is_moid(server_template):
                template_moid = server_template
            else:
                template_moid = self.resolve_server_template_reference(server_template)
            
            if not template_moid:
                return {"error": f"Server template '{server_template}' not found"}
            
            # Get template details to extract policy bucket
            template_policies = self._get_template_policy_bucket(template_moid)
            
            # Prepare profile parameters with template relationship
            profile_params = {
                'name': profile_name,
                'organization': organization,
                'description': profile_data.get('description', f'Profile created from template {server_template}'),
                'target_platform': profile_data.get('target_platform', 'FIAttached'),
                'src_template': PolicyAbstractPolicyRelationship(
                    moid=template_moid,
                    object_type="server.ProfileTemplate",
                    class_id="mo.MoRef"
                )
            }
            
            # Add policy bucket from template
            if template_policies:
                profile_params['policy_bucket'] = template_policies
                logging.info(f"Using {len(template_policies)} policies from template '{server_template}'")
            
            # Handle server assignment if provided
            select_server = profile_data.get('select_server')
            if select_server:
                object_type = self._determine_server_object_type(select_server)
                if object_type:
                    profile_params['assigned_server'] = ComputePhysicalRelationship(
                        moid=select_server,
                        object_type=object_type,
                        class_id="mo.MoRef"
                    )
                    logging.debug(f"Profile will be assigned to server: {select_server}")
            
            # Create the profile with template relationship and policies
            server_profile = ServerProfile(**profile_params)
            api_response = self._create_with_retry(server_profile, profile_name)
            
            logging.info(f"Successfully created Server Profile '{profile_name}' with template relationship to '{server_template}'")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Error creating profile with template for '{profile_name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error creating profile with template for '{profile_name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def _get_template_policy_bucket(self, template_moid):
        """
        Extract the policy bucket from a server profile template.
        
        Args:
            template_moid (str): MOID of the server profile template
            
        Returns:
            list: List of PolicyAbstractPolicyRelationship objects from template
        """
        try:
            from ..templates.server_profile_template import ServerProfileTemplateManager
            template_manager = ServerProfileTemplateManager(self.client)
            
            # Get template details
            template = template_manager.api_instance.get_server_profile_template_by_moid(template_moid)
            
            if hasattr(template, 'policy_bucket') and template.policy_bucket:
                logging.info(f"Found {len(template.policy_bucket)} policies in template {template_moid}")
                return template.policy_bucket
            else:
                logging.warning(f"Template {template_moid} has no policy bucket")
                return []
                
        except Exception as e:
            logging.error(f"Error getting policy bucket from template {template_moid}: {e}")
            return []

    def _create_with_policies(self, profile_name, organization, profile_data):
        """
        Create a server profile with explicit policy attachment (fallback when no template).
        
        Args:
            profile_name (str): Name for the new profile
            organization: Organization relationship object
            profile_data (dict): Profile data including policy_bucket
        
        Returns:
            bool or dict: True if successful, error info if failed
        """
        try:
            # Prepare basic profile parameters
            profile_params = {
                'name': profile_name,
                'organization': organization,
                'description': profile_data.get('description', ''),
                'target_platform': profile_data.get('target_platform', 'FIAttached')
            }
            
            # Add explicit policy bucket if provided
            policy_bucket = profile_data.get('policy_bucket', [])
            if policy_bucket:
                profile_params['policy_bucket'] = policy_bucket
                logging.info(f"Using {len(policy_bucket)} explicit policies for profile '{profile_name}'")
            else:
                logging.warning(f"No policy_bucket found for profile '{profile_name}' - profile may not be deployable")
            
            # Handle server assignment
            select_server = profile_data.get('select_server')
            if select_server:
                object_type = self._determine_server_object_type(select_server)
                if object_type:
                    profile_params['assigned_server'] = ComputePhysicalRelationship(
                        moid=select_server,
                        object_type=object_type,
                        class_id="mo.MoRef"
                    )
                    logging.debug(f"Profile will be assigned to server: {select_server}")
            
            # Create the profile
            server_profile = ServerProfile(**profile_params)
            api_response = self._create_with_retry(server_profile, profile_name)
            
            logging.info(f"Successfully created Server Profile '{profile_name}' with explicit policies")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Error creating profile with explicit policies for '{profile_name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error creating profile with explicit policies for '{profile_name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def _attach_policies_to_profile(self, profile_moid, policy_bucket):
        """
        Attach policies from policy bucket to an existing server profile.
        
        Args:
            profile_moid (str): MOID of the server profile
            policy_bucket (dict): Dictionary of policy types and their MOIDs/names
        
        Returns:
            bool or dict: True if successful, error info if failed
        """
        try:
            # Mapping of policy bucket keys to ServerProfile attributes
            policy_mapping = {
                'boot_order_policy': 'boot_policy',
                'lan_connectivity_policy': 'lan_connectivity_policy', 
                'san_connectivity_policy': 'san_connectivity_policy',
                'storage_policy': 'storage_policy',
                'bios_policy': 'bios_policy',
                'imc_access_policy': 'imc_access_policy',
                'local_user_policy': 'local_user_policy',
                'ldap_policy': 'ldap_policy',
                'sol_policy': 'sol_policy',
                'snmp_policy': 'snmp_policy',
                'syslog_policy': 'syslog_policy',
                'ntp_policy': 'ntp_policy',
                'ssh_policy': 'ssh_policy',
                'ipmi_over_lan_policy': 'ipmi_over_lan_policy',
                'firmware_policy': 'firmware_policy',
                'power_policy': 'power_policy',
                'thermal_policy': 'thermal_policy',
                'virtual_media_policy': 'virtual_media_policy'
            }
            
            # Prepare policy relationships
            policy_updates = {}
            attached_count = 0
            
            for bucket_key, policy_value in policy_bucket.items():
                if bucket_key in policy_mapping and policy_value:
                    profile_attr = policy_mapping[bucket_key]
                    
                    # Resolve policy name to MOID if needed
                    if self._is_moid(policy_value):
                        policy_moid = policy_value
                    else:
                        policy_moid = self._resolve_policy_moid(bucket_key, policy_value)
                    
                    if policy_moid:
                        # Create policy relationship
                        policy_updates[profile_attr] = PolicyAbstractPolicyRelationship(
                            moid=policy_moid,
                            object_type=self._get_policy_object_type(bucket_key),
                            class_id="mo.MoRef"
                        )
                        attached_count += 1
                        logging.debug(f"Prepared attachment for {bucket_key}: {policy_value} -> {policy_moid}")
                    else:
                        logging.warning(f"Could not resolve policy '{bucket_key}': {policy_value}")
            
            if policy_updates:
                # Update the profile with attached policies
                update_profile = ServerProfile(**policy_updates)
                api_response = self.api_instance.patch_server_profile(
                    moid=profile_moid,
                    server_profile=update_profile
                )
                
                logging.info(f"Successfully attached {attached_count} policies to profile {profile_moid}")
                return True
            else:
                logging.warning("No valid policies found to attach")
                return {"warning": "No valid policies found to attach"}
                
        except intersight.ApiException as e:
            error_msg = f"Error attaching policies to profile {profile_moid}: {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error attaching policies to profile {profile_moid}: {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def _get_profile_moid_by_name(self, profile_name):
        """
        Get the MOID of a server profile by its name.
        
        Args:
            profile_name (str): Name of the profile
            
        Returns:
            str or None: MOID if found, None otherwise
        """
        try:
            profiles = self.api_instance.get_server_profile_list(filter=f"Name eq '{profile_name}'")
            if profiles.results and len(profiles.results) > 0:
                return profiles.results[0].moid
            return None
        except Exception as e:
            logging.error(f"Error getting profile MOID for '{profile_name}': {e}")
            return None

    def _resolve_policy_moid(self, policy_type, policy_name):
        """
        Resolve a policy name to its MOID based on policy type.
        """
        try:
            # This is a simplified version - you might need to expand based on your policy types
            # For now, return the policy_name assuming it might already be a MOID
            if self._is_moid(policy_name):
                return policy_name
            
            # TODO: Add specific policy resolution logic for each policy type
            logging.warning(f"Policy MOID resolution not implemented for {policy_type}: {policy_name}")
            return policy_name
            
        except Exception as e:
            logging.error(f"Error resolving policy MOID for {policy_type}: {policy_name}: {e}")
            return None

    def _get_policy_object_type(self, policy_type):
        """
        Map policy types to their Intersight object types.
        """
        object_type_mapping = {
            'boot_order_policy': 'boot.Policy',
            'lan_connectivity_policy': 'vnic.LanConnectivityPolicy',
            'san_connectivity_policy': 'vnic.SanConnectivityPolicy',
            'storage_policy': 'storage.StoragePolicy',
            'bios_policy': 'bios.Policy',
            'imc_access_policy': 'access.Policy',
            'local_user_policy': 'iam.LocalUserPolicy',
            'ldap_policy': 'iam.LdapPolicy',
            'sol_policy': 'sol.Policy',
            'snmp_policy': 'snmp.Policy',
            'syslog_policy': 'syslog.Policy',
            'ntp_policy': 'ntp.Policy',
            'ssh_policy': 'ssh.Policy',
            'ipmi_over_lan_policy': 'ipmioverlan.Policy',
            'firmware_policy': 'firmware.Policy',
            'power_policy': 'power.Policy',
            'thermal_policy': 'thermal.Policy',
            'virtual_media_policy': 'vmedia.Policy'
        }
        
        return object_type_mapping.get(policy_type, 'policy.AbstractPolicy')

    def test_server_profile_creation_approaches(self, profile_data):
        """
        Test method to validate server profile creation approach.
        This helps determine if template and policy extraction work properly.
        
        Args:
            profile_data (dict): Profile data from asbuilt.json
        
        Returns:
            dict: Test results showing template and policy information
        """
        results = {
            "template_exists": False,
            "template_moid": None,
            "template_policies": 0,
            "approach": None,
            "recommendations": []
        }
        
        try:
            name = profile_data.get('name', 'test-profile')
            server_template = profile_data.get('server_template')
            
            # Test 1: Check if template exists
            if server_template:
                if self._is_moid(server_template):
                    template_moid = server_template
                else:
                    template_moid = self.resolve_server_template_reference(server_template)
                
                if template_moid:
                    results["template_exists"] = True
                    results["template_moid"] = template_moid
                    results["recommendations"].append(f"✅ Template '{server_template}' found with MOID: {template_moid}")
                    
                    # Test 2: Check template policies
                    template_policies = self._get_template_policy_bucket(template_moid)
                    results["template_policies"] = len(template_policies) if template_policies else 0
                    
                    if template_policies:
                        results["approach"] = "TEMPLATE_WITH_POLICIES"
                        results["recommendations"].append(f"✅ Template has {len(template_policies)} policies - will create profile with template relationship")
                    else:
                        results["approach"] = "TEMPLATE_NO_POLICIES"
                        results["recommendations"].append("⚠️ Template exists but has no policies")
                else:
                    results["recommendations"].append(f"❌ Template '{server_template}' not found")
                    results["approach"] = "NO_TEMPLATE"
                    
            else:
                results["approach"] = "NO_TEMPLATE"
                results["recommendations"].append("ℹ️ No template specified")
            
            # Test 3: Check explicit policy bucket availability
            policy_bucket = profile_data.get('policy_bucket', [])
            if policy_bucket:
                if results["approach"] == "NO_TEMPLATE":
                    results["approach"] = "EXPLICIT_POLICIES"
                results["recommendations"].append(f"✅ Explicit policy bucket available with {len(policy_bucket)} policies")
            elif results["approach"] == "NO_TEMPLATE":
                results["approach"] = "NO_POLICIES"
                results["recommendations"].append("⚠️ No template and no explicit policy bucket - profile may not be deployable")
            
            # Final recommendations
            if results["approach"] == "TEMPLATE_WITH_POLICIES":
                results["recommendations"].append("🎯 RECOMMENDED: Use template relationship approach with policy inheritance")
            elif results["approach"] == "EXPLICIT_POLICIES":
                results["recommendations"].append("🎯 RECOMMENDED: Use explicit policy attachment approach")
            else:
                results["recommendations"].append("⚠️ WARNING: Profile may not be deployable without policies")
                
        except Exception as e:
            results["recommendations"].append(f"❌ Test failed: {e}")
            
        return results

    def validate_deployment_readiness(self, profile_name):
        """
        Check if a server profile is ready for deployment (has policies attached or inherited).
        
        Args:
            profile_name (str): Name of the profile to check
            
        Returns:
            dict: Deployment readiness status
        """
        try:
            profile_moid = self._get_profile_moid_by_name(profile_name)
            if not profile_moid:
                return {"ready": False, "reason": "Profile not found"}
            
            # Get the profile details
            profile = self.api_instance.get_server_profile_by_moid(profile_moid)
            
            # Check for directly attached policies first
            policy_count = 0
            policy_list = []
            policy_source = "direct"
            
            # Check common policy attributes
            policy_attrs = [
                'boot_policy', 'lan_connectivity_policy', 'san_connectivity_policy',
                'bios_policy', 'imc_access_policy', 'power_policy', 'thermal_policy'
            ]
            
            for attr in policy_attrs:
                if hasattr(profile, attr) and getattr(profile, attr):
                    policy_count += 1
                    policy_list.append(attr)
            
            # If no direct policies, check if profile inherits from template
            if policy_count == 0 and hasattr(profile, 'src_template') and profile.src_template:
                template_moid = profile.src_template.moid
                template_policies = self._get_template_policy_bucket(template_moid)
                
                if template_policies:
                    policy_count = len(template_policies)
                    policy_source = "template_inherited"
                    policy_list = [f"template_policy_{i+1}" for i in range(policy_count)]
                    
                    return {
                        "ready": True,
                        "policy_count": policy_count,
                        "attached_policies": policy_list,
                        "policy_source": policy_source,
                        "template_moid": template_moid,
                        "message": f"Profile inherits {policy_count} policies from template"
                    }
            
            # If we have direct policies
            if policy_count > 0:
                return {
                    "ready": True,
                    "policy_count": policy_count,
                    "attached_policies": policy_list,
                    "policy_source": policy_source,
                    "message": f"Profile has {policy_count} directly attached policies"
                }
            else:
                return {
                    "ready": False,
                    "policy_count": 0,
                    "reason": "No policies attached or inherited - deployment will fail",
                    "suggestion": "Attach profile to template or add explicit policies"
                }
                
        except Exception as e:
            return {"ready": False, "reason": f"Error checking profile: {e}"}


