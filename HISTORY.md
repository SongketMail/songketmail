---
okf_version: "0.2"
type: "ledger"
title: "SongketMail Project History"
description: "High-level milestone history for the SongketMail infrastructure and DSOM alignment."
topics: ["history", "ledger", "milestones", "dsom"]
timestamp: "2026-12-02T16:22:00+08:00"
resource: "file:///HISTORY.md"
status: stable
---

# Project History

## 2026-12-02 — Dovecot & Roundcube OIDC/XOAUTH2 SSO via PostgreSQL-Backed Keycloak 26
- Added `quay.io/keycloak/keycloak:26.1.4` (`KC_DB=postgres`) as a 9th Mail Data Plane per-service Pod (`14/14` total containers healthy), storing all user identities and access rules in cluster PostgreSQL (`keycloak` DB) with zero hardcoded secrets (`podman secret`).
- Implemented Nicu Jalba's Dovecot + Keycloak SSO architecture (`XOAUTH2`/`OAUTHBEARER` OIDC token introspection + Keycloak 26 `dovecot-audience` protocol mapper + TLS-protected ROPC fallback), wired Roundcube 1.6 OIDC SSO, fixed BunkerWeb Podman `DNS_RESOLVERS` for Roundcube/Keycloak HTTPS `:8443`, added declarative `playbooks/bootstrap_keycloak_sso.yml`, persisted the `dovecot-keycloak-sso` skill, and synced the EOD Memory Palace & Triple-Ledger.

## 2026-12-02 — Council Remediation Blueprint Phase 1D Verified (13/13 Quadlets, GitOps, RPO Drill)
- Stabilised all **8/8 Mail Data Plane Per-Service Pods** alongside **5/5 Ops Control Plane Quadlets** (`13/13` UP & healthy) with per-daemon `UserNS=keep-id`, persistent `smallstep/secrets`, live Smallstep ACMEv2 verified over TLS from BunkerWeb, live SMTP 587 / fail-closed IMAP 143 / Rspamd / RustFS / Roundcube probes, and `aardvark-dns` across all 8 Pod aliases.
- Wired sovereign Gitea (`admin/songketmail.git`), SemaphoreUI (`UserNS=keep-id:uid=1001,gid=1001`, `/var/lib/semaphore/pylibs` ARA client, 7 declarative Task Templates), and live ARA telemetry recording.
- Passed live `playbooks/backup_restore_drill.yml` RPO/RTO gate in **8 seconds** (`<900s` Council Kill Criterion) and triaged stale `Gemfile.lock` Dependabot alerts.

## 2026-12-02 — Council Remediation Blueprint Phases 1A–1C Implemented
- Eliminated hardcoded passwords from Git, widened `scripts/check_secrets.sh`, pinned `postgres:16-alpine` + `/var/lib/postgresql/data:Z`, added `Restart haproxy` handler, fixed `ansible.cfg` (`become = False` + `ara_default`), and restored `is_limited_environment: false`.
- Hardened mail runtime and TLS (`smallstep/certs` volume mounts, per-service Pod `NetworkAlias`, BunkerWeb `web:80` + TLS streams `465`/`587`/`993`, `s3.container` Podman secret, pre-templated `main.cf.j2` & `dovecot.conf.j2`, and `rspamd` `HealthStartPeriod=60s`).
- Migrated the Ops Control Plane (`skm-ops-postgres`, `skm-gitea`, `skm-semaphore`, `skm-ara`, `skm-grafana`) from imperative `podman run` to reboot-safe rootless systemd Quadlets (`roles/ops_quadlet/`) with declarative SemaphoreUI bootstrap (`playbooks/bootstrap_gitops.yml`).

## 2026-12-02 — Full 19-Member Council of High Intelligence Architecture & Cluster Audit
- Convened all 19 Council members across 3 rounds (`57/57` live seats, anonymised Round 2 cross-examination, Agreement Check on `taleb`/`karpathy`/`musashi`, non-deliberating Pro Chairman, and Consolidator Audit).
- Unanimously endorsed `A-STABILISE-SINGLE-NODE-FIRST` (`19.50/19.50`, `torvalds` `1.5×` domain seat) with 10 verified defects documented, Smallstep end-to-end TLS architecture, SemaphoreUI + ARA + Gitea dual-remote GitOps blueprint, and falsifiable weekday-verified Kill Criteria gating Phase 2 multi-node clustering.

## 2026-12-01 — DSOM Protocol & Rootless Podman 5.7.0 Alignment
- Cloned and adopted `https://github.com/SongketMail/songketmail` into the local workspace.
- Integrated `managing-podman` skill and documented namespace-style multi-tenant Podman deployment.
- Completed non-destructive DSOM initialisation (`palace_registry.md`, `AI-COGNITIVE-TWIN-PROTOCOL.md`, `CHANGELOG.md`, `HISTORY.md`).
- Hardened all 8 Quadlet `.container` templates with Podman secrets, capability drops, healthchecks, `AutoUpdate=registry`, and `journald` logging.
- Upgraded all active Markdown documents to `okf_version: "0.2"` and verified 653 passing unit tests via `.venv/bin/pytest`.

## 2026-10-31 — Google Jules Historical Archive & Antigravity Transition
- Exported 30 merged Jules sessions and 58 operational memories into `.agents/brain/jules_history/`.
- Verified 681+ passing tests under `pytest`.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
