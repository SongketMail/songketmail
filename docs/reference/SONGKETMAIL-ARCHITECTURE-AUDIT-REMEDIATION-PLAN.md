---
okf_version: "0.2"
type: "reference"
title: "SongketMail Architecture Audit & Cluster-Readiness Remediation Blueprint"
description: "File-by-file engineering remediation plan implementing the 19-member Council verdict across Podman Quadlets, Ansible/SemaphoreUI/ARA, Gitea GitOps, Smallstep TLS, and multi-node clustering."
topics: ["architecture", "remediation", "podman", "ansible", "tls"]
resource: "file:///docs/reference/SONGKETMAIL-ARCHITECTURE-AUDIT-REMEDIATION-PLAN.md"
timestamp: "2026-12-02T10:30:00+08:00"
status: stable
---

# SongketMail Architecture Audit & Cluster-Readiness Remediation Blueprint

This reference blueprint translates the unanimous **19-member Council of High Intelligence verdict** ([`COUNCIL-SONGKETMAIL-PRODUCTION-CLUSTER-AUDIT-20261202.md`](../explanation/COUNCIL-SONGKETMAIL-PRODUCTION-CLUSTER-AUDIT-20261202.md)) into an exact, auditable engineering plan covering every verified defect at commit `05be368`.

---

## 1. Verified Defect & Remediation Matrix (Commit `05be368`)

| # | Severity | Audited File / Component | Verified Defect | Exact Remediation |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **CRITICAL** | `roles/podman_quadlet/templates/db.container` | Uses `docker.io/pgsty/pigsty:latest` (Debian 13 Ansible sandbox, not a Postgres container) with `/var/lib/postgresql/data`. | Switch to pinned **`docker.io/library/postgres:16-alpine`** with `/var/lib/postgresql/data:Z` **or** pinned **`docker.io/library/postgres:18-alpine`** with `/var/lib/postgresql:Z`. Reserve Pigsty `v4.6.0` for dedicated VMs/bare-metal. |
| **2** | **CRITICAL** | `roles/host_prepare/tasks/ingress.yml:18` | `notify: Restart haproxy` references a handler, but `roles/host_prepare/handlers/` does not exist (immediate Ansible crash). | Create `roles/host_prepare/handlers/main.yml` defining `Restart haproxy` via `ansible.builtin.service`. |
| **3** | **CRITICAL** | `playbooks/requirements.yml` | Lists only `containers.podman`; omits `ansible.posix` (`sysctl`, `profile_tasks`) and `community.general` (`modprobe`). | Add `ansible.posix` and `community.general` with pinned minimum versions; provide offline vendoring/collection cache instructions for Galaxy timeouts. |
| **4** | **CRITICAL** | `roles/podman_quadlet/templates/proxy.container` & `skm_service_pod.pod` | `proxy` targets `http://...-web:8080` (Roundcube listens on **80**), listens on SMTP `25` while Pod publishes `8465/8587/8993`, uses container names instead of Pod `NetworkAlias=`, and duplicates `proxy_protocol` with HAProxy `send-proxy-v2`. | Add explicit `NetworkAlias=` on every per-service `.pod` (`skm_service_pod.pod`), fix web upstream to port `80` (or HTTPS `443`), align mail stream ports (`465`, `587`, `993`), terminate PROXY v2 at exactly one hop, and stop overriding `boky/postfix`'s entrypoint. |
| **5** | **CRITICAL** | `roles/podman_quadlet/templates/smallstep.container` & `proxy.container` | `smallstep.container` mounts `/home/step/config` instead of `/home/step/certs`; `proxy.container` mounts an empty `smallstep/config/certs` dir and sets `GENERATE_SELF_SIGNED_SSL=yes`. | Mount `smallstep/certs:/home/step/certs:Z` in `smallstep.container`, mount `smallstep/certs:/etc/ssl/smallstep-certs:ro,Z` in `proxy.container`, and remove `GENERATE_SELF_SIGNED_SSL=yes`. |
| **6** | **CRITICAL** | `postfix.container` & `dovecot.container` | Empty host bind-mounts over `/etc/postfix:Z` and `/etc/dovecot:Z` wipe image defaults on boot; `skm_test-rspamd` enters restart loop during cold map download. | Pre-template `main.cf`, `master.cf`, and `dovecot.conf` (including Obox/S3 and TLS directives) via Ansible before starting units; add `HealthStartPeriod=60s` to `rspamd.container`. |
| **7** | **CRITICAL** | `group_vars/all.yml:46`, `s3.container:12`, `deploy_ops_stack.yml:14`, `scripts/check_secrets.sh` | Hardcoded passwords (`super_secure_db_pass`, `rustfs_secure_pass`, `changeme`) committed in public Git; `check_secrets.sh` misses YAML/INI secrets. | **Rotate all 3 leaked credentials**, store strictly in Ansible Vault / `podman secret` (`Secret=...,type=env`), and extend `scripts/check_secrets.sh` to flag plaintext password assignments in YAML/INI/Quadlet templates. |
| **8** | **CRITICAL** | `playbooks/deploy_ops_stack.yml` | Uses imperative `podman run -d` (all 5 Ops containers exited on host restart), plaintext HTTP on `127.0.0.1`, and misnames `grafana` as `skm-pigsty`. | Convert all Ops services (`skm-ops-postgres`, `skm-gitea`, `skm-semaphore`, `skm-ara`, `skm-grafana`) into rootless user systemd Quadlets (`~/.config/containers/systemd/`) with `loginctl enable-linger`, TLS in transit, and honest naming. |
| **9** | **HIGH** | `ansible.cfg` & `group_vars/all.yml:7` | Global `become = True` breaks rootless `scope: user` systemd and `podman unshare`; `is_limited_environment: true` silently skips real setup; no `ara_default` callback wired. | Remove global `become = True` (scope per-play/task), default `is_limited_environment: false` (explicit sandbox CI flag), wire `ara_default` callback (`ARA_API_CLIENT=http`, `ARA_API_SERVER`), and fix `inventory = inventory/hosts.yml`. |
| **10** | **HIGH** | GitOps, Dependabot, QMD RAG & Cluster Path | SemaphoreUI has no provisioned project/templates; Gitea has no GitHub mirror; 12 Dependabot alerts (`Gemfile.lock`); QMD local RAG returns 0 docs; local `/var/srv` bind-mounts block multi-node scale-out. | Provision SemaphoreUI declaratively via API; configure Gitea↔GitHub TLS mirror; triage Dependabot `Gemfile.lock`; index `songketmail` in QMD; execute Phase-1 reboot & `<15m` RPO restore drill before Phase-2 HA clustering. |

---

## 2. Target Architecture: End-to-End TLS & Plane Separation

Even on a single host during **Phase 1**, isolate the **Control Plane** (`skm_ops_net`) from the **Mail Data Plane** (`songketmail-net`) so moving Control Plane to a dedicated Ops host or scaling Mail Data Plane to Node 2/3 in **Phase 2** requires **zero Quadlet rewrites**—only Ansible inventory changes.

```mermaid
flowchart TB
    subgraph Ext["External Clients & Remote Git"]
        Client["Mail / Web / Admin Clients"]
        GH["GitHub (SongketMail/songketmail)\nTLS / SSH Mirror"]
    end

    subgraph BaseOS["Base OS Ingress Layer"]
        HAP["HAProxy (Host)\n443 / 465 / 587 / 993 / 8443\nTLS Passthrough / PROXY v2"]
    end

    subgraph ControlPlane["Control Plane — Rootless Quadlets (skm_ops_net)"]
        CA["Smallstep Private CA\n(ca.songketmail.internal:9000)\nACMEv2 + Internal mTLS Certs"]
        Gitea["Gitea Quadlet\n(https://git.songketmail.internal)"]
        Sem["SemaphoreUI Quadlet\n(https://semaphore.songketmail.internal)"]
        ARA["ARA API & UI Quadlet\n(https://ara.songketmail.internal)"]
        OpsPG["Ops PostgreSQL Quadlet\n(sslmode=verify-full)"]
        Graf["Grafana Quadlet\n(https://monitor.songketmail.internal)"]
    end

    subgraph MailPlane["Mail Data Plane — Per-Service Rootless Pods (songketmail-net)"]
        Proxy["BunkerWeb Proxy Pod\n(8443/8465/8587/8993)"]
        Web["Roundcube Web Pod (TLS)"]
        Postfix["Postfix MTA Pod (TLS)"]
        Dovecot["Dovecot IMAP/JMAP Pod (TLS)"]
        Rspamd["Rspamd Pod"]
        MailPG["Mail PostgreSQL Pod\n(sslmode=verify-full)"]
        S3["RustFS S3 Pod (TLS)\n(Phase 2: Ceph RGW)"]
    end

    Client -->|TLS 1.3| HAP
    HAP -->|TLS + PROXY v2| Proxy
    Gitea <-->|TLS Push/Pull Mirror| GH
    Sem -->|Git Pull over TLS| Gitea
    Sem -->|Ansible + ara_default HTTPS| ARA
    Sem -->|Ansible over SSH/TLS| MailPlane
    Gitea & Sem & ARA -->|TLS verify-full| OpsPG
    CA -.->|ACMEv2 / X.509 Certs| Proxy
    CA -.->|Internal Certs| ControlPlane
    CA -.->|Internal Certs| MailPlane
    Proxy -->|TLS| Web & Postfix & Dovecot
    Postfix <--> Rspamd
    Postfix & Dovecot -->|TLS verify-full| MailPG
    Dovecot -->|S3 over TLS| S3
```

---

## 3. Ansible + SemaphoreUI + ARA + Gitea Execution Contract

### 3.1 `ansible.cfg` (ARA Wired + Scoped Privilege)
{% raw %}
```ini
[defaults]
inventory = inventory/hosts.yml
host_key_checking = False
roles_path = roles:playbooks/roles
stdout_callback = ansible.builtin.default
callbacks_enabled = ansible.posix.profile_tasks, ara_default

[privilege_escalation]
become = False
become_method = sudo
become_ask_pass = False

[ssh_connection]
pipelining = True
```
{% endraw %}

Environment variables injected by **SemaphoreUI** on every Task Template run:
```bash
ARA_API_CLIENT=http
ARA_API_SERVER=https://ara.songketmail.internal
ARA_API_CA_CERT=/var/srv/songketmail/smallstep/certs/root_ca.crt
```

### 3.2 Gitea Dual-Remote GitOps Flow
1. **Primary Sovereign Remote**: Self-hosted **Gitea Quadlet** (`https://git.songketmail.internal/songketmail/songketmail.git`).
2. **Remote Backup / Public Upstream**: GitHub (`https://github.com/SongketMail/songketmail.git`).
3. **Mirroring**: Configure Gitea **Push Mirror** (or scheduled signed mirror sync over TLS/SSH) so commits pushed to Gitea automatically replicate to GitHub **only after** `./scripts/check_secrets.sh` and `pytest` pass.
4. **SemaphoreUI Source**: SemaphoreUI pulls playbooks exclusively from Gitea over TLS (verifying Smallstep `root_ca.crt`), runs Ansible with Ansible Vault secrets, and streams every playbook/task/host telemetry record to **ARA**.

### 3.3 Mandatory TLS-in-Transit Matrix

| Hop | Protocol / Enforcement | Certificate Authority |
| :--- | :--- | :--- |
| External Client → HAProxy (`443`, `465`, `587`, `993`, `8443`) | TLS 1.3 (public ACME or Smallstep ACMEv2) | Let's Encrypt / Smallstep CA |
| BunkerWeb Proxy → Roundcube / Dovecot JMAP | HTTPS (`TLS 1.3`), no plain `http://` | Smallstep Private CA |
| Postfix ↔ Dovecot ↔ Rspamd | STARTTLS / TLS (`smtpd_tls_security_level=encrypt`) | Smallstep Private CA |
| Gitea / SemaphoreUI / ARA / Postfix / Dovecot → PostgreSQL | `sslmode=verify-full` + `sslrootcert` | Smallstep Private CA |
| Dovecot Obox → RustFS S3 (Phase 2: Ceph RGW) | HTTPS S3 endpoint (`verify_ssl=yes`) | Smallstep Private CA |
| SemaphoreUI → ARA API & Gitea API | HTTPS (`ARA_API_CA_CERT`, `GIT_SSL_CAINFO`) | Smallstep Private CA |
| Smallstep Root CA Rotation | **MANUAL ONLY** (Council Dealbreaker — never automated in `site.yml`) | Human Operator Quorum |

---

## 4. Phased Implementation & Cluster-Readiness Gates

### Phase 1A — Critical Fixes & Secret Hygiene (Completed 2026-12-02)
- [x] Rotate all 3 leaked passwords (`postgres_password`, `RUSTFS_SECRET_KEY`, `ops_db_password`); move into `podman secret` + Ansible Vault.
- [x] Extend `scripts/check_secrets.sh` to detect hardcoded YAML/INI/Quadlet passwords.
- [x] Fix `db.container` (`postgres:16-alpine` + `/var/lib/postgresql/data:Z`).
- [x] Create `roles/host_prepare/handlers/main.yml` (`Restart haproxy`).
- [x] Update `playbooks/requirements.yml` with `ansible.posix` and `community.general`.
- [x] Set `become = False` in `ansible.cfg` (scope `become: yes` per rootful play/task) and default `is_limited_environment: false`.

### Phase 1B — Mail Quadlets, Configs & End-to-End Smallstep TLS (Completed 2026-12-02)
- [x] Mount `/home/step/certs` and `/home/step/secrets` in `smallstep.container`, set `DOCKER_STEPCA_INIT_ACME=true`; remove `GENERATE_SELF_SIGNED_SSL=yes` in `proxy.container`.
- [x] Add `NetworkAlias=` and per-daemon `UserNS=keep-id` on per-service Pods in `skm_service_pod.pod`; fix `proxy -> web:80`; stop overriding `boky/postfix` entrypoint; terminate PROXY v2 cleanly at one layer.
- [x] Pre-template baseline `main.cf` and fail-closed `dovecot.conf` via Ansible before starting services.
- [x] Add `HealthStartPeriod=60s` to `rspamd.container` to stop cold-start restart loops.
- [ ] Enforce `sslmode=verify-full` on Postgres and TLS on internal `web`/JMAP/S3 hops (Phase 1D+ follow-up once Smallstep leaf cert issuance cron/systemd timer is wired).

### Phase 1C — Quadletised Ops Stack, SemaphoreUI, ARA & Gitea Mirror (Completed 2026-12-02)
- [x] Convert `playbooks/deploy_ops_stack.yml` to rootless systemd Quadlets (`skm_ops_postgres`, `skm_ops_gitea`, `skm_ops_semaphore`, `skm_ops_ara`, `skm_ops_grafana`) with `loginctl enable-linger`.
- [ ] Expose all Ops UIs/APIs over Smallstep HTTPS (`git.`, `semaphore.`, `ara.`, `monitor.songketmail.internal`) via host HAProxy/BunkerWeb.
- [x] Enable `ara_default` in `ansible.cfg`; declaratively provision SemaphoreUI project, Gitea repository, inventory, ARA environment, and 7 Task Templates (`playbooks/bootstrap_gitops.yml`).
- [x] Configure sovereign Gitea dual-remote push (`gitea` + `origin`); triage the 12 Dependabot alerts by untracking stale `Gemfile.lock`.

### Phase 1D — Falsifiable Proof Drills (Kill Criteria Gates)
- [x] **2026-12-02 (Workstation Gate)**: All 13/13 rootless Quadlets (8 Mail + 5 Ops) UP & `(healthy)`, verified Smallstep ACMEv2 TLS trust from BunkerWeb, live SMTP 587 / fail-closed IMAP 143 / Rspamd / RustFS / Roundcube probes, and live SemaphoreUI → Gitea → Ansible → ARA execution.
- [x] **2026-12-02 (RPO/RTO Gate)**: Live simulated DB table-loss backup & restore drill (`playbooks/backup_restore_drill.yml`) passed in **8 seconds** (`<15 min` / `<900s` Kill Criterion).
- [ ] **Wed 2026-12-09 / Wed 2026-12-23**: Physical/VM host reboot survival check & two-node VM template-portability check (`<30%` Quadlet churn) prior to Phase 2 clustering.

### Phase 2 — Opt-In Multi-Node Cluster Scale-Out (Target Review: Mon 2027-01-04 / Mon 2027-02-01)
Only after Phase 1D passes all Kill Criteria:
1. **Separate Control Plane Host**: Move `skm_ops_*` Quadlets to a dedicated Ops node/VM; Mail nodes run zero Ops containers.
2. **Distributed Storage (`ceph_deploy/`)**: Wire Dovecot Obox/S3 to Ceph RGW (or HA RustFS on Ceph RBD) and eliminate node-local `/var/srv/songketmail` state dependencies for stateless scale-out.
3. **Database HA**: Deploy Patroni + etcd PostgreSQL cluster (or Pigsty `v4.6.0` on dedicated DB VMs) behind PgBouncer/HAProxy with `sslmode=verify-full` and human-quorum failover gates.
4. **Ingress & PKI HA**: Add Keepalived VRRP floating VIP across dual base-OS HAProxy nodes and multi-node Smallstep SANs.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
