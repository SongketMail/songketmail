---
okf_version: "0.2"
type: "task_tracker"
title: "Active Task Tracker & Milestones"
description: "Live milestone and remediation progress tracker for SongketMail single-node stabilisation and cluster readiness."
resource: "file:///.agents/brain/task.md"
timestamp: "2026-12-02T16:22:00+08:00"
topics: [dsom, task, brain, milestones, council, remediation, antigravity]
status: stable
---

# 📋 Active Task Tracker & Milestones

---

## 🎯 Current Milestone: Council Audit Remediation Blueprint (Option A — Stabilise Single Node First)

### Phase 1A: Critical Fixes & Hygiene (Completed)
- [x] Eliminate hardcoded passwords from `group_vars/all.yml` and widen `scripts/check_secrets.sh`.
- [x] Restore `postgres:16-alpine` paired with `/var/lib/postgresql/data:Z` in `db.container`.
- [x] Add missing `roles/host_prepare/handlers/main.yml` (`Restart haproxy`).
- [x] Add `ansible.posix` and `community.general` to `playbooks/requirements.yml`.
- [x] Remove global `become = True` from `ansible.cfg`, configure `ara_default` callback, and default `is_limited_environment: false`.

### Phase 1B: Runtime & TLS Hardening (Completed)
- [x] Mount `smallstep/certs` in `smallstep.container` and `proxy.container` and disable `GENERATE_SELF_SIGNED_SSL`.
- [x] Add explicit `NetworkAlias` on per-service Pods (`skm_service_pod.pod`).
- [x] Fix BunkerWeb upstream (`web:80`) and align TLS mail streams (`465`/`587`/`993`).
- [x] Migrate `s3.container` secret key to `podman secret`.
- [x] Pre-template `main.cf.j2` and `dovecot.conf.j2` before container boot and stop overriding `boky/postfix` entrypoint.
- [x] Add `HealthStartPeriod=60s` to `rspamd.container`.

### Phase 1C: Reboot-Safe Ops Quadlets & GitOps Bootstrap (Completed)
- [x] Convert `playbooks/deploy_ops_stack.yml` to rootless systemd Quadlets (`roles/ops_quadlet/`) for `skm-ops-postgres`, `skm-gitea`, `skm-semaphore`, `skm-ara`, and `skm-grafana`.
- [x] Create declarative `playbooks/bootstrap_gitops.yml` for SemaphoreUI + ARA integration.
- [x] Verify all 5 Ops Quadlets live, ARA live playbook recording, widened `check_secrets.sh`, and `pytest` suite.

### Phase 1D: End-to-End Mail Verification, GitOps & RPO Gate (Completed on Workstation)
- [x] Bring up and stabilise all **8/8 Mail Data Plane Quadlets** + **5/5 Ops Control Plane Quadlets** (`13/13` healthy) with per-daemon `UserNS=keep-id`, persistent `smallstep/secrets`, and verified Smallstep ACMEv2 TLS trust from BunkerWeb.
- [x] Provision sovereign Gitea repository (`admin/songketmail.git`), SemaphoreUI project/repo/inventory/ARA environment/8 Task Templates, and prove live SemaphoreUI → Gitea → Ansible → ARA execution.
- [x] Execute live `playbooks/backup_restore_drill.yml` achieving **8s RTO/RPO** (`<900s` Council Kill Criterion) and triage stale `Gemfile.lock` Dependabot alerts.
- [x] Implement PostgreSQL-backed **Keycloak 26** (`skm_test-keycloak`), **Dovecot 2.3 OAuth2** (`XOAUTH2`/`OAUTHBEARER` + ROPC + Keycloak 26 audience mapper), **Roundcube 1.6 OIDC SSO**, and **BunkerWeb** Podman `DNS_RESOLVERS` + `auth.songketmail.internal` routing (`14/14` healthy).
- [x] Persist Phase 1A–1D and Keycloak 26 / Dovecot OAuth2 / BunkerWeb invariants into workspace skills (`dovecot-keycloak-sso`, `managing-podman`, `songketmail-architecture`) and sync EOD Memory Palace & Triple-Ledger.

### Next Session Backlog (Queued for Phase 1D Closeout / Pre-Phase 2)
- [ ] Wire Postfix outbound submission SASL (`smtpd_sasl_type = dovecot`) to the Dovecot/Keycloak auth backend.
- [ ] Expose the 4 Ops UIs (`git.`, `semaphore.`, `ara.`, `monitor.songketmail.internal`) behind Smallstep HTTPS via BunkerWeb/HAProxy.
- [ ] Enforce `sslmode=verify-full` on PostgreSQL and Smallstep leaf certificates across internal Dovecot/Postfix/RustFS hops.
- [ ] Run multi-day production host reboot soak test and 2-node VM template-portability check (`<30%` churn) before opting into Phase 2 clustering.

---

## ✅ Completed Milestones
- [x] **2026-12-02**: 19-Member Council of High Intelligence Architecture & Cluster Audit (`19.50/19.50`, Option A).
- [x] **2026-12-01**: Podman 5.7.0 Quadlet Hardening, OKF v0.2 Upgrade, DSOM Palace Alignment.
- [x] **2026-10-31**: Google Jules Historical Export & Antigravity Transition Sync.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
