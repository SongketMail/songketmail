---
okf_version: "0.2"
type: "documentation"
title: "Rootless Podman Quadlets for Gitea, SemaphoreUI, and ARA"
description: "How-to guide for deploying Gitea, SemaphoreUI, and ARA Ansible Records alongside SongketMail using rootless Podman."
topics: ["podman", "gitea", "semaphoreui", "ara", "ansible"]
resource: "file:///docs/how-to/PODMAN-GITEA-SEMAPHORE-ARA.md"
timestamp: "2026-12-01T23:22:00+08:00"
status: stable
---

# Rootless Podman Quadlets for Gitea, SemaphoreUI, and ARA

This guide summarises how to run **Gitea** (GitOps), **SemaphoreUI** (Ansible Web UI), and **ARA** (Ansible Run Analysis) as rootless Podman services alongside SongketMail.

## 1. Gitea + PostgreSQL
See [GITEA-POSTGRESQL-PODMAN-SETUP.md](GITEA-POSTGRESQL-PODMAN-SETUP.md) for full rootless Podman + PostgreSQL setup.

## 2. SemaphoreUI (Ansible Automation UI)
Run SemaphoreUI in rootless Podman on port `3000`:
```bash
podman run -d --name skm-semaphore -p 3000:3000 \
  -e SEMAPHORE_DB_DIALECT=bolt \
  -e SEMAPHORE_ADMIN=admin \
  -e SEMAPHORE_ADMIN_PASSWORD=changeme \
  -e SEMAPHORE_ADMIN_NAME=Admin \
  -e SEMAPHORE_ADMIN_EMAIL=admin@songketmail.internal \
  docker.io/semaphoreui/semaphore:latest
```

## 3. ARA (Ansible Records)
Run ARA API server in rootless Podman on port `8000` and point `ansible.cfg` callback plugins to it:
```bash
podman run -d --name skm-ara -p 8000:8000 \
  docker.io/recordsansible/ara-api:latest
```

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-01*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
