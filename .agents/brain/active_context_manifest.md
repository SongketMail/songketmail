---
okf_version: "0.1"
type: "manifest"
title: "Active Context Manifest & Cognitive Twin State"
timestamp: 2026-10-31T17:30:00Z
topics: [dsom, manifest, brain, cognitive_twin, jules_history, antigravity]
---

# 🧠 Active Context Manifest & Cognitive Twin State

## 📌 Project Overview
SongketMail Infrastructure, Storage Performance Tuning, and Jules Historical Archive Specification.

## 🏛️ Active Palace State & Architecture
- **Jules Historical Archive**: `.agents/brain/jules_history/` (Full export of all 30 merged sessions, sources, settings, and 58 operational memories for Google Antigravity inspection).
- **Session Catalog**: `.agents/brain/jules_history/sessions_catalog.md` and `sessions.json`.
- **Part 29 Documentation**: `docs/nfs-ceph-performance-tuning.md` and `.html` (UK English).
- **Ceph RBD fio Utility**: `scripts/benchmark_ceph_rbd_fio.sh`.
- **Code Health Configs**: `pyproject.toml` (ruff) and `.yamllint` (yamllint).
- **Molecule Testing**: `ceph_deploy/molecule/default/` (`molecule.yml`, `converge.yml`, `verify.yml`).
- **Playwright E2E Tests**: `tests/test_playwright_e2e.py` (Fixed socket server context management).
- **Unit Test Suite**: 681+ test cases passing 100% under pytest (`tests/test_all.py`, `tests/test_benchmark_ceph_rbd_fio.py`, `tests/test_playwright_e2e.py`, etc.).
- **Podman 5.7.0 Skill**: `.agents/skills/managing-podman/SKILL.md` (Rootless Podman, Quadlets, Buildah, Skopeo, Docker parity).
- **Podman Namespace-Like Grouping**:
  - **Pod Grouping**: `PodName={{ cluster_prefix }}_pod` with `UserNS=keep-id:uid={{ songketmail_uid }},gid={{ songketmail_gid }}`.
  - **Network & Label Grouping**: `NetworkName={{ podman_network_name }}` and `Label=fabric_cluster={{ cluster_prefix }}` (filter via `podman ps --filter label=fabric_cluster=<cluster_prefix>`).
  - **Rootless User Isolation**: Parameterized via `songketmail_user`, `songketmail_uid`, `songketmail_gid`, and `storage_base_path` in `group_vars/all.yml`.
- **19-Member Council Production & Cluster Audit (2026-12-02)**:
  - Verdict (`A-STABILISE-SINGLE-NODE-FIRST`, 19.50/19.50, 57/57 live seats): `docs/explanation/COUNCIL-SONGKETMAIL-PRODUCTION-CLUSTER-AUDIT-20261202.md`
  - Remediation Blueprint (10 defects, TLS-in-transit, SemaphoreUI/ARA/Gitea, Phase 2 cluster gates): `docs/reference/SONGKETMAIL-ARCHITECTURE-AUDIT-REMEDIATION-PLAN.md`
  - Verbatim Transcript: `references/council/council-songketmail-production-cluster-audit-20261202-transcript.md`

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-10-31*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
