# Network topology

The lab has two independent nine-router Clos fabrics, a three-router MPLS core, and two Internet routers. Management is out of band and omitted from the overview screenshot.

| Domain | DC1 | DC2 |
|---|---|---|
| Spine ASN | 65000 | 65300 |
| Leaf ASNs | 65001–65003 | 65301–65303 |
| Border ASNs | 65011–65012 | 65311–65312 |
| Edge ASN | 65100 | 65101 |
| Fabric link space | 10.0.x.x | 10.1.x.x |
| Cilium ASN | 64999 | 64998 |

Each leaf connects to both spines; each border connects to both spines and both edges. ECMP and BFD provide redundant forwarding and failure detection. The MPLS provider uses AS 65400, VRF DC-INTERCONNECT, RDs 65400:1 and 65400:2 and RT 65400:100.

| CE | CE IP | PE IP |
|---|---|---|
| DC1 Edge-1 | 10.250.1.1 | 10.250.1.2 |
| DC1 Edge-2 | 10.250.1.5 | 10.250.1.6 |
| DC2 Edge-1 | 10.250.2.1 | 10.250.2.2 |
| DC2 Edge-2 | 10.250.2.5 | 10.250.2.6 |

The provider uses OSPF and LDP for transport, MP-BGP VPNv4 for customer routes, and PE-CE prefix policies to restrict route exchange. The Internet providers are separate from the private WAN. One P router remains a single point of failure.

See the YAML definitions in this directory for exact interface addresses and routing parameters.
