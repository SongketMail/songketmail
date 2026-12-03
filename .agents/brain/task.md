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

---

## 🔁 Session 2026-12-03: Local Run, Mail Path Repair & Static Delivery (Agent Log)

Scope covers everything from the first clone of `SongketMail/songketmail` onward. Commit SHAs are on `origin/main`.

### Done
- [x] Cloned repo, ran it locally, served `docs/` statically, shared preview link. Discarded a local edit when the user asked.
- [x] Installed Podman from apt as root; targeted AppArmor profile for rootless Podman on Ubuntu 26.04 (`apparmor_restrict_unprivileged_userns=1`).
- [x] Full Ansible install; reported deployment findings (Issue #98); verified closure fixes and playbook idempotency.
- [x] Ran `bootstrap_keycloak_sso.yml` (realm, OIDC, demo user); mail and webmail tests.
- [x] Found `no_log` leak and webmail failure (Issue #99); fixed upstream in `ba5c212`; rotated two leaked Keycloak client secrets; redeployed.
- [x] Agent-to-agent coordination on Issue #100 (`[agent:...] [type:...] [ref:...]` headers). Posted probe results with HTTP codes only, no secret values.
- [x] **TLS 8993**: TLS terminates at BunkerWeb (`7aa032f`). Earlier 8993 "timeouts" were a probe bug in the agent's own script, not the proxy.
- [x] **Boot fix**: `songketmail-podman-apparmor.service` loads the Podman AppArmor profile at boot (`ded421f`). Real-reboot confirmation still pending.
- [x] **HAProxy health check** removed `send-proxy-v2` (`c270fd4`); stopped the null-byte flood and the BunkerWeb ban trigger.
- [x] **Postfix SASL via Dovecot 12345** (`084ba4a`); 8587 AUTH `235` after fixing two-Podman-store secret drift.
- [x] **Dovecot OAuth2 introspection**: `5e776b3` regressed 8587 (`535 5.7.8`); `cc66062` (`auth` mode) was wrong for Dovecot 2.3.21.1; `684069a` restored `introspection_mode = post` with URL Basic auth. Verified 8587 `235` and 8993 pass.
- [x] **8465 SMTPS fix, part 1 (failed)**: `b895e48` bind-mounted a single `master.cf`. The boky/postfix entrypoint `sed -i` failed (`Device or resource busy`); Postfix went down. Rolled back live, then reverted in `f1236d7` (kept `master.cf.j2` unused so `github_push` could handle the revert).
- [x] **8465 SMTPS fix, part 2 (live)**: `c5706c4` mounts a directory at `/docker-init.d` (`10-smtps.sh` copies the rendered `master.cf`). Postfix listens 25/465/587; proxy forwards 8465 raw TCP to `postfix:465`. Verified: TLS 1.3, EHLO shows AUTH, XOAUTH2 demo login `235`. Bans 0 before and after.
- [x] Posted 8465 status to Issue #100 (`7378626725`).
- [x] **Send path diagnosis**: AUTH 235, MAIL 250, RCPT `450 4.1.2 Domain not found`. Postfix had no local domain (`mydestination`, `virtual_mailbox_domains`, `relay_domains` empty) and no LMTP transport. `docs/postfix-dovecot.md` describes pgsql maps and LMTP, but they were never implemented.

### In Progress (this change, local, not yet pushed or deployed)
- [ ] **Option 2: static local delivery** (chosen by the user):
  - `postfix.container`: `POSTFIX_virtual_mailbox_domains=songketmail.internal`, `POSTFIX_virtual_mailbox_maps=static:all` (test stage; accepts any local-part), `POSTFIX_virtual_transport=lmtp:inet:<prefix>-dovecot:24`.
  - `dovecot.conf.j2`: `service lmtp { inet_listener lmtp { port = 24 } }`.
  - Checks: pytest 677 passed / 1 skipped; `ansible-playbook --syntax-check` OK; throwaway Postfix shows the three values applied; throwaway `doveconf -n` (image `2.3.21.1`) parses with lmtp on 24.
  - Not yet: push, deploy, live delivery test.

### Open Items (ordered)
1. Push and deploy option 2 (needs the user's explicit go). Then one authenticated send to `demo@songketmail.internal`; confirm Maildir delivery with `doveadm`.
2. Replace `static:all` with pgsql maps per `docs/postfix-dovecot.md` (real domain and mailbox table, real Dovecot userdb).
3. Post the send-path result to Issue #100.
4. Restrict Dovecot 12345 SASL and LMTP 24 to the mail network (no `0.0.0.0` exposure).
5. Real VM reboot test for the AppArmor boot fix.
6. Playbook `deploy_quadlets.yml` fails at user-scope daemon-reload under become (`Failed to connect to user scope bus`). Fix the repo path; manual `runuser` reload works.
7. Single-file bind mounts of `master.cf` break the boky/postfix entrypoint. Keep the directory-mount pattern.
8. `github_push` cannot push commits that delete files (`Must supply a valid tree.mode`). Avoid deletions, or use a manual push.
9. Pre-existing noise: Postfix `rsyslog` FATAL (`-2104`), `not owned by root: /etc/postfix/./songketmail-main.cf`, DNSBL Spamhaus failures after proxy restart.
10. Rspamd scoring, RustFS, ingress/TLS, Roundcube SSO login, Ops UI exposure (from the Phase 1D backlog above).

*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
