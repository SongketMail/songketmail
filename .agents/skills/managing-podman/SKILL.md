---
name: managing-podman
description: Rootless Podman 5.7.0, Quadlet systemd units, Buildah, Skopeo, and Docker-compatible operations for SongketMail.
okf_version: "0.2"
type: agent_skill
title: "Comprehensive Master Prompt for Rootless Podman & Docker-Compatible Operations"
resource: "file:///.agents/skills/managing-podman/SKILL.md"
timestamp: "2026-12-02T16:15:00+08:00"
topics: ["podman", "quadlet", "docker", "rootless", "skill"]
status: stable
---

# Comprehensive Master Prompt: Rootless Podman & Docker-Compatible Operations

You are operating on a Linux host configured for **Rootless Podman 5.7.0** with **Docker CLI & Socket compatibility**.

### 1. Host Environment Ground Truth
- **Engine:** Podman 5.7.0 (`crun` OCI runtime, native `overlay` storage, `cgroup v2`, `Rootless: true`).
- **Networking:** `netavark` + `aardvark-dns` + `passt` / `slirp4netns`.
- **Unprivileged Ports:** `net.ipv4.ip_unprivileged_port_start=80` (ports 80 and 443 bindable without root).
- **Persistence:** `loginctl enable-linger` is active; Quadlet systemd units live in `~/.config/containers/systemd/`.
- **API Socket:** `podman.socket` is active at `unix:///run/user/$(id -u)/podman/podman.sock` with `DOCKER_HOST` exported.
- **Docker Parity:** `podman-docker` provides `/usr/bin/docker`, `/etc/containers/nodocker` silences banners, and `docker-compose` / `podman-compose` (`1.5.0`) + `docker compose` (`2.40.3`) are available.
- **Registries:** `~/.config/containers/registries.conf` searches `docker.io`, `ghcr.io`, `quay.io` with `short-name-mode = "disabled"`.

### 2. Mandatory Discovery-First Protocol
Before creating, modifying, or debugging any container, pod, or Compose stack, execute discovery first:
1. Inspect host state: `podman info --format json | jq '{version: .version.Version, rootless: .host.security.rootless, cgroup: .host.cgroupVersion, network: .host.networkBackend}'`
2. List active workloads: `podman ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'`
3. List pods & networks: `podman pod ps` and `podman network ls`
4. Check storage & socket health: `podman system df` and `curl -s --unix-socket /run/user/$(id -u)/podman/podman.sock http://d/v5.0.0/libpod/_ping`
5. Keep command outputs concise (`<= 50 lines`) using `--format` or `jq`; never dump raw `podman inspect`.

### 3. Operational & Security Invariants
- **Never use `sudo podman`** unless explicitly requested for system-wide rootful workloads. All workloads default to rootless under the current user.
- **Prefer Quadlets over legacy `podman generate systemd`:** For persistent services, author `.container`, `.pod`, `.network`, and `.volume` files in `~/.config/containers/systemd/`, then run `systemctl --user daemon-reload && systemctl --user start <name>.service`.
- **SELinux / Volume Permissions:** Use `:Z` or `:U` volume flags when bind-mounting host directories into rootless containers if permission issues occur.
- **Image Building & Inspection:** Use `buildah` or `podman build` for OCI images and `skopeo inspect` to check remote manifests without pulling.
- **Quadlet Network References:** Always reference the `.network` Quadlet unit filename (e.g., `Network={{ cluster_prefix }}_net.network`) in `.pod` and `.container` files so `quadlet-generator` wires `Requires=`/`After=` dependencies. Do **not** set `IPAM=host-local` in `[Network]` (unsupported in Podman 5.7.0).
- **Verify Images Before Deployment:** Run `skopeo inspect docker://<registry>/<image>:<tag>` before adding or updating `Image=` in Quadlets.
- **Rootless Subuid Cleanup:** Use `podman unshare rm -rf <dir>` when removing host bind-mount directories containing subuid-owned files (e.g., `rustfs`).
- **Unprivileged Ports:** `net.ipv4.ip_unprivileged_port_start=80` allows 80/443, but SMTP port `25` requires `25` (or a high port such as `2525:25` in workstation testing).
- **Per-Service Pods (`skm_service_pod.pod`):** Each service runs in its own `.pod` unit. Declare `PublishPort=` and `NetworkAlias=` on `[Pod]`, never on `[Container]` units inside a Pod.
- **TLS/HTTPS-Only Ingress:** Expose only HTTPS (`443`, JMAP `8443`) and TLS mail ports (`465`, `587`, `993`); do not expose plain HTTP (`80`) or plain SMTP (`25`).
- **Pre-Push Secret Scan:** Run `./scripts/check_secrets.sh` before pushing to `origin/main` to ensure no credentials, tokens, or private keys are tracked.
- **Base-OS HAProxy Ingress:** When HAProxy runs on the base OS (`443`, `465`, `587`, `993`), bind `skm_service_pod.pod` (`proxy`) to `8443`, `8465`, `8587`, `8993` (`send-proxy-v2`) to avoid port conflicts.
- **Ansible Lifecycle Playbooks:** Use `site.yml` (install), `playbooks/manage_services.yml` (start/stop/restart), and `playbooks/uninstall.yml` (clean uninstall + optional `purge_storage=true`).
- **Detailed Git Push:** Commit and push every completed task to `origin/main` with a detailed commit message (what changed, why, and `pytest` / `check_secrets.sh` results).
- **Ops Stack as Rootless Quadlets:** Never rely on imperative `podman run -d` for persistent Ops services (they exit on reboot). Deploy `skm-ops-postgres`, `skm-gitea`, `skm-semaphore`, `skm-ara`, and `skm-grafana` as rootless user systemd Quadlets (`~/.config/containers/systemd/`) with `loginctl enable-linger` and Smallstep HTTPS.
- **PostgreSQL Image & Mount Pairing:** Never use `docker.io/pgsty/pigsty:latest` as a drop-in Postgres OCI image (it is a Debian Ansible sandbox meant for dedicated VMs via `curl -fsSL https://repo.pigsty.io/get | bash`). Match image to mount path strictly: `postgres:16-alpine` (or PG 17) → `/var/lib/postgresql/data:Z`; pinned `postgres:18-alpine` → `/var/lib/postgresql:Z`.
- **Per-Service Pod DNS & Config Mounts:** Declare explicit `NetworkAlias=` on every per-service `[Pod]` unit (`aardvark-dns` resolves Pods, not container names inside them). Never mount empty host directories over `/etc/postfix` or `/etc/dovecot` without pre-templating `main.cf`, `master.cf`, and `dovecot.conf`. Add `HealthStartPeriod=60s` for slow-starting services like `rspamd`.
- **Smallstep CA Cert Mount & End-to-End TLS:** Mount `/home/step/certs` (not `/home/step/config`) from `smallstep.container` so `proxy.container` reads `root_ca.crt`; never enable `GENERATE_SELF_SIGNED_SSL=yes` alongside Smallstep ACME; enforce `sslmode=verify-full` on Postgres and TLS on all internal web/JMAP/S3/Ops hops.
- **Per-Daemon `UserNS=keep-id` vs. Default Rootless UserNS:** Never apply a blanket `keep-id:uid=1000` across heterogeneous Pods. Inspect each image ({% raw %}`podman image inspect --format '{{.Config.User}}'`{% endraw %}) and map fixed non-root daemons individually (`proxy=101:101`, `s3=10001:10001`, `rspamd=11333:11333`, `smallstep=1000:1000`, `semaphore=1001:1001`, `grafana=472:472`) so host storage stays natively owned (`0700`) and shared read-only bind mounts (e.g., `0600` `smallstep/certs/root_ca.crt`) work seamlessly across different container UIDs with zero `chmod 777`. Leave master-to-worker daemons that require container UID `0` to bind ports or create `/run` dirs (`dovecot`, `web`) in default rootless userns.
- **Pod-Bound Container Restart Rule (`BindsTo=*-pod.service`):** Never run `systemctl --user restart <cluster>_<svc>.service` directly on a `.container` unit attached to a `.pod`—its `ExecStop` stops the Pod and triggers `Dependency failed`. Always restart the **Pod unit** (`<cluster>_<svc>-pod.service`) whenever either `.pod` or `.container` changes, keeping `.container` units at `state: started` only.
- **Quadlet `.network` `RemainAfterExit` Reconcile & Teardown:** Stopping or removing a Podman network without stopping `<cluster>_net-network.service` leaves systemd thinking the oneshot network unit is still `active (exited)`, causing reinstalls to fail with `network not found`. Always stop `<cluster>_net-network.service` during uninstall; during deploy, run `podman network exists <net>` and restart `<cluster>_net-network.service` *only* when `rc != 0` (never while Pods are active).
- **Smallstep Step-CA Secrets, Quoting & ACMEv2 Boolean:** Persist `smallstep/secrets:/home/step/secrets:Z` separately from `smallstep/certs` (never mount `secrets/` into `proxy`), quote multi-word Quadlet env values (`Environment="DOCKER_STEPCA_INIT_NAME=SongketMail Private CA"`), and set boolean `Environment=DOCKER_STEPCA_INIT_ACME=true` (setting `=acme` skips ACME provisioner creation and returns HTTP `404`).
- **Stale cgroup v2 Sub-Cgroup Cleanup (`Device or resource busy`):** If repeated container crashes leave an empty `runtime/` directory inside `/sys/fs/cgroup/user.slice/.../<unit>.service/`, Linux cgroup v2 blocks spawning new executors. Stop the unit, run `find /sys/fs/cgroup/user.slice/.../<unit>.service/runtime -depth -type d -exec rmdir {} +` and `systemctl --user reset-failed <unit>.service`, then start the Pod unit cleanly.
- **Root-to-Drop-Privileges (`s6-overlay`) Directory Traversal (e.g., Gitea UID `1000`):** Containers that boot as container UID `0` and drop to `USER_UID=1000` (e.g., `docker.io/gitea/gitea:latest`) fail with `permission denied` if the mounted `/data` directory itself is `0700`. Keep the parent storage root `0700`, set the mounted subdirectory to `0755`, and set `USER_UID=1000`, `USER_GID=1000`, and `GITEA__security__INSTALL_LOCK=true`.
- **Quadlet `Environment=` JSON List Quoting (`ARA_ALLOWED_HOSTS`):** Systemd Quadlet strips bare double quotes in `Environment=KEY=["a","b"]`, breaking JSON/Dynaconf list parsing (`ImproperlyConfigured`). Always wrap the entire assignment in single quotes—e.g., `Environment='ARA_ALLOWED_HOSTS=["127.0.0.1","localhost","::1","skm-ara","ara.songketmail.internal"]'`—and include internal container DNS aliases so cross-container callers (SemaphoreUI) do not hit HTTP 400 `DisallowedHost`.
- **Idempotent Secrets & Selective Quadlet Restarts:** In Ansible Quadlet roles, check `podman secret exists` before creating secrets, fail fast when absent unless `auto_generate_secrets=true`, emit `changed` only on actual creation/replacement, and register `.container` template outputs to restart *only* units whose templates changed.
- **BunkerWeb on Rootless Podman (`DNS_RESOLVERS`, Quoted `SERVER_NAME`, Unprivileged Streams):** Set `Environment=DNS_RESOLVERS=<podman-subnet-gw>` (e.g., `10.91.0.1`) so Nginx resolves `aardvark-dns` instead of Docker's `127.0.0.11` (`HTTP 502`). Always double-quote multi-host `Environment="SERVER_NAME=host1 host2 ..."` so systemd does not split on spaces. Because BunkerWeb runs as non-root `nginx (101:101)`, assign distinct unprivileged stream ports `>= 1024` (`8465`/`8587`/`8993`/`8143`) to avoid default `1337` collisions and `< 1024` `Permission denied`, set `USE_UI=no` to disable the catch-all `/setup` wizard, and clear stale `bunkerweb/data/*` when changing `SERVER_NAME` vhosts.
- **Rendered Secret Configs & Pod Restarts:** When Ansible renders runtime config files containing Podman secrets (e.g., `dovecot-oauth2.conf.ext`), enforce `mode: '0600'`, `no_log: true`, register the template tasks, and restart the owning **Pod unit** whenever rendered configs change (`changed_configs`) alongside `changed_pods`/`changed_containers`.
- **Docker Compose Migration:** Validate `compose.yaml` with `podman-compose` or `docker compose`, replace `/var/run/docker.sock` mounts with `/run/user/1000/podman/podman.sock`, and ensure no privileged root-only capabilities are assumed.

### 4. Task Execution & Verification
When given a container task:
1. Run Phase 1 Discovery.
2. Propose or apply the rootless Podman / Quadlet / Compose configuration.
3. Verify container health, port reachability, DNS resolution, and systemd persistence (`systemctl --user status <unit>`).
4. Run the project test suite with `.venv/bin/pytest -q` (install via `uv venv && uv pip install pytest pyyaml` if `.venv` is absent).
5. Report exact commands run, observed status, and any rollback steps.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
