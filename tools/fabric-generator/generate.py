
import argparse
import ipaddress
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "automation/inventory/host_vars"

parser = argparse.ArgumentParser()
parser.add_argument("--write", action="store_true")
args = parser.parse_args()

with open(ROOT / "topology/dc1.yml") as file:
    topology = yaml.safe_load(file)

prefix = topology["fabric_prefix"]

for leaf in topology["leafs"]:
    leaf_id = leaf["id"]

    hostname = f'{topology["site"]}-leaf{leaf_id}'
    loopback = f"{prefix}.255.{10 + leaf_id}"

    interfaces = []
    neighbors = []

    for spine in topology["spines"]:
        spine_id = spine["id"]

        subnet = ipaddress.ip_network(
            f"{prefix}.{spine_id * 10 + leaf_id}.0/30"
        )

        spine_ip, leaf_ip = list(subnet.hosts())

        interfaces.append({
            "name": f"Ethernet0/{spine_id - 1}",
            "description": f"UPLINK-TO-SPINE{spine_id}",
            "ip": str(leaf_ip),
            "mask": str(subnet.netmask)
        })

        neighbors.append({
            "ip": str(spine_ip),
            "asn": topology["spine_asn"],
            "role": "spine"
        })

    node_network = ipaddress.ip_network(
        leaf["node_network"]
    )

    gateway = node_network.network_address + 1
    node_ip = node_network.network_address + 10

    interfaces.append({
        "name": "Ethernet0/2",
        "description": f'DOWNLINK-TO-{leaf["node_name"]}',
        "ip": str(gateway),
        "mask": str(node_network.netmask)
    })

    neighbors.append({
        "ip": str(node_ip),
        "asn": topology["cilium_asn"],
        "role": "cilium"
    })

    data = {
        "loopback": loopback,
        "interfaces": interfaces,
        "bgp": {
            "asn": topology["leaf_asn_base"] + leaf_id,
            "neighbors": neighbors,
            "networks": [
                {
                    "ip": str(node_network.network_address),
                    "mask": str(node_network.netmask)
                },
                {
                    "ip": loopback,
                    "mask": "255.255.255.255"
                }
            ]
        }
    }

    rendered = yaml.safe_dump(data, sort_keys=False)

    if args.write:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        destination = OUTPUT / f"{hostname}.yml"
        destination.write_text(rendered)
        print(f"Generated: {destination}")
    else:
        print(f"\n--- {hostname} ---")
        print(rendered)

