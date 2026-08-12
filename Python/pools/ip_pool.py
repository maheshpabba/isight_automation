from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.ippool_ip_v4_config import IppoolIpV4Config
from intersight.model.ippool_ip_v4_block import IppoolIpV4Block
from intersight.model.ippool_pool import IppoolPool
from intersight.api import ippool_api, organization_api
import intersight
import logging
import sys
from ..defaults import DefaultsLoader

class IPPool:
    def __init__(self,client):
        logging.debug("self.client: %s" % client)
        self.ippool_instance = ippool_api.IppoolApi(client)
        logging.debug("self.ippool_instance: %s" % self.ippool_instance)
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
            print("No organization was found with given name")
            sys.exit(1)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=moid)

    def get_ip_pool(self, pool_name, return_obj=False):
        try:
            odata = {"filter": f"Name eq '{pool_name}'"}
            ip_pools_response = self.ippool_instance.get_ippool_pool_list(**odata)
            if ip_pools_response.results and len(ip_pools_response.results) > 0:
                if return_obj:
                    ip_pool = ip_pools_response.results[0]
                    return {
                        "name": ip_pool.name,
                        "moid": ip_pool.moid,
                        "description": ip_pool.description,
                        "organization": ip_pool.organization.moid if ip_pool.organization else None,
                        "others": {
                            "ipv4_block": [{"_from": b._from, "size": b.size} for b in getattr(ip_pool, "ip_v4_blocks", [])],
                            "ipv4_config": {
                                "gateway": getattr(ip_pool.ip_v4_config, "gateway", None),
                                "netmask": getattr(ip_pool.ip_v4_config, "netmask", None),
                                "primary_dns": getattr(ip_pool.ip_v4_config, "primary_dns", None),
                                "secondary_dns": getattr(ip_pool.ip_v4_config, "secondary_dns", None)
                            } if getattr(ip_pool, "ip_v4_config", None) else {}
                        }
                    }
                return True
            else:
                return False
        except Exception as e:
            logging.error(f"Error fetching IP pool: {e}")
            return False

    def create_ippool_pool_reference(self, ippool_pool_moid):
        return IppoolPool(class_id="mo.MoRef", moid=ippool_pool_moid, object_type="ippool.Pool")


    def create_ip_pool(self, pool_dict):
        # pool_dict: {"name":..., "description":..., "organization":..., "others":{...}}
        # logging.debug(f"Creating IP Pool with pool_dict: {pool_dict}")
        name = pool_dict.get('name') or 'Orbis-Auto-IPPool'
        description = pool_dict.get('description')
        organization_moid = pool_dict.get('organization') or 'default'
        others = pool_dict.get('others', {})
        ipv4_blocks = others.get('ipv4_block') or [{"_from": "10.108.190.11", "size": 10}]
        ipv4_config = others.get('ipv4_config') or {"gateway": "10.108.190.1", "netmask": "255.255.255.0", "primary_dns": "10.108.190.100"}
        ipv4_block_objs = [IppoolIpV4Block(_from=block["_from"], size=block["size"]) for block in ipv4_blocks]
        ipv4_config_obj = IppoolIpV4Config(**ipv4_config)
        ip_pool = IppoolPool(name=name,
                            description=description,
                            ip_v4_blocks=ipv4_block_objs,
                            ip_v4_config=ipv4_config_obj,
                            organization=self.get_organization(moid=organization_moid)
                            )
        # logging.debug(ip_pool.to_dict())
        try:
            self.ippool_instance.create_ippool_pool(ip_pool)
            return True
        except intersight.ApiException as e:
            logging.error("Exception when calling IppoolApi->create_ippool_pool: %s\n" % e.body)
            return e.body

    def update_ip_pool(self, pool_moid, pool_dict):
        # pool_dict: {"name":..., "description":..., "organization":..., "others":{...}}
        try:
            obj = self.ippool_instance.get_ippool_pool_by_moid(pool_moid)
            if pool_dict.get('name'):
                obj.name = pool_dict['name']
            if pool_dict.get('description'):
                obj.description = pool_dict['description']
            others = pool_dict.get('others', {})
            if others.get('ipv4_blocks'):
                obj.ip_v4_blocks = [IppoolIpV4Block(_from=b["_from"], size=b["size"]) for b in others['ipv4_blocks']]
            if others.get('ipv4_config'):
                obj.ip_v4_config = IppoolIpV4Config(**others['ipv4_config'])
            updated = self.ippool_instance.update_ippool_pool(pool_moid, obj)
            logging.info(f"IP pool '{pool_dict.get('name', pool_moid)}' updated successfully.")
            return updated
        except Exception as e:
            logging.error(f"Error updating IP pool: {e}")
            return None

    def delete_ip_pool(self, pool_dict):
        moid = pool_dict.get('moid')
        if not moid:
            pool = self.get_ip_pool(pool_dict.get('name'), return_obj=True)
            moid = pool.get('moid') if pool else None
        if not moid:
            logging.error(f"No Moid found for pool: {pool_dict}")
            return False
        try:
            self.ippool_instance.delete_ippool_pool(moid)
            return True
        except Exception as e:
            logging.error(f"Error deleting IP Pool: {e}")
            return False

    def get_ip_pool_default_values(self):
        defaults = DefaultsLoader.get_defaults('pools', 'ip_pool')
        return defaults.get('others', {}) if defaults else {
            "ipv4_block": [{"_from": "10.0.0.1", "to": "10.0.0.10", "size": 10}],
            "ipv4_config": {"gateway": "10.0.0.1", "netmask": "255.255.255.0", "primary_dns": "8.8.8.8", "secondary_dns": "8.8.4.4"}
        }

    def get_all_ip_pools(self, pool_name=None):
        try:
            ip_pools_response = self.ippool_instance.get_ippool_pool_list()
            ip_pools_list = [ip_pool for ip_pool in ip_pools_response.results]
            out = []
            for ip_pool in ip_pools_list:
                out.append({
                    "name": ip_pool.name,
                    "moid": ip_pool.moid,
                    "description": ip_pool.description,
                    "organization": self.get_org_name_by_moid(ip_pool.organization.moid) if ip_pool.organization else None,
                    "organization_moid": ip_pool.organization.moid if ip_pool.organization else None,
                    "others": {
                        "ipv4_block": [{"_from": b._from, "size": b.size,"to":b.to} for b in getattr(ip_pool, "ip_v4_blocks", [])],
                        "ipv4_config": {
                            "gateway": getattr(ip_pool.ip_v4_config, "gateway", None),
                            "netmask": getattr(ip_pool.ip_v4_config, "netmask", None),
                            "primary_dns": getattr(ip_pool.ip_v4_config, "primary_dns", None),
                            "secondary_dns": getattr(ip_pool.ip_v4_config, "secondary_dns", None)
                        } if getattr(ip_pool, "ip_v4_config", None) else {}
                    }
                })
            return out
        except Exception as e:
            logging.error(f"Error fetching IP pools: {e}")
            return []

    # --- Test Functions ---
    def test_create_ip_pool(self):
        defaults = self.get_ip_pool_default_values()
        pool_dict = {
            "name": "TestAutomationIPPool",
            "description": "This is Test IP Pool for Automation",
            "organization": "default",
            "others": {
                "ipv4_blocks": defaults.get("ipv4_blocks", defaults.get("ipv4_block", [])),
                "ipv4_config": defaults.get("ipv4_config", {})
            }
        }
        return self.create_ip_pool(pool_dict)

    def test_delete_ip_pool(self, pool_name="TestAutomationIPPool"):
        pool = self.get_ip_pool(pool_name, return_obj=True)
        if pool:
            pool_dict = {"name": pool_name, "moid": pool.get('moid')}
            return self.delete_ip_pool(pool_dict)
        else:
            return False
