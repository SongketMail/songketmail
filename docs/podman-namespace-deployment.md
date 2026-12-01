---
okf_version: "0.2"
type: documentation
title: "Podman Namespace-Style Multi-Tenant Deployment Guide"
description: "Deployment guide for isolating and grouping SongketMail fabrics using Podman Pods, dedicated networks, labels, and rootless Linux users."
resource: "file:///docs/podman-namespace-deployment.md"
timestamp: "2026-12-01T10:36:42+08:00"
topics: [deployment, podman, quadlet, namespace, multi-tenant, ansible]
status: stable
---

# Podman Namespace-Style Multi-Tenant Deployment Guide

SongketMail achieves Kubernetes-namespace-style grouping and isolation in **rootless Podman 5+** without requiring Kubernetes. It combines **Podman Pods**, **dedicated bridge networks**, **cluster labels**, and **per-tenant rootless Linux users**.

---

## 1. Isolation & Grouping Architecture

| Kubernetes Concept | SongketMail / Podman Equivalent | Configuration Variable |
| :--- | :--- | :--- |
| **Namespace (Logical)** | Cluster-prefixed Pod, Network & Labels | `cluster_prefix`, `podman_network_name` |
| **Namespace (Hard OS Isolation)** | Dedicated rootless Linux user + `UserNS=keep-id` | `songketmail_user`, `songketmail_uid`, `songketmail_gid` |
| **Pod** | Systemd Quadlet `.pod` unit | `PodName={{ cluster_prefix }}_pod` |
| **NetworkPolicy / Isolation** | Dedicated `netavark` bridge subnet | `podman_network_subnet` |
| **PersistentVolume Root** | Node-isolated host directory | `storage_base_path` |

---

## 2. Deploying a New Namespace / Tenant

To deploy an isolated instance (for example, `staging` or `tenant_a`) alongside the default `songketmail` fabric, override the fabric variables in your inventory or via `--extra-vars`:

{% raw %}
```yaml
# Example: inventory/host_vars/staging.yml
is_limited_environment: false
cluster_prefix: "skm_staging"
podman_network_name: "skm_staging-net"
podman_network_subnet: "10.90.0.0/16"

songketmail_user: "skm_staging"
songketmail_uid: 2002
songketmail_gid: 2002
storage_base_path: "/var/srv/skm_staging"
```
{% endraw %}

Run the deployment playbook:

```bash
ansible-playbook -i inventory/hosts.ini site.yml -e "@inventory/host_vars/staging.yml"
```

---

## 3. Managing & Filtering Grouped Deployments

Once deployed, use the `fabric_cluster` label to inspect or manage a specific namespace:

```bash
# List all containers belonging to a namespace
podman ps -a --filter label=fabric_cluster=songketmail --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'

# Inspect pods and networks
podman pod ps --filter label=fabric_cluster=songketmail
podman network ls --filter label=fabric_cluster=songketmail

# Check systemd user persistence for the target user
systemctl --user status songketmail_pod-pod.service
```

---

## 4. Discovery-First Verification Checklist

Before modifying or troubleshooting a deployed namespace:
1. Verify rootless engine & socket health:
   ```bash
   podman info --format json | jq '{version: .version.Version, rootless: .host.security.rootless, cgroup: .host.cgroupVersion, network: .host.networkBackend}'
   curl -s --unix-socket /run/user/$(id -u)/podman/podman.sock http://d/v5.0.0/libpod/_ping
   ```
2. Confirm `UserNS=keep-id` ownership on `storage_base_path` matches `songketmail_uid:songketmail_gid`.
3. Confirm `loginctl enable-linger <songketmail_user>` is active for boot persistence.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-01*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
