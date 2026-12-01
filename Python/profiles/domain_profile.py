import logging
import sys
import time
import random
import intersight
from intersight.api import fabric_api, organization_api, network_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.fabric_switch_profile import FabricSwitchProfile
from intersight.model.fabric_switch_cluster_profile import FabricSwitchClusterProfile
from intersight.model.fabric_switch_cluster_profile_relationship import FabricSwitchClusterProfileRelationship
from intersight.model.network_element_relationship import NetworkElementRelationship
from intersight.model.policy_abstract_policy_relationship import PolicyAbstractPolicyRelationship

class DomainProfileManager:
    def __init__(self, api_client):
        self.api_client = api_client
        self.api_instance = fabric_api.FabricApi(api_client)
        self.organization_instance = organization_api.OrganizationApi(api_client)

    def get_organization(self, organization_name='default', moid=None):
        from Python.intersight_base import resolve_org_moid
        resolved_moid = resolve_org_moid(self.organization_instance, moid or organization_name)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=resolved_moid)

    def create_policy_reference(self, policy_moid, obj_type):
        return PolicyAbstractPolicyRelationship(moid=policy_moid,
                                                object_type=obj_type,
                                                class_id="mo.MoRef")

    def create_domain_profile(self, profile_data):
        """
        Create a domain profile: a switch cluster profile plus a pair of switch
        profiles (Fabric Interconnect A and B) attached to that cluster.
        """
        try:
            # Extract basic information
            name = profile_data.get("name", "sample_domain_profile_1")
            description = profile_data.get("description", "")

            # Handle policy bucket and other configuration
            others = profile_data.get("others", {})
            policy_bucket = others.get("policy_bucket", [])

            # Note: fabric.SwitchProfile does NOT have an organization property.
            # Organization is only used for FabricSwitchClusterProfile.

            # Handle switch cluster profile - REQUIRED for domain profiles
            switch_cluster_profile_moid = profile_data.get("switch_cluster_profile") or profile_data.get("select_domain")
            cluster_moid = None
            
            if switch_cluster_profile_moid:
                if self._is_moid(switch_cluster_profile_moid):
                    # Validate that this MOID actually corresponds to a cluster profile
                    cluster_moid = self._validate_cluster_profile_moid(switch_cluster_profile_moid)
                else:
                    # Try to resolve cluster profile name to MOID
                    cluster_moid = self._resolve_cluster_profile_reference(switch_cluster_profile_moid)
                
                if cluster_moid:
                    logging.info(f"Using existing switch cluster profile MOID: {cluster_moid}")
                else:
                    logging.warning(f"Switch cluster profile '{switch_cluster_profile_moid}' not found or invalid")
            
            # If no valid cluster profile found, create one automatically
            if not cluster_moid:
                logging.info("No valid switch cluster profile found, creating a new one")
                cluster_name = f"{name}_cluster"
                cluster_data = {
                    'name': cluster_name,
                    'description': f"Auto-created cluster profile for {name}",
                    'organization': profile_data.get("organization", "default")
                }
                
                cluster_profile = self.create_fabric_switch_cluster_profile(cluster_data)
                if isinstance(cluster_profile, dict) and 'error' in cluster_profile:
                    raise Exception(f"Failed to create required cluster profile: {cluster_profile['error']}")
                
                cluster_moid = cluster_profile.moid
                logging.info(f"Created new switch cluster profile: {cluster_name} (MOID: {cluster_moid})")
            
            # Add the cluster profile reference (required)
            if not cluster_moid or not self._is_moid(cluster_moid):
                raise Exception(f"Invalid cluster profile MOID: {cluster_moid}")

            cluster_relationship = FabricSwitchClusterProfileRelationship(
                class_id="mo.MoRef",
                object_type="fabric.SwitchClusterProfile",
                moid=cluster_moid
            )

            logging.debug(f"Cluster profile relationship created with MOID: {cluster_moid}")

            # A domain is a pair of switch profiles (Fabric Interconnect A and B)
            # attached to the same switch cluster profile.
            switch_results = {}
            for switch_id in ("A", "B"):
                switch_profile_config = {
                    "name": f"{name}_{switch_id}",
                    "description": description or f"Switch {switch_id} profile for {name}",
                    "switch_id": switch_id,
                    "switch_cluster_profile": cluster_relationship
                }
                if policy_bucket:
                    switch_profile_config["policy_bucket"] = policy_bucket

                select_switch = profile_data.get(f"select_switch_{switch_id.lower()}")
                if select_switch:
                    switch_moid = self._resolve_network_element_reference(select_switch, switch_id)
                    if switch_moid:
                        switch_profile_config["assigned_switch"] = NetworkElementRelationship(
                            class_id="mo.MoRef",
                            object_type="network.Element",
                            moid=switch_moid
                        )
                    else:
                        logging.warning(f"Fabric Interconnect '{select_switch}' not found for switch {switch_id} — creating profile unassigned")

                switch_profile = FabricSwitchProfile(**switch_profile_config)
                logging.info(f"Creating switch profile '{switch_profile_config['name']}' (switch {switch_id}) under cluster MOID: {cluster_moid}")
                api_response = self._create_with_retry(switch_profile, switch_profile_config['name'])

                if not api_response or not getattr(api_response, 'moid', None):
                    raise Exception(f"Switch profile creation for switch {switch_id} returned no MOID")

                switch_results[switch_id] = api_response
                logging.info(f"Created switch profile '{switch_profile_config['name']}' — MOID: {api_response.moid}")

            logging.info(f"Successfully created domain profile '{name}' (cluster MOID: {cluster_moid}, switch A: {switch_results['A'].moid}, switch B: {switch_results['B'].moid})")
            return True

        except intersight.ApiException as e:
            error_msg = f"Intersight API error creating Domain Profile '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            logging.error(f"Error in create_domain_profile: {e}")
            logging.error(f"Profile data received: {profile_data}")
            return {"error": f"Failed to create domain profile: {str(e)}"}

    def get_domain_profiles(self, name=None):
        try:
            if name:
                odata = {"filter": f"Name eq '{name}'"}
                response = self.api_instance.get_fabric_switch_profile_list(**odata)
            else:
                response = self.api_instance.get_fabric_switch_profile_list()
            result = []
            for item in (response.results if hasattr(response, 'results') else []):
                d = item.to_dict() if hasattr(item, 'to_dict') else item
                result.append({
                    'name': d.get('name'),
                    'moid': d.get('moid'),
                    'organization': d.get('organization', {}).get('name') if isinstance(d.get('organization'), dict) else d.get('organization'),
                    'description': d.get('description'),
                    'others': {'policy_bucket': d.get('policy_bucket')} if 'policy_bucket' in d else {}
                })
            return result
        except intersight.ApiException as e:
            logging.error(f"Error fetching domain profiles: {e}")
            return []
        
    def _is_moid(self, value):
        """Check if a value looks like a MOID (24 character hex string)."""
        return isinstance(value, str) and len(value) == 24 and all(c in '0123456789abcdef' for c in value.lower())

    def _resolve_network_element_reference(self, identifier, switch_id=None):
        """Resolve a Fabric Interconnect name/serial/moid to its MOID."""
        if self._is_moid(identifier):
            return identifier
        try:
            network_instance = network_api.NetworkApi(self.api_client)
            for field in ("Name", "Serial"):
                odata = {"filter": f"{field} eq '{identifier}'"}
                response = network_instance.get_network_element_list(**odata)
                if response.results:
                    return response.results[0].moid
            logging.warning(f"Fabric Interconnect '{identifier}' not found by name or serial")
            return None
        except Exception as e:
            logging.error(f"Error resolving Fabric Interconnect '{identifier}': {e}")
            return None

    def attach_switch_to_profile(self, switch_profile_moid, switch_identifier):
        """Attach a physical Fabric Interconnect to an existing switch profile."""
        try:
            switch_moid = self._resolve_network_element_reference(switch_identifier)
            if not switch_moid:
                return {"error": f"Fabric Interconnect '{switch_identifier}' not found"}

            domain_profile = FabricSwitchProfile()
            domain_profile.assigned_switch = NetworkElementRelationship(
                class_id="mo.MoRef",
                object_type="network.Element",
                moid=switch_moid
            )
            self.api_instance.patch_fabric_switch_profile(
                moid=switch_profile_moid,
                fabric_switch_profile=domain_profile
            )
            logging.info(f"Successfully attached Fabric Interconnect {switch_moid} to Switch Profile: {switch_profile_moid}")
            return True
        except intersight.ApiException as e:
            error_msg = f"Intersight API error attaching switch to Switch Profile '{switch_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error attaching switch to Switch Profile '{switch_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def create_fabric_switch_cluster_profile(self, cluster_profile_data):
        """
        Create a fabric switch cluster profile (required for domain profiles).
        
        Args:
            cluster_profile_data (dict): Cluster profile data containing:
                - name: Cluster profile name
                - description: Description (optional)
                - organization: Organization name or MOID
        
        Returns:
            object or dict: Cluster profile object if successful, error dict if failed
        """
        try:
            # Validate required fields
            if not isinstance(cluster_profile_data, dict):
                error_msg = f"Invalid cluster_profile_data type: expected dict, got {type(cluster_profile_data)}"
                logging.error(error_msg)
                return {"error": error_msg}

            name = cluster_profile_data.get('name')
            if not name:
                error_msg = "Cluster profile name is required"
                logging.error(error_msg)
                return {"error": error_msg}

            # Get organization
            organization_name = cluster_profile_data.get('organization', 'default')
            if self._is_moid(organization_name):
                organization = OrganizationOrganizationRelationship(
                    class_id="mo.MoRef",
                    object_type="organization.Organization",
                    moid=organization_name
                )
            else:
                organization = self.get_organization(organization_name)
            
            if not organization:
                error_msg = f"Failed to get organization: {organization_name}"
                logging.error(error_msg)
                return {"error": error_msg}

            # Create switch cluster profile
            fabric_switch_cluster_profile = FabricSwitchClusterProfile(
                name=name,
                description=cluster_profile_data.get('description', ''),
                organization=organization
            )
            
            cluster_profile = self._create_cluster_with_retry(fabric_switch_cluster_profile, name)
            logging.info(f"Successfully created Fabric Switch Cluster Profile: {name}")
            return cluster_profile
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error creating Fabric Switch Cluster Profile '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error creating Fabric Switch Cluster Profile '{name}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def create_cluster_profile_reference(self, cluster_profile):
        """
        Create a reference to a switch cluster profile.
        
        Args:
            cluster_profile: Cluster profile object with moid
        
        Returns:
            FabricSwitchClusterProfileRelationship: Reference object
        """
        try:
            organization = self.get_organization()
            profile_ref = FabricSwitchClusterProfileRelationship(
                moid=cluster_profile.moid,
                object_type="fabric.SwitchClusterProfile",
                class_id="mo.MoRef",
                organization=organization
            )
            return profile_ref
        except Exception as e:
            logging.error(f"Error creating cluster profile reference: {e}")
            return None

    def attach_policies_to_domain_profile(self, domain_profile_moid, policy_mapping):
        """
        Attach policies to an existing domain profile.
        
        Args:
            domain_profile_moid (str): MOID of the domain profile
            policy_mapping (dict): Dictionary with object_type as key and moid as value
                Example: {"power.Policy": "moid1", "snmp.Policy": "moid2"}
        
        Returns:
            bool or dict: True if successful, error dict if failed
        """
        try:
            policy_bucket = []
            
            for obj_type, moid in policy_mapping.items():
                policy = self.create_policy_reference(moid, obj_type)
                policy_bucket.append(policy)
            
            # Create domain profile instance for update
            domain_profile = FabricSwitchProfile()
            domain_profile.policy_bucket = policy_bucket
            
            # Patch the domain profile with new policies
            api_response = self.api_instance.patch_fabric_switch_profile(
                moid=domain_profile_moid,
                fabric_switch_profile=domain_profile
            )
            
            logging.info(f"Successfully attached policies to Domain Profile: {domain_profile_moid}")
            logging.debug(f"Attached policies: {list(policy_mapping.keys())}")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error attaching policies to Domain Profile '{domain_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error attaching policies to Domain Profile '{domain_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def attach_cluster_to_domain_profile(self, domain_profile_moid, cluster_profile_moid):
        """
        Attach a switch cluster profile to a domain profile.
        
        Args:
            domain_profile_moid (str): MOID of the domain profile
            cluster_profile_moid (str): MOID of the switch cluster profile
        
        Returns:
            bool or dict: True if successful, error dict if failed
        """
        try:
            # Create domain profile instance for update
            domain_profile = FabricSwitchProfile()
            
            # Create cluster profile relationship
            cluster_profile_ref = FabricSwitchClusterProfileRelationship(
                class_id="mo.MoRef",
                object_type="fabric.SwitchClusterProfile",
                moid=cluster_profile_moid
            )
            domain_profile.switch_cluster_profile = cluster_profile_ref
            
            # Patch the domain profile with cluster assignment
            api_response = self.api_instance.patch_fabric_switch_profile(
                moid=domain_profile_moid,
                fabric_switch_profile=domain_profile
            )
            
            logging.info(f"Successfully attached cluster {cluster_profile_moid} to Domain Profile: {domain_profile_moid}")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error attaching cluster to Domain Profile '{domain_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error attaching cluster to Domain Profile '{domain_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def deploy_domain_profile(self, domain_profile_moid):
        """
        Deploy a domain profile (triggers configuration application).
        
        Args:
            domain_profile_moid (str): MOID of the domain profile to deploy
        
        Returns:
            bool or dict: True if successful, error dict if failed
        """
        try:
            # Create domain profile instance for update
            domain_profile = FabricSwitchProfile()
            domain_profile.action = "Deploy"
            
            # Patch the domain profile to trigger deployment
            api_response = self.api_instance.patch_fabric_switch_profile(
                moid=domain_profile_moid,
                fabric_switch_profile=domain_profile
            )
            
            logging.info(f"Successfully initiated deployment of Domain Profile: {domain_profile_moid}")
            logging.debug(f"Deployment response: {api_response}")
            return True
            
        except intersight.ApiException as e:
            error_msg = f"Intersight API error deploying Domain Profile '{domain_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}
        except Exception as e:
            error_msg = f"Unexpected error deploying Domain Profile '{domain_profile_moid}': {e}"
            logging.error(error_msg)
            return {"error": error_msg, "details": str(e)}

    def create_domain_profile_with_cluster(self, profile_data):
        """
        Create a complete domain profile with switch cluster profile.
        This method is now deprecated since create_domain_profile automatically handles cluster creation.
        
        Args:
            profile_data (dict): Complete profile data including cluster configuration
        
        Returns:
            dict: Dictionary with cluster_profile and domain_profile objects, or error dict
        """
        logging.warning("create_domain_profile_with_cluster is deprecated. Use create_domain_profile instead.")
        
        # Simply call the main create_domain_profile method which now handles cluster creation
        domain_profile = self.create_domain_profile(profile_data)
        
        if isinstance(domain_profile, dict) and 'error' in domain_profile:
            return domain_profile
        
        # Try to get the cluster profile MOID from the created domain profile
        cluster_moid = None
        if hasattr(domain_profile, 'switch_cluster_profile') and domain_profile.switch_cluster_profile:
            cluster_moid = domain_profile.switch_cluster_profile.moid
        
        return {
            "domain_profile": domain_profile,
            "cluster_profile_moid": cluster_moid
        }

    def _resolve_cluster_profile_reference(self, cluster_name):
        """
        Resolve a cluster profile name to its MOID.
        
        Args:
            cluster_name (str): Name of the cluster profile
            
        Returns:
            str or None: MOID of the cluster profile, or None if not found
        """
        try:
            # Query for cluster profile by name
            filter_query = f"Name eq '{cluster_name}'"
            cluster_response = self.api_instance.get_fabric_switch_cluster_profile_list(filter=filter_query)
            
            if cluster_response.results and len(cluster_response.results) > 0:
                return cluster_response.results[0].moid
            else:
                logging.warning(f"Cluster profile '{cluster_name}' not found")
                return None
                
        except AttributeError as e:
            logging.error(f"API method not available for cluster profile lookup: {e}")
            return None
        except Exception as e:
            logging.error(f"Error resolving cluster profile reference for '{cluster_name}': {e}")
            return None

    def _validate_cluster_profile_moid(self, moid):
        """
        Validate that a MOID actually corresponds to a switch cluster profile.
        
        Args:
            moid (str): MOID to validate
            
        Returns:
            str or None: MOID if valid cluster profile, None otherwise
        """
        try:
            if not self._is_moid(moid):
                logging.warning(f"'{moid}' is not a valid MOID format")
                return None
                
            # Try to fetch the cluster profile by MOID
            cluster_response = self.api_instance.get_fabric_switch_cluster_profile_by_moid(moid=moid)
            
            if cluster_response and hasattr(cluster_response, 'moid'):
                logging.debug(f"Validated cluster profile MOID: {moid}")
                return moid
            else:
                logging.warning(f"MOID '{moid}' does not correspond to a valid cluster profile")
                return None
                
        except intersight.ApiException as e:
            if e.status == 404:
                logging.warning(f"Cluster profile with MOID '{moid}' not found")
            else:
                logging.error(f"API error validating cluster profile MOID '{moid}': {e}")
            return None
        except Exception as e:
            logging.error(f"Error validating cluster profile MOID '{moid}': {e}")
            return None

    def _create_with_retry(self, domain_profile, name, max_retries=3, base_delay=2):
        """
        Create domain profile with retry logic for handling timeouts and transient errors.
        
        Args:
            domain_profile: FabricSwitchProfile object to create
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
                    logging.info(f"Retrying domain profile creation for '{name}' in {delay:.2f} seconds (attempt {attempt + 1}/{max_retries + 1})")
                    time.sleep(delay)
                
                api_response = self.api_instance.create_fabric_switch_profile(domain_profile)
                
                if attempt > 0:
                    logging.info(f"Domain profile '{name}' created successfully on attempt {attempt + 1}")
                
                return api_response
                
            except intersight.ApiException as e:
                last_exception = e
                
                # Log detailed error information
                error_details = f"Status: {e.status}, Reason: {e.reason}"
                if hasattr(e, 'body') and e.body:
                    error_details += f", Body: {e.body}"
                if hasattr(e, 'headers') and e.headers:
                    error_details += f", Headers: {e.headers}"
                
                logging.error(f"API Exception creating domain profile '{name}': {error_details}")
                
                # Check if this is a retryable error
                if self._is_retryable_error(e):
                    if attempt < max_retries:
                        logging.warning(f"Retryable error creating domain profile '{name}' (attempt {attempt + 1}/{max_retries + 1}): {e.status} - {e.reason}")
                        continue
                    else:
                        logging.error(f"All retry attempts failed for domain profile '{name}'. Last error: {e.status} - {e.reason}")
                else:
                    # Non-retryable error, fail immediately
                    logging.error(f"Non-retryable error creating domain profile '{name}': {e.status} - {e.reason}")
                    break
            except Exception as e:
                last_exception = e
                logging.error(f"Unexpected error creating domain profile '{name}': {e}")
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

    def _create_cluster_with_retry(self, fabric_switch_cluster_profile, name, max_retries=3, base_delay=2):
        """
        Create fabric switch cluster profile with retry logic for handling timeouts and transient errors.
        
        Args:
            fabric_switch_cluster_profile: FabricSwitchClusterProfile object to create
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
                    logging.info(f"Retrying cluster profile creation for '{name}' in {delay:.2f} seconds (attempt {attempt + 1}/{max_retries + 1})")
                    time.sleep(delay)
                
                api_response = self.api_instance.create_fabric_switch_cluster_profile(fabric_switch_cluster_profile)
                
                if attempt > 0:
                    logging.info(f"Cluster profile '{name}' created successfully on attempt {attempt + 1}")
                
                return api_response
                
            except intersight.ApiException as e:
                last_exception = e
                
                # Check if this is a retryable error
                if self._is_retryable_error(e):
                    if attempt < max_retries:
                        logging.warning(f"Retryable error creating cluster profile '{name}' (attempt {attempt + 1}/{max_retries + 1}): {e.status} - {e.reason}")
                        continue
                    else:
                        logging.error(f"All retry attempts failed for cluster profile '{name}'. Last error: {e.status} - {e.reason}")
                else:
                    # Non-retryable error, fail immediately
                    logging.error(f"Non-retryable error creating cluster profile '{name}': {e.status} - {e.reason}")
                    break
            except Exception as e:
                last_exception = e
                logging.error(f"Unexpected error creating cluster profile '{name}': {e}")
                break
        
        # If we get here, all retries failed
        raise last_exception


