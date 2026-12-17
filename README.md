# isight_automation

Cisco Intersight automation toolkit — deploy and inventory UCS infrastructure using **Python** or **Ansible**. Both technologies share a single `config.json` and `defaults.yaml` at the repo root.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Repository Structure](#repository-structure)
3. [Configuration](#configuration)
4. [Python Usage](#python-usage)
   - [Install Dependencies](#install-dependencies)
   - [Using a Custom Config File](#using-a-custom-config-file)
   - [Generate Inventory](#generate-inventory-python)
   - [Deploy Pools](#deploy-pools-python)
   - [Deploy Policies](#deploy-policies-python)
   - [Deploy Templates](#deploy-templates-python)
   - [Deploy Profiles](#deploy-profiles-python)
   - [Run Everything at Once](#run-everything-at-once-python)
5. [Ansible Usage](#ansible-usage)
   - [Install Collections](#install-collections)
   - [Run the Playbook](#run-the-playbook)
6. [Resource Reference](#resource-reference)
   - [Pools](#pools)
   - [Server Policies](#server-policies)
   - [Templates](#templates)
   - [Profiles](#profiles)
7. [Inventory Output](#inventory-output)
8. [Defaults](#defaults)

---

## Prerequisites

| Requirement | Version |
|-------------|---------|
| Python | 3.9+ |
| `intersight` SDK | `pip install intersight` |
| `PyYAML` | `pip install pyyaml` |
| `requests` | `pip install requests` |
| Ansible | 2.14+ (for Ansible usage) |
| `cisco.intersight` collection | `ansible-galaxy collection install cisco.intersight` |

---

## Repository Structure

```
isight_automation/
├── config.json                  # ← single config: credentials + toggles + deployment data
├── defaults.yaml                # ← default values for all policies/pools/profiles/templates
├── Ansible/
│   ├── Intersight-SecretKey.txt # API private key (place here or update path in config.json)
│   ├── isight_role.yml          # main Ansible playbook
│   ├── inventory/               # Ansible-generated inventory output
│   ├── policies/server/         # Ansible policy task files
│   ├── pools/                   # Ansible pool task files
│   ├── profiles/                # Ansible profile task files
│   └── templates/               # Ansible template task files
└── Python/
    ├── gather_details.py        # inventory generation entry point
    ├── deploy.py                # deployment entry point
    ├── intersight_base.py       # base class (config loading, API calls)
    ├── proxy_manager.py         # proxy detection + Intersight client
    ├── defaults.py              # defaults.yaml loader
    ├── isight_pools.py          # pool deploy orchestrator
    ├── isight_policies.py       # policy deploy orchestrator
    ├── isight_templates.py      # template deploy orchestrator
    ├── isight_profiles.py       # profile deploy orchestrator
    ├── inventory/               # Python-generated inventory output
    ├── pools/                   # IP / MAC / UUID pool implementations
    ├── policies/                # chassis, domain, server policy implementations
    ├── profiles/                # chassis, domain, server profile implementations
    └── templates/               # chassis, domain, server template implementations
```

---

## Configuration

All configuration lives in **`config.json`** at the repo root. Edit this file before running anything.

### Credentials

```json
{
  "api_key_id": "YOUR_API_KEY_ID_HERE",
  "api_private_key": "./Intersight-SecretKey.txt"
}
```

Place your Intersight private key at `Intersight-SecretKey.txt` (repo root, or next to whatever `-config` file you're using), or change `api_private_key` to an absolute path. `*.txt` is gitignored so this file is never committed.

To generate an API key: **Intersight UI → Settings → API Keys → Generate API Key**.

**Never commit real credentials.** Keep `api_key_id` in `config.json` as the `YOUR_API_KEY_ID_HERE` placeholder and set it locally via environment variable instead — `load_config()` prefers these over the file if set:

```bash
export INTERSIGHT_API_KEY_ID="<your real api key id>"
export INTERSIGHT_API_PRIVATE_KEY="/path/to/your/Intersight-SecretKey.txt"   # optional, overrides api_private_key
```

If you've previously committed a real `api_key_id` to git (even if you've since redacted the current file), it still exists in git history and must be treated as compromised — regenerate/rotate the key in **Intersight UI → Settings → API Keys** and delete the old one.

### Toggle Flags

Control what gets fetched or deployed by setting flags to `true` or `false`. Fetch and deploy are both split per category (`chassis` / `domain` / `server`) so you can, for example, deploy server policies without touching domain policies:

```json
"fetch_organizations":     true,
"fetch_domains":           true,
"fetch_compute_resources": true,
"fetch_graphics_cards":    true,
"fetch_pools":             true,
"deploy_pools":            false,

"fetch_chassis_policies":  true,
"fetch_domain_policies":   true,
"fetch_server_policies":   true,
"deploy_chassis_policies": false,
"deploy_domain_policies":  false,
"deploy_server_policies":  false,

"fetch_chassis_templates": true,
"fetch_domain_templates":  true,
"fetch_server_templates":  true,
"deploy_chassis_templates":false,
"deploy_domain_templates": false,
"deploy_server_templates": false,

"fetch_chassis_profiles":  true,
"fetch_domain_profiles":   true,
"fetch_server_profiles":   true,
"deploy_chassis_profiles": false,
"deploy_domain_profiles":  false,
"deploy_server_profiles":  false
```

> Note: `fetch_*_policies`/`fetch_*_templates`/`fetch_*_profiles` only control what `gather_details` pulls into `inventory.json`. The underlying Intersight object model doesn't separate pools by category, so there is a single `fetch_pools`/`deploy_pools` pair covering IP/MAC/UUID/WWNN/WWPN pools.

### Proxy (optional)

```json
"proxy": {
  "http_proxy":  "http://proxy.example.com:8080",
  "https_proxy": "http://proxy.example.com:8080",
  "no_proxy":    "localhost,127.0.0.1"
}
```

Leave all values empty (`""`) if no proxy is needed. The tool will attempt a direct connection first and fall back to the proxy automatically.

### Deployment Data

The data sections define what gets created when a deploy toggle is `true`:

```json
"intersight_pools":          { "ip_pool": [...], "mac_pool": [...], "uuid_pool": [...], "wwnn_pool": [...], "wwpn_pool": [...] },
"intersight_server_policies":{ "Biospolicy": [...], "Kvmpolicy": [...], "Snmppolicy": [...], "Sanconnectivitypolicy": [...], ... },
"intersight_templates":      { "ServerTemplate": [...] },
"intersight_profiles":       { "ServerProfile": [...] }
```

---

## Python Usage

All Python commands are run from the **repo root**.

### Install Dependencies

```bash
pip install intersight pyyaml requests
```

### Using a Custom Config File

Both entry points accept a `-config`/`--config` flag to point at a site-specific config file instead of the default `config.json`. This is useful for managing multiple Intersight accounts/sites from the same repo:

```bash
python -m Python.gather_details -config chicago-config.json
python -m Python.deploy -config texas-config.json
```

If `-config` is omitted, `config.json` at the repo root is used. Relative paths are resolved against the current working directory first, falling back to the repo root. The `api_private_key` path inside the config file is resolved relative to that config file's own directory, so a site-specific config can ship its own secret key file alongside it.

### Generate Inventory (Python)

Fetches all Intersight resources and saves them to `inventory.json` under the directory set by `inventory_output_path` in `config.json` (default: `./Python/inventory`).

```bash
python -m Python.gather_details
```

Control what is fetched via the `fetch_*` flags in `config.json`.

Relative `inventory_output_path` values are resolved against the active config file's directory (not the current working directory), so a site-specific config (see [Using a Custom Config File](#using-a-custom-config-file)) can keep its own inventory output alongside it, e.g.:

```json
"inventory_output_path": "./chicago-inventory"
```

The following files are also written individually during the fetch (paths relative to `inventory_output_path`):

| File | Contents |
|------|----------|
| `inventory.json` | Full consolidated inventory |
| `organizations.json` | Organizations and resource groups |
| `compute.json` | Servers (blades + rack) |
| `fis.json` | Fabric Interconnects |

### Deploy Pools (Python)

1. Set `"deploy_pools": true` in `config.json`
2. Fill in the `intersight_pools` section with your pool definitions
3. Run:

```bash
python -m Python.deploy
```

Or deploy only pools:

```python
# one-liner in Python
from Python.isight_pools import IntersightPools
IntersightPools()()
```

**Supported pool types** (keys in `intersight_pools`):

| Key | Type |
|-----|------|
| `ip_pool` | IP Pool |
| `mac_pool` | MAC Pool |
| `uuid_pool` | UUID Pool |
| `wwnn_pool` | WWNN Pool (FC node identity) |
| `wwpn_pool` | WWPN Pool (FC port identity) |

### Deploy Policies (Python)

1. Set the relevant granular flag(s) to `true` in `config.json`: `deploy_chassis_policies`, `deploy_domain_policies`, and/or `deploy_server_policies`
2. Fill in the `intersight_server_policies` section
3. Run:

```bash
python -m Python.deploy
```

**Supported policy keys** (keys in `intersight_server_policies`):

| Key | Policy Type | Category |
|-----|-------------|----------|
| `Powerpolicy` | Power Policy | Chassis |
| `Thermalpolicy` | Thermal Policy | Chassis |
| `Multicastpolicy` | Multicast Policy | Domain |
| `Vlanpolicy` | VLAN Policy | Domain |
| `Biospolicy` | BIOS Policy | Server (Compute) |
| `Bootpolicy` | Boot Order Policy — supports local disk, vMedia, and **SAN boot** (vHBA + WWPN + LUN) devices | Server (Compute) |
| `Vmediapolicy` | vMedia Policy | Server (Compute) |
| `Firmwarepolicy` | Firmware Policy | Server (Compute) |
| `Imcaccesspolicy` | IMC Access Policy | Server (Management) |
| `Kvmpolicy` | KVM Policy | Server (Management) |
| `Localuserpolicy` | Local User Policy | Server (Management) |
| `Ipmioverlanpolicy` | IPMI over LAN Policy | Server (Management) |
| `Ldappolicy` | LDAP Policy | Server (Management) |
| `Serialoverlanpolicy` | Serial over LAN (SOL) Policy | Server (Management) |
| `Snmppolicy` | SNMP Policy | Server (Management) |
| `Sshpolicy` | SSH Policy | Server (Management) |
| `Syslogpolicy` | Syslog Policy | Server (Management) |
| `Ethernetadapterpolicy` | Ethernet Adapter Policy | Server (Network) |
| `Ethernetnetworkcontrolpolicy` | Ethernet Network Control Policy | Server (Network) |
| `Ethernetnetworkgrouppolicy` | Ethernet Network Group Policy | Server (Network) |
| `Ethernetnetworkpolicy` | Ethernet Network Policy | Server (Network) |
| `Ethernetqospolicy` | Ethernet QoS Policy | Server (Network) |
| `Lanconnectivitypolicy` | LAN Connectivity Policy (vNICs) | Server (Network) |
| `Sanconnectivitypolicy` | SAN Connectivity Policy (vHBAs) | Server (Network) |
| `Vnic` | vNIC (Ethernet Interface) | Server (Network) |
| `Storagepolicy` | Storage Policy | Server (Storage) |
| `Fiberchanneladapterpolicy` | Fibre Channel Adapter Policy | Server (Storage) |
| `Fiberchannelnetworkpolicy` | Fibre Channel Network Policy (VSAN) | Server (Storage) |
| `Fiberchannelqospolicy` | Fibre Channel QoS Policy | Server (Storage) |

### Deploy Templates (Python)

1. Set the relevant granular flag(s) to `true` in `config.json`: `deploy_chassis_templates`, `deploy_domain_templates`, and/or `deploy_server_templates`
2. Fill in the `intersight_templates` section
3. Run:

```bash
python -m Python.deploy
```

**Supported template keys**:

| Key | Type |
|-----|------|
| `ServerTemplate` | Server Profile Template |
| `ChassisTemplate` | Chassis Profile Template |
| `DomainTemplate` | Domain Profile Template |

### Deploy Profiles (Python)

1. Set the relevant granular flag(s) to `true` in `config.json`: `deploy_chassis_profiles`, `deploy_domain_profiles`, and/or `deploy_server_profiles`
2. Fill in the `intersight_profiles` section
3. Run:

```bash
python -m Python.deploy
```

**Supported profile keys**:

| Key | Type |
|-----|------|
| `ServerProfile` | Server Profile |
| `ChassisProfile` | Chassis Profile |
| `DomainProfile` | Domain Profile |

### Run Everything at Once (Python)

The `deploy.py` script reads all toggles from `config.json` (or the file passed via `-config`) and runs each deployer in order: pools → policies → templates → profiles.

```bash
python -m Python.deploy
```

To run a full fetch-then-deploy cycle:

```bash
python -m Python.gather_details   # fetch current state → inventory_output_path (default: Python/inventory/)
python -m Python.deploy           # deploy based on config.json toggles
```

Both support `-config`/`--config` for targeting a specific site's config file (see [Using a Custom Config File](#using-a-custom-config-file)).

---

## Ansible Usage

### Install Collections

```bash
ansible-galaxy collection install cisco.intersight
```

### Run the Playbook

```bash
# From the repo root
ansible-playbook Ansible/isight_role.yml
```

The playbook reads credentials and toggles from `config.json` (root) and default values from `defaults.yaml` (root).

Control execution via the toggle flags in `config.json`. Ansible respects the same `deploy_pools`, `deploy_server_policies`, `deploy_templates`, `deploy_profiles` flags.

#### Run only specific resource types

```bash
# Deploy pools only
ansible-playbook Ansible/isight_role.yml --tags pools

# Deploy server policies only
ansible-playbook Ansible/isight_role.yml --tags server_policies

# Deploy templates only
ansible-playbook Ansible/isight_role.yml --tags templates

# Deploy profiles only
ansible-playbook Ansible/isight_role.yml --tags profiles
```

#### Run individual task files

```bash
# IP Pool
ansible-playbook Ansible/pools/ip_pool.yaml -e @config.json

# MAC Pool
ansible-playbook Ansible/pools/mac_pool.yaml -e @config.json

# UUID Pool
ansible-playbook Ansible/pools/uuid_pool.yaml -e @config.json

# Server Profile
ansible-playbook Ansible/profiles/server_profile.yml -e @config.json

# Server Template
ansible-playbook Ansible/templates/server_template.yml -e @config.json
```

#### Run with verbose output

```bash
ansible-playbook Ansible/isight_role.yml -v
```

---

## Resource Reference

### Pools

Pools are shared address ranges assigned to server profiles.

#### IP Pool

```json
"ip_pool": [{
  "name": "Auto-IPPool",
  "description": "Auto IP Pool",
  "organization": "default",
  "others": {
    "ipv4_config": {
      "gateway":     "192.168.1.1",
      "netmask":     "255.255.255.0",
      "primary_dns": "8.8.8.8"
    },
    "ipv4_blocks": [
      { "from": "192.168.1.100", "size": 50 }
    ]
  }
}]
```

#### MAC Pool

```json
"mac_pool": [{
  "name": "Auto-MACPool-A",
  "organization": "default",
  "others": {
    "mac_blocks": [
      { "from": "00:25:B5:A0:00:00", "size": 256 }
    ]
  }
}]
```

#### UUID Pool

```json
"uuid_pool": [{
  "name": "Auto-UUIDPool",
  "organization": "default",
  "others": {
    "prefix": "000025B5-0000-0000",
    "uuid_blocks": [
      { "from": "0000-000000000000", "size": 256 }
    ]
  }
}]
```

> `prefix` holds the first 8-4-4 hex groups of the UUID; each block's `from` holds only the last 4-12 hex groups (NOT a full UUID) — Intersight validates `from` against `^[a-fA-F0-9]{4}-[a-fA-F0-9]{12}$`.

#### WWNN Pool

```json
"wwnn_pool": [{
  "name": "Auto-WWNNPool",
  "organization": "default",
  "others": {
    "wwnn_blocks": [
      { "from": "20:00:00:25:B5:00:00:00", "size": 64 }
    ]
  }
}]
```

#### WWPN Pool

```json
"wwpn_pool": [{
  "name": "Auto-WWPNPool",
  "organization": "default",
  "others": {
    "wwpn_blocks": [
      { "from": "20:00:00:25:B5:01:00:00", "size": 64 }
    ]
  }
}]
```

---

### Server Policies

All policy objects share the same base structure:

```json
{
  "name":         "Policy-Name",
  "description":  "Optional description",
  "organization": "default",
  "others":       { <policy-specific settings> }
}
```

#### BIOS Policy (`Biospolicy`)

```json
"others": {
  "work_load_config":              "Balanced",
  "cpu_power_management":          "energy-efficient",
  "intel_hyper_threading_tech":    "enabled",
  "intel_virtualization_technology":"enabled",
  "processor_c6report":            "enabled"
}
```

#### Boot Policy (`Bootpolicy`)

```json
"others": {
  "boot_devices": [
    { "class_id": "boot.LocalDisk", "object_type": "boot.LocalDisk",
      "name": "MStorBootVd", "slot": "MSTOR-RAID", "enabled": true },
    { "class_id": "boot.VirtualMedia", "object_type": "boot.VirtualMedia",
      "name": "KVM-Mapped-ISO", "subtype": "kvm-mapped-dvd", "enabled": true }
  ]
}
```

To boot from a Fibre Channel SAN target instead (or in addition), add a `boot.San` device referencing a vHBA name (defined in the SAN Connectivity Policy) and the target WWPN:

```json
"others": {
  "boot_devices": [
    { "class_id": "boot.VirtualMedia", "object_type": "boot.VirtualMedia",
      "name": "KVM-Mapped-ISO", "subtype": "kvm-mapped-dvd", "enabled": true },
    { "class_id": "boot.San", "object_type": "boot.San",
      "name": "san-boot-primary", "interface_name": "vHBA-A",
      "wwpn": "20:00:00:25:B5:00:00:01", "lun": 0, "enabled": true },
    { "class_id": "boot.San", "object_type": "boot.San",
      "name": "san-boot-secondary", "interface_name": "vHBA-B",
      "wwpn": "20:00:00:25:B5:00:00:02", "lun": 0, "enabled": true }
  ]
}
```

#### Firmware Policy (`Firmwarepolicy`)

```json
"others": {
  "target_platform": "FIAttached",
  "model_bundle_combo": [
    { "model_family": "UCSC-C220-M6", "bundle_version": "4.3(2.240046)" }
  ],
  "exclude_component_list": ["storage-controller"]
}
```

#### IMC Access Policy (`Imcaccesspolicy`)

```json
{
  "name": "Auto-IMCAccessPolicy",
  "organization": "default",
  "inband_vlan":   "111",
  "inband_ippool": "Auto-IPPool-IBP",
  "others": {
    "access_type": { "enable_ip_v4": true, "enable_ip_v6": false },
    "access_configuration_type": { "configure_inband": true, "configure_out_of_band": true }
  }
}
```

#### KVM Policy (`Kvmpolicy`)

```json
"others": {
  "enabled":                   true,
  "enable_video_encryption":   true,
  "enable_local_server_video": true,
  "remote_port":               2068,
  "maximum_sessions":          3,
  "tunneled_kvm_enabled":      true
}
```

#### Local User Policy (`Localuserpolicy`)

```json
"others": {
  "password_properties": {
    "password_history":      5,
    "enable_password_expiry":false,
    "enforce_strong_password":false
  },
  "local_users": [
    { "username": "admin", "password": "Cisco.123" }
  ]
}
```

#### IPMI over LAN Policy (`Ipmioverlanpolicy`)

```json
"others": {
  "enabled":        true,
  "privilege":      "admin",
  "encryption_key": ""
}
```

#### LDAP Policy (`Ldappolicy`)

```json
"others": {
  "enabled":     false,
  "enable_dns":  false,
  "base_properties": {
    "base_dn":        "DC=example,DC=com",
    "domain":         "example.com",
    "enable_encryption": true,
    "bind_method":    "Anonymous",
    "timeout":        30,
    "nested_group_search_depth": 128
  }
}
```

#### Serial over LAN Policy (`Serialoverlanpolicy`)

```json
"others": {
  "enabled":   true,
  "baud_rate": 115200,
  "com_port":  "com0",
  "ssh_port":  2400
}
```

#### SNMP Policy (`Snmppolicy`)

```json
"others": {
  "enabled":                 true,
  "snmp_port":                161,
  "v2_enabled":               false,
  "v3_enabled":               false,
  "access_community_string":  "",
  "community_access":         "Disabled",
  "trap_community":           "",
  "sys_contact":              "",
  "sys_location":             "",
  "snmp_users":  [],
  "snmp_traps":  []
}
```

#### SSH Policy (`Sshpolicy`)

```json
"others": {
  "enabled": true,
  "port":    22,
  "timeout": 1800
}
```

#### Syslog Policy (`Syslogpolicy`)

```json
"others": {
  "local_clients": [
    { "class_id": "syslog.LocalFileLoggingClient", "object_type": "syslog.LocalFileLoggingClient",
      "min_severity": "warning" }
  ],
  "remote_clients": []
}
```

#### LAN Connectivity Policy (`Lanconnectivitypolicy`)

```json
"others": {
  "iqn_allocation_type": "None",
  "placement_mode":      "custom",
  "target_platform":     "FIAttached",
  "azure_qos_enabled":   true
}
```

#### SAN Connectivity Policy (`Sanconnectivitypolicy`)

```json
"others": {
  "placement_mode":     "custom",
  "target_platform":    "FIAttached",
  "wwnn_address_type":  "POOL",
  "wwnn_pool":          "Auto-WWNNPool",
  "fc_ifs":             []
}
```

#### vNIC (`Vnic`)

```json
{
  "name": "management",
  "organization": "default",
  "ethernet_network_group_policy":   "Auto-EthernetNetworkGroupPolicy-mgmt",
  "ethernet_network_control_policy": "Auto-EthernetNetworkControlPolicy",
  "ethernet_qos_policy":             "Auto-EthernetQoSPolicy",
  "ethernet_adapter_policy":         "Auto-EthernetAdapterPolicy",
  "mac_pool":                        "Auto-MACPool-A",
  "lan_connectivity_policy":         "Auto-LANConnectivityPolicy",
  "failover_enabled": true,
  "others": {
    "cdn":   "management",
    "order": 0,
    "placement": { "auto_pci_link": true, "auto_slot_id": true, "switch_id": "A" }
  }
}
```

#### Storage Policy (`Storagepolicy`)

```json
"others": {
  "default_drive_mode":      "Jbod",
  "unused_disks_state":      "NoChange",
  "use_jbod_for_vd_creation":false,
  "m2_virtual_drive":        { "enable": true, "controller_slot": "MSTOR-RAID-1" },
  "raid0_drive":             { "enable": false }
}
```

#### Fibre Channel Adapter Policy (`Fiberchanneladapterpolicy`)

```json
"others": {
  "error_detection_timeout":      2000,
  "io_throttle_count":            256,
  "lun_count":                    1024,
  "lun_queue_depth":              20,
  "resource_allocation_timeout":  10000
}
```

#### Fibre Channel Network Policy (`Fiberchannelnetworkpolicy`)

```json
"others": {
  "vsan_settings": { "id": 1, "default_vlan_id": 0 }
}
```

#### Fibre Channel QoS Policy (`Fiberchannelqospolicy`)

```json
"others": {
  "cos":                  3,
  "burst":                10240,
  "rate_limit":           0,
  "max_data_field_size":  2112
}
```

---

### Templates

Templates bundle policies into a reusable unit that server profiles derive from.

#### Server Template (`ServerTemplate`)

```json
"ServerTemplate": [{
  "name":                    "Auto-ServerTemplate",
  "organization":            "default",
  "bios_policy":             "Auto-BIOSPolicy",
  "boot_policy":             "Auto-BootPolicy",
  "vmedia_policy":           "Auto-vMediaPolicy",
  "imc_access_policy":       "Auto-IMCAccessPolicy",
  "kvm_policy":              "Auto-KVMPolicy",
  "local_user_policy":       "Auto-LocalUserPolicy",
  "lan_connectivity_policy": "Auto-LANConnectivityPolicy",
  "san_connectivity_policy": "Auto-SANConnectivityPolicy",
  "storage_policy":          "Auto-StoragePolicy",
  "power_policy":            "Auto-PowerPolicy",
  "thermal_policy":          "Auto-ThermalPolicy",
  "ipmi_over_lan_policy":    "Auto-IPMIOverLANPolicy",
  "ldap_policy":             "Auto-LDAPPolicy",
  "sol_policy":              "Auto-SerialOverLANPolicy",
  "snmp_policy":             "Auto-SNMPPolicy",
  "ssh_policy":              "Auto-SSHPolicy",
  "syslog_policy":           "Auto-SyslogPolicy",
  "firmware_policy":         "Auto-FirmwarePolicy"
}]
```

> Each key's value is the policy's `name` as defined in `intersight_server_policies`; it gets resolved to a MOID at deploy time. `lan_connectivity_policy`/`san_connectivity_policy` attach vNIC/vHBA policy groups; the individual Ethernet/FC Adapter/Network/QoS policies are referenced from *within* those, not listed here directly.

---

### Profiles

Profiles are applied directly to hardware. They can derive from a template or be built standalone.

#### Server Profile (`ServerProfile`)

```json
"ServerProfile": [{
  "name":            "Auto-ServerProfile",
  "organization":    "default",
  "server_template": "Auto-ServerTemplate"
}]
```

To assign a profile to a specific server, set the server serial or moid in `node_profile_mapping`:

```json
"node_profile_mapping": {
  "node1": {
    "profile": "Auto-ServerProfile",
    "server":  "FCH2234V0PQ"
  }
}
```

---

## Inventory Output

After running `python -m Python.gather_details`, the inventory is written to `<inventory_output_path>/inventory.json` (default: `Python/inventory/inventory.json`) with the following structure:

```json
{
  "organizations": [ { "name": "...", "id": "..." } ],
  "compute": [
    {
      "server_name":     "Server-01",
      "server_model":    "UCSC-C240-M5SX",
      "server_firmware": "4.3(2.240010)",
      "organization":    "default",
      "server_type":     "Rack",
      "server_mode":     "Intersight"
    }
  ],
  "pools": {
    "ip_pools":   [ { "name": "...", "moid": "...", "organization": "...", "organization_moid": "..." } ],
    "mac_pools":  [ ... ],
    "uuid_pools": [ ... ],
    "wwnn_pools": [ ... ],
    "wwpn_pools": [ ... ]
  },
  "policies": {
    "chassis": {
      "power_policies":   [ { "name": "...", "moid": "...", "organization": "...", "organization_moid": "...", "others": { ... } } ],
      "thermal_policies": [ ... ]
    },
    "domain": {
      "multicast_policies": [ ... ],
      "vlan_policies":       [ ... ]
    },
    "server": {
      "compute":    { "bios_policies": [...], "boot_policies": [...], "vmedia_policies": [...], "firmware_policies": [...] },
      "management": { "imc_policies": [...], "kvm_policies": [...], "local_user_policies": [...],
                       "ipmi_over_lan_policies": [...], "ldap_policies": [...], "sol_policies": [...],
                       "snmp_policies": [...], "ssh_policies": [...], "syslog_policies": [...] },
      "network":    { "ethernet_adapter_policies": [...], "lan_connectivity_policies": [...],
                       "san_connectivity_policies": [...], ... },
      "storage":    { "storage_policies": [...], "fc_adapter_policies": [...], "fc_network_policies": [...], "fc_qos_policies": [...] }
    }
  },
  "templates": { "chassis": [...], "domain": [...], "server": [...] },
  "profiles":  { "chassis": [...], "domain": [...], "server": [...] }
}
```

---

## Defaults

`defaults.yaml` at the repo root holds the fallback values used when a field is not specified in `config.json`. Both Python and Ansible read from this file.

Python uses `DefaultsLoader.get_defaults(category, component)`:

```python
from Python.defaults import DefaultsLoader
bios_defaults = DefaultsLoader.get_defaults("policies", "bios_policy")
pool_defaults  = DefaultsLoader.get_defaults("pools", "ip_pool")
```

The categories in `defaults.yaml` are:

| Category | Components |
|----------|-----------|
| `policies` | `bios_policy`, `boot_policy`, `power_policy`, `thermal_policy`, `kvmpolicy`, `localuserpolicy`, `imcaccesspolicy`, `ethernetadapterpolicy`, `ethernetnetworkcontrolpolicy`, `ethernetnetworkpolicy`, `ethernetqospolicy`, `ethernetnetworkgrouppolicy`, `lanconnectivitypolicy`, `sanconnectivitypolicy`, `storagepolicy`, `fiberchanneladapterpolicy`, `fiberchannelnetworkpolicy`, `fiberchannelqospolicy`, `firmwarepolicy`, `ipmioverlanpolicy`, `ldappolicy`, `serialoverlanpolicy`, `snmppolicy`, `sshpolicy`, `syslogpolicy`, `vlans`, `vlanpolicy`, `multicastpolicy`, `vnicpolicy` |
| `pools` | `ip_pool`, `mac_pool`, `uuid_pool`, `wwnn_pool`, `wwpn_pool` |
| `profiles` | `server_profile`, `chassis_profile`, `domain_profile` |
| `templates` | `server_template`, `chassis_template`, `domain_template` |

> Note: `defaults.yaml`'s `profiles`/`templates` sections (including their `policy_bucket` lists) are currently informational only \u2014 no code reads `DefaultsLoader.get_defaults("profiles"|"templates", ...)`. The actual set of policies a template can attach is controlled by the hardcoded `policy_fields` list in [`Python/templates/server_profile_template.py`](Python/templates/server_profile_template.py).
