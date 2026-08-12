from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.uuidpool_uuid_block import UuidpoolUuidBlock
from intersight.model.uuidpool_pool import UuidpoolPool
from intersight.api import uuidpool_api, organization_api
from ..defaults import DefaultsLoader
import intersight
import logging
import sys


class UUIDPool:
    def __init__(self, client):
        self.uuidpool_instance = uuidpool_api.UuidpoolApi(client)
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
            sys.exit(1)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=moid)


    def get_uuid_pool(self, pool_name, return_obj=False):
        try:
            odata = {"filter": f"Name eq '{pool_name}'"}
            uuid_pools_response = self.uuidpool_instance.get_uuidpool_pool_list(**odata)
            if uuid_pools_response.results and len(uuid_pools_response.results) > 0:
                if return_obj:
                    uuid_pool = uuid_pools_response.results[0]
                    return {
                        "name": uuid_pool.name,
                        "moid": uuid_pool.moid,
                        "description": uuid_pool.description,
                        "organization": self.get_org_name_by_moid(uuid_pool.organization.moid) if uuid_pool.organization else None,
                        "others": {
                            "prefix": uuid_pool.prefix,
                            "uuid_blocks": [{"_from": b._from, "size": b.size, "to": b.to} for b in getattr(uuid_pool, "uuid_suffix_blocks", [])]
                        }
                    }
                else:
                    return True
            else:
                return False
        except Exception as e:
            logging.error(f"Error fetching UUID pool: {e}")
            return False

    def create_uuid_pool_reference(self, uuid_pool_moid):
        return UuidpoolPool(class_id="mo.MoRef", moid=uuid_pool_moid, object_type="uuidpool.Pool")

    def create_uuid_pool(self, pool_dict):
        name = pool_dict.get('name') or 'Orbis-Auto-UUIDPool'
        description = pool_dict.get('description')
        organization_moid = pool_dict.get('organization') or 'default'
        others = pool_dict.get('others', {})
        # Valid prefix: 8 hex - 4 hex - 4 hex
        prefix = others.get('prefix') or 'aabbccdd-1234-5678'
        # Valid _from: 4 hex - 12 hex
        default_from = '1abc-123456789abc'
        uuid_blocks = others.get('uuid_blocks') or [{"_from": default_from, "size": 100}]
        # Ensure _from is valid for all blocks
        for block in uuid_blocks:
            if not block.get('_from') or not isinstance(block['_from'], str) or not block['_from'].strip():
                block['_from'] = default_from
        uuid_block_objs = [UuidpoolUuidBlock(_from=block["_from"], size=block["size"]) for block in uuid_blocks]
        uuid_pool = UuidpoolPool(
            name=name,
            description=description,
            prefix=prefix,
            uuid_suffix_blocks=uuid_block_objs,
            assignment_order="default",
            organization=self.get_organization(moid=organization_moid)
        )
        try:
            self.uuidpool_instance.create_uuidpool_pool(uuid_pool)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling UuidpoolApi->create_uuidpool_pool: {e}")
            return e.body

    def update_uuid_pool(self, pool_moid, pool_dict):
        try:
            obj = self.uuidpool_instance.get_uuidpool_pool_by_moid(pool_moid)
            if pool_dict.get('name'):
                obj.name = pool_dict['name']
            if pool_dict.get('description'):
                obj.description = pool_dict['description']
            others = pool_dict.get('others', {})
            if others.get('prefix'):
                obj.prefix = others['prefix']
            if others.get('uuid_blocks'):
                obj.uuid_suffix_blocks = [UuidpoolUuidBlock(_from=b["_from"], size=b["size"]) for b in others['uuid_blocks']]
            updated = self.uuidpool_instance.update_uuidpool_pool(pool_moid, obj)
            logging.info(f"UUID pool '{pool_dict.get('name', pool_moid)}' updated successfully.")
            return updated
        except Exception as e:
            logging.error(f"Error updating UUID pool: {e}")
            return None

    def delete_uuid_pool(self, pool_dict):
        moid = pool_dict.get('moid')
        if not moid:
            pool = self.get_uuid_pool(pool_dict.get('name'))
            moid = pool.get('moid') if pool else None
        if not moid:
            logging.error(f"No Moid found for pool: {pool_dict}")
            return False
        try:
            self.uuidpool_instance.delete_uuidpool_pool(moid)
            return True
        except Exception as e:
            logging.error(f"Error deleting UUID Pool: {e}")
            return False

    def get_uuid_pool_default_values(self):
        defaults = DefaultsLoader.get_defaults('pools', 'uuid_pool')
        return defaults.get('others', {}) if defaults else {
            "uuid_blocks": [{"from": "00000000-0000-0000-0000-000000000001", "to": "00000000-0000-0000-0000-0000000000FF", "size": 255}]
        }

    def get_all_uuid_pools(self, pool_name=None):
        try:
            if pool_name:
                odata = {"filter": f"Name eq '{pool_name}'"}
                uuid_pools_response = self.uuidpool_instance.get_uuidpool_pool_list(**odata)
            else:
                uuid_pools_response = self.uuidpool_instance.get_uuidpool_pool_list()
            uuid_pools_list = [uuid_pool for uuid_pool in uuid_pools_response.results]
            out = []
            for uuid_pool in uuid_pools_list:
                out.append({
                    "name": uuid_pool.name,
                    "moid": uuid_pool.moid,
                    "description": uuid_pool.description,
                    "organization": self.get_org_name_by_moid(uuid_pool.organization.moid) if uuid_pool.organization else None,
                    "organization_moid": uuid_pool.organization.moid if uuid_pool.organization else None,
                    "others": {
                        "prefix": uuid_pool.prefix,
                        "uuid_blocks": [{"_from": b._from, "size": b.size,"to":b.to} for b in getattr(uuid_pool, "uuid_suffix_blocks", [])]
                    }
                })
            return out
        except Exception as e:
            logging.error(f"Error fetching UUID pools: {e}")
            return []

    def test_create_uuid_pool(self):
        defaults = self.get_uuid_pool_default_values()
        pool_dict = {
            "name": "TestAutomationUUIDPool",
            "description": "This is Test UUID Pool for Automation",
            "organization": "default",
            "others": {
                "prefix": defaults.get("prefix", "aabbccdd-1234-5678"),
                "uuid_blocks": defaults.get("uuid_blocks", [])
            }
        }
        return self.create_uuid_pool(pool_dict)

    def test_delete_uuid_pool(self, pool_name="TestAutomationUUIDPool"):
        pool = self.get_uuid_pool(pool_name, return_obj=True)
        if pool:
            pool_dict = {"name": pool_name, "moid": pool.get('moid')}
            return self.delete_uuid_pool(pool_dict)
        else:
            return False