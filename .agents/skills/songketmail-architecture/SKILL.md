---
okf_version: "0.2"
type: agent_skill
title: "SongketMail Architecture Skill"
name: songketmail-architecture
description: "Teaches AI agents the architectural rules, the Persistence Trinity, per-service Pod isolation, and keep-id mapping requirements for SongketMail."
resource: "file:///.agents/skills/songketmail-architecture/SKILL.md"
timestamp: "2026-12-02T10:10:00+08:00"
topics: [skills, architecture, songketmail, systemd, podman, tls]
status: stable
---

# 🏗️ SongketMail Architecture Skill

This skill teaches Google Antigravity and other AI agents the core architectural guidelines of the SongketMail persistence system, container services, and storage mappings.

## 🎯 When to use this skill
- Use this skill when designing, auditing, modifying, or troubleshooting the SongketMail service stack.
- This is helpful when validating volume storage structures, service namespaces, and permission models.

## 🛠️ The SongketMail Container Services
SongketMail is composed of **eight decoupled mail container services** running in per-service rootless Pods over a dedicated user-level network bridge (`songketmail-net`), fronted by base-OS HAProxy (`send-proxy-v2` on TLS-only ports `443`, `465`, `587`, `993`, `8443`):
1.  **`proxy`**: Reverse proxy utilising BunkerWeb All-In-One WAF (TLS mail streams `465`/`587`/`993` and HTTPS webmail/JMAP, reading Smallstep certs from `/etc/ssl/smallstep-certs`).
2.  **`postfix`**: Mail Transfer Agent (MTA, `boky/postfix`) handling SMTP relaying with targeted config overrides (`/etc/postfix/songketmail-main.cf`).
3.  **`dovecot`**: Mail Delivery Agent (MDA) managing IMAP/LMTP and mailbox structures (fail-closed `passdb` until SQL auth is wired).
4.  **`db`**: PostgreSQL (`postgres:16-alpine` paired with `/var/lib/postgresql/data:Z`) storing virtual accounts, domains, and alias maps, authenticated via `podman secret`.
5.  **`s3`**: RustFS S3-compatible object storage for remote, compressed, and dispersed mailbox objects (`RUSTFS_SECRET_KEY` injected via `podman secret`).
6.  **`web`**: Roundcube webmail client (upstream `web:80` behind BunkerWeb TLS termination).
7.  **`rspamd`**: Spam filtering, DKIM/DMARC signing, and antivirus checks (`HealthStartPeriod=60s`).
8.  **`smallstep`**: Internal Step-CA ACME server issuing short-lived TLS certificates into `smallstep/certs` (`/home/step/certs:Z`).

Alongside the mail fabric, the **Ops Control Plane (`skm_ops` Quadlets)** runs on an isolated `skm_ops_net.network` with five rootless systemd services: `skm-ops-postgres` (`postgres:16-alpine`), `skm-gitea` (sovereign Git mirror, `INSTALL_LOCK=true`), `skm-semaphore` (Ansible UI), `skm-ara` (PostgreSQL-backed Ansible telemetry), and `skm-grafana` (observability UI, `UserNS=keep-id:uid=472,gid=472`).

## 🏛️ The Persistence Trinity Strategy
AI agents must align every design decision with the Persistence Trinity:

1.  **Fabric Isolation (Cluster-Prefixed Networks & Per-Service Pods)**
    - All Podman network, pod, and container objects must utilise the configured prefix (e.g., `songketmail_net`, `songketmail_<service>_pod`).
    - Each mail service runs in its own `.pod` unit (`skm_service_pod.pod`) declaring explicit {% raw %}`NetworkAlias={{ cluster_prefix }}-{{ item }}`{% endraw %} and `PublishPort=` at the `[Pod]` level so `aardvark-dns` resolves every service cleanly and multiple parallel mail fabrics can co-exist on a single host with zero port or namespace conflicts.
2.  **Native Orchestration via User-Level Systemd Quadlets**
    - High-level orchestrations must utilise systemd Quadlets rather than docker-compose or ad-hoc `podman run` scripts.
    - Quadlet configurations (`.container`, `.pod`, `.network`) are placed under the user's home directory (`~/.config/containers/systemd/`).
3.  **Node-Isolated Host Storage & Sovereignty**
    - All persistent volumes point to host directories under `/var/srv/songketmail` or a parameterised storage root.
    - **User Namespace Keep-ID Mapping** is enforced where containers require native host-user ownership:
      ```ini
      UserNS=keep-id:uid=2001,gid=2001
      ```
    - This maps the unprivileged user/group UID/GID natively inside and outside the container so files are owned directly by the host service user with no root/sudo privileges required for backups, auditing, or management.

## 🗄️ Storage Paths & Subdirectories
The fabric enforces a strict host-level directory schema under `/var/srv/songketmail`. There are **14 specific folders** provisioned with `0700` permissions and owned by the `songketmail` user (UID/GID 2001):
1.  `nginx/conf` - Reverse proxy site configurations.
2.  `certs` - SSL/TLS certificates and keys.
3.  `postfix/config` - Postfix maps, virtual lookup policies, and baseline `main.cf`.
4.  `postfix/spool` - Active, deferred, and incoming mail queues.
5.  `dovecot/config` - Dovecot configuration overrides (`dovecot.conf`), SSL directives, and protocol policies.
6.  `dovecot/indexes` - Fast metadata storage indexes for IMAP/POP operations.
7.  `dovecot/cache` - Local NVMe caching folders.
8.  `postgres/data` - PostgreSQL virtual mailbox maps databases.
9.  `rustfs/data` - Object blocks storage for RustFS S3 backend.
10. `roundcube/config` - Webmail client plugin and site settings.
11. `roundcube/db` - Local SQLite/metadata tables for Roundcube client sessions.
12. `rspamd/config` - Filter rules, local symbols, and classifier settings.
13. `rspamd/data` - Local database cache for spam neural weights and history.
14. `smallstep/certs` - Internal Step-CA root and leaf certificates shared read-only with BunkerWeb.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
