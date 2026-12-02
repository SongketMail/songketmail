---
okf_version: "0.2"
type: agent_skill
title: "SongketMail Deployment Skill"
name: songketmail-deployment
description: "Guides AI agents through host preparation, Ansible FQCN compliance, rootless session variables, and Quadlet activation."
resource: "file:///.agents/skills/songketmail-deployment/SKILL.md"
timestamp: "2026-12-02T18:10:00+08:00"
topics: [skills, deployment, ansible, fqcn]
status: stable
---

# 🚀 SongketMail Deployment Skill

This skill teaches Google Antigravity and other AI agents the step-by-step procedures for server host preparation, Ansible FQCN compliance, rootless session variables, and Quadlet activation.

## 🎯 When to use this skill
- Use this skill when deploying, updating, or maintaining SongketMail services via Ansible.
- Use this skill when configuring host-level network kernel modules or debugging rootless user systemd executions.

## 📋 Host-Level Environment Tuning
Before deploying the rootless container fabric, the host OS must be prepared. These operations require root privileges (`become: yes`):

1.  **Ingress Forwarding & Low-Port Binding**:
    Base-OS **HAProxy** binds external TLS-only ports (`443`, `465`, `587`, `993`, `8443`) and forwards with `send-proxy-v2` to the rootless Podman `proxy` Pod on high backend ports (`127.0.0.1:8443`, `8465`, `8587`, `8993`), avoiding plain HTTP (`80`) and plain SMTP (`25`) exposure. Where rootless direct binding below `1024` is still required:
    ```bash
    sysctl -w net.ipv4.ip_unprivileged_port_start=80
    ```
2.  **Kernel Networking & Memory Optimizations**:
    Ensure the `br_netfilter` module is loaded and packet forwarding is enabled to support container routing:
    ```bash
    modprobe br_netfilter
    sysctl -w net.ipv4.ip_forward=1
    sysctl -w vm.max_map_count=262144
    ```
3.  **Unprivileged User & Namespace Mapping**:
    Create the unprivileged service user account `songketmail` (UID/GID `2001:2001`) and ensure subordinate UIDs/GIDs are correctly configured in `/etc/subuid` and `/etc/subgid`:
    ```bash
    songketmail:100000:65536
    ```
4.  **Systemd User Session Lingering**:
    Activate systemd linger so that the user's services run continuously without requiring an active shell session:
    ```bash
    loginctl enable-linger songketmail
    ```

## ⚙️ Ansible Best Practices & Orchestration Rules
When creating or modifying Ansible tasks in this repository, agents must follow these guidelines:

1.  **Fully Qualified Collection Names (FQCN)**:
    - Never use legacy short modules (e.g., `copy`, `template`, `sysctl`).
    - Always use FQCN. For example:
      - `ansible.builtin.copy`
      - `ansible.builtin.template`
      - `ansible.posix.sysctl`
2.  **Rootless Systemd Execution Context**:
    When invoking user systemd tasks via Ansible for the rootless user, you must explicitly declare the session environment variables:
    {% raw %}
    ```yaml
    environment:
      XDG_RUNTIME_DIR: "/run/user/{{ songketmail_uid }}"
      DBUS_SESSION_BUS_ADDRESS: "unix:path=/run/user/{{ songketmail_uid }}/bus"
    ```
    {% endraw %}

## 📦 Quadlet Activation & User Systemd Management
Container definitions are deployed as systemd Quadlet files under:
`~/.config/containers/systemd/`

To apply changes or activate containers:
1.  Perform a systemd user daemon reload to parse the Quadlet configurations:
    ```bash
    systemctl --user daemon-reload
    ```
2.  Start and enable per-service Pods and containers natively under the unprivileged user scope:
    ```bash
    systemctl --user enable --now songketmail_db-pod.service songketmail_db.service
    ```

## 🛡️ Council-Mandated Ansible, GitOps & Security Guardrails
1. **No Global `become = True`:** Keep `become = False` in `ansible.cfg` and scope `become: yes` per rootful play/task so rootless `systemd_service` (`scope: user`) and `podman unshare` never run as `root`.
2. **No Silent Sandbox Defaults:** Default `is_limited_environment: false` in `group_vars/all.yml` (pass `-e is_limited_environment=true` explicitly for sandbox CI).
3. **Complete Handlers & Collections:** Every `notify:` must have a matching `handlers/main.yml` task, and every used collection (`ansible.posix`, `community.general`, `containers.podman`) must be declared in `playbooks/requirements.yml`.
4. **Rotate Leaked Secrets & Widen Scans:** Store all DB/S3/Ops credentials in `podman secret` or Ansible Vault (never plaintext YAML/INI); rotate any previously committed credential and scan YAML/INI/Quadlets in `scripts/check_secrets.sh`.
5. **SemaphoreUI + ARA + Gitea Execution:** Wire `ara_default` in `ansible.cfg`, pull playbooks from TLS-protected Gitea (mirrored with GitHub), and execute all lifecycle playbooks (`site.yml`, `deploy_quadlets.yml`, `manage_services.yml`, `health_recover.yml`, `uninstall.yml`) through SemaphoreUI.
6. **Manual-Only Critical Operations (Dealbreakers):** Never automate Smallstep Root CA rotation, unattended `health_recover.yml` restart loops over broken mounts, or multi-node Ceph/Patroni failover without human quorum and verified `<15 min` RPO restore drills.
7. **Bypass Host `HTTP_PROXY` for Localhost Control-Plane APIs:** When `HTTP_PROXY`/`HTTPS_PROXY` is set in the shell, `ara_default`, `ansible.builtin.uri`, and `curl` route `127.0.0.1` traffic through the proxy and fail with `HTTP 400 Direct IP access is not allowed`. Export `NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost` for local Ansible/ARA runs, use `curl --noproxy '*'` for local probes, and set {% raw %}`use_proxy: "{{ '127.0.0.1' not in url and 'localhost' not in url }}"`{% endraw %} on localhost `uri` tasks.
8. **Avoid Self-Restart Callback Drops on ARA Updates:** When `playbooks/deploy_ops_stack.yml` modifies `skm_ops_ara.container` and restarts `skm-ara` mid-run, pass `ANSIBLE_CALLBACKS_ENABLED=ansible.posix.profile_tasks` so `ara_default` does not hit transient `Connection refused` during the restart, then verify live recording via a subsequent run (e.g., `playbooks/bootstrap_gitops.yml`).
9. **Stage Before Secret Scanning:** Because `scripts/check_secrets.sh` scans tracked/staged files (`git ls-files`), newly created files are missed if scanned before staging. Always run `git add -A && ./scripts/check_secrets.sh` prior to `git commit`.
10. **Fail-Closed Baseline Mail Configs & Entrypoint Preservation:** Never default Dovecot `passdb` to `nopassword=y` (use fail-closed `passdb { driver = static; deny = yes }` until PostgreSQL SQL auth is wired); never override `boky/postfix`'s entrypoint or bind-mount an empty directory over `/etc/postfix` (mount targeted overrides such as `/etc/postfix/songketmail-main.cf:ro,Z`).
11. **Parent `0700` Privacy Without Breaking Daemon-Chowned Subdirectories:** Enforce `mode: '0700'` on the parent `storage_base_path` directory, and omit `mode:` when ensuring child subdirectories exist in `playbooks/deploy_quadlets.yml`. Forcing `0700` on subdirs breaks idempotent re-runs (`Errno 1 Operation not permitted`) once containers (`postfix/spool`, `roundcube/config`) chown mountpoints to internal subuids.
12. **SemaphoreUI + ARA Side-Loading & Air-Gapped `skip_galaxy_install`:** Run `skm-semaphore` with `UserNS=keep-id:uid=1001,gid=1001`, install pure-Python `ara` into persistent `~/var/srv/skm_ops/semaphore/pylibs` (`uv pip install --target`), and set `PYTHONPATH=/var/lib/semaphore/pylibs`, `ANSIBLE_CALLBACK_PLUGINS=/var/lib/semaphore/pylibs/ara/plugins/callback`, and `ARA_API_SERVER=http://skm-ara:8000`. Because SemaphoreUI runs `ansible-galaxy --force` whenever `playbooks/requirements.yml` is present, set `task_params: { skip_galaxy_install: true, allow_override_skip_galaxy_install: true }` on templates that do not require Galaxy downloads (and pass `params: {"skip_galaxy_install": true}` when triggering via API) so air-gapped runs finish in seconds.
13. **Credential-Free Dual-Remote Push & Safe `pkill -f`:** Never embed credentials in `.git/config` for the sovereign `gitea` remote; authenticate pushes with an ephemeral `0700` `GIT_ASKPASS` script reading `podman secret inspect --showsecret` (deleted immediately after push) while keeping `main` tracking `origin/main` and pushing to both `origin` and `gitea`. When killing stray processes in shell commands, always bracket the first character (`pkill -9 -f '[a]nsible-galaxy'`) to avoid self-matching (`exit 137`).
14. **Continuous RPO Verification & Static-Docs Lockfile Triage:** Validate backups with `playbooks/backup_restore_drill.yml` (live canary seed → `pg_dump` + SHA-256 cert/config snapshot → simulated `DROP TABLE` → full restore asserting `<900s` RPO/RTO). When GitHub Pages deploys `./docs` statically without Bundler, keep stale `Gemfile.lock` untracked and `.gitignore`d (retaining `Gemfile` / `docs/Gemfile`) to avoid false Dependabot noise.
15. **SemaphoreUI Container-to-Host SSH Orchestration & Direct-API `skip_galaxy_install`:** Because `skm-semaphore` runs inside a rootless container, `localhost` executes inside the container rather than on the host. Target the managed host via `host.containers.internal:22` (`169.254.1.2` via `pasta`/`slirp4netns`; the bridge gateway `.1:22` refuses connections) using an untracked host ed25519 key (`~/.ssh/id_ed25519_semaphore`, authorized in `~/.ssh/authorized_keys`, registered in SemaphoreUI Key Store with `no_log: true`) and a Static Inventory (`SongketMail Local Host (SSH)`). When triggering SemaphoreUI tasks directly via `POST /api/project/<id>/tasks`, always pass `"params": {"skip_galaxy_install": true}` explicitly—Template `task_params` is only auto-copied by the Web UI, not direct API calls.
16. **Protected Ops Core & Order-Preserving Graceful Shutdown (`playbooks/shutdown_non_ops_podman.yml`):** Because `skm_ops_gitea.service`, `skm_ops_semaphore.service`, and `skm_ops_ara.service` all declare `Requires=skm_ops_postgres.service`, graceful shutdown must strictly protect all 4 (`skm-ops-postgres`, `skm-gitea`, `skm-semaphore`, `skm-ara`). Discover active Quadlets under `/run/user/<uid>/systemd/generator/` and filter with Jinja2 `reject('in', protected_systemd_units) | list` (never set-based `difference()`/`unique`, which scrambles reverse-dependency order `proxy → web → postfix → dovecot → rspamd → keycloak → s3 → smallstep → db`).
17. **Ansible `command` `argv:` & Safe Container Process Termination:** Use `argv:` instead of `cmd:` when passing `podman ps --format` strings with whitespace/tabs or empty arguments (`ssh-keygen -N ""`) to avoid `shlex.split` word splitting. When terminating a stuck process inside a container via `podman exec`, kill by exact PID (`kill <pid>`) rather than `sh -c 'pkill -f ...'` (which can match the `sh -c` wrapper itself and exit `143`).

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
