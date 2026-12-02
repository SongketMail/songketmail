---
okf_version: "0.2"
type: documentation
title: "Ansible Playbook and Related Documents Map"
description: "A comprehensive map linking all SongketMail Ansible playbooks, SemaphoreUI task templates, and ARA-monitored workflows to their operational and architectural documentation."
resource: "file:///docs/ansible-playbook-map.md"
timestamp: "2026-12-02T18:00:00+08:00"
topics: [ansible, playbook-map, deployment, monitoring, operations, semaphoreui, ara]
status: stable
---

# 🤖 Ansible Playbook and Related Documents Map

This document maps every **Ansible playbook** in the SongketMail repository to its roles, managed services, **SemaphoreUI** task template registration, **ARA** telemetry scope, and corresponding documentation across three operational pillars: **Deployment**, **Day-2 Operations & DR**, and **Validation & Hardening**.

---

## 🗺️ Master Playbook and Document Matrix

| Playbook | SemaphoreUI Template | Roles / Key Modules | Services Managed / Audited | Related Documentation |
| :--- | :--- | :--- | :--- | :--- |
| **`site.yml`** | `#2` Deploy SongketMail Site | `host_prepare`, `podman_quadlet` | Full host prep + all 9 Mail Data Plane Pods (`proxy`, `web`, `postfix`, `dovecot`, `rspamd`, `keycloak`, `s3`, `smallstep`, `db`) | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md), [Part 1](podman-rootless.md), [Part 7](architectural-blueprint.md), [Part 25](email-security-design.md) |
| **`playbooks/deploy_ops_stack.yml`** | *(Bootstrap prerequisite)* | `ops_quadlet` | All 5 Ops Control Plane Quadlets (`skm-ops-postgres`, `skm-gitea`, `skm-semaphore`, `skm-ara`, `skm-grafana`) | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md), [Ops Quadlets](how-to/PODMAN-GITEA-SEMAPHORE-ARA.md) |
| **`playbooks/bootstrap_gitops.yml`** | *(Bootstrap prerequisite)* | `ansible.builtin.uri`, `ansible.builtin.command`, `ansible.builtin.lineinfile` | Headless Gitea admin/repo, host SSH keypair & `SongketMail Local Host (SSH)` inventory, ARA Variable Group, 9 SemaphoreUI Task Templates | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md), [Remediation Blueprint](reference/SONGKETMAIL-ARCHITECTURE-AUDIT-REMEDIATION-PLAN.md) |
| **`playbooks/deploy_quadlets.yml`** | `#3` Deploy Mail Quadlets | `podman_quadlet` | All 9 Mail Data Plane Per-Service Pods, `podman secret` generation/validation, rendered `0600` configs & Pod restarts | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md), [Podman Findings](podman-deployment-findings.md), [Namespace Guide](podman-namespace-deployment.md) |
| **`playbooks/bootstrap_keycloak_sso.yml`** | `#8` Bootstrap Keycloak SSO | `ansible.builtin.uri`, `ansible.builtin.shell` | Keycloak 26 `songketmail` realm, `dovecot` & `roundcube` confidential clients, `dovecot-audience` protocol mapper, `demo@songketmail.internal` | [Dovecot + Keycloak SSO](how-to/dovecot-keycloak-sso.md), [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md) |
| **`playbooks/verify_control_plane.yml`** | `#1` Verify Control Plane (ARA Smoke) | `ansible.builtin.uri`, `ansible.builtin.debug` | Read-only live HTTP probes against `skm-gitea`, `skm-ara`, `skm-grafana`, and `skm-semaphore` (proves Gitea → SemaphoreUI → ARA pipeline) | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md) |
| **`playbooks/manage_services.yml`** | `#4` Manage Mail Services | `ansible.builtin.systemd_service` | Start, stop, or restart Mail Data Plane rootless Pod and container systemd units (`service_state=started\|stopped\|restarted`) | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md), [Part 1](podman-rootless.md) |
| **`playbooks/shutdown_non_ops_podman.yml`** | `#9` Shutdown Non-Ops Podman Services *(SSH Host Inventory)* | `ansible.builtin.systemd_service`, `ansible.builtin.assert`, `ansible.builtin.uri` | Gracefully stops all Mail Pods (reverse-dependency order `proxy → db`), `skm_ops_grafana.service`, and any stray containers while strictly preserving `skm-ops-postgres`, `skm-gitea`, `skm-semaphore`, and `skm-ara` | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md) |
| **`playbooks/health_recover.yml`** | `#5` Health Check & Recover | `ansible.builtin.systemd_service`, `ansible.builtin.command` | Checks rootless service health and recovers unhealthy Mail Data Plane Quadlets | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md) |
| **`playbooks/backup_restore_drill.yml`** | `#6` Backup & Restore RPO Drill | `ansible.builtin.shell`, `ansible.builtin.assert` | Live canary seed → `pg_dump` + SHA-256 cert/config snapshot → simulated `DROP TABLE` → full restore & checksum proof (`<900s` Council Kill Criterion; verified in 8s) | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md), [Council Audit](explanation/COUNCIL-SONGKETMAIL-PRODUCTION-CLUSTER-AUDIT-20261202.md) |
| **`playbooks/uninstall.yml`** | `#7` Clean Uninstall | `ansible.builtin.systemd_service`, `ansible.builtin.file` | Cleanly stops and removes Mail Data Plane Pod/container/network Quadlet units (`<prefix>_net-network.service`) | [Operations Runbook](how-to/OPERATIONS-RUNBOOK.md) |
| **`playbooks/matrix_test.yml`** | *(Local CI / Matrix)* | `containers.podman`, `playbooks/tasks/run_distro.yml` | Multi-OS rootless test matrix across Ubuntu 24.04/26.04, AlmaLinux 9, and Debian 12 | [ANSIBLE-ADOPTION-REVIEW.md](ANSIBLE-ADOPTION-REVIEW.md) |
| **`asimp_hardening_playbook.yml`** | *(Security Audit)* | `scripts/privilege_and_safety_test.py`, `asimp/play-localhost.yml` | Host OS kernel, systemd hardening, OpenSCAP & Lynis compliance with dynamic privilege gating (`full_privilege` vs `limited_sandbox`) | [ASIMP Report](asimp-hardening-report.md), [Privilege Safety Report](privilege-safety-report.md) |
| **`wsl_feedback_playbook.yml`** | *(Dev Telemetry)* | `ansible.builtin.shell`, `ansible.builtin.uri` | WSL2 environment telemetry and Jules / GitHub PR feedback loop (gated by `wsl_development_mode`) | [WSL Feedback Guide](wsl-development-feedback.md) |

---

## 🏗️ 1. Deployment Playbooks (`site.yml`, `deploy_ops_stack.yml`, `deploy_quadlets.yml`)

SongketMail enforces **scoped privilege escalation** (`become = False` globally in `ansible.cfg`) and splits deployment cleanly across three composable layers:

1. **Ops Control Plane (`playbooks/deploy_ops_stack.yml` → `roles/ops_quadlet`)**:
   - Provisions 5 reboot-safe rootless systemd Quadlets on `skm_ops_net`: `skm-ops-postgres`, `skm-gitea` (`INSTALL_LOCK=true`), `skm-semaphore` (`UserNS=keep-id:uid=1001,gid=1001`), `skm-ara` (PostgreSQL-backed), and `skm-grafana` (`UserNS=keep-id:uid=472,gid=472`).
   - Stores credentials solely in `podman secret` (`skm_ops_db_password`, `skm_ops_admin_password`).
2. **Host Preparation (`site.yml` → `roles/host_prepare`)**:
   - Provisions host packages, kernel `sysctl` parameters (`net.ipv4.ip_unprivileged_port_start=25`), `songketmail` unprivileged user (`2001:2001`), systemd linger (`loginctl enable-linger`), and HAProxy ingress (`Restart haproxy` handler).
   - Respects `is_limited_environment` to safely bypass root-only tasks inside restricted sandboxes.
3. **Mail Data Plane (`playbooks/deploy_quadlets.yml` → `roles/podman_quadlet`)**:
   - Deploys 9 decoupled per-service Pods (`db`, `smallstep`, `s3`, `keycloak`, `rspamd`, `dovecot`, `postfix`, `web`, `proxy`) with per-daemon `UserNS=keep-id` mapping, 17 sovereign storage directories, 7 mail `podman secret` objects, and rendered `0600` configs.
   - Restarts owning `-pod.service` units cleanly whenever templates or configs change.

---

## ⚙️ 2. Day-2 Operations, GitOps & Disaster Recovery

Every Day-2 playbook executes natively through **SemaphoreUI** (`http://127.0.0.1:3000/`) pulling from sovereign **Gitea** (`http://skm-gitea:3000/admin/songketmail.git`) and streaming full task-level audit telemetry into **ARA** (`http://127.0.0.1:8000/`):

- **GitOps Wiring (`playbooks/bootstrap_gitops.yml`)**: Idempotently provisions Gitea admin/repo, generates an untracked host SSH key (`~/.ssh/id_ed25519_semaphore`), registers **SongketMail Host SSH Key** (`no_log: true`) and **SongketMail Local Host (SSH)** targeting `host.containers.internal`, wires the `ARA Telemetry (skm-ara)` Variable Group (`/var/lib/semaphore/pylibs`), and creates all 9 SemaphoreUI Task Templates with `skip_galaxy_install` enabled for standalone playbooks.
- **Graceful Shutdown (`playbooks/shutdown_non_ops_podman.yml`)**: Runs from SemaphoreUI over SSH to the host, stopping Mail Pods in strict reverse-dependency order (`proxy → web → postfix → dovecot → rspamd → keycloak → s3 → smallstep → db`) plus `skm_ops_grafana.service`, while asserting `skm-ops-postgres`, `skm-gitea`, `skm-semaphore`, and `skm-ara` stay UP and pass HTTP probes.
- **SSO Provisioning (`playbooks/bootstrap_keycloak_sso.yml`)**: Declaratively configures Keycloak 26's PostgreSQL-backed `songketmail` realm, `dovecot` & `roundcube` clients, the mandatory Keycloak 26 `dovecot-audience` mapper, and `demo@songketmail.internal`.
- **RPO/RTO Proof (`playbooks/backup_restore_drill.yml`)**: Automates live PostgreSQL canary backup, simulated table loss, full restore, and SHA-256 verification against the `<15 min` Council Kill Criterion.

---

## 🔗 Essential Navigation Links

- **[Comprehensive Operations Runbook (Day-0 to Day-2)](how-to/OPERATIONS-RUNBOOK.md)**: Primary SRE manual for day-to-day operations, credentials, shutdown/startup, backups, and troubleshooting.
- **[Dovecot & Roundcube Keycloak 26 SSO Guide](how-to/dovecot-keycloak-sso.md)**: Full OIDC/XOAUTH2/ROPC flow and audience-mapper details.
- **[Council Audit Verdict](explanation/COUNCIL-SONGKETMAIL-PRODUCTION-CLUSTER-AUDIT-20261202.md)** & **[Remediation Blueprint](reference/SONGKETMAIL-ARCHITECTURE-AUDIT-REMEDIATION-PLAN.md)**: Architecture review findings and Phase 2 clustering gates.
- **[Part 1: Podman Rootless & Quadlets](podman-rootless.md)**, **[Part 2: Ansible FQCN Standards](ansible-fqcn.md)**, **[Part 7: Architectural Blueprint](architectural-blueprint.md)**, and **[Part 25: Email Security & JMAP](email-security-design.md)**.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
