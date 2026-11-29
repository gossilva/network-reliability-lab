# Cloud Native Reliability Lab

A multi-datacenter reliability engineering laboratory
designed to explore network resilience, distributed
systems, Kubernetes networking and application availability.

## Project architecture

- Two independent datacenters.
- 23 Cisco IOL routers running on EVE-NG and Proxmox.
- Redundant BGP spine-leaf fabrics.
- ECMP forwarding and BFD failure detection.
- MPLS L3VPN with OSPF, LDP and MP-BGP VPNv4.
- Independent Internet providers with NAT.
- BGP routing policies and community-based classification.
- Out-of-band management network.
- Automated network provisioning using Python, Ansible and Jinja2.
- Six Kubernetes nodes across two independent clusters.
- Cilium native routing, BGP, DSR and Maglev.
- Multi-cluster state synchronization using ClusterMesh.

## Repository structure

| Directory | Purpose |
|---|---|
| topology/ | Declarative network topology definitions |
| tools/ | Python fabric configuration generator |
| automation/ | Ansible inventory, templates and playbooks |
| kubernetes/ | Kubernetes and Cilium configuration |

## Cilium Multi-Cluster Networking

## Architecture

- Two independent Kubernetes clusters: dc1 and dc2
- Kubernetes v1.37.0
- Containerd v2.3.5
- Cilium v1.20.1
- Multi-Pool IPAM
- Native routing over BGP and MPLS L3VPN
- eBPF kube-proxy replacement
- Direct Server Return (DSR) with IP Options
- Maglev load balancing
- Hubble observability
- ClusterMesh with KVStoreMesh
- Independent Certificate Authorities with mutual TLS

## Cluster configuration

| Parameter | DC1 | DC2 |
|---|---|---|
| Cluster ID | 1 | 2 |
| Pod CIDR | 10.64.0.0/12 | 10.80.0.0/12 |
| Default pool | 10.64.0.0/16 | 10.80.0.0/16 |
| Production pool | 10.65.0.0/16 | 10.81.0.0/16 |
| Staging pool | 10.66.0.0/16 | 10.82.0.0/16 |
| Development pool | 10.67.0.0/16 | 10.83.0.0/16 |
| Service CIDR | 10.96.0.0/12 | 10.112.0.0/16 |
| LoadBalancer pool | 192.168.200.240/28 | 192.168.201.240/28 |
| Cilium ASN | 64999 | 64998 |
| Fabric peer ASN | 65000 | 65300 |
| ClusterMesh NodePort | 32379 | 32379 |

Both clusters share the native routing CIDR 10.64.0.0/11.

## Control plane and data plane

BGP distributes node, pod and LoadBalancer reachability
through the physical network fabric.

MPLS L3VPN provides private inter-datacenter transport.

ClusterMesh synchronizes workload identities, nodes,
endpoints and shared service information.

KVStoreMesh caches remote cluster state in the local
ClusterMesh etcd, reducing cross-datacenter connections.

Application traffic flows directly through the Cilium
eBPF dataplane and the underlying routed network.
It does not traverse the ClusterMesh API Server.

## ClusterMesh bootstrap

Prerequisites:

- Both Cilium installations are operational.
- Kubernetes contexts dc1 and dc2 are configured.
- Bidirectional node and pod connectivity is available.
- Cilium CLI supports --allow-mismatching-ca.
- TCP port 32379 is reachable between clusters.

Enable ClusterMesh on both existing Cilium releases
from the repository root:

```bash
for dc in dc1 dc2; do
  helm upgrade cilium oci://quay.io/cilium/charts/cilium \
    --version 1.20.1 \
    --namespace kube-system \
    --kube-context "$dc" \
    --reuse-values \
    -f kubernetes/cilium/common/clustermesh.yaml || break
done
```

Wait for both deployments:

```bash
for dc in dc1 dc2; do
  kubectl --context "$dc" -n kube-system \
    rollout status deploy/clustermesh-apiserver \
    --timeout=300s || break
done
```

Connect both clusters using their independent CAs:

```bash
cilium clustermesh connect \
  --context dc1 \
  --destination-context dc2 \
  --allow-mismatching-ca
```

Validate connectivity:

```bash
cilium clustermesh status --context dc1 --wait
cilium clustermesh status --context dc2 --wait
```

Inspect the discovered nodes:

```bash
for dc in dc1 dc2; do
  kubectl --context "$dc" -n kube-system \
    exec ds/cilium -- cilium-dbg node list
done
```

## Troubleshooting

### BGP speaker fails to bind TCP port 179

The Cilium agent requires the NET_BIND_SERVICE capability
when using localPort 179.

The capability is configured in kubernetes/cilium/common/values.yaml.

### ClusterMesh pod stuck at Init:0/1

If the clustermesh-remote-users ConfigMap is missing,
verify that clustermesh.config.enabled is set to true.

This configuration is included in kubernetes/cilium/common/clustermesh.yaml.

### ClusterMesh rollout temporarily reports 1 of 2 replicas

The deployment uses a rolling update strategy.
A temporary additional pod may be created while the
previous replica remains available.

Inspect ReplicaSets, pod events and readiness probes
before restarting components.

## Validated results

- Six Kubernetes nodes operational across two clusters.
- Six established Cilium BGP sessions.
- Eight allocated pod CIDRs propagated across MPLS L3VPN.
- Bidirectional inter-datacenter pod connectivity.
- Bidirectional LoadBalancer connectivity.
- Cross-datacenter DSR and client IP preservation.
- 3/3 Cilium agents connected in each cluster.
- 1/1 KVStoreMesh replicas connected in each cluster.
- All six nodes discovered through ClusterMesh.

### Initial latency measurements

| Direction | Average RTT | Packet loss | Samples |
|---|---|---|---|
| DC1 to DC2 | 7.098 ms | 0% | 4 |
| DC2 to DC1 | 6.520 ms | 0% | 4 |

These measurements are initial connectivity tests,
not sustained performance or availability benchmarks.

## Current limitations

- Single ClusterMesh API Server replica per cluster.
- NodePort-based ClusterMesh connectivity.
- Single Kubernetes control-plane node per cluster.
- Single MPLS provider path between datacenters.
- BGP Anycast is not implemented yet.

## Security

Do not commit kubeconfigs, TLS private keys,
Kubernetes Secrets or generated ClusterMesh credentials.

Preserve existing ClusterMesh connection configuration
during subsequent Helm upgrades.

The bootstrap procedure recreates the connection state
that is intentionally excluded from version control.

## Next steps

- Global Services
- Local service affinity
- Cross-datacenter application failover
- BGP Anycast
- Go-based synthetic monitoring
- eBPF observability
- SLIs, SLOs and error budgets
- Chaos engineering
- GitOps automation

## Global Services and Application Resilience

Global Services are implemented using Cilium ClusterMesh
with local backend affinity.

Each datacenter prioritizes its local application backends
to minimize latency and cross-datacenter bandwidth usage.

Remote backends provide automatic fallback when local
endpoints become unavailable.

### Experimental results

| Experiment | Result |
|---|---|
| DC1 local affinity | 100/100 local responses |
| DC2 local affinity | 100/100 local responses |
| DC1 application failover | Successful |
| DC1 application failback | Successful |
| Observed failed requests during failover | 1 |
| Observed interval between successful responses | ~2 seconds |

The failure was simulated by scaling the DC1 application
deployment to zero replicas.

The application recovered through the remote DC2 backend
without DNS changes or manual routing intervention.

The observed recovery interval is based on synthetic
HTTP probes and does not represent exact control-plane
convergence time.

### Anycast routing failover validation

After scaling the DC1 Anycast application to zero:

- Both DC1 Cilium speakers withdrew the Anycast prefix.
- Both DC2 speakers continued advertising the prefix.
- PE1 removed the locally learned eBGP paths.
- PE1 selected the remote VPNv4 route through PE2.
- Remote next-hop: 10.250.255.3.
- Remote site ASN: 65101.
- Observed outgoing MPLS VPN label: 21.

This validates application-driven route withdrawal
and automatic inter-datacenter routing failover
in the provider routing table, without manual
routing intervention.

End-to-end Anycast HTTP failover and exact convergence
time remain unmeasured.
