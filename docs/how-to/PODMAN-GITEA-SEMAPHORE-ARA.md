---
okf_version: "0.2"
type: "documentation"
title: "Rootless Podman Quadlets for Gitea, SemaphoreUI, and ARA (PostgreSQL Latest)"
description: "How-to guide for deploying Gitea, SemaphoreUI, and ARA Ansible Records backed by PostgreSQL latest using rootless Podman."
topics: ["podman", "gitea", "semaphoreui", "ara", "postgresql"]
resource: "file:///docs/how-to/PODMAN-GITEA-SEMAPHORE-ARA.md"
timestamp: "2026-12-01T23:28:30+08:00"
status: stable
---

# Rootless Podman for Gitea, SemaphoreUI, and ARA (Pigsty PostgreSQL)

All three management services (**Gitea**, **SemaphoreUI**, and **ARA**) use **Pigsty PostgreSQL** ([https://pigsty.io/docs/setup/docker/](https://pigsty.io/docs/setup/docker/)) in rootless Podman as their database backend.

## 1. Gitea + PostgreSQL `latest`
See [GITEA-POSTGRESQL-PODMAN-SETUP.md](GITEA-POSTGRESQL-PODMAN-SETUP.md) for full rootless Podman + PostgreSQL setup.

## 2. SemaphoreUI (Ansible Automation UI + PostgreSQL `latest`)
```bash
podman run -d --name skm-semaphore -p 127.0.0.1:3000:3000 \
  -e SEMAPHORE_DB_DIALECT=postgres \
  -e SEMAPHORE_DB_HOST=127.0.0.1 \
  -e SEMAPHORE_DB_PORT=5432 \
  -e SEMAPHORE_DB_USER=semaphore \
  -e SEMAPHORE_DB_PASS=changeme \
  -e SEMAPHORE_DB_NAME=semaphore \
  -e SEMAPHORE_ADMIN=admin \
  -e SEMAPHORE_ADMIN_PASSWORD=changeme \
  -e SEMAPHORE_ADMIN_NAME=Admin \
  -e SEMAPHORE_ADMIN_EMAIL=admin@songketmail.internal \
  docker.io/semaphoreui/semaphore:latest
```

## 3. ARA (Ansible Records + PostgreSQL `latest`)
```bash
podman run -d --name skm-ara -p 127.0.0.1:8000:8000 \
  -e ARA_DATABASE_ENGINE=django.db.backends.postgresql \
  -e ARA_DATABASE_NAME=ara \
  -e ARA_DATABASE_USER=ara \
  -e ARA_DATABASE_PASSWORD=changeme \
  -e ARA_DATABASE_HOST=127.0.0.1 \
  -e ARA_DATABASE_PORT=5432 \
  docker.io/recordsansible/ara-api:latest
```

## 4. HTTPS via Smallstep Private CA
All management UIs and APIs must be served over **HTTPS** using certificates issued by SongketMail's **Smallstep Private CA** (`https://ca.songketmail.internal:9000/acme/acme/directory`):

- `https://git.songketmail.internal` → `127.0.0.1:3001` (Gitea)
- `https://semaphore.songketmail.internal` → `127.0.0.1:3000` (SemaphoreUI)
- `https://ara.songketmail.internal` → `127.0.0.1:8000` (ARA)
- `https://pigsty.songketmail.internal` → `127.0.0.1:8088` (Pigsty UI)

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-01*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
