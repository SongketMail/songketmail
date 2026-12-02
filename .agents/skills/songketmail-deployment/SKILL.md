---
okf_version: "0.2"
type: agent_skill
title: "SongketMail Deployment Skill"
name: songketmail-deployment
description: "Guides AI agents through host preparation, Ansible FQCN compliance, rootless session variables, and Quadlet activation."
resource: "file:///.agents/skills/songketmail-deployment/SKILL.md"
timestamp: "2026-12-02T10:10:00+08:00"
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

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
