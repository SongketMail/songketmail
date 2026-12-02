---
okf_version: "0.2"
type: "ledger"
title: "SongketMail Changelog"
description: "Chronological record of notable changes to the SongketMail deployment fabric."
topics: ["changelog", "ledger", "releases", "dsom"]
timestamp: "2026-12-02T10:00:00+08:00"
resource: "file:///CHANGELOG.md"
status: stable
---

# Changelog

All notable changes to SongketMail are documented in this file.

## [Unreleased]

### Added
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
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-01*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
