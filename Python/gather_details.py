import logging
import os
import json

try:
    from .intersight_base import IntersightBase, load_config, populate_org_cache
    from .isight_pools import IntersightPools
    from .isight_policies import IntersightPolicies
    from .isight_templates import IntersightTemplates
    from .isight_profiles import IntersightProfiles
except ImportError:
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from Python.intersight_base import IntersightBase, load_config
    from Python.isight_pools import IntersightPools
    from Python.isight_policies import IntersightPolicies
    from Python.isight_templates import IntersightTemplates
    from Python.isight_profiles import IntersightProfiles

class IsightGatherDetails(IntersightBase):
    def __init__(self):
        super().__init__()
        self.inventory = {
            "organizations": [],
            "compute": [],
            "domains": [],
            "pools": {
                "ip_pools": [],
                "mac_pools": [],
                "uuid_pools": [],
                "fc_pools": []
            },
            "policies": {},
            "templates": {},
            "profiles": {}
        }

    def run(self):
        logging.info("Starting Intersight data gathering...")
        try:
            self.generate_inventory()
            logging.info("Completed gathering Intersight details!")
            return {"status": "completed"}
        except Exception as e:
            logging.error(f"Error in IsightGatherDetails: {e}", exc_info=True)
            return {"status": "failed", "error": str(e)}

    def get_org_list(self):
        from intersight.api import organization_api
        api_instance = organization_api.OrganizationApi(self.client)
        try:
            orgs = self.make_api_call(
                api_instance.get_organization_organization_list,
                expand="ResourceGroups",
                timeout=10
            )
            self._save_to_file(orgs.to_dict(), "organizations.json")
            orgs_list = [{"name": org.name, "id": org.moid, "resourceGroups": [{'name': rg.name, 'id': rg.moid} for rg in org.resource_groups]} for org in orgs.results]
            populate_org_cache(orgs_list)
            logging.info(f"Found {len(orgs_list)} organizations.")
            self.get_resource_groups()
            return orgs_list

        except Exception as e:
            logging.error(f"Error fetching organizations: {e}")
            return None

    def get_resource_groups(self):
        from intersight.api import resource_api
        resource_instance = resource_api.ResourceApi(self.client)
        try:
            query_filter = "not startsWith(Name,'License')"
            api_response = self.make_api_call(
                resource_instance.get_resource_group_list,
                filter=query_filter,
                timeout=10
            )
            resource_groups = [result.to_dict() for result in api_response.results]
            self._save_to_file(resource_groups, "resource_groups.json")
            logging.info(f"Found {len(resource_groups)} resource groups.")
        except Exception as e:
            logging.error(f"Error fetching resource groups: {e}")

    def get_all_fis(self):
        from intersight.api import network_api
        network_instance = network_api.NetworkApi(self.client)
        try:
            api_response = self.make_api_call(
                network_instance.get_network_element_summary_list,
                timeout=10
            )
            self._save_to_file(api_response.to_dict(), "fis.json")
            logging.info("Gathered all Fabric Interconnects.")
        except Exception as e:
            logging.error(f"Error fetching fabric interconnect list: {e}")

    def get_all_compute(self):
        from intersight.api import compute_api
        compute_instance = compute_api.ComputeApi(self.client)
        try:
            api_response = self.make_api_call(
                compute_instance.get_compute_physical_summary_list,
                expand="EquipmentChassis,Ancestors,RegisteredDevice",
                timeout=10
            )
            self._save_to_file(api_response.to_dict(), "compute.json")
            logging.info("Gathered all Physical Compute.")
        except Exception as e:
            logging.error(f"Error fetching compute list: {e}")

    def get_all_chassis(self):
        from intersight.api import equipment_api
        equipment_instance = equipment_api.EquipmentApi(self.client)
        try:
            chassis_response = self.make_api_call(
                equipment_instance.get_equipment_chassis_list,
                timeout=10
            )
            chassis_list = []
            for chassis in chassis_response.results:
                chassis_data = chassis.to_dict()
                expanded_modules = []
                for module in chassis_data.get("expander_modules", []):
                    try:
                        module_details = self.make_api_call(
                            equipment_instance.get_equipment_expander_module_by_moid,
                            module["moid"],
                            timeout=5
                        )
                        expanded_modules.append(module_details.to_dict())
                    except Exception as e:
                        logging.error(f"Error fetching details for expander module {module['moid']}: {e}")
                chassis_data["expanded_expander_modules"] = expanded_modules
                chassis_list.append(chassis_data)
            self._save_to_file(chassis_list, "chassis.json")
            logging.info("Gathered all Chassis.")
        except Exception as e:
            logging.error(f"Error fetching chassis list: {e}")

    
    def get_graphics_components(self, server_moid):
        """
        Gather GPU/graphics card and controller details for a given server Moid using graphics_api.
        """
        from intersight.api import graphics_api
        graphics_instance = graphics_api.GraphicsApi(self.client)
        filter_str = f"(Ancestors/any(t:t/Moid eq '{server_moid}'))"
        gpus = []
        controllers = []
        try:
            # Get graphics cards (GPUs)
            card_results = self.make_api_call(
                graphics_instance.get_graphics_card_list,
                filter=filter_str,
                top=1000,
                timeout=5
            )
            for card in card_results.results:
                card_dict = card.to_dict() if hasattr(card, 'to_dict') else card
                gpus.append({
                    'GPU ID': card_dict.get('gpu_id', ''),
                    'Description': card_dict.get('description', ''),
                    'SlotId': card_dict.get('pci_slot', ''),
                })
        except Exception as e:
            logging.error(f"Error fetching graphics cards for {server_moid}: {e}")
        
        return {
            'Graphics Cards': gpus,
        }

    def get_processor_components(self, server_moid):
        """
        Gather processor details for a given server Moid using compute_api.
        """
        from intersight.api import compute_api
        processor_instance = compute_api.ComputeApi(self.client)
        filter_str = f"(Ancestors/any(t:t/Moid eq '{server_moid}'))"
        processors = []
        try:
            # Get processors
            processor_results = self.make_api_call(
                processor_instance.get_processor_unit_list,
                filter=filter_str,
                top=1000,
                timeout=5
            )
            for processor in processor_results.results:
                processor_dict = processor.to_dict() if hasattr(processor, 'to_dict') else processor
                processors.append({
                    'Processor ID': processor_dict.get('processor_id', ''),
                    'Description': processor_dict.get('description', ''),
                    'SocketId': processor_dict.get('socket_id', ''),
                })
        except Exception as e:
            logging.error(f"Error fetching processors for {server_moid}: {e}")
        
        return {
            'Processors': processors,
        }

    def get_service_profile_templates_summary(self):
        """
        Gather all UCS Server Profile Templates and return summary info (name, type, org).
        """
        from intersight.api import server_api
        server_instance = server_api.ServerApi(self.client)
        try:
            templates = self.make_api_call(
                server_instance.get_server_profile_template_list,
                top=1000,
                timeout=10
            )
            summaries = []
            for template in templates.results:
                t = template.to_dict() if hasattr(template, 'to_dict') else template
                name = t.get('name') or t.get('Name') or ''
                org = ''
                if 'organization' in t and isinstance(t['organization'], dict):
                    org = t['organization'].get('name') or t['organization'].get('moid') or ''
                elif 'Organization' in t and isinstance(t['Organization'], dict):
                    org = t['Organization'].get('name') or t['Organization'].get('moid') or ''
                summaries.append({
                    'name': name,
                    'type': 'Service Profile Template',
                    'org': org
                })
            return summaries
        except Exception as e:
            logging.error(f"Error fetching Service Profile Templates: {e}")
            return []

    
    def generate_inventory(self):
        config = load_config()

        if config.get("fetch_organizations", True):
            self.inventory["organizations"] = self.orgs = self.get_org_list()
        else:
            self.orgs = []
            logging.info("Skipping organizations fetch (fetch_organizations is false).")

        if config.get("fetch_compute_resources", True):
            logging.info("Getting all Compute...")
            self.get_all_compute()
            compute_data = self._load_from_file("compute.json")
            servers = compute_data.get("results", [])
            logging.info("Getting all Chassis...")
            self.get_all_chassis()
        else:
            servers = []
            logging.info("Skipping compute/chassis fetch (fetch_compute_resources is false).")

        if config.get("fetch_domains", True):
            logging.info("Getting all Fabric Interconnects...")
            self.get_all_fis()
            fis_data = self._load_from_file("fis.json")
            fis = {fi["device_mo_id"]: fi for fi in fis_data.get("results", [])}
            logging.info("Getting all UCS Domains...")
            self.inventory["domains"] = self.get_all_domains()
        else:
            fis = {}
            self.inventory["domains"] = []
            logging.info("Skipping domains/Fabric Interconnect fetch (fetch_domains is false).")
        server_inventory = []
        # Filter servers for management_mode: Intersight or IntersightStandalone
        filtered_servers = [
            server for server in servers
            if server.get("management_mode") in ["Intersight", "IntersightStandalone"]
        ]
        
        # Get domains data for cross-referencing
        domains_data = self.inventory["domains"]
        
        # capability_instance = capability_api.CapabilityApi(self.client)
        for server in filtered_servers:
            org_moid = None
            org_name = None
            for res in server.get("permission_resources", []):
                if res.get("object_type") == "organization.Organization":
                    org_moid = res.get("moid")
                    break
            # Lookup the org name from self.orgs
            if org_moid and self.orgs:
                for org in self.orgs:
                    if org.get("id") == org_moid:
                        org_name = org.get("name")
                        break
            server_entry = {
                "organization_moid": org_moid,
                "organization": org_name,
                "server_moid": server.get("moid"),
                "server_name": server.get("name"),
                "server_model": server.get("model"),
                "server_firmware": server.get("firmware"),
                "server_memory": server.get("total_memory"),
                "server_type": "Blade" if server.get("platform_type") == "IMCBlade" else "Rack",
                "server_mode": server.get("management_mode"),
                "chassis_moid": None,
                "chassis_name": None,
                "chassis_model": None,
                "fi_name": None,
                "fi_model": None,
                "fi_moid": None,
                "domain_info": "",
                "available_switch_ids": [],
                
            }
            # Populate chassis details for Blade servers
            if server_entry["server_type"] == "Blade":
                if "equipment_chassis" in server and server["equipment_chassis"]:
                    server_entry["chassis_moid"] = server["equipment_chassis"]["moid"]
                    server_entry["chassis_name"] = server["equipment_chassis"].get("name")
                    server_entry["chassis_model"] = server["equipment_chassis"].get("model")
                    # Check if chassis is connected to an FI
                    if "registered_device" in server["equipment_chassis"] and server["equipment_chassis"]["registered_device"].get("moid") in fis:
                        fi_moid = server["equipment_chassis"]["registered_device"].get("moid")
                        server_entry["fi_moid"] = fi_moid
                        server_entry["fi_name"] = fis[fi_moid].get("name")
                        server_entry["fi_model"] = fis[fi_moid].get("model")
            else:
                # Populate FI details for Rack servers
                if "registered_device" in server and server["registered_device"].get("parent_connection"):
                    fi_moid = server["registered_device"]["parent_connection"].get("moid")
                    server_entry["fi_moid"] = fi_moid
                    server_entry["fi_name"] = fis.get(fi_moid, {}).get("name")
                    server_entry["fi_model"] = fis.get(fi_moid, {}).get("model")
            
            # Add graphics card/controller details
            if config.get("fetch_graphics_cards", True):
                graphics = self.get_graphics_components(server_entry["server_moid"])
                server_entry.update(graphics)
            else:
                server_entry["Graphics Cards"] = []
            
            # Add domain and switch ID information
            server_entry.update(self._get_server_domain_info(server_entry, domains_data))
            
            server_inventory.append(server_entry)
        self.inventory["compute"] = server_inventory
        if config.get("fetch_pools", True):
            logging.info("Gathering Pools...")
            self.inventory["pools"] = IntersightPools().get_all_pools()
        else:
            logging.info("Skipping pools fetch (fetch_pools is false).")

        policies = {}
        policies_instance = IntersightPolicies()
        if config.get("fetch_chassis_policies", True):
            logging.info("Fetching Chassis Policies...")
            policies.update(policies_instance.get_all_policies(section="chassis") or {})
        else:
            logging.info("Skipping chassis policies fetch (fetch_chassis_policies is false).")
        if config.get("fetch_domain_policies", True):
            logging.info("Fetching Domain Policies...")
            policies.update(policies_instance.get_all_policies(section="domain") or {})
        else:
            logging.info("Skipping domain policies fetch (fetch_domain_policies is false).")
        if config.get("fetch_server_policies", True):
            logging.info("Fetching Server Policies...")
            policies.update(policies_instance.get_all_policies(section="server") or {})
        else:
            logging.info("Skipping server policies fetch (fetch_server_policies is false).")
        self.inventory["policies"] = policies

        templates = {}
        templates_instance = IntersightTemplates()
        if config.get("fetch_chassis_templates", True):
            logging.info("Fetching Chassis Templates...")
            templates.update(templates_instance.get_all_templates(section="chassis") or {})
        else:
            logging.info("Skipping chassis templates fetch (fetch_chassis_templates is false).")
        if config.get("fetch_domain_templates", True):
            logging.info("Fetching Domain Templates...")
            templates.update(templates_instance.get_all_templates(section="domain") or {})
        else:
            logging.info("Skipping domain templates fetch (fetch_domain_templates is false).")
        if config.get("fetch_server_templates", True):
            logging.info("Fetching Server Templates...")
            templates.update(templates_instance.get_all_templates(section="server") or {})
        else:
            logging.info("Skipping server templates fetch (fetch_server_templates is false).")
        self.inventory["templates"] = templates

        profiles = {}
        profiles_instance = IntersightProfiles()
        if config.get("fetch_chassis_profiles", True):
            logging.info("Fetching Chassis Profiles...")
            profiles.update(profiles_instance.get_all_profiles(section="chassis") or {})
        else:
            logging.info("Skipping chassis profiles fetch (fetch_chassis_profiles is false).")
        if config.get("fetch_domain_profiles", True):
            logging.info("Fetching Domain Profiles...")
            profiles.update(profiles_instance.get_all_profiles(section="domain") or {})
        else:
            logging.info("Skipping domain profiles fetch (fetch_domain_profiles is false).")
        if config.get("fetch_server_profiles", True):
            logging.info("Fetching Server Profiles...")
            profiles.update(profiles_instance.get_all_profiles(section="server") or {})
        else:
            logging.info("Skipping server profiles fetch (fetch_server_profiles is false).")
        self.inventory["profiles"] = profiles

        self.inventory["node_profile_mapping"] = self.build_node_profile_mapping()
        self._save_to_file(self.inventory, "inventory.json")
        logging.info(f"Intersight inventory saved to {os.path.join(self.inventory_dir, 'inventory.json')}")

    def build_node_profile_mapping(self):
        """
        Enrich node_profile_mapping from config.json with live profile and
        server/chassis/FI data from the already-fetched inventory.
        """
        config = load_config()
        node_mapping = config.get("node_profile_mapping", {})
        if not node_mapping:
            return {}

        # Index fetched server profiles by name
        profile_by_name = {
            p["name"]: p
            for p in self.inventory.get("profiles", {}).get("server", [])
            if p.get("name")
        }
        # Index compute by moid and by name/serial for flexible lookup
        compute_by_moid = {s["server_moid"]: s for s in self.inventory.get("compute", []) if s.get("server_moid")}
        compute_by_name = {s["server_name"]: s for s in self.inventory.get("compute", []) if s.get("server_name")}

        result = {}
        for node, mapping in node_mapping.items():
            profile_name = mapping.get("profile", "")
            server_identifier = mapping.get("server", "")

            profile = profile_by_name.get(profile_name, {})
            assigned_moid = profile.get("assigned_server_moid")

            # Resolve physical server: prefer assigned from profile, fall back to config field
            server = None
            if assigned_moid:
                server = compute_by_moid.get(assigned_moid)
            if not server and server_identifier:
                server = compute_by_moid.get(server_identifier) or compute_by_name.get(server_identifier)

            result[node] = {
                "profile":            profile_name,
                "profile_moid":       profile.get("moid"),
                "organization":       profile.get("organization"),
                "server_serial":      server_identifier,
                "server_name":        server.get("server_name")  if server else None,
                "server_moid":        server.get("server_moid")  if server else assigned_moid,
                "server_model":       server.get("server_model") if server else None,
                "server_type":        server.get("server_type")  if server else None,
                "server_mode":        server.get("server_mode")  if server else None,
                "chassis_name":       server.get("chassis_name") if server else None,
                "chassis_model":      server.get("chassis_model") if server else None,
                "fi_name":            server.get("fi_name")       if server else None,
                "fi_model":           server.get("fi_model")      if server else None,
                "domain_info":        server.get("domain_info")   if server else None,
            }
            if server:
                logging.info(f"node_profile_mapping: {node} → profile={profile_name}, server={server.get('server_name')}")
            else:
                logging.info(f"node_profile_mapping: {node} → profile={profile_name}, server not yet assigned")

        return result


    def get_all_domains(self):
        """
        Get all UCS domains (fabric switch cluster profiles) with their associated
        Fabric Interconnects and switch profiles.
        """
        from intersight.api import fabric_api
        fabric_instance = fabric_api.FabricApi(self.client)
        domains_info = []
        
        try:
            # Get all fabric switch cluster profiles (domains)
            cluster_response = self.make_api_call(
                fabric_instance.get_fabric_switch_cluster_profile_list,
                expand="SwitchProfiles,Organization",
                timeout=10
            )
            
            for cluster in cluster_response.results:
                cluster_dict = cluster.to_dict()
                domain_info = {
                    "domain_name": cluster_dict.get("name", ""),
                    "domain_moid": cluster_dict.get("moid", ""),
                    "description": cluster_dict.get("description", ""),
                    "organization": cluster_dict.get("organization", {}).get("name", "") if cluster_dict.get("organization") else "",
                    "organization_moid": cluster_dict.get("organization", {}).get("moid", "") if cluster_dict.get("organization") else "",
                    "fabric_interconnects": []
                }
                
                # Get switch profiles (FIs) associated with this domain
                switch_profiles = cluster_dict.get("switch_profiles", [])
                for switch_profile_ref in switch_profiles:
                    try:
                        # Get detailed switch profile information
                        switch_profile = self.make_api_call(
                            fabric_instance.get_fabric_switch_profile_by_moid,
                            switch_profile_ref.get("moid"),
                            timeout=5
                        )
                        switch_dict = switch_profile.to_dict()
                        
                        # Get the actual FI device information
                        assigned_switch = switch_dict.get("assigned_switch", {})
                        
                        fi_info = {
                            "switch_profile_name": switch_dict.get("name", ""),
                            "switch_profile_moid": switch_dict.get("moid", ""),
                            "switch_id": switch_dict.get("switch_id", ""),  # A or B
                            "description": switch_dict.get("description", ""),
                            "fi_name": assigned_switch.get("name", "") if assigned_switch else "",
                            "fi_model": assigned_switch.get("model", "") if assigned_switch else "",
                            "fi_moid": assigned_switch.get("moid", "") if assigned_switch else "",
                            "fi_serial": assigned_switch.get("serial", "") if assigned_switch else "",
                        }
                        
                        domain_info["fabric_interconnects"].append(fi_info)
                        
                    except Exception as e:
                        logging.error(f"Error fetching switch profile details for {switch_profile_ref.get('moid')}: {e}")
                        continue
                
                domains_info.append(domain_info)
                
            self._save_to_file(domains_info, "domains.json")
            logging.info(
                f"Found {len(domains_info)} UCS domains with "
                f"{sum(len(d['fabric_interconnects']) for d in domains_info)} fabric interconnects."
            )
            return domains_info
            
        except Exception as e:
            logging.error(f"Error fetching UCS domains: {e}")
            return []
    
    def _get_server_domain_info(self, server_entry, domains_data):
        """
        Get domain and switch ID information for a server based on its FI connection.
        
        Args:
            server_entry (dict): Server information
            domains_data (list): List of domain information
        
        Returns:
            dict: Domain information to be added to server entry
        """
        domain_info = ""
        available_switch_ids = []
        
        server_fi_name = server_entry.get("fi_name")
        server_org_moid = server_entry.get("organization_moid")
        
        if not server_fi_name:
            return {
                "domain_info": "No FI connection",
                "available_switch_ids": []
            }
        
        # Extract domain name from FI name (e.g., "FI-IMM FI-A" -> "FI-IMM")
        # This handles patterns like "FI-IMM FI-A", "FI4 FI-A", etc.
        domain_name_from_fi = server_fi_name.replace(" FI-A", "").replace(" FI-B", "")
        
        # Find the specific domain that matches the FI name pattern
        server_domain = None
        for domain in domains_data:
            # Check if domain is in same organization (if specified)
            if server_org_moid and domain.get("organization_moid"):
                if domain["organization_moid"] != server_org_moid:
                    continue
            
            domain_name = domain.get("domain_name", "")
            
            # Check if domain name matches the FI name pattern
            # E.g., "GES-IMM" domain should match "FI-IMM FI-A" server FI
            if (domain_name.replace("GES-", "FI-") == domain_name_from_fi or 
                domain_name == domain_name_from_fi or
                domain_name.replace("-", "") in domain_name_from_fi.replace("-", "")):
                server_domain = domain
                break
        
        if server_domain:
            # Get the domain name and available switch IDs from this specific domain
            domain_info = server_domain.get("domain_name", "Unknown")
            switch_ids_set = set()
            
            for fi in server_domain.get("fabric_interconnects", []):
                switch_id = fi.get("switch_id", "")
                if switch_id:
                    switch_ids_set.add(switch_id)
            
            available_switch_ids = sorted(list(switch_ids_set))
        else:
            # If no specific domain found, fall back to organization-wide switch IDs
            switch_ids_set = set()
            for domain in domains_data:
                if server_org_moid and domain.get("organization_moid") == server_org_moid:
                    for fi in domain.get("fabric_interconnects", []):
                        switch_id = fi.get("switch_id", "")
                        if switch_id:
                            switch_ids_set.add(switch_id)
            
            available_switch_ids = sorted(list(switch_ids_set))
            domain_info = f"Domain not matched ({domain_name_from_fi})"
        
        return {
            "domain_info": domain_info,
            "available_switch_ids": available_switch_ids
        }


if __name__ == "__main__":
    import argparse
    import sys

    logging.basicConfig(
        level=logging.DEBUG,  # effective level set below from config.json
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    parser = argparse.ArgumentParser(description="Gather Intersight inventory details.")
    parser.add_argument("-config", "--config", dest="config", default=None,
                        help="Path to the config JSON file (default: config.json in the repo root)")
    args = parser.parse_args()
    if args.config:
        from .intersight_base import set_config_file
        set_config_file(args.config)

    try:
        _cfg = load_config()
        logging.getLogger().setLevel(getattr(logging, _cfg.get("log_level", "INFO").upper(), logging.INFO))
    except Exception:
        pass

    gatherer = IsightGatherDetails()
    result = gatherer.run()
    sys.exit(0 if result["status"] == "completed" else 1)