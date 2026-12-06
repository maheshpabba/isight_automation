from .intersight_base import IntersightBase, load_config, build_payload
from .pools import IPPool, MACPool, UUIDPool, WWNNPool, WWPNPool
import logging

# Maps normalized config key → pool creator method name
_POOL_DISPATCH = {
    "ippool":   lambda client, data: IPPool(client).create_ip_pool(data),
    "macpool":  lambda client, data: MACPool(client).create_mac_pool(data),
    "uuidpool": lambda client, data: UUIDPool(client).create_uuid_pool(data),
    "wwnnpool": lambda client, data: WWNNPool(client).create_wwnn_pool(data),
    "wwpnpool": lambda client, data: WWPNPool(client).create_wwpn_pool(data),
}

# Existence checks: return True if the pool already exists in Intersight
_POOL_EXISTS = {
    "ippool":   lambda client, name: bool(IPPool(client).get_ip_pool(name)),
    "macpool":  lambda client, name: bool(MACPool(client).get_mac_pool(name)),
    "uuidpool": lambda client, name: bool(UUIDPool(client).get_uuid_pool(name)),
    "wwnnpool": lambda client, name: bool(WWNNPool(client).get_wwnn_pool(name)),
    "wwpnpool": lambda client, name: bool(WWPNPool(client).get_wwpn_pool(name)),
}

# Maps normalized key → defaults.yaml component name under pools.*
_POOL_DEFAULTS_KEY = {
    "ippool":   "ip_pool",
    "macpool":  "mac_pool",
    "uuidpool": "uuid_pool",
    "wwnnpool": "wwnn_pool",
    "wwpnpool": "wwpn_pool",
}

def _pool_key(k):
    """Normalize 'ip_pool', 'IPPool', 'ip pool' → 'ippool'."""
    return k.lower().replace("_", "").replace(" ", "")


class IntersightPools(IntersightBase):
    def __init__(self, deployment=None, endpoint=None):
        super().__init__(deployment, endpoint)
        self.pools = {
            "ip_pools":   IPPool(self.client).get_all_ip_pools(),
            "mac_pools":  MACPool(self.client).get_all_mac_pools(),
            "uuid_pools": UUIDPool(self.client).get_all_uuid_pools(),
            "wwnn_pools": WWNNPool(self.client).get_all_wwnn_pools(),
            "wwpn_pools": WWPNPool(self.client).get_all_wwpn_pools(),
        }

    def __call__(self, queue=None):
        config = load_config()
        if not config.get("deploy_pools", False):
            logging.info("deploy_pools is false in config.json — skipping pool deployment.")
            return

        pools_config = config.get("intersight_pools", {})
        if not pools_config:
            logging.info("No intersight_pools section found in config.json.")
            return

        logging.info("Starting pool deployment...")
        for pool_type, pool_list in pools_config.items():
            key = _pool_key(pool_type)
            creator = _POOL_DISPATCH.get(key)
            if not creator:
                logging.warning(f"Unknown pool type '{pool_type}' — skipping.")
                continue
            exists_check = _POOL_EXISTS.get(key)
            defaults_component = _POOL_DEFAULTS_KEY.get(key, pool_type)
            for pool_data in pool_list:
                pool_name = pool_data.get("name", "Unknown")
                if exists_check and exists_check(self.client, pool_name):
                    logging.info(f"Pool '{pool_name}' already exists — skipping.")
                    continue
                pool_data = build_payload(pool_data, "pools", defaults_component)
                logging.info(f"Creating {pool_type}: {pool_name}")
                try:
                    result = creator(self.client, pool_data)
                    if result is True:
                        logging.info(f"Created {pool_type}: {pool_name}")
                    else:
                        logging.error(f"Failed to create {pool_type}: {pool_name} — {result}")
                except Exception as e:
                    logging.error(f"Error creating {pool_type} '{pool_name}': {e}")
        logging.info("Pool deployment completed.")
            
    def get_all_pools(self):
        logging.info(f"Found {len(self.pools['ip_pools'])} IP pools, {len(self.pools['mac_pools'])} MAC pools, {len(self.pools['uuid_pools'])} UUID pools, "
                     f"{len(self.pools['wwnn_pools'])} WWNN pools, and {len(self.pools['wwpn_pools'])} WWPN pools.")
        return self.pools
        
    def create_pool(self, pool_type, pool_data):
        logging.debug(f"Recieved pool type: {pool_type} with data: {pool_data}")
        if "ip" in pool_type.lower():
            response=IPPool(self.client).create_ip_pool(pool_data)
            logging.debug(f"Response from create_ip_pool: {response}")
            if response == True:
                logging.info(f"✅ Created IP pool: {pool_data.get('name', 'Unknown')}")
            else:
                logging.error(f"❌ [ERROR] Failed to create IP pool: {pool_data.get('name', 'Unknown'),} Reason: {response}")
        elif "mac" in pool_type.lower():
            response= MACPool(self.client).create_mac_pool(pool_data)
            if response == True:
                logging.info(f"✅ Created MAC pool: {pool_data.get('name', 'Unknown')}")
            else:
                logging.error(f"❌ [ERROR] Failed to create MAC pool: {pool_data.get('name', 'Unknown')}, Reason: {response}")
        elif "uuid" in pool_type.lower():
            response=UUIDPool(self.client).create_uuid_pool(pool_data)
            if response == True:
                logging.info(f"✅ Created UUID pool: {pool_data.get('name', 'Unknown')}")
            else:
                logging.error(f"❌ [ERROR] Failed to create UUID pool: {pool_data.get('name', 'Unknown')}, Reason: {response}")
        else:
            logging.error(f"Unsupported pool type: {pool_type}")
            return None

    def delete_pool(self, pool_type, pool_id):
        if pool_type not in self.pools:
            logging.error(f"Invalid pool type: {pool_type}")
            return None
        if pool_type == "ip_pools":
            return IPPool(self.client).delete_ip_pool(pool_id)
        elif pool_type == "mac_pools":
            return MACPool(self.client).delete_mac_pool(pool_id)
        elif pool_type == "uuid_pools":
            return UUIDPool(self.client).delete_uuid_pool(pool_id)
        else:
            logging.error(f"Unsupported pool type: {pool_type}")
            return None

    def update_pool(self, pool_type, pool_id, pool_data):
        if pool_type not in self.pools:
            logging.error(f"Invalid pool type: {pool_type}")
            return None
        if pool_type == "ip_pools":
            return IPPool(self.client).update_ip_pool(pool_id, pool_data)
        elif pool_type == "mac_pools":
            return MACPool(self.client).update_mac_pool(pool_id, pool_data)
        elif pool_type == "uuid_pools":
            return UUIDPool(self.client).update_uuid_pool(pool_id, pool_data)
        else:
            logging.error(f"Unsupported pool type: {pool_type}")
            return None

    def test_create_pool(self, pool_type, pool_data=None):
        logging.info(f"Testing create pool of type {pool_type} with data: {pool_data}")
        if pool_type == "ip_pools":
            return IPPool(self.client).test_create_ip_pool()
        elif pool_type == "mac_pools":
            return MACPool(self.client).test_create_mac_pool() if hasattr(MACPool(self.client), 'test_create_mac_pool') else None
        elif pool_type == "uuid_pools":
            return UUIDPool(self.client).test_create_uuid_pool() if hasattr(UUIDPool(self.client), 'test_create_uuid_pool') else None
        else:
            logging.error(f"Unsupported pool type: {pool_type}")
            return None

    def test_delete_pool(self, pool_type, pool_name):
        logging.info(f"Testing delete pool of type {pool_type} with name: {pool_name}")
        if pool_type == "ip_pools":
            return IPPool(self.client).test_delete_ip_pool(pool_name)
        elif pool_type == "mac_pools":
            return MACPool(self.client).test_delete_mac_pool(pool_name) if hasattr(MACPool(self.client), 'test_delete_mac_pool') else None
        elif pool_type == "uuid_pools":
            return UUIDPool(self.client).test_delete_uuid_pool(pool_name) if hasattr(UUIDPool(self.client), 'test_delete_uuid_pool') else None
        else:
            logging.error(f"Unsupported pool type: {pool_type}")
            return None

    def test_all_pools(self):
        results = {}
        # Test create
        create_ip = IPPool(self.client).test_create_ip_pool()
        create_mac = MACPool(self.client).test_create_mac_pool()
        create_uuid = UUIDPool(self.client).test_create_uuid_pool()
        
        if not create_ip or not create_mac or not create_uuid:
            print("Failed to create one or more pools.")
            return None
        else:
            print("All pools created successfully.")
            # Wait Timier for 10 secods to ensure pools are created
            time.sleep(5)
        
        # Test delete
        del_ip = IPPool(self.client).test_delete_ip_pool("TestAutomationIPPool")
        del_mac = MACPool(self.client).test_delete_mac_pool("TestAutomationMACPool")
        del_uuid = UUIDPool(self.client).test_delete_uuid_pool("TestAutomationUUIDPool")
        if not del_ip or not del_mac or not del_uuid:
            print("Failed to delete one or more pools.")
            return None
        else:
            print("All pools deleted successfully.")