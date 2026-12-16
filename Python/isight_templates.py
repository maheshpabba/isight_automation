from .intersight_base import IntersightBase, load_config, build_payload
from .templates.chassis_profile_template import ChassisProfileTemplateManager
from .templates.server_profile_template import ServerProfileTemplateManager
from .templates.domain_profile_template import DomainProfileTemplateManager
import logging
import re
import traceback


def _template_key(k):
    """'ServerTemplate' → 'server template', 'server_template' → 'server template'."""
    spaced = re.sub(r'(?<!^)(?=[A-Z])', ' ', k).lower().replace('_', ' ')
    return spaced.strip()


_TEMPLATE_CATEGORY_DEPLOY_FLAG = {
    "chassis": "deploy_chassis_templates",
    "domain": "deploy_domain_templates",
    "server": "deploy_server_templates",
}


def _get_template_category(template_type):
    tt = _template_key(template_type)
    if "chassis" in tt:
        return "chassis"
    if "domain" in tt:
        return "domain"
    return "server"


class IntersightTemplates(IntersightBase):
    def __init__(self, deployment=None, endpoint=None):
        super().__init__(deployment, endpoint)

    def __call__(self, queue=None):
        config = load_config()
        if not any(config.get(flag, False) for flag in _TEMPLATE_CATEGORY_DEPLOY_FLAG.values()):
            logging.info("All deploy_*_templates flags are false in config.json — skipping template deployment.")
            return

        templates_config = config.get("intersight_templates", {})
        if not templates_config:
            logging.info("No intersight_templates section found in config.json.")
            return

        logging.info("Starting template deployment...")
        for template_type, template_list in templates_config.items():
            category = _get_template_category(template_type)
            deploy_flag = _TEMPLATE_CATEGORY_DEPLOY_FLAG[category]
            if not config.get(deploy_flag, False):
                logging.info(f"{deploy_flag} is false — skipping {template_type} ({category} template).")
                continue
            for template_data in template_list:
                template_name = template_data.get("name", "Unknown")
                tt = _template_key(template_type)
                try:
                    if "server template" in tt:
                        existing = ServerProfileTemplateManager(self.client).get_server_profile_template_list(name=template_name)
                    elif "domain template" in tt:
                        existing = DomainProfileTemplateManager(self.client).get_domain_profile_template_list(name=template_name)
                    elif "chassis template" in tt:
                        existing = ChassisProfileTemplateManager(self.client).get_chassis_profile_template_list(name=template_name)
                    else:
                        existing = []
                    if existing:
                        logging.info(f"Template '{template_name}' already exists — skipping.")
                        continue
                except Exception as e:
                    logging.debug(f"Template existence check failed for '{template_name}': {e} — proceeding with create")

                template_data = build_payload(template_data, "templates", template_type)
                logging.info(f"Creating {template_type}: {template_name}")
                try:
                    self.create_template(template_type, template_data)
                except Exception as e:
                    logging.error(f"Error creating {template_type} '{template_name}': {e}")
        logging.info("Template deployment completed.")

    def get_all_templates(self, section=None):
        """
        Retrieve all templates from the Intersight API.
        If `section` is given ('chassis', 'domain', or 'server'), only that category is fetched.
        Each category is isolated so a failure in one doesn't lose data already fetched for the
        others, and this never returns None.
        """
        templates = {}
        if not section or section == "chassis":
            try:
                templates["chassis"] = ChassisProfileTemplateManager(self.client).get_chassis_profile_template_list()
            except Exception as e:
                logging.error(f"Error retrieving chassis templates: {e}")
                logging.error(traceback.format_exc())
                templates["chassis"] = []
        if not section or section == "domain":
            try:
                templates["domain"] = DomainProfileTemplateManager(self.client).get_domain_profile_template_list()
            except Exception as e:
                logging.error(f"Error retrieving domain templates: {e}")
                logging.error(traceback.format_exc())
                templates["domain"] = []
        if not section or section == "server":
            try:
                templates["server"] = ServerProfileTemplateManager(self.client).get_server_profile_template_list()
            except Exception as e:
                logging.error(f"Error retrieving server templates: {e}")
                logging.error(traceback.format_exc())
                templates["server"] = []
        return templates

    def create_template(self, template_type, template_data):
        tt = _template_key(template_type)  # e.g. "ServerTemplate" → "server template"
        logging.info(f"Processing template type '{template_type}'...")

        try:
            if "server template" in tt:
                server_template_manager = ServerProfileTemplateManager(self.client)
                response = server_template_manager.create_server_profile_template(template_data)
                if response is True:
                    logging.info(f"Created Server Template: {template_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"Failed to create Server Template: {template_data.get('name', 'Unknown')} — {response}")
            elif "domain template" in tt:
                domain_template_manager = DomainProfileTemplateManager(self.client)
                response = domain_template_manager.create_domain_profile_template(template_data)
                if response is True:
                    logging.info(f"Created Domain Template: {template_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"Failed to create Domain Template: {template_data.get('name', 'Unknown')} — {response}")
            elif "chassis template" in tt:
                chassis_template_manager = ChassisProfileTemplateManager(self.client)
                response = chassis_template_manager.create_chassis_profile_template(template_data)
                if response is True:
                    logging.info(f"Created Chassis Template: {template_data.get('name', 'Unknown')}")
                else:
                    logging.error(f"Failed to create Chassis Template: {template_data.get('name', 'Unknown')} — {response}")
            else:
                logging.error(f"Unknown template type: '{template_type}'")
        except Exception as e:
            logging.error(f"Error creating template '{template_data.get('name', 'Unknown')}': {e}")
            logging.error(traceback.format_exc())

    def delete_template(self, template_type, template_name):
        # Implement delete logic for each template type as needed
        logging.error(f"Delete not implemented for template type: {template_type}")
        return None
