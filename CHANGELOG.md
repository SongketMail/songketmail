---
okf_version: "0.2"
type: "ledger"
title: "SongketMail Changelog"
description: "Chronological record of notable changes to the SongketMail deployment fabric."
topics: ["changelog", "ledger", "releases", "dsom"]
timestamp: "2026-12-01T10:38:15+08:00"
resource: "file:///CHANGELOG.md"
status: stable
---

# Changelog

All notable changes to SongketMail are documented in this file.

## [Unreleased]

### Added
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
