import intersight
import logging

from intersight.api import fcpool_api, organization_api
from intersight.model.organization_organization_relationship import OrganizationOrganizationRelationship
from intersight.model.fcpool_pool import FcpoolPool
from intersight.model.fcpool_block import FcpoolBlock
from ..defaults import DefaultsLoader


class WWPNPool:
    def __init__(self, client):
        self.fcpool_instance = fcpool_api.FcpoolApi(client)
        self.organization_instance = organization_api.OrganizationApi(client)

    def get_org_name_by_moid(self, organization_moid):
        from Python.intersight_base import resolve_org_name
        return resolve_org_name(self.organization_instance, organization_moid)

    def get_organization(self, organization_name='default', moid=None):
        from Python.intersight_base import resolve_org_moid
        resolved_moid = resolve_org_moid(self.organization_instance, moid or organization_name)
        return OrganizationOrganizationRelationship(class_id="mo.MoRef",
                                                    object_type="organization.Organization",
                                                    moid=resolved_moid)

    def get_wwpn_pool_default_values(self):
        defaults = DefaultsLoader.get_defaults('pools', 'wwpn_pool')
        return defaults.get('others', {}) if defaults else {
            "wwpn_blocks": [{"from": "20:00:00:25:B5:01:00:00", "size": 64}]
        }

    def get_wwpn_pool(self, pool_name, return_obj=False):
        try:
            odata = {"filter": f"Name eq '{pool_name}'"}
            response = self.fcpool_instance.get_fcpool_pool_list(**odata)
            results = [r for r in (response.results or []) if getattr(r, 'pool_purpose', None) == 'WWPN']
            if results:
                if return_obj:
                    pool = results[0]
                    return {
                        "name": pool.name,
                        "moid": pool.moid,
                        "description": pool.description,
                        "organization": pool.organization.moid if pool.organization else None,
                        "others": {
                            "wwpn_blocks": [{"from": b._from, "size": b.size} for b in getattr(pool, "id_blocks", [])]
                        }
                    }
                return True
            return False
        except Exception as e:
            logging.error(f"Error fetching WWPN pool: {e}")
            return False

    def create_wwpn_pool(self, pool_dict):
        name = pool_dict.get('name') or 'Orbis-Auto-WWPNPool'
        description = pool_dict.get('description')
        organization_moid = pool_dict.get('organization') or 'default'
        others = pool_dict.get('others', {})
        wwpn_blocks = others.get('wwpn_blocks') or [{"from": "20:00:00:25:B5:01:00:00", "size": 64}]
        block_objs = [FcpoolBlock(_from=block["from"], size=block["size"]) for block in wwpn_blocks]
        wwpn_pool = FcpoolPool(
            name=name,
            description=description,
            pool_purpose="WWPN",
            assignment_order="default",
            id_blocks=block_objs,
            organization=self.get_organization(moid=organization_moid)
        )
        try:
            self.fcpool_instance.create_fcpool_pool(wwpn_pool)
            return True
        except intersight.ApiException as e:
            logging.error(f"Exception when calling FcpoolApi->create_fcpool_pool: {e}")
            return e.body

    def get_all_wwpn_pools(self, pool_name=None):
        try:
            if pool_name:
                odata = {"filter": f"Name eq '{pool_name}'"}
                response = self.fcpool_instance.get_fcpool_pool_list(**odata)
            else:
                response = self.fcpool_instance.get_fcpool_pool_list()
            out = []
            for pool in (response.results or []):
                if getattr(pool, 'pool_purpose', None) != 'WWPN':
                    continue
                out.append({
                    "name": pool.name,
                    "moid": pool.moid,
                    "description": pool.description,
                    "organization": self.get_org_name_by_moid(pool.organization.moid) if pool.organization else None,
                    "organization_moid": pool.organization.moid if pool.organization else None,
                    "others": {
                        "wwpn_blocks": [{"from": b._from, "size": b.size} for b in getattr(pool, "id_blocks", [])]
                    }
                })
            return out
        except Exception as e:
            logging.error(f"Error fetching WWPN pools: {e}")
            return []

    def delete_wwpn_pool(self, pool_dict):
        moid = pool_dict.get('moid')
        if not moid:
            pool = self.get_wwpn_pool(pool_dict.get('name'), return_obj=True)
            moid = pool.get('moid') if pool else None
        if not moid:
            logging.error(f"No Moid found for pool: {pool_dict}")
            return False
        try:
            self.fcpool_instance.delete_fcpool_pool(moid)
            return True
        except Exception as e:
            logging.error(f"Error deleting WWPN Pool: {e}")
            return False
