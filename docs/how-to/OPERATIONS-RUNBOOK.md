---
okf_version: "0.2"
type: "how-to"
title: "SongketMail Comprehensive Operations Runbook (Day-0 to Day-2)"
description: "Authoritative human operator handbook covering the 14-service rootless Podman Quadlet fabric, SemaphoreUI and ARA GitOps lifecycle, Keycloak 26 SSO administration, backup/DR, secret rotation, and incident troubleshooting."
resource: "file:///docs/how-to/OPERATIONS-RUNBOOK.md"
timestamp: "2026-12-02T18:00:00+08:00"
topics: [operations, runbook, sop, podman, quadlets, semaphoreui, ara, gitea, keycloak, dovecot, backup, troubleshooting]
status: stable
---

# 🛠️ SongketMail Comprehensive Operations Runbook (Day-0 to Day-2)

This runbook is the single operational manual for deploying, operating, auditing, shutting down, backing up, and troubleshooting the **SongketMail Sovereign Email Fabric** (9 decoupled Mail Data Plane per-service Pods + 5 Ops Control Plane Quadlets running under rootless Podman 5+ and user systemd).

---

## 1. Fabric Architecture & Service Inventory

SongketMail separates its **Ops Control Plane** (`skm_ops_net`) from its **Mail Data Plane** (`<cluster_prefix>-net`, e.g., `skm_test-net` on `10.91.0.0/16`). Every service runs rootless via systemd Quadlets under `~/.config/containers/systemd/` with persistent host storage and zero plaintext secrets in Git.

```mermaid
flowchart TB
    subgraph OPS["Ops Control Plane (skm_ops_net)"]
        OPG["skm-ops-postgres :5433 (Required DB)"]
        GIT["skm-gitea :3001 / SSH :2222"]
        SEM["skm-semaphore :3000 (Ansible Runner)"]
        ARA["skm-ara :8000 (Playbook Audit API)"]
        GRF["skm-grafana :8088 (Observability)"]
        GIT --> OPG
        SEM --> OPG
        ARA --> OPG
        SEM -- "Git Pull" --> GIT
        SEM -- "Callback Telemetry" --> ARA
    end

    subgraph HOST["Managed Host (host.containers.internal:22)"]
        SYS["User Systemd + Rootless Podman (Linger=yes)"]
    end

    SEM -- "SSH (id_ed25519_semaphore)" --> SYS

    subgraph MAIL["Mail Data Plane (9 Per-Service Pods)"]
        PRX["proxy (BunkerWeb :8443/:8465/:8587/:8993)"]
        WEB["web (Roundcube 1.6 OIDC)"]
        KC["keycloak (Keycloak 26 IdP :8085)"]
        PFX["postfix (MTA :587)"]
        DVC["dovecot (IMAP/S :143/:993 OAuth2)"]
        RSP["rspamd (Anti-Spam/DKIM)"]
        S3["s3 (RustFS Object Storage)"]
        CA["smallstep (ACMEv2 Private CA :9000)"]
        DB["db (PostgreSQL 16: mail + keycloak)"]
        PRX --> WEB
        PRX --> KC
        PRX --> PFX
        PRX --> DVC
        WEB --> KC
        WEB --> DVC
        WEB --> PFX
        DVC --> KC
        DVC --> S3
        KC --> DB
        DVC --> DB
        PFX --> DB
        PFX --> RSP
        PRX --> CA
    end

    SYS --> MAIL
```

### 1.1 Ops Control Plane Services (`roles/ops_quadlet/`)

| Container | Systemd User Unit | Port Binding (Host) | `UserNS` | Protected Core? | Purpose |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `skm-ops-postgres` | `skm_ops_postgres.service` | `127.0.0.1:5433->5432` | Default | **YES** | PostgreSQL 16 backing DB for `gitea`, `semaphore`, and `ara` (`Requires=`) |
| `skm-gitea` | `skm_ops_gitea.service` | `127.0.0.1:3001->3000`, `:2222->22` | Default (`USER_UID=1000`) | **YES** | Sovereign Git mirror (`admin/songketmail.git`) |
| `skm-semaphore` | `skm_ops_semaphore.service` | `127.0.0.1:3000->3000` | `keep-id:uid=1001,gid=1001` | **YES** | Web UI & API Ansible orchestrator (9 Task Templates) |
| `skm-ara` | `skm_ops_ara.service` | `127.0.0.1:8000->8000` | Default | **YES** | Persistent Ansible playbook execution audit & telemetry |
| `skm-grafana` | `skm_ops_grafana.service` | `127.0.0.1:8088->3000` | `keep-id:uid=472,gid=472` | No | Observability dashboards (standalone SQLite) |

> **Protected Core Invariant:** `skm_ops_gitea.service`, `skm_ops_semaphore.service`, and `skm_ops_ara.service` all declare `Requires=skm_ops_postgres.service`. **Never stop `skm_ops_postgres.service`** while expecting Gitea, SemaphoreUI, or ARA to remain operational.

### 1.2 Mail Data Plane Services (`roles/podman_quadlet/`, prefix `<prefix>`)

| Service | Pod Unit (Manage This) | Published Host Ports | `UserNS` | Network Alias | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `proxy` | `<prefix>_proxy-pod.service` | `:8443` (HTTPS/QUIC), `:8465`, `:8587`, `:8993` | `keep-id:uid=101,gid=101` | `<prefix>-proxy` | BunkerWeb WAF + TLS mail stream ingress |
| `web` | `<prefix>_web-pod.service` | Internal (`:80`) via `proxy` | Default | `<prefix>-web` | Roundcube 1.6 webmail client (Generic OIDC/XOAUTH2) |
| `postfix` | `<prefix>_postfix-pod.service` | Internal (`:587`) via `proxy` | Default | `<prefix>-postfix` | SMTP Mail Transfer Agent (`boky/postfix`) |
| `dovecot` | `<prefix>_dovecot-pod.service` | Internal (`:143`, `:993`, `:24`) | Default | `<prefix>-dovecot` | IMAP/POP3 server with OAuth2 (`XOAUTH2`/`OAUTHBEARER` + ROPC) |
| `rspamd` | `<prefix>_rspamd-pod.service` | Internal (`:11332–11334`) | `keep-id:uid=11333,gid=11333` | `<prefix>-rspamd` | Spam filtering, DKIM/DMARC signing |
| `keycloak` | `<prefix>_keycloak-pod.service` | `127.0.0.1:8085->8080` + `proxy` | `keep-id:uid=1000,gid=1000` | `keycloak.songketmail.internal` | Keycloak 26 OIDC/OAuth2 IdP (`KC_DB=postgres`) |
| `s3` | `<prefix>_s3-pod.service` | Internal (`:9000–9001`) | `keep-id:uid=10001,gid=10001` | `<prefix>-s3` | RustFS S3-compatible object storage for Dovecot Obox |
| `smallstep` | `<prefix>_smallstep-pod.service` | `0.0.0.0:9000->9000` | `keep-id:uid=1000,gid=1000` | `<prefix>-smallstep` | Smallstep ACMEv2 Private CA |
| `db` | `<prefix>_db-pod.service` | Internal (`:5432`) | Default | `<prefix>-db` | PostgreSQL `16-alpine` (`mail` + `keycloak` databases) |

### 1.3 Sovereign Host Storage Layout

- **Ops Storage (`~/var/srv/skm_ops`, parent `0700`)**: `postgres/`, `gitea/` (`0755`), `semaphore/` (includes `/var/lib/semaphore/pylibs` for ARA client), `ara/`, `grafana/`.
- **Mail Storage (`storage_base_path`, e.g., `~/var/srv/skm_test` or `/var/srv/songketmail`, 17 subdirectories)**:
  `nginx/conf`, `certs`, `postfix/config`, `postfix/spool`, `dovecot/config`, `dovecot/indexes`, `dovecot/cache`, `postgres/data`, `rustfs/data`, `roundcube/config`, `roundcube/custom`, `roundcube/db`, `rspamd/config`, `rspamd/data`, `smallstep/certs`, `smallstep/secrets`, `keycloak/data`, and `bunkerweb/data`.

---

## 2. Operator Access, Local DNS & Credentials Sovereignty

### 2.1 Local DNS Setup (`/etc/hosts`)

Map both virtual hosts before opening the web UIs in a browser:

```bash
echo "127.0.0.1 mail.songketmail.internal auth.songketmail.internal" | sudo tee -a /etc/hosts
```

*(On WSL2, add the same line to `C:\Windows\System32\drivers\etc\hosts` as Administrator if browsing from Windows.)*

### 2.2 Operator Endpoint Directory

| Service | URL | Login Identity | Credential Secret Name |
| :--- | :--- | :--- | :--- |
| **Roundcube Webmail** | `https://mail.songketmail.internal:8443/` | `demo@songketmail.internal` (via **SongketMail Keycloak SSO**) | `<prefix>_demo_mail_password` |
| **Keycloak Admin Console** | `https://auth.songketmail.internal:8443/admin/` or `http://127.0.0.1:8085/admin/` | `admin` | `<prefix>_keycloak_admin_password` |
| **SemaphoreUI (Ansible)** | `http://127.0.0.1:3000/` | `admin` | `skm_ops_admin_password` |
| **Gitea (Sovereign Git)** | `http://127.0.0.1:3001/` | `admin` | `skm_ops_admin_password` |
| **ARA (Playbook Audit)** | `http://127.0.0.1:8000/` | Read-only UI (no auth on loopback) | — |
| **Grafana** | `http://127.0.0.1:8088/` | `admin` | `skm_ops_admin_password` |
| **Smallstep CA Health** | `https://127.0.0.1:9000/health` | — | CA root in `smallstep/certs/root_ca.crt` |

### 2.3 Retrieving Credentials Safely (`podman secret`)

All 9 runtime secrets are stored strictly in rootless `podman secret` objects (never in Git or plaintext playbooks):

1. `skm_ops_db_password` — Shared PostgreSQL password for Ops databases (`gitea`, `semaphore`, `ara`).
2. `skm_ops_admin_password` — Admin password for Gitea, SemaphoreUI, and Grafana.
3. `<prefix>_postgres_password` — Mail PostgreSQL superuser password.
4. `<prefix>_rustfs_secret_key` — RustFS S3 secret key.
5. `<prefix>_keycloak_db_password` — PostgreSQL role password for `keycloak` database.
6. `<prefix>_keycloak_admin_password` — Keycloak bootstrap `admin` password.
7. `<prefix>_keycloak_dovecot_secret` — Confidential OIDC client secret for `dovecot`.
8. `<prefix>_keycloak_roundcube_secret` — Confidential OIDC client secret for `roundcube`.
9. `<prefix>_demo_mail_password` — Initial demo account (`demo@songketmail.internal`) password.

Inspect any secret on demand without storing it on disk:

{% raw %}
```bash
podman secret ls --format "table {{.Name}}\t{{.CreatedAt}}"
podman secret inspect --showsecret --format '{{.SecretData}}' skm_ops_admin_password
```
{% endraw %}

### 2.4 Host Proxy Bypass Rule

If your shell exports `HTTP_PROXY` / `HTTPS_PROXY` (common in corporate or workstation setups), local loopback API requests fail with `HTTP 400 Direct IP access is not allowed`. Always bypass proxies for local control-plane calls:

```bash
export NO_PROXY="127.0.0.1,localhost"
export no_proxy="127.0.0.1,localhost"
curl --noproxy '*' -sf http://127.0.0.1:8000/api/v1/
```

---

## 3. Day-0 & Day-1 Deployment Procedures

### Step 1: Deploy the Ops Control Plane (`skm_ops_*`)

```bash
NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost \
.venv/bin/ansible-playbook -i inventory/hosts.yml playbooks/deploy_ops_stack.yml \
  --limit localhost -e "auto_generate_secrets=true"
```

### Step 2: Bootstrap Sovereign Gitea, SemaphoreUI, Host SSH & ARA

This creates the headless Gitea `admin` user and `songketmail` repo, generates `~/.ssh/id_ed25519_semaphore` (untracked), authorizes it on the host, registers **SongketMail Host SSH Key** and **SongketMail Local Host (SSH)** (`host.containers.internal`), wires **ARA Telemetry (`skm-ara`)**, and provisions all **9 Task Templates**:

{% raw %}
```bash
SKM_OPS_ADMIN_PASSWORD="$(podman secret inspect --showsecret --format '{{.SecretData}}' skm_ops_admin_password)" \
NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost \
.venv/bin/ansible-playbook -i inventory/hosts.yml playbooks/bootstrap_gitops.yml --limit localhost
```
{% endraw %}

### Step 3: Deploy Mail Data Plane Quadlets (9 Per-Service Pods)

For workstation/local deployment (`skm_test` cluster):

```bash
NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost \
.venv/bin/ansible-playbook -i inventory/hosts.yml playbooks/deploy_quadlets.yml --limit localhost \
  -e "cluster_prefix=skm_test podman_network_name=skm_test-net podman_network_subnet=10.91.0.0/16 \
      songketmail_user=$USER songketmail_uid=$(id -u) songketmail_gid=$(id -g) \
      songketmail_home=$HOME storage_base_path=$HOME/var/srv/skm_test auto_generate_secrets=true"
```

*(For full bare-metal / VM provisioning including OS packages, kernel `sysctl`, and user creation, run `site.yml` against your target host.)*

### Step 4: Bootstrap Keycloak 26 Realm, Clients & Audience Mapper

```bash
NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost \
.venv/bin/ansible-playbook -i inventory/hosts.yml playbooks/bootstrap_keycloak_sso.yml \
  --limit localhost -e "cluster_prefix=skm_test auto_generate_secrets=true"
```

### Step 5: Dual-Remote Git Sync (GitHub + Sovereign Gitea)

Always push verified commits to **both** `origin` (GitHub) and `gitea` (local mirror) without storing credentials in `.git/config`:

{% raw %}
```bash
git add -A && ./scripts/check_secrets.sh
.venv/bin/pytest -q --ignore=tests/test_playwright_e2e.py
git push origin main

ASKPASS="$(mktemp)" && trap 'rm -f "$ASKPASS"' EXIT && chmod 0700 "$ASKPASS"
cat <<'EOF' > "$ASKPASS"
#!/usr/bin/env bash
case "$1" in
  *Username*) printf '%s\n' "admin" ;;
  *Password*) podman secret inspect --showsecret --format '{{.SecretData}}' skm_ops_admin_password ;;
esac
EOF
NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost GIT_TERMINAL_PROMPT=0 GIT_ASKPASS="$ASKPASS" git push gitea main
```
{% endraw %}

---

## 4. Day-2 Lifecycle Management (Start, Shutdown & Restart)

### 4.1 The Golden Rule of Pod-Bound Quadlet Restarts

Never run `systemctl --user restart <prefix>_<svc>.service` on a Pod-bound container unit — systemd rejects it with `Dependency failed` because of `BindsTo=<prefix>_<svc>-pod.service`.

**Always manage the Pod unit:**

```bash
# CORRECT — restarts both the pod infra and its bound container cleanly
systemctl --user restart skm_test_dovecot-pod.service

# INCORRECT — fails with BindsTo dependency error
# systemctl --user restart skm_test_dovecot.service
```

### 4.2 Graceful Shutdown via SemaphoreUI + ARA (Preserving Gitea, SemaphoreUI & ARA)

Use **SemaphoreUI Template `#9` (`Shutdown Non-Ops Podman Services`)** backed by `playbooks/shutdown_non_ops_podman.yml`:

- **Via SemaphoreUI Web UI** (`http://127.0.0.1:3000/`):
  1. Open Project **SongketMail** → **Task Templates** → **Shutdown Non-Ops Podman Services**.
  2. Click **Run** (confirm `Skip Galaxy Install` is checked on air-gapped/proxied hosts).
  3. Watch real-time output in SemaphoreUI and inspect the full structured audit record in **ARA** (`http://127.0.0.1:8000/`).
- **Via SemaphoreUI API** *(important: always pass `"params": {"skip_galaxy_install": true}` when triggering via API so SemaphoreUI does not stall downloading `playbooks/requirements.yml`)*:
  ```json
  {
    "template_id": 9,
    "debug": false,
    "dry_run": false,
    "message": "Graceful shutdown preserving Gitea, SemaphoreUI, ARA",
    "params": { "skip_galaxy_install": true }
  }
  ```
- **What the playbook does**:
  1. Discovers all active Quadlet Pod units under `/run/user/<uid>/systemd/generator/`.
  2. Stops Mail Data Plane Pods in strict reverse-dependency order (`proxy → web → postfix → dovecot → rspamd → keycloak → s3 → smallstep → db`) so PostgreSQL checkpoints cleanly after upstream clients close connections.
  3. Stops non-protected standalone Ops units (`skm_ops_grafana.service`) and any stray non-Quadlet containers (`podman stop --time 30`).
  4. Enforces pre/post assertions and HTTP health probes verifying **zero** non-protected containers remain and all 4 core Ops containers (`skm-ops-postgres`, `skm-gitea`, `skm-semaphore`, `skm-ara`) stay **UP & healthy**.
  5. Leaves all volumes, secrets, and Quadlet unit files untouched (`state: stopped` only).

### 4.3 Ordered Startup / Resume Procedure

Bring the Mail Data Plane and Grafana back up cleanly in dependency order (database and CA first, ingress last):

```bash
systemctl --user start \
  skm_ops_grafana.service \
  skm_test_db-pod.service \
  skm_test_smallstep-pod.service \
  skm_test_s3-pod.service \
  skm_test_keycloak-pod.service \
  skm_test_rspamd-pod.service \
  skm_test_dovecot-pod.service \
  skm_test_postfix-pod.service \
  skm_test_web-pod.service \
  skm_test_proxy-pod.service
```

Verify all 14 containers report `(healthy)`:

{% raw %}
```bash
podman ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```
{% endraw %}

### 4.4 Reboot Persistence & Lingering Check

Ensure rootless user units survive SSH logout and host reboots:

```bash
loginctl show-user "$USER" -p Linger        # Must output: Linger=yes
systemctl --user list-units 'skm*' --no-pager
```

If `Linger=no`, enable it once with `sudo loginctl enable-linger "$USER"`.

### 4.5 Clean Uninstall (Mail Data Plane Only)

To remove Mail Quadlets and their network unit cleanly (preserving persistent volumes unless explicitly wiped):

```bash
NO_PROXY=127.0.0.1,localhost .venv/bin/ansible-playbook -i inventory/hosts.yml \
  playbooks/uninstall.yml --limit localhost -e "cluster_prefix=skm_test"
```

---

## 5. User, Mailbox & SSO Administration

**Note:** Roundcube (`roundcube/roundcubemail`) has **no built-in `/admin` panel**. All user accounts, passwords, MFA policies, and OIDC clients live in **PostgreSQL-backed Keycloak 26**.

### 5.1 Managing Mail Accounts in Keycloak

1. Open `https://auth.songketmail.internal:8443/admin/` (or `http://127.0.0.1:8085/admin/`).
2. Log in as `admin` (password in `<prefix>_keycloak_admin_password`).
3. Switch the top-left realm selector to **`songketmail`**.
4. Go to **Users → Add user**, set **Email** (e.g., `alice@songketmail.internal`), mark **Email verified = On**, and set a password under **Credentials**.
5. Verify login immediately in Roundcube (`https://mail.songketmail.internal:8443/` → **SongketMail Keycloak SSO**) or test IMAPS `:993` ROPC/XOAUTH2 against Dovecot.

### 5.2 Declarative Roundcube & Dovecot Config Changes

- Roundcube settings live in `roles/podman_quadlet/templates/web.container` and `roundcube-oauth.inc.php.j2` (rendered read-only to `<storage_base_path>/roundcube/custom`).
- Dovecot OAuth2 settings live in `dovecot.conf.j2`, `dovecot-oauth2.conf.ext.j2`, and `dovecot-oauth2-grant.conf.ext.j2`.
- After editing templates, re-run `playbooks/deploy_quadlets.yml` — it renders updated configs and restarts the owning `-pod.service` automatically.
- Full SSO architecture and protocol-mapper notes: [dovecot-keycloak-sso.md](dovecot-keycloak-sso.md).

---

## 6. Monitoring, Auditing & Security Verification

### 6.1 ARA Ansible Execution Audit

- **Web UI**: `http://127.0.0.1:8000/` (browse every playbook run, duration, per-task status, and host facts).
- **Quick CLI query** (latest 5 playbooks):
  ```bash
  curl --noproxy '*' -sf "http://127.0.0.1:8000/api/v1/playbooks?limit=5&order=-id" \
    | python3 -m json.tool | head -n 45
  ```
- **SemaphoreUI Integration**: `skm-semaphore` loads the pure-Python ARA callback client from `/var/lib/semaphore/pylibs` via the `ARA Telemetry (skm-ara)` Variable Group.

### 6.2 Container & Systemd Forensics

{% raw %}
```bash
# Quick health overview
podman ps -a --format "table {{.Names}}\t{{.Status}}\t{{.RunningFor}}"
systemctl --user --failed

# Tail logs for any service (LogDriver=journald)
journalctl --user -u skm_test_dovecot.service -n 100 --no-pager
journalctl --user -u skm_test_keycloak.service -n 100 --no-pager
journalctl --user -u skm_ops_semaphore.service -n 100 --no-pager
```
{% endraw %}

### 6.3 Mandatory Pre-Commit Quality & Secret Gates

Run before every Git commit:

```bash
git add -A && ./scripts/check_secrets.sh
.venv/bin/pytest -q --ignore=tests/test_playwright_e2e.py
```

---

## 7. Backup, Restore & Disaster Recovery (`< 15 min` RPO/RTO Gate)

### 7.1 Automated RPO/RTO Proof Drill

SongketMail includes a non-destructive live verification drill (`playbooks/backup_restore_drill.yml`) that seeds a canary record, executes `pg_dump` + SHA-256 config/certificate snapshots, drops the canary table, restores from dump, and verifies checksum parity (verified at **8 seconds**, well under the 900s Council Kill Criterion):

```bash
NO_PROXY=127.0.0.1,localhost .venv/bin/ansible-playbook -i inventory/hosts.yml \
  playbooks/backup_restore_drill.yml --limit localhost \
  -e "cluster_prefix=skm_test storage_base_path=$HOME/var/srv/skm_test"
```

### 7.2 Production Backup Scope & Priority

| Asset | Host Location / Dump Command | Recovery Sensitivity |
| :--- | :--- | :--- |
| **Mail + Keycloak PostgreSQL** | `podman exec <prefix>-db pg_dumpall -U postgres` | **Critical** (users, realms, OIDC clients, mail metadata) |
| **Ops PostgreSQL** | `podman exec skm-ops-postgres pg_dumpall -U postgres` | **High** (Gitea, SemaphoreUI templates/keys, ARA audit history) |
| **Smallstep Private CA** | `<storage_base_path>/smallstep/secrets/` & `certs/` | **Critical — Manual Human Custody Only** (never auto-rotate Root CA) |
| **RustFS S3 Mailboxes** | `<storage_base_path>/rustfs/data/` | **Critical** (compressed Obox mail bodies) |
| **Gitea Git Repositories** | `~/var/srv/skm_ops/gitea/` (also mirrored on GitHub `origin`) | **High** |
| **Rendered Configs & Quadlets** | `~/.config/containers/systemd/` + `<storage_base_path>/*/config` | **Reproducible from Git** via `deploy_quadlets.yml` |

### 7.3 Manual Database Snapshot & Restore Snippets

```bash
# Consistent logical backup of both Mail+Keycloak DB and Ops DB
mkdir -p ~/backups/$(date +%F)
podman exec skm_test-db pg_dumpall -U postgres | zstd -3 > ~/backups/$(date +%F)/mail_keycloak_pg.sql.zst
podman exec skm-ops-postgres pg_dumpall -U postgres | zstd -3 > ~/backups/$(date +%F)/ops_pg.sql.zst

# Restore Mail+Keycloak DB (stop upstream writers first!)
systemctl --user stop skm_test_keycloak-pod.service skm_test_dovecot-pod.service skm_test_postfix-pod.service
zstd -dc ~/backups/<YYYY-MM-DD>/mail_keycloak_pg.sql.zst | podman exec -i skm_test-db psql -U postgres
systemctl --user start skm_test_keycloak-pod.service skm_test_dovecot-pod.service skm_test_postfix-pod.service
```

---

## 8. Secret & TLS Certificate Rotation

### 8.1 Rotating a Podman Secret

1. Replace the secret in place (never commit the value to Git):
   ```bash
   openssl rand -base64 24 | tr -d '\n/+=' | podman secret create --replace skm_test_keycloak_dovecot_secret -
   ```
2. Re-run `playbooks/deploy_quadlets.yml` to re-render any mounted `0600` secret config files (e.g., Dovecot OAuth2 configs) and restart the affected Pod units.
3. For Keycloak client secrets (`dovecot`, `roundcube`), re-run `playbooks/bootstrap_keycloak_sso.yml` so Keycloak's PostgreSQL client record matches the new `podman secret`.
4. Verify live login via Roundcube SSO and IMAPS `993`.

### 8.2 Smallstep ACMEv2 Certificate Verification

Verify Smallstep CA health and TLS trust from inside BunkerWeb:

```bash
podman exec skm_test-proxy curl -sf --cacert /etc/step/certs/root_ca.crt \
  https://skm_test-smallstep:9000/acme/acme/directory | head -c 300
```

> **Governance Rule (Council Verdict):** Smallstep Root CA rotation is strictly a **manual, human-authorised ceremony** — never automate Root CA replacement in Ansible or cron.

---

## 9. Incident Response & Troubleshooting Matrix

| Symptom | Root Cause | Exact Remediation |
| :--- | :--- | :--- |
| `HTTP 400 Direct IP access is not allowed` on local `curl` / Ansible / ARA | Host shell exports `HTTP_PROXY` / `HTTPS_PROXY` intercepting `127.0.0.1` | Prefix commands with `NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost` or `curl --noproxy '*'`. |
| `Dependency failed` on `systemctl --user restart <prefix>_<svc>.service` | Pod-bound container unit has `BindsTo=<prefix>_<svc>-pod.service` | Restart the Pod unit instead: `systemctl --user restart <prefix>_<svc>-pod.service`. |
| SemaphoreUI task hangs at `Downloading ... galaxy.ansible.com` | Direct API launch omitted `skip_galaxy_install`, causing `ansible-galaxy` to fetch `playbooks/requirements.yml` | Pass `"params": {"skip_galaxy_install": true}` (or tick **Skip Galaxy Install** in UI). Kill any stuck process inside `skm-semaphore` by PID. |
| BunkerWeb returns `HTTP 502` or redirects to `/setup` (`302`) | Missing Podman aardvark-dns `DNS_RESOLVERS` (`.1` gateway), unquoted `SERVER_NAME`, `USE_UI=yes`, or stale `bunkerweb/data/*` | Verify `DNS_RESOLVERS` matches subnet `.1` gateway, `USE_UI=no`, quote `Environment="SERVER_NAME=..."`, clear stale `bunkerweb/data/*`, and restart `skm_test_proxy-pod.service`. |
| Dovecot logs `Error 9001 Invalid HTTP URL` calling Keycloak | Dovecot's HTTP client rejects underscores (`_`) in hostnames (e.g., `skm_test-keycloak`) | Always address Keycloak via its RFC-1123 `NetworkAlias`: `http://keycloak.songketmail.internal:8080`. |
| Dovecot introspection fails: `Client is not in the token audience` | Keycloak 26 requires explicit `aud` claim matching `dovecot` | Re-run `playbooks/bootstrap_keycloak_sso.yml` to attach `oidc-audience-mapper` (`dovecot-audience`) to both `roundcube` and `dovecot` clients. |
| Dovecot ROPC fails: `Missing active_attribute` or `No username returned` | ROPC uses `/userinfo` rather than `/token/introspect` | Ensure `dovecot-oauth2-grant.conf.ext` has `scope = openid email profile`, `introspection_mode = auth`, `introspection_url = .../userinfo`, `username_attribute = email`, and **no** `active_attribute`. |
| `rspamd` fails to restart with `Device or resource busy` | Stale cgroup v2 `runtime/` directory after hard container stop | Stop `skm_test_rspamd-pod.service`, remove any empty stale `runtime/` dir under `/sys/fs/cgroup/user.slice/.../skm_test_rspamd.service/`, then start the Pod unit. |
| PostgreSQL fails to start on volume mount | PG 18+ requires `/var/lib/postgresql`, whereas PG 16 uses `/var/lib/postgresql/data` | Keep `postgres:16-alpine` paired strictly with `/var/lib/postgresql/data:Z`. |
| Re-deploy fails with `unable to find network <prefix>-net` | Network Quadlet unit left inactive after uninstall | Start `<prefix>_net-network.service` (`systemctl --user start skm_test_net-network.service`) or re-run `deploy_quadlets.yml`. |
| `deploy_quadlets.yml` fails with `EPERM` on `postfix/spool` or `roundcube/config` | Subdirectories are owned by mapped container subuids | Enforce `mode: '0700'` on parent `storage_base_path` only; never set `mode:` on daemon-owned child directory tasks. |

---

## 10. Pre-Phase-2 Cluster Readiness Gates (Council Kill Criteria)

Before graduating from single-node sovereign operation to Phase 2 multi-node clustering (see [SONGKETMAIL-ARCHITECTURE-AUDIT-REMEDIATION-PLAN.md](../reference/SONGKETMAIL-ARCHITECTURE-AUDIT-REMEDIATION-PLAN.md)), verify all four gates:

1. **RPO/RTO Restore Proof (`< 15 min`)**: `playbooks/backup_restore_drill.yml` passes cleanly (**PASSED — 8s**).
2. **Reboot Soak Test**: Physical or VM host survives cold reboot with `14/14` rootless Quadlets returning `(healthy)` automatically via `Linger=yes` and zero manual intervention.
3. **2-Node Portability Check (`< 30%` churn)**: Deploying the same Quadlet templates and Ansible playbooks to a second VM host requires `< 30%` template modification.
4. **TLS-in-Transit Completion**: Outbound Postfix submission SASL wired to Dovecot/Keycloak, 4 Ops UIs exposed behind Smallstep HTTPS, and `sslmode=verify-full` + internal leaf certs enforced across database/mail hops.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
