
import argparse
import ipaddress
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "automation/inventory/host_vars"

parser = argparse.ArgumentParser()

parser.add_argument(
    "--site",
    choices=["dc1", "dc2"],
    default="dc1"
)

parser.add_argument("--write", action="store_true")
args = parser.parse_args()

topology_path = ROOT / "topology" / f"{args.site}.yml"

with topology_path.open() as file:
    topology = yaml.safe_load(file)

prefix = topology["fabric_prefix"]
site = topology["site"]

devices = {}


def create_device(loopback, asn):
    return {
        "loopback": loopback,
        "interfaces": [],
        "bfd": topology["bfd"].copy(),
        "bfd_interfaces": [],
        "bgp": {
            "asn": asn,
            "neighbors": [],
            "networks": []
        }
    }


def add_interface(device, name, description, ip, mask):
    device["interfaces"].append({
        "name": name,
        "description": description,
        "ip": str(ip),
        "mask": str(mask)
    })


def add_neighbor(device, ip, asn, role):
    device["bgp"]["neighbors"].append({
        "ip": str(ip),
        "asn": asn,
        "role": role
    })


# 1. Create spine data models

for spine in topology["spines"]:
    spine_id = spine["id"]
    hostname = f"{site}-spine{spine_id}"
    loopback = f"{prefix}.255.{spine_id}"

    devices[hostname] = create_device(
        loopback,
        topology["spine_asn"]
    )


# 2. Create leaf data models

for leaf in topology["leafs"]:
    leaf_id = leaf["id"]
    hostname = f"{site}-leaf{leaf_id}"
    loopback = f"{prefix}.255.{10 + leaf_id}"

    devices[hostname] = create_device(
        loopback,
        topology["leaf_asn_base"] + leaf_id
    )

# 3. Generate both sides of every spine-leaf link

for leaf in topology["leafs"]:
    leaf_id = leaf["id"]
    leaf_device = devices[f"{site}-leaf{leaf_id}"]

    for spine in topology["spines"]:
        spine_id = spine["id"]
        spine_device = devices[f"{site}-spine{spine_id}"]

        subnet = ipaddress.ip_network(
            f"{prefix}.{spine_id * 10 + leaf_id}.0/30"
        )

        spine_ip, leaf_ip = list(subnet.hosts())

        # Leaf-facing interface on the spine

        add_interface(
            spine_device,
            f"Ethernet0/{leaf_id - 1}",
            f"DOWNLINK-TO-LEAF{leaf_id}",
            spine_ip,
            subnet.netmask
        )

        # Spine-facing interface on the leaf

        add_interface(
            leaf_device,
            f"Ethernet0/{spine_id - 1}",
            f"UPLINK-TO-SPINE{spine_id}",
            leaf_ip,
            subnet.netmask
        )

        # Register interfaces eligible for BFD

        spine_device["bfd_interfaces"].append(
            f"Ethernet0/{leaf_id - 1}"
        )

        leaf_device["bfd_interfaces"].append(
            f"Ethernet0/{spine_id - 1}"
        )

        # Reciprocal BGP neighbors

        add_neighbor(
            spine_device,
            leaf_ip,
            leaf_device["bgp"]["asn"],
            "leaf"
        )

        add_neighbor(
            leaf_device,
            spine_ip,
            spine_device["bgp"]["asn"],
            "spine"
        )

# 4. Generate Kubernetes-facing interfaces

for leaf in topology["leafs"]:
    leaf_id = leaf["id"]
    device = devices[f"{site}-leaf{leaf_id}"]

    node_network = ipaddress.ip_network(
        leaf["node_network"]
    )

    gateway = node_network.network_address + 1
    node_ip = node_network.network_address + 10

    add_interface(
        device,
        "Ethernet0/2",
        f'DOWNLINK-TO-{leaf["node_name"]}',
        gateway,
        node_network.netmask
    )

    add_neighbor(
        device,
        node_ip,
        topology["cilium_asn"],
        "cilium"
    )

    device["bgp"]["networks"].append({
        "ip": str(node_network.network_address),
        "mask": str(node_network.netmask)
    })


# Create border leaf data models

for border in topology["border_leafs"]:
    border_id = border["id"]
    hostname = f"{site}-border{border_id}"

    devices[hostname] = create_device(
        border["loopback"],
        border["asn"]
    )


# Generate border-spine links

for link in topology["border_links"]:
    spine_id = link["spine"]
    border_id = link["border"]

    spine_device = devices[f"{site}-spine{spine_id}"]
    border_device = devices[f"{site}-border{border_id}"]

    subnet = ipaddress.ip_network(link["subnet"])
    spine_ip, border_ip = list(subnet.hosts())

    # Configure spine interface

    add_interface(
        spine_device,
        link["spine_interface"],
        f"UPLINK-TO-BORDER{border_id}",
        spine_ip,
        subnet.netmask
    )

    # Configure border interface

    add_interface(
        border_device,
        link["border_interface"],
        f"DOWNLINK-TO-SPINE{spine_id}",
        border_ip,
        subnet.netmask
    )

    # Register interfaces for BFD

    spine_device["bfd_interfaces"].append(
        link["spine_interface"]
    )

    border_device["bfd_interfaces"].append(
        link["border_interface"]
    )

    # Reciprocal BGP neighbors

    add_neighbor(
        spine_device,
        border_ip,
        border_device["bgp"]["asn"],
        "border"
    )

    add_neighbor(
        border_device,
        spine_ip,
        spine_device["bgp"]["asn"],
        "spine"
    )

# Create edge router data models

for edge in topology["edges"]:
    edge_id = edge["id"]
    hostname = f"{site}-edge{edge_id}"

    devices[hostname] = create_device(
        edge["loopback"],
        edge["asn"]
    )


# Generate edge-border links

for link in topology["edge_links"]:
    edge_id = link["edge"]
    border_id = link["border"]

    edge_device = devices[f"{site}-edge{edge_id}"]
    border_device = devices[f"{site}-border{border_id}"]

    subnet = ipaddress.ip_network(link["subnet"])
    edge_ip, border_ip = list(subnet.hosts())

    add_interface(
        edge_device,
        link["edge_interface"],
        f"DOWNLINK-TO-BORDER{border_id}",
        edge_ip,
        subnet.netmask
    )

    add_interface(
        border_device,
        link["border_interface"],
        f"UPLINK-TO-EDGE{edge_id}",
        border_ip,
        subnet.netmask
    )

    # Register interfaces for BFD

    edge_device["bfd_interfaces"].append(
        link["edge_interface"]
    )

    border_device["bfd_interfaces"].append(
        link["border_interface"]
    )

    # Reciprocal BGP neighbors

    add_neighbor(
        edge_device,
        border_ip,
        border_device["bgp"]["asn"],
        "border"
    )

    add_neighbor(
        border_device,
        edge_ip,
        edge_device["bgp"]["asn"],
        "edge"
    )


# 5. Advertise device loopbacks

for device in devices.values():
    device["bgp"]["networks"].append({
        "ip": device["loopback"],
        "mask": "255.255.255.255"
    })


# 6. Render generated host variables

for hostname, device in devices.items():
    rendered = yaml.safe_dump(device, sort_keys=False)

    if args.write:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        destination = OUTPUT / f"{hostname}.yml"
        destination.write_text(rendered)

        print(f"Generated: {destination}")
    else:
        print(f"\n--- {hostname} ---")
        print(rendered)

