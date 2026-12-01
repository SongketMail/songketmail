---
okf_version: "0.2"
type: documentation
title: "SongketMail: Secure Email Server Fabric"
description: "Welcome to SongketMail, an enterprise-grade, highly secure, and scalable email server baseline."
resource: "file:///docs/index.md"
timestamp: 2026-07-04T12:00:00Z
topics: [songketmail, email, portal, documentation]
status: stable
---
# 🏠 SongketMail: Secure Email Server Fabric

Welcome to **SongketMail**, an enterprise-grade, highly secure, and scalable email server baseline orchestrated using **Ansible** and unprivileged **Podman 5+ Quadlets**.

By enforcing the **"Persistence Trinity"** strategy—combining network/pod fabric isolation, native user-level systemd Quadlet orchestration, and node-isolated host storage paths—this setup delivers absolute storage sovereignty and state isolation without root privileges.

---

## 🌟 The "SongketMail" Persistence Trinity

The deployment design strictly adheres to three architectural pillars:

1. **Fabric Isolation**: Cluster-prefixed network/pod zone isolation keeps internal DB and TCP streams secure.
2. **Quadlet systemd**: Delegated directly to unprivileged systemd user session manager via Podman 5 Quadlets.
3. **Sovereign Storage**: Node-isolated directories owned strictly by `2001:2001` on the host OS natively.

---

## 🛠️ Security & Namespace Mapping

- **Storage Sovereignty**: Namespace mapping using `keep-id:uid=2001,gid=2001` preserves host and container permissions natively.
- **Systemd Lingering**: Enables background services to run continuously without active SSH sessions via `loginctl enable-linger`.
- **Host-Level Isolation**: Standardized path structures under `/var/srv/songketmail` aligned with the architectural blueprint.
- **Symmetric Privilege**: Superuser privileges for OS tuning separated from unprivileged Quadlet container specifications.
- **User-level Systemd**: Explicit configuration of `XDG_RUNTIME_DIR` and `DBUS_SESSION_BUS_ADDRESS` environment context in Ansible.
- **Decoupled Service Fabric**: A 7-service unprivileged mesh communicating on a dedicated bridge network.

---

## 📊 Optimized Deployment Stack

| Component | Description |
|---|---|
| **Runtime** | Podman 5.0+ (Rootless with UserNS=keep-id) |
| **Standards** | Ansible FQCN, systemd Quadlet, UID/GID 2001 Mapping |
| **Base Directory** | `/var/srv/songketmail` (13 customized subdirectories) |
| **Mail Protocol Ingress** | BunkerWeb WAF, Client IP via PROXY protocol |

---

## 📚 Deep Research Series

Explore our interactive and interconnected deep research topics:

1. [Rootless Podman 5+ & Quadlets](podman-rootless.md)
2. [Ansible FQCN Best Practices](ansible-fqcn.md)
3. [Postfix & Dovecot Integration Patterns](postfix-dovecot.md)
4. [S3-Compatible Object Storage Options](s3-storage.md)
5. [Open-Source Webmail Clients Comparison](webmail-clients.md)
6. [BunkerWeb Proxy and Mail Protocol Handling](bunkerweb-proxy.md)
7. [Comprehensive Architectural Blueprint](architectural-blueprint.md)
8. [AI-Assisted Development: Gemini + Jules](ai-dev.md)
9a. [Creating a GitHub Pages Site with Jekyll](creating-a-github-pages-site-with-jekyll.md)
9b. [GitHub Pages Automation Setup Guide](github-pages-setup.md)
10. [Project References & Resource Compilation](references.md)
11. [DockPod Control Plane Integration](dockpod-integration.md)
12. [Google Jules End-to-End Operational Plan](jules-planning.md)
13. [ASIMP OS Hardening and Compliance Report](asimp-hardening-report.md)
14. [SOP: Knowledge-First Discovery & Context Preservation Protocol](SOP-KNOWLEDGE-FIRST-DISCOVERY.md)
15. [WSL Ubuntu 26.04 Development & Jules CLI Feedback](wsl-development-feedback.md)
16. [Ansible Configuration Review and Adoption Assessment](ANSIBLE-ADOPTION-REVIEW.md)
17. [Mail Web Application Ingress Verification](mail-web-app-verification.md)
18. [Ansible Playbook and Related Documents Map](ansible-playbook-map.md)
20. [Proxmox and Ceph Hyper-Converged Integration](proxmox-ceph-hci.md)
21. [Ceph Native Deployment on Ubuntu 26.04 Server LTS](ceph-ubuntu-deployment.md)
22. [Geolocated Regional Data Center Design](regional-design-proxmox-ceph.md)
23. [Enterprise Kubernetes & Distributed Ceph Architecture](k8s-ceph-design.md)
24. [Proxmox VE Enterprise Datacentre Architecture](proxmox-datacenter-architecture.md)
26. [FreeBSD Options & Bhyve Hypervisor Architecture](freebsd-bhyve-solutions.md)

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-07-25*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
