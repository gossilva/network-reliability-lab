# Network Reliability Lab

A multi-datacenter lab exploring how network and application failures affect availability, from a routed underlay to Kubernetes services.

**23 Cisco IOL routers · 2 datacenters · 6 Kubernetes nodes · EVE-NG / Proxmox**

## Architecture

![Lab topology: two Clos fabrics, MPLS provider and independent ISPs](docs/topology.png)

- **Fabric:** eBGP Clos, ECMP, BFD, routing policies and OOB management.
- **WAN:** MPLS L3VPN (OSPF, LDP, MP-BGP VPNv4), separate Internet providers and NAT.
- **Kubernetes:** Cilium native routing, Multi-Pool IPAM, BGP, DSR, Maglev and Hubble.
- **Resilience:** ClusterMesh, KVStoreMesh, local-affinity Global Services and private health-aware BGP Anycast.
- **Automation:** declarative YAML, Python, Jinja2 and Ansible.

## Experimental results

| Experiment | Observed result |
|---|---|
| Spine failure with BFD | 809.54 ms between ICMP replies |
| Cross-DC pod connectivity | 0% loss in 4 probes per direction |
| DSR | Direct return and original client IP observed |
| ClusterMesh | 6/6 Cilium agents connected |
| Global Service local affinity | 200/200 local responses |
| Global Service failover | ~2 s between successful responses; 1 connection failure |
| Anycast | DC1 withdrew its VIP; PE1 selected the DC2 VPNv4 route |

These are lab observations, not production SLOs or exact convergence measurements. External Anycast HTTP failover and full Anycast failback remain unverified.

## Documentation

| Directory | Contents |
|---|---|
| [topology/](topology/README.md) | Addressing, network domains and routing design |
| [automation/](automation/README.md) | Inventory, templates, provisioning and validation |
| [tools/](tools/) | Python fabric generator |
| [kubernetes/](kubernetes/README.md) | Cluster networking, IPAM, ClusterMesh and service resilience |

## Next phase

Go-based synthetic monitoring, Prometheus metrics, eBPF instrumentation, SLIs/SLOs and repeatable failure experiments.

Current limitations: one MPLS core P router, one Kubernetes control-plane node and one ClusterMesh API server replica per site. Anycast is private, not publicly advertised.
