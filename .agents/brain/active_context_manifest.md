---
okf_version: "0.2"
type: "manifest"
title: "Active Context Manifest & Cognitive Twin State"
description: "Live architectural state, running fabric inventory, and Cognitive Twin memory manifest for SongketMail."
resource: "file:///.agents/brain/active_context_manifest.md"
timestamp: "2026-12-02T16:22:00+08:00"
topics: [dsom, manifest, brain, cognitive_twin, podman, keycloak, gitops, jules_history, antigravity]
status: stable
---

# 🧠 Active Context Manifest & Cognitive Twin State

## 📌 Project Overview
SongketMail Sovereign Rootless Email Fabric (Podman 5.7+ Systemd Quadlets, Ansible, PostgreSQL-backed Keycloak 26 SSO, Smallstep Private CA, Sovereign GitOps Control Plane, Storage Performance Tuning, and Jules Historical Archive).

## 🏛️ Active Palace State & Architecture
- **Live Single-Node Fabric (`14/14` UP & Healthy, `25` active `skm*` systemd user units, `Linger=yes`)**:
  - **9 Mail Data Plane Per-Service Pods (`skm_test-net`, `10.91.0.0/16`)**: `db` (`postgres:16-alpine`), `keycloak` (`quay.io/keycloak/keycloak:26.1.4`, `KC_DB=postgres`, `keycloak.songketmail.internal`), `smallstep` (ACMEv2 Private CA), `s3` (RustFS), `rspamd`, `dovecot` (2.3 `XOAUTH2`/`OAUTHBEARER` + TLS ROPC), `postfix`, `web` (Roundcube 1.6 OIDC SSO), and `proxy` (BunkerWeb HTTPS `:8443` + TLS mail streams `:8465`/`:8587`/`:8993`).
  - **5 Ops Control Plane Quadlets (`skm_ops_net`, `roles/ops_quadlet/`)**: `skm-ops-postgres` (`:5433`), `skm-gitea` (`:3001`, SSH `:2222`), `skm-semaphore` (`:3000`, 8 declarative Task Templates, `/var/lib/semaphore/pylibs` ARA client), `skm-ara` (`:8000`, PostgreSQL-backed), and `skm-grafana` (`:8088`).
- **Rootless Isolation & Secrets Sovereignty**:
  - **Per-Daemon `UserNS=keep-id`**: `proxy=101:101`, `s3=10001:10001`, `rspamd=11333:11333`, `smallstep=1000:1000`, `keycloak=1000:1000`, `semaphore=1001:1001`, `grafana=472:472`; `dovecot` and `web` use default rootless userns.
  - **9 Active Podman Secrets** (zero plaintext secrets in Git, verified by `scripts/check_secrets.sh`): `skm_ops_db_password`, `skm_ops_admin_password`, `skm_test_postgres_password`, `skm_test_rustfs_secret_key`, `skm_test_keycloak_db_password`, `skm_test_keycloak_admin_password`, `skm_test_keycloak_dovecot_secret`, `skm_test_keycloak_roundcube_secret`, and `skm_test_demo_mail_password`.
  - **17 Node-Isolated Host Storage Directories** under `storage_base_path` (including `keycloak/data` and `roundcube/custom`).
- **Sovereign Dual-Remote GitOps**:
  - Synced across `origin` (GitHub `SongketMail/songketmail`) and `gitea` (`http://127.0.0.1:3001/admin/songketmail.git`).
  - Verified live `playbooks/backup_restore_drill.yml` RPO/RTO gate (**8s** vs `<900s` Council Kill Criterion).
- **19-Member Council Production & Cluster Audit (2026-12-02)**:
  - Verdict (`A-STABILISE-SINGLE-NODE-FIRST`, `19.50/19.50`, `57/57` live seats): `docs/explanation/COUNCIL-SONGKETMAIL-PRODUCTION-CLUSTER-AUDIT-20261202.md`
  - Remediation Blueprint (10 defects, TLS-in-transit, SemaphoreUI/ARA/Gitea, Phase 2 cluster gates): `docs/reference/SONGKETMAIL-ARCHITECTURE-AUDIT-REMEDIATION-PLAN.md`
  - Verbatim Transcript: `references/council/council-songketmail-production-cluster-audit-20261202-transcript.md`
- **Project Agent Skills (`.agents/skills/`)**:
  - Includes `dovecot-keycloak-sso`, `managing-podman`, `songketmail-architecture`, `songketmail-deployment`, `s3-storage-integration`, `ceph-deployment`, `dockpod-integration`, `jekyll-gh-pages`, `jules-agent-protocol`, `jules-sandbox-mode`, `template-unification`, and `wsl-development-feedback`.
- **Quality & Testing Harness**:
  - **Unit Test Suite**: `.venv/bin/pytest -q --ignore=tests/test_playwright_e2e.py` (`674 passed, 1 skipped`, `75` OKF Markdown files validated).
  - **Playwright E2E, Molecule & Linters**: `tests/test_playwright_e2e.py`, `ceph_deploy/molecule/default/`, `pyproject.toml` (`ruff`), `.yamllint`.
  - **Storage & Performance**: `docs/nfs-ceph-performance-tuning.md` and `scripts/benchmark_ceph_rbd_fio.sh`.
- **Jules Historical Archive**: `.agents/brain/jules_history/` (Full export of 30 merged sessions, `sessions_catalog.md`, `sessions.json`, and 58 operational memories).

---

---

## 📡 Live Mail Path State (2026-12-03)
- **Repo HEAD**: `origin/main` = `c5706c4` (8465 SMTPS fix). Working tree has the uncommitted option 2 local-delivery change (`postfix.container`, `dovecot.conf.j2`).
- **Ports verified live**: Postfix 25/465/587; proxy 8465 (SMTPS passthrough), 8587 (submission), 8993 (IMAPS). Dovecot SASL 12345 and LMTP 24 (LMTP after option 2 deploy).
- **Auth**: 8465 XOAUTH2 `235` (demo user via Keycloak `post` introspection + URL Basic auth). 8587 `235`.
- **Delivery**: NOT WORKING until option 2 is deployed. Before: `RCPT` to a local domain returns `450 4.1.2`.
- **Bans**: `bans_ip_*` is 0 as of the last check. Do not clear without explicit approval.
- **Known limitation**: `static:all` accepts any local-part on `songketmail.internal`. Test-stage only.
- **Secrets**: rootless `songketmail` Podman store holds `songketmail_demo_mail_password` and `songketmail_keycloak_dovecot_secret`. Root's store does not; read as `songketmail` with `runuser`.
- **Host reboot**: VM rebooted during the session; all 9 pods came back healthy in about 2 minutes (`ded421f` boot fix in effect, unverified by a planned reboot).
- **Operator rules**: deploy only from committed code on `origin/main`; probes one at a time with connection counts; no secret values in Issue comments; state-changing actions only on the user's explicit go.

*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
