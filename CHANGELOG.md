---
okf_version: "0.2"
type: "ledger"
title: "SongketMail Changelog"
description: "Chronological record of notable changes to the SongketMail deployment fabric."
topics: ["changelog", "ledger", "releases", "dsom"]
timestamp: "2026-12-02T16:22:00+08:00"
resource: "file:///CHANGELOG.md"
status: stable
---

# Changelog

All notable changes to SongketMail are documented in this file.

## [Unreleased]

### Added
- **Dovecot + Roundcube SSO with PostgreSQL-Backed Keycloak 26** (adopting Nicu Jalba's *SSO with Dovecot and Keycloak*):
  - Added `keycloak` (`quay.io/keycloak/keycloak:26.1.4`, `UserNS=keep-id:uid=1000,gid=1000`, `KC_DB=postgres`) as a decoupled per-service Pod Quadlet (`roles/podman_quadlet/templates/keycloak.container`) storing all realms, clients, users, and credentials in cluster PostgreSQL (`keycloak` DB) with 4 Podman secrets (`keycloak_db_password`, `keycloak_admin_password`, `keycloak_dovecot_secret`, `keycloak_roundcube_secret`).
  - Configured Dovecot 2.3 (`dovecot.conf.j2`, `dovecot-oauth2.conf.ext.j2`, `dovecot-oauth2-grant.conf.ext.j2`, `dovecot.container`) for TLS-enforced `XOAUTH2` / `OAUTHBEARER` token introspection and Keycloak ROPC password grant against PostgreSQL-backed Keycloak.
  - Configured Roundcube 1.6 (`web.container`, `roundcube-oauth.inc.php.j2`) for Generic OIDC/XOAUTH2 SSO against Keycloak and fixed BunkerWeb (`proxy.container`) Podman `DNS_RESOLVERS` (`aardvark-dns` gateway) plus `auth.songketmail.internal` reverse-proxy routing.
  - Added declarative `playbooks/bootstrap_keycloak_sso.yml` (provisioning `songketmail` realm, `dovecot` & `roundcube` confidential clients, Keycloak 26 `dovecot-audience` protocol mapper, and `demo@songketmail.internal`), registered it as Template `#8` in `playbooks/bootstrap_gitops.yml`, documented in `docs/how-to/dovecot-keycloak-sso.md`, persisted `.agents/skills/dovecot-keycloak-sso/SKILL.md` + BunkerWeb Podman invariants, and added unit tests in `tests/test_email_security.py`.
- Completed **Phase 1D (Full Single-Node Mail Bring-Up, GitOps Wiring & Falsifiable Proof Drills)**:
  - **13/13 Rootless Quadlets Healthy (8 Mail + 5 Ops)**: Aligned per-daemon `UserNS=keep-id` mappings in `roles/podman_quadlet/templates/skm_service_pod.pod` (`proxy=101:101`, `s3=10001:10001`, `rspamd=11333:11333`, `smallstep=1000:1000`), mounted persistent `smallstep/secrets:/home/step/secrets:Z`, fixed `DOCKER_STEPCA_INIT_ACME=true` + quoted `DOCKER_STEPCA_INIT_NAME`, fixed Pod-bound restart semantics in `roles/podman_quadlet/tasks/main.yml` and network unit teardown in `playbooks/uninstall.yml`, and made `deploy_quadlets.yml` idempotent across daemon-owned subuid subdirectories.
  - **Sovereign Gitea + SemaphoreUI + ARA Live Pipeline**: Expanded `playbooks/bootstrap_gitops.yml` to bootstrap headless Gitea admin + `songketmail` repo, SemaphoreUI repository (`http://skm-gitea:3000/admin/songketmail.git`), inventory, ARA environment (`/var/lib/semaphore/pylibs` with `UserNS=keep-id:uid=1001,gid=1001`), and 8 lifecycle Task Templates including `playbooks/verify_control_plane.yml` and `playbooks/bootstrap_keycloak_sso.yml`.
  - **Live E2E & RPO/RTO Restore Drill (`<15 min` Kill Criterion)**: Added `playbooks/backup_restore_drill.yml` (verified live: canary seed → `pg_dump` + cert/config SHA-256 snapshot → simulated `DROP TABLE` → full restore & checksum verification in **8s**, well under the 900s gate).
  - **Dependabot Triage**: Untracked stale `Gemfile.lock` (unused by static `deploy-pages.yml` workflow) and added it to `.gitignore` while preserving `Gemfile` and `docs/Gemfile`.
- Implemented **Phases 1A–1C** of the 19-Member Council Remediation Blueprint (`docs/reference/SONGKETMAIL-ARCHITECTURE-AUDIT-REMEDIATION-PLAN.md`):
  - **Phase 1A (Critical Fixes & Hygiene)**: Eliminated hardcoded passwords from `group_vars/all.yml`, widened `scripts/check_secrets.sh` to YAML/INI/Quadlet secret patterns, restored `postgres:16-alpine` paired with `/var/lib/postgresql/data:Z` in `db.container`, added `roles/host_prepare/handlers/main.yml` (`Restart haproxy`), declared `ansible.posix` and `community.general` in `playbooks/requirements.yml`, set `become = False` in `ansible.cfg` with `ara_default` callback, and restored `is_limited_environment: false`.
  - **Phase 1B (Runtime & TLS Hardening)**: Mounted `smallstep/certs` into `smallstep.container` and `proxy.container`, added explicit `NetworkAlias={{ cluster_prefix }}-{{ item }}` on per-service Pods (`skm_service_pod.pod`), fixed BunkerWeb upstream (`web:80`) and clean TLS mail streams (`465`/`587`/`993`) with `GENERATE_SELF_SIGNED_SSL=no`, switched `s3.container` to `podman secret` (`Secret={{ cluster_prefix }}_rustfs_secret_key`), pre-templated `main.cf.j2` and `dovecot.conf.j2` without clobbering `/etc/postfix` or overriding `boky/postfix` entrypoint, and added `HealthStartPeriod=60s` on `rspamd.container`.
  - **Phase 1C (Reboot-Safe Ops Quadlets & GitOps Bootstrap)**: Converted `playbooks/deploy_ops_stack.yml` into rootless systemd Quadlets (`roles/ops_quadlet/`) for `skm-ops-postgres`, `skm-gitea` (headless `INSTALL_LOCK=true`), `skm-semaphore`, `skm-ara` (PostgreSQL-backed with `ARA_ALLOWED_HOSTS`), and `skm-grafana` (`UserNS=keep-id:uid=472,gid=472`), and added declarative `playbooks/bootstrap_gitops.yml`.
- Convened full 19-member Council of High Intelligence (`57/57` live seats + Agreement Check + non-deliberating Pro Chairman) to audit SongketMail production and cluster readiness (`A-STABILISE-SINGLE-NODE-FIRST`, `19.50/19.50`):
  - Verdict: `docs/explanation/COUNCIL-SONGKETMAIL-PRODUCTION-CLUSTER-AUDIT-20261202.md`
  - Remediation Blueprint: `docs/reference/SONGKETMAIL-ARCHITECTURE-AUDIT-REMEDIATION-PLAN.md`
  - Verbatim Transcript: `references/council/council-songketmail-production-cluster-audit-20261202-transcript.md`
- Adopted `managing-podman` project skill (`.agents/skills/managing-podman/SKILL.md`) for Rootless Podman 5.7.0 and Quadlet operations.
- Added [docs/podman-namespace-deployment.md](file:///docs/podman-namespace-deployment.md) for Kubernetes-namespace-style multi-tenant Podman deployments.
- Added DSOM spatial & governance files: `.agents/brain/palace_registry.md`, `docs/AI-COGNITIVE-TWIN-PROTOCOL.md`, `CHANGELOG.md`, and `HISTORY.md`.
- Hardened Quadlet templates (`roles/podman_quadlet/templates/`) with `podman secret` for PostgreSQL, `DropCapability=ALL`, `LogDriver=journald`, `AutoUpdate=registry`, service healthchecks (`HealthCmd=`), and `Restart=on-failure`.

### Changed
- Upgraded all active Markdown documents to `okf_version: "0.2"` and updated `tests/` assertions (653 unit tests passing under `.venv/bin/pytest`).

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
