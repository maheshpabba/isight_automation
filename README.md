# isight_automation

Cisco Intersight automation toolkit — deploy and inventory UCS infrastructure using **Python** or **Ansible**. Both technologies share a single `config.json` and `defaults.yaml` at the repo root.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Repository Structure](#repository-structure)
3. [Configuration](#configuration)
4. [Python Usage](#python-usage)
   - [Install Dependencies](#install-dependencies)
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
  "api_private_key": "./Ansible/Intersight-SecretKey.txt"
}
```

Place your Intersight private key at `Ansible/Intersight-SecretKey.txt`, or change `api_private_key` to an absolute path.

To generate an API key: **Intersight UI → Settings → API Keys → Generate API Key**.

### Toggle Flags

Control what gets fetched or deployed by setting flags to `true` or `false`:

```json
"fetch_organizations":    true,
"fetch_domains":          true,
"fetch_compute_resources":true,
"fetch_pools":            true,
"fetch_server_policies":  true,
"fetch_templates":        true,
"fetch_profiles":         true,

"deploy_pools":           false,
"deploy_server_policies": false,
"deploy_templates":       false,
"deploy_profiles":        false
```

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
"intersight_pools":          { "ip_pool": [...], "mac_pool": [...], "uuid_pool": [...] },
"intersight_server_policies":{ "Biospolicy": [...], "Kvmpolicy": [...], ... },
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

### Generate Inventory (Python)

Fetches all Intersight resources and saves them to `Python/inventory/inventory.json`.

```bash
python -m Python.gather_details
```

Control what is fetched via the `fetch_*` flags in `config.json`.

The following files are also written individually during the fetch:

| File | Contents |
|------|----------|
| `Python/inventory/inventory.json` | Full consolidated inventory |
| `Python/inventory/organizations.json` | Organizations and resource groups |
| `Python/inventory/compute.json` | Servers (blades + rack) |
| `Python/inventory/fis.json` | Fabric Interconnects |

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

### Deploy Policies (Python)

1. Set `"deploy_server_policies": true` in `config.json`
2. Fill in the `intersight_server_policies` section
3. Run:

```bash
python -m Python.deploy
```

**Supported policy keys** (keys in `intersight_server_policies`):

| Key | Policy Type |
|-----|-------------|
| `Biospolicy` | BIOS Policy |
| `Bootpolicy` | Boot Order Policy |
| `Vmediapolicy` | vMedia Policy |
| `Imcaccesspolicy` | IMC Access Policy |
| `Kvmpolicy` | KVM Policy |
| `Localuserpolicy` | Local User Policy |
| `Ethernetadapterpolicy` | Ethernet Adapter Policy |
| `Ethernetnetworkcontrolpolicy` | Ethernet Network Control Policy |
| `Ethernetnetworkgrouppolicy` | Ethernet Network Group Policy |
| `Ethernetnetworkpolicy` | Ethernet Network Policy |
| `Ethernetqospolicy` | Ethernet QoS Policy |
| `Lanconnectivitypolicy` | LAN Connectivity Policy |
| `Vnic` | vNIC (Ethernet Interface) |
| `Storagepolicy` | Storage Policy |
| `Powerpolicy` | Power Policy |
| `Thermalpolicy` | Thermal Policy |

### Deploy Templates (Python)

1. Set `"deploy_templates": true` in `config.json`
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

1. Set `"deploy_profiles": true` in `config.json`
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

The `deploy.py` script reads all toggles from `config.json` and runs each deployer in order: pools → policies → templates → profiles.

```bash
python -m Python.deploy
```

To run a full fetch-then-deploy cycle:

```bash
python -m Python.gather_details   # fetch current state → Python/inventory/
python -m Python.deploy           # deploy based on config.json toggles
```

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
      { "from": "000025B5-0000-0000-0000-000000000000", "size": 256 }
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

#### LAN Connectivity Policy (`Lanconnectivitypolicy`)

```json
"others": {
  "iqn_allocation_type": "None",
  "placement_mode":      "custom",
  "target_platform":     "FIAttached",
  "azure_qos_enabled":   true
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
  "imc_access_policy":       "Auto-IMCAccessPolicy",
  "kvm_policy":              "Auto-KVMPolicy",
  "local_user_policy":       "Auto-LocalUserPolicy",
  "lan_connectivity_policy": "Auto-LANConnectivityPolicy",
  "storage_policy":          "Auto-StoragePolicy",
  "power_policy":            "Auto-PowerPolicy",
  "thermal_policy":          "Auto-ThermalPolicy"
}]
```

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

After running `python -m Python.gather_details`, the inventory is written to `Python/inventory/inventory.json` with the following structure:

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
    "uuid_pools": [ ... ]
  },
  "policies": {
    "chassis": {
      "power_policies":   [ { "name": "...", "moid": "...", "organization": "...", "organization_moid": "...", "others": { ... } } ],
      "thermal_policies": [ ... ]
    },
    "server": {
      "compute":    { "bios_policies": [...], "boot_policies": [...], "vmedia_policies": [...] },
      "management": { "imc_policies": [...], "kvm_policies": [...], "local_user_policies": [...] },
      "network":    { "ethernet_adapter_policies": [...], "lan_connectivity_policies": [...], ... },
      "storage":    { "storage_policies": [...] }
    }
  },
  "templates": { "chassis": [...], "domain": [...], "server": [...] },
  "profiles":  { "server": [...] }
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
| `policies` | `bios_policy`, `boot_policy`, `power_policy`, `thermal_policy`, `kvmpolicy`, `localuserpolicy`, `imcaccesspolicy`, `ethernetadapterpolicy`, `ethernetnetworkcontrolpolicy`, `ethernetnetworkpolicy`, `ethernetqospolicy`, `lanconnectivitypolicy`, `storagepolicy`, `vlans`, `vlanpolicy`, `multicastpolicy`, `vnicpolicy` |
| `pools` | `ip_pool`, `mac_pool`, `uuid_pool` |
| `profiles` | `server_profile`, `chassis_profile`, `domain_profile` |
| `templates` | `server_template`, `chassis_template`, `domain_template` |
