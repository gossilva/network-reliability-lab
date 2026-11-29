# Network automation

The declarative topology definitions in [topology/](../topology/) are the source of device addressing and links. The [Python generator](../tools/fabric-generator/) produces per-device variables; Jinja2 templates render IOS configuration; Ansible applies and validates it.

- `inventory/`: hosts and generated per-device variables, plus common routing policy.
- `templates/`: IOS configurations.
- `playbooks/`: deployment, routing policies and validation.

Run commands from the repository root using the existing virtual environment and inventory configuration. Review the generated diff before applying changes. Do not commit passwords, private keys or kubeconfigs.

```bash
python tools/fabric-generator/generate.py --write
ansible-playbook automation/playbooks/validate-fabric.yml --ask-pass
```

Validation checks include interface state, established BGP sessions, BFD, expected CEF next-hops and reachability. Losing a redundant path is a degraded state even if traffic still succeeds.

In the spine failure experiment, the BFD retest observed 809.54 ms between successful ICMP replies while the spine remained down. This is not an exact BFD detection or BGP convergence measurement.
