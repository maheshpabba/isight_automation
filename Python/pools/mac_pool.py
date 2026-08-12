import intersight
import logging
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.macpool_block import MacpoolBlock
from intersight.model.macpool_pool import MacpoolPool
from intersight.api import macpool_api, organization_api
from ..defaults import DefaultsLoader
import sys

class MACPool:
    def __init__(self, client):
        self.macpool_instance = macpool_api.MacpoolApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)
        self.organization = self.get_organization()

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)

    def get_organization(self, organization_name='default',moid=None):
        if moid:
            return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                        object_type="organization.Organization",
                                                        moid=moid)
        odata = {"filter": f"Name eq {organization_name}"}
        organizations = self.organization_instance.get_organization_organization_list(**odata)
        if organizations.results and len(organizations.results) > 0:
            moid = organizations.results[0].moid
        else:
            logging.error("No organization was found with given name")
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=moid)

    def get_mac_pool(self, pool_name, return_obj=False):
        try:
            odata = {"filter": f"Name eq '{pool_name}'"}
            mac_pools_response = self.macpool_instance.get_macpool_pool_list(**odata)
            if mac_pools_response.results and len(mac_pools_response.results) > 0:
                if return_obj:
                    mac_pool = mac_pools_response.results[0]
                    return {
                        "name": mac_pool.name,
                        "moid": mac_pool.moid,
                        "description": mac_pool.description,
                        "organization": self.get_org_name_by_moid(mac_pool.organization.moid) if mac_pool.organization else None,
                        "others": {
                            "mac_blocks": [{"_from": b._from, "size": b.size, "to": b.to} for b in getattr(mac_pool, "mac_blocks", [])]
                        }
                    }
                else:
                    return True
            else:
                return False
        except Exception as e:
            logging.error(f"Error fetching MAC pool: {e}")
            return False

    def create_mac_pool_reference(self, mac_pool_moid):
        return MacpoolPool(class_id="mo.MoRef", moid=mac_pool_moid, object_type="macpool.Pool")

    def create_mac_pool(self, pool_dict):
        name = pool_dict.get('name') or 'Orbis-Auto-MACPool'
        description = pool_dict.get('description')
        organization_moid = pool_dict.get('organization') or 'default'
        others = pool_dict.get('others', {})
        mac_blocks = others.get('mac_blocks') or [{"_from": "00:25:B5:00:00:00", "size": 256}]
        mac_block_objs = [MacpoolBlock(_from=block["_from"], size=block["size"]) for block in mac_blocks]
        mac_pool = MacpoolPool(
            name=name,
            description=description,
            mac_blocks=mac_block_objs,
            organization=self.get_organization(moid=organization_moid)
        )
        try:
            self.macpool_instance.create_macpool_pool(mac_pool)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling MacpoolApi->create_macpool_pool: {e}")
            return e.body

    def update_mac_pool(self, pool_moid, pool_dict):
        try:
            obj = self.macpool_instance.get_macpool_pool_by_moid(pool_moid)
            if pool_dict.get('name'):
                obj.name = pool_dict['name']
            if pool_dict.get('description'):
                obj.description = pool_dict['description']
            others = pool_dict.get('others', {})
            if others.get('mac_blocks'):
                obj.mac_blocks = [MacpoolBlock(_from=b["_from"], size=b["size"]) for b in others['mac_blocks']]
            updated = self.macpool_instance.update_macpool_pool(pool_moid, obj)
            logging.info(f"MAC pool '{pool_dict.get('name', pool_moid)}' updated successfully.")
            return updated
        except Exception as e:
            logging.error(f"Error updating MAC pool: {e}")
            return None

    def delete_mac_pool(self, pool_dict):
        moid = pool_dict.get('moid')
        if not moid:
            pool = self.get_mac_pool(pool_dict.get('name'))
            moid = pool.get('moid') if pool else None
        if not moid:
            logging.error(f"No Moid found for pool: {pool_dict}")
            return False
        try:
            self.macpool_instance.delete_macpool_pool(moid)
            return True
        except Exception as e:
            logging.error(f"Error deleting MAC Pool: {e}")
            return False

    def get_mac_pool_default_values(self):
        defaults = DefaultsLoader.get_defaults('pools', 'mac_pool')
        return defaults.get('others', {}) if defaults else {
            "mac_blocks": [{"_from": "00:25:B5:00:00:00", "to": "00:25:B5:00:00:FF", "size": 256}]
        }

    def get_all_mac_pools(self, pool_name=None):
        try:
            if pool_name:
                odata = {"filter": f"Name eq '{pool_name}'"}
                mac_pools_response = self.macpool_instance.get_macpool_pool_list(**odata)
            else:
                mac_pools_response = self.macpool_instance.get_macpool_pool_list()
            mac_pools_list = [mac_pool for mac_pool in mac_pools_response.results]
            out = []
            for mac_pool in mac_pools_list:
                out.append({
                    "name": mac_pool.name,
                    "moid": mac_pool.moid,
                    "description": mac_pool.description,
                    "organization": self.get_org_name_by_moid(mac_pool.organization.moid) if mac_pool.organization else None,
                    "organization_moid": mac_pool.organization.moid if mac_pool.organization else None,
                    "others": {
                        "mac_blocks": [{"_from": b._from, "size": b.size,"to":b.to} for b in getattr(mac_pool, "mac_blocks", [])]
                    }
                })
            return out
        except Exception as e:
            logging.error(f"Error fetching MAC pools: {e}")
            return []

    def test_create_mac_pool(self):
        defaults = self.get_mac_pool_default_values()
        pool_dict = {
            "name": "TestAutomationMACPool",
            "description": "This is Test MAC Pool for Automation",
            "organization": "default",
            "others": {
                "mac_blocks": defaults["mac_blocks"]
            }
        }
        return self.create_mac_pool(pool_dict)

    def test_delete_mac_pool(self, pool_name="TestAutomationMACPool"):
        pool = self.get_mac_pool(pool_name, return_obj=True)
        if pool:
            pool_dict = {"name": pool_name, "moid": pool.get('moid')}
            return self.delete_mac_pool(pool_dict)
        else:
            return False
