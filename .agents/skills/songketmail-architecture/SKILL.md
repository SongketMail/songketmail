---
okf_version: "0.2"
type: agent_skill
title: "SongketMail Architecture Skill"
name: songketmail-architecture
description: "Teaches AI agents the architectural rules, the Persistence Trinity, per-service Pod isolation, and keep-id mapping requirements for SongketMail."
resource: "file:///.agents/skills/songketmail-architecture/SKILL.md"
timestamp: "2026-12-02T16:15:00+08:00"
topics: [skills, architecture, songketmail, systemd, podman, tls]
status: stable
---

# 🏗️ SongketMail Architecture Skill

This skill teaches Google Antigravity and other AI agents the core architectural guidelines of the SongketMail persistence system, container services, and storage mappings.

## 🎯 When to use this skill
- Use this skill when designing, auditing, modifying, or troubleshooting the SongketMail service stack.
- This is helpful when validating volume storage structures, service namespaces, and permission models.

## 🛠️ The SongketMail Container Services
SongketMail is composed of **nine decoupled mail container services** running in per-service rootless Pods over a dedicated user-level network bridge (`songketmail-net`), fronted by base-OS HAProxy (`send-proxy-v2` on TLS-only ports `443`, `465`, `587`, `993`, `8443`):
1.  **`proxy`**: Reverse proxy utilising BunkerWeb All-In-One WAF (TLS mail streams on unprivileged ports `8465`/`8587`/`8993`/`8143`, HTTPS webmail/Keycloak/JMAP on `8443`, Podman `DNS_RESOLVERS`, reading Smallstep certs from `/etc/ssl/smallstep-certs`).
2.  **`postfix`**: Mail Transfer Agent (MTA, `boky/postfix`) handling SMTP relaying with targeted config overrides (`/etc/postfix/songketmail-main.cf`).
3.  **`dovecot`**: Mail Delivery Agent (MDA) managing IMAPS/LMTP and mailbox structures, authenticating via Keycloak OAuth2 (`XOAUTH2`/`OAUTHBEARER` token introspection + TLS ROPC).
4.  **`db`**: PostgreSQL (`postgres:16-alpine` paired with `/var/lib/postgresql/data:Z`) storing mail and Keycloak databases, authenticated via `podman secret`.
5.  **`s3`**: RustFS S3-compatible object storage for remote, compressed, and dispersed mailbox objects (`RUSTFS_SECRET_KEY` injected via `podman secret`).
6.  **`web`**: Roundcube webmail client (upstream `web:80` behind BunkerWeb TLS termination, wired for Generic OIDC/XOAUTH2 SSO against Keycloak).
7.  **`rspamd`**: Spam filtering, DKIM/DMARC signing, and antivirus checks (`HealthStartPeriod=60s`).
8.  **`smallstep`**: Internal Step-CA ACME server (`DOCKER_STEPCA_INIT_ACME=true`) issuing short-lived TLS certificates into `smallstep/certs` (`/home/step/certs:Z`) while isolating private keys and password files in `smallstep/secrets` (`/home/step/secrets:Z`, never shared with `proxy`).
9.  **`keycloak`**: PostgreSQL-backed Keycloak 26 OIDC/OAuth2 identity provider (`UserNS=keep-id:uid=1000,gid=1000`, `NetworkAlias=keycloak.songketmail.internal`) authenticating Dovecot and Roundcube SSO.

Alongside the mail fabric, the **Ops Control Plane (`skm_ops` Quadlets)** runs on an isolated `skm_ops_net.network` with five rootless systemd services: `skm-ops-postgres` (`postgres:16-alpine`), `skm-gitea` (sovereign Git mirror, `INSTALL_LOCK=true`), `skm-semaphore` (Ansible UI with `UserNS=keep-id:uid=1001,gid=1001` and persistent `/var/lib/semaphore/pylibs` ARA client), `skm-ara` (PostgreSQL-backed Ansible telemetry), and `skm-grafana` (observability UI, `UserNS=keep-id:uid=472,gid=472`).

## 🏛️ The Persistence Trinity Strategy
AI agents must align every design decision with the Persistence Trinity:

1.  **Fabric Isolation (Cluster-Prefixed Networks & Per-Service Pods)**
    - All Podman network, pod, and container objects must utilise the configured prefix (e.g., `songketmail_net`, `songketmail_<service>_pod`).
    - Each mail service runs in its own `.pod` unit (`skm_service_pod.pod`) declaring explicit {% raw %}`NetworkAlias={{ cluster_prefix }}-{{ item }}`{% endraw %} and `PublishPort=` at the `[Pod]` level so `aardvark-dns` resolves every service cleanly and multiple parallel mail fabrics can co-exist on a single host with zero port or namespace conflicts.
2.  **Native Orchestration via User-Level Systemd Quadlets**
    - High-level orchestrations must utilise systemd Quadlets rather than docker-compose or ad-hoc `podman run` scripts.
    - Quadlet configurations (`.container`, `.pod`, `.network`) are placed under the user's home directory (`~/.config/containers/systemd/`).
3.  **Node-Isolated Host Storage & Sovereignty**
    - All persistent volumes point to host directories under a strict `0700` parent storage root (`/var/srv/songketmail` or parameterised `storage_base_path`).
    - **Per-Daemon User Namespace Keep-ID Mapping** maps each non-root daemon natively to the host service user (`proxy=101:101`, `s3=10001:10001`, `rspamd=11333:11333`, `smallstep=1000:1000`, `keycloak=1000:1000`, `semaphore=1001:1001`, `grafana=472:472`; default rootless userns for `dovecot` and `web` master processes):
      ```ini
      UserNS=keep-id:uid=2001,gid=2001
      ```
    - This preserves native host ownership for backups, auditing, and cross-pod read-only cert sharing with no root/sudo privileges required.

## 🗄️ Storage Paths & Subdirectories
The fabric enforces a strict host-level directory schema under a `0700` parent root (`/var/srv/songketmail`). There are **17 specific folders** owned by the `songketmail` service user (UID/GID 2001):
1.  `nginx/conf` - Reverse proxy site configurations.
2.  `certs` - SSL/TLS certificates and keys.
3.  `postfix/config` - Postfix maps, virtual lookup policies, and baseline `main.cf`.
4.  `postfix/spool` - Active, deferred, and incoming mail queues.
5.  `dovecot/config` - Dovecot configuration overrides (`dovecot.conf`, `dovecot-oauth2*.conf.ext`), SSL directives, and protocol policies.
6.  `dovecot/indexes` - Fast metadata storage indexes for IMAP/POP operations.
7.  `dovecot/cache` - Local NVMe caching folders.
8.  `postgres/data` - PostgreSQL mail and Keycloak databases.
9.  `rustfs/data` - Object blocks storage for RustFS S3 backend.
10. `roundcube/config` - Webmail client plugin and site settings.
11. `roundcube/db` - Local SQLite/metadata tables for Roundcube client sessions.
12. `rspamd/config` - Filter rules, local symbols, and classifier settings.
13. `rspamd/data` - Local database cache for spam neural weights and history.
14. `smallstep/certs` - Internal Step-CA root and leaf certificates shared read-only with BunkerWeb.
15. `smallstep/secrets` - Internal Step-CA private keys and password file (mounted exclusively into `smallstep`, never shared with `proxy`).
16. `keycloak/data` - Keycloak runtime data and themes (realms, users, and clients persisted in PostgreSQL `keycloak` DB).
17. `roundcube/custom` - Custom Roundcube PHP config overrides (`oauth.inc.php`) mounted read-only at `/var/roundcube/config`.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
