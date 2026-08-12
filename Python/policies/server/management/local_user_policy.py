from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.iam_end_point_user_policy import IamEndPointUserPolicy
from intersight.model.iam_end_point_password_properties import IamEndPointPasswordProperties
from intersight.model.iam_end_point_user_policy import IamEndPointUserPolicy
from intersight.model.iam_end_point_user_policy_relationship import IamEndPointUserPolicyRelationship
from intersight.model.iam_end_point_password_properties import IamEndPointPasswordProperties
from intersight.model.iam_end_point_user_role import IamEndPointUserRole
from intersight.model.iam_end_point_role_relationship import IamEndPointRoleRelationship
from intersight.model.iam_end_point_user import IamEndPointUser
from intersight.model.iam_end_point_user_relationship import IamEndPointUserRelationship
from intersight.api import iam_api, organization_api
from ....defaults import DefaultsLoader
import intersight
import logging
import sys

class LocalUserPolicy:
    def __init__(self, client):
        self.api_instance = iam_api.IamApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)


    def get_organization(self,organization_name = 'default',moid=None):
        if moid:
            return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                        object_type="organization.Organization",
                                                        moid=moid)
        odata = {"filter":f"Name eq {organization_name}"}
        organizations = self.organization_instance.get_organization_organization_list(**odata)
        if organizations.results and len(organizations.results) > 0:
            moid = organizations.results[0].moid
        else:
            logging.error("No organization was found with given name")
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=moid)


    def get_local_user_policy_default_values(self):
        defaults = DefaultsLoader.get_defaults('policies', 'localuserpolicy')
        if defaults and "others" in defaults:
            return defaults["others"]
        return {}

    

    def get_local_user_policy(self, policy_name):
        odata = {"filter": f"Name eq '{policy_name}'"}
        policies = self.api_instance.get_iam_end_point_user_policy_list(**odata)
        if policies.results and len(policies.results) > 0:
            p = policies.results[0]
            return {
                "name": p.name,
                "moid": p.moid,
                "description": p.description,
                "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                "organization_moid": p.organization.moid if p.organization else None,
                "others": {
                    "password_properties": getattr(p, 'password_properties', None)
                }
            }
        else:
            logging.error("No Local User Policy was found with given name")
            return None

    def get_all_local_user_policies(self):
        try:
            policies = self.api_instance.get_iam_end_point_user_policy_list()
            logging.debug(f"Fetched {len(policies.results)} Local User Policies.")
            if policies.results and len(policies.results) > 0:
                out = []
                for p in policies.results:
                    # Safely extract password_properties
                    password_props = getattr(p, 'password_properties', None)
                    others_data = {}
                    if password_props:
                        others_data['password_properties'] = {
                            'password_history': getattr(password_props, 'password_history', 5),
                            'enable_password_expiry': getattr(password_props, 'enable_password_expiry', False),
                            'password_expiry_duration': getattr(password_props, 'password_expiry_duration', 90),
                            'enforce_strong_password': getattr(password_props, 'enforce_strong_password', True),
                            'force_send_password': getattr(password_props, 'force_send_password', False)
                        }
                    else:
                        others_data['password_properties'] = {}
                    
                    out.append({
                        "name": p.name,
                        "moid": p.moid,
                        "description": p.description or "",
                        "organization": self.get_org_name_by_moid(p.organization.moid) if p.organization else None,
                        "organization_moid": p.organization.moid if p.organization else None,
                        "others": others_data
                    })
                return out
            else:
                logging.info("No Local User Policies found.")
                return []
        except intersight.ApiException as e:
            logging.error(f"Exception when calling IamApi->get_iam_end_point_user_policy_list: {e}")
            return []

    def update_local_user_policy(self, policy_name, **kwargs):
        policy = self.get_local_user_policy(policy_name)
        if policy:
            moid = policy["moid"]
            obj = self.api_instance.get_iam_end_point_user_policy_by_moid(moid)
            for k, v in kwargs.items():
                if hasattr(obj, k):
                    setattr(obj, k, v)
            try:
                updated_policy = self.api_instance.update_iam_end_point_user_policy(moid, obj)
                logging.info(f"Local User Policy '{policy_name}' updated successfully.")
                return updated_policy
            except intersight.ApiException as e:
                logging.error(f"Exception when calling IamApi->update_iam_end_point_user_policy: {e}")
        else:
            logging.error(f"Local User Policy '{policy_name}' not found.")
            return None

    def delete_local_user_policy(self, policy_name):
        policy = self.get_local_user_policy(policy_name)
        if policy:
            try:
                self.api_instance.delete_iam_end_point_user_policy(policy["moid"])
                logging.info(f"Local User Policy '{policy_name}' deleted successfully.")
            except intersight.ApiException as e:
                logging.error(f"Exception when calling IamApi->delete_iam_end_point_user_policy: {e}")
        else:
            logging.error(f"Local User Policy '{policy_name}' not found.")


    def create_end_point_user_policy(self,policy_dict):
        defaults = self.get_local_user_policy_default_values()
        name = policy_dict.get("name", "Orbis_LocalUserPolicy")
        description = policy_dict.get("description", "Orbis Local User Policy")
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        
        # Handle defaults more explicitly
        default_others = defaults.get('others', {}) if defaults else {}
        others = policy_dict.get('others', default_others)

        # Extract password_properties from the nested structure
        default_password_props = default_others.get('password_properties', {})
        password_properties = others.get('password_properties', default_password_props)
        
        # Add comprehensive logging to debug the input data
        logging.info(f"Creating Local User Policy '{name}' - Input data analysis:")
        logging.info(f"  - Full policy_dict: {policy_dict}")
        logging.info(f"  - defaults: {defaults}")
        logging.info(f"  - default_others: {default_others}")
        logging.info(f"  - default_password_props: {default_password_props}")
        logging.info(f"  - others: {others}")
        logging.info(f"  - password_properties: {password_properties}")
        
        # Create an instance of organization and password policy.
        # Use the defaults from the template as final fallback
        password_property = IamEndPointPasswordProperties(
            class_id="iam.EndPointPasswordProperties",
            password_history=password_properties.get('password_history', default_password_props.get('password_history', 5)),
            enable_password_expiry=password_properties.get('enable_password_expiry', default_password_props.get('enable_password_expiry', False)),
            password_expiry_duration=password_properties.get('password_expiry_duration', default_password_props.get('password_expiry_duration', 90)),
            enforce_strong_password=password_properties.get('enforce_strong_password', default_password_props.get('enforce_strong_password', True)),
            force_send_password=password_properties.get('force_send_password', default_password_props.get('force_send_password', False))
        )

        # Add logging to debug the password properties
        logging.info(f"Creating Local User Policy '{name}' with final password properties:")
        logging.info(f"  - password_history: {password_properties.get('password_history', default_password_props.get('password_history', 5))}")
        logging.info(f"  - enable_password_expiry: {password_properties.get('enable_password_expiry', default_password_props.get('enable_password_expiry', False))}")
        logging.info(f"  - password_expiry_duration: {password_properties.get('password_expiry_duration', default_password_props.get('password_expiry_duration', 90))}")
        logging.info(f"  - enforce_strong_password: {password_properties.get('enforce_strong_password', default_password_props.get('enforce_strong_password', True))}")
        logging.info(f"  - force_send_password: {password_properties.get('force_send_password', default_password_props.get('force_send_password', False))}")
        
        # Log the created password_property object
        logging.info(f"Created password_property object: {password_property}")
        logging.info(f"Password property attributes:")
        for attr in ['password_history', 'enable_password_expiry', 'password_expiry_duration', 'enforce_strong_password', 'force_send_password']:
            if hasattr(password_property, attr):
                value = getattr(password_property, attr)
                logging.info(f"  - {attr}: {value} (type: {type(value)})")
            else:
                logging.warning(f"  - {attr}: NOT FOUND")

        # IamEndPointUserPolicy | The 'iam.EndPointUserPolicy' resource to create.
        user_policy = IamEndPointUserPolicy()

        # Setting all the attributes for user_policy instance.
        user_policy.name = name
        user_policy.description = description
        user_policy.organization = organization
        user_policy.password_properties = password_property
        
        # Create a 'iam.EndPointUserPolicy' resource.
        resp_user_policy = self.api_instance.create_iam_end_point_user_policy(user_policy)
        
        # Log the created policy response
        logging.info(f"Local User Policy created successfully with MOID: {resp_user_policy.moid}")
        if hasattr(resp_user_policy, 'password_properties') and resp_user_policy.password_properties:
            pp = resp_user_policy.password_properties
            logging.info(f"Created policy password properties:")
            for attr in ['password_history', 'enable_password_expiry', 'password_expiry_duration', 'enforce_strong_password', 'force_send_password']:
                if hasattr(pp, attr):
                    value = getattr(pp, attr)
                    logging.info(f"  - {attr}: {value}")
                else:
                    logging.warning(f"  - {attr}: NOT FOUND in response")
        else:
            logging.warning("No password_properties found in the API response")
        
        return IamEndPointUserPolicyRelationship(class_id="mo.MoRef",
                                                object_type="iam.EndPointUserPolicy",
                                                moid=resp_user_policy.moid)
    
    def create_iam_endpoint_role_ref(self):
        """
        Create an IAM endpoint role reference.
        Searches for admin-type roles, preferring 'Account Administrator' with IMC platform.
        """
        logging.info("Creating IAM EndPoint Role Reference")
        
        try:
            # Fetch all roles without filters for better reliability
            # Use skip_deserialization to avoid enum validation issues
            from intersight.api import iam_api
            api_client = iam_api.IamApi(self.api_instance.api_client)
            
            # Try different approaches to get roles
            role_list = None
            
            # Method 1: Try with skip_deserialization to avoid enum validation issues
            try:
                response = api_client.get_iam_end_point_role_list(_preload_content=False)
                import json
                response_data = json.loads(response.data.decode('utf-8'))
                
                if 'Results' in response_data:
                    role_list = response_data['Results']
                    logging.info(f"Found {len(role_list)} roles using raw API response")
                
            except Exception as e:
                logging.warning(f"Raw API approach failed: {e}")
            
            # Method 2: Try with filters to get specific roles
            if not role_list:
                try:
                    # Try to get roles with specific filters that might avoid problematic data
                    params = {"filter": "Name sw 'Account' or Name sw 'Admin'"}
                    api_response = self.api_instance.get_iam_end_point_role_list(**params)
                    role_list = []
                    for role in api_response.results:
                        role_list.append({
                            'Name': getattr(role, 'name', ''),
                            'Moid': getattr(role, 'moid', ''),
                            'PlatformType': getattr(role, 'platform_type', ''),
                            'Type': getattr(role, 'type', '')
                        })
                    logging.info(f"Found {len(role_list)} roles using filtered approach")
                
                except Exception as e:
                    logging.warning(f"Filtered API approach failed: {e}")
            
            # Method 3: Fallback - use a known role MOID if available
            if not role_list:
                logging.warning("Could not fetch roles through API. Checking for known role MOIDs...")
                # You can add known working role MOIDs here for your environment
                known_admin_roles = [
                    # Add known MOIDs from your environment if needed
                    # {'Name': 'Account Administrator', 'Moid': 'known_moid_here', 'PlatformType': 'IMC'}
                ]
                
                if known_admin_roles:
                    role_list = known_admin_roles
                    logging.info(f"Using {len(role_list)} known role MOIDs")
                else:
                    logging.error("No roles found and no known role MOIDs configured")
                    return None
            
            if not role_list:
                logging.error("No endpoint roles found through any method")
                return None
            
            # Categorize roles for selection
            account_admin_roles = []
            admin_roles = []
            all_roles = []
            
            for role_data in role_list:
                # Handle both API response objects and dictionary formats
                if isinstance(role_data, dict):
                    role_name = role_data.get('Name', 'Unknown')
                    role_moid = role_data.get('Moid', 'Unknown')
                    platform_type = role_data.get('PlatformType', 'Unknown')
                else:
                    role_name = getattr(role_data, 'name', 'Unknown')
                    role_moid = getattr(role_data, 'moid', 'Unknown')
                    platform_type = getattr(role_data, 'platform_type', 'Unknown')
                
                all_roles.append(f"{role_name} ({platform_type}) [MOID: {role_moid}]")
                
                # Look for Account Administrator roles (exact match)
                if role_name == 'Account Administrator' or 'Account Administrator' in role_name:
                    account_admin_roles.append({
                        'name': role_name,
                        'platform': platform_type,
                        'moid': role_moid
                    })
                    logging.info(f"Found Account Administrator role: {role_name} ({platform_type}) [MOID: {role_moid}]")
                
                # Look for any admin-type roles
                elif 'admin' in role_name.lower():
                    admin_roles.append({
                        'name': role_name,
                        'platform': platform_type,
                        'moid': role_moid
                    })
                    logging.info(f"Found admin-type role: {role_name} ({platform_type}) [MOID: {role_moid}]")
            
            # Selection priority: Account Administrator (IMC) > Account Administrator (any) > Admin (IMC) > Admin (any)
            selected_role = None
            
            # Priority 1: Account Administrator with IMC platform
            for role_info in account_admin_roles:
                if role_info['platform'] == 'IMC':
                    selected_role = role_info
                    logging.info(f"Selected Account Administrator with IMC platform: {role_info['name']}")
                    break
            
            # Priority 2: Any Account Administrator
            if not selected_role and account_admin_roles:
                selected_role = account_admin_roles[0]
                logging.info(f"Selected Account Administrator: {selected_role['name']} ({selected_role['platform']})")
            
            # Priority 3: Admin role with IMC platform
            if not selected_role:
                for role_info in admin_roles:
                    if role_info['platform'] == 'IMC':
                        selected_role = role_info
                        logging.info(f"Selected admin role with IMC platform: {role_info['name']}")
                        break
            
            # Priority 4: Any admin role
            if not selected_role and admin_roles:
                selected_role = admin_roles[0]
                logging.info(f"Selected admin role: {selected_role['name']} ({selected_role['platform']})")
            
            if selected_role:
                logging.info(f"Using role: {selected_role['name']} ({selected_role['platform']}) [MOID: {selected_role['moid']}]")
                return IamEndPointRoleRelationship(
                    class_id="mo.MoRef",
                    object_type="iam.EndPointRole",
                    moid=selected_role['moid']
                )
            else:
                # Log available roles for debugging
                logging.error("No suitable admin role found!")
                logging.error(f"Available roles: {', '.join(all_roles[:10])}{'...' if len(all_roles) > 10 else ''}")
                logging.error("Please ensure 'Account Administrator' or admin-type roles are configured in Intersight")
                return None
                
        except Exception as e:
            logging.error(f"Failed to fetch endpoint roles: {e}")
            return None
    
    def create_endpoint_user(self,policy_dict):
        defaults = self.get_local_user_policy_default_values()
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get('others', defaults.get('others', {}))
        
        # Get username from the local_users structure (matches asbuilt.json format)
        local_users = others.get('local_users', {})
        username = local_users.get('username', others.get('name', "Orbis_LocalUser"))
        
        # Log the username extraction for debugging
        logging.info(f"Creating endpoint user - extracted username: '{username}'")
        logging.debug(f"  - local_users structure: {local_users}")
        logging.debug(f"  - others.get('name'): {others.get('name')}")
        
        # Ensure username is within Intersight limits (16 characters max)
        if len(username) > 16:
            original_username = username
            username = username[:16]
            logging.warning(f"Username truncated to 16 characters: '{original_username}' -> '{username}'")
        
        logging.info(f"Creating endpoint user with final username: '{username}'")
        
        endpoint_user = IamEndPointUser(name=username,
                                        organization=organization)
        api_response = self.api_instance.create_iam_end_point_user(endpoint_user)
        return IamEndPointUserRelationship(class_id="mo.MoRef",
                                        object_type="iam.EndPointUser",
                                        moid=api_response.moid)
    
    def create_end_point_user_role(self,policy_dict):
        defaults = self.get_local_user_policy_default_values()
        organization = self.get_organization(moid=policy_dict.get('organization')) if policy_dict.get('organization') else self.get_organization()
        others = policy_dict.get('others', defaults.get('others', {}))
        
        # Get password from the local_users structure (matches asbuilt.json format)
        local_users = others.get('local_users', {})
        password = local_users.get('password', others.get('password', "admin123"))
        
        # Log the password extraction for debugging (mask the actual password)
        logging.info(f"Creating endpoint user role - extracted password: {'*' * len(password) if password else 'None'}")
        logging.debug(f"  - local_users structure: {local_users}")
        logging.debug(f"  - others.get('password'): {'*' * len(others.get('password', '')) if others.get('password') else 'None'}")
        
        # Create an instance of IamEndPointUserRole
        end_point_user_role = IamEndPointUserRole()
        end_point_user_role.enabled = others.get('enabled', True)
        end_point_user_role.end_point_role = [self.create_iam_endpoint_role_ref()]
        end_point_user_role.password = password
        end_point_user_role.end_point_user_policy = self.create_end_point_user_policy(policy_dict)
        end_point_user_role.end_point_user = self.create_endpoint_user(policy_dict)
        try:
            api_response = self.api_instance.create_iam_end_point_user_role(end_point_user_role)
            logging.debug(f"Created End Point User Role: {api_response.moid}")
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling IamApi->create_iam_end_point_user_role: {e}")
            return e.body