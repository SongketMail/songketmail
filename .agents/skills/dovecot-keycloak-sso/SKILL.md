---
okf_version: "0.2"
type: agent_skill
title: "Dovecot & Roundcube OIDC/OAuth2 SSO with PostgreSQL-Backed Keycloak 26"
name: dovecot-keycloak-sso
description: "Guides AI agents through deploying, configuring, bootstrapping, and verifying PostgreSQL-backed Keycloak 26 SSO for Dovecot 2.3 (XOAUTH2/OAUTHBEARER + ROPC) and Roundcube 1.6 behind BunkerWeb on rootless Podman."
resource: "file:///.agents/skills/dovecot-keycloak-sso/SKILL.md"
timestamp: "2026-12-02T16:15:00+08:00"
topics: [skills, keycloak, dovecot, oauth2, oidc, sso, postgresql, roundcube]
status: stable
---

# 🔐 Dovecot & Roundcube SSO with PostgreSQL-Backed Keycloak 26

This skill codifies the live-verified SongketMail OIDC/OAuth2 SSO architecture adopting Nicu Jalba's [*SSO with Dovecot and Keycloak*](https://medium.com/@nicu.jalba/sso-with-dovecot-and-keycloak-83b1c530fce0) pattern on **Rootless Podman 5.7.0**, **PostgreSQL 16**, **Keycloak 26**, **Dovecot 2.3**, **Roundcube 1.6**, and **BunkerWeb**.

## 🎯 When to Use This Skill
- Deploying, updating, or troubleshooting Keycloak 26 backed by PostgreSQL (`keycloak` DB).
- Wiring or debugging Dovecot 2.3 `XOAUTH2` / `OAUTHBEARER` token introspection or TLS ROPC password grants.
- Configuring Roundcube 1.6 Generic OIDC SSO or verifying end-to-end IMAPS `993` authentication.

---

## 1. Keycloak 26 + PostgreSQL 16 Quadlet Invariants
- **Pinned Image & Native UID**: Use `quay.io/keycloak/keycloak:26.1.4` (`User=1000`) with `UserNS=keep-id:uid=1000,gid=1000` on `[Pod]` and `Exec=start`.
- **PostgreSQL Persistence**: Provision the `keycloak` PostgreSQL role and database in cluster PostgreSQL ({% raw %}`{{ cluster_prefix }}-db`{% endraw %}) *before* starting Keycloak, and set `KC_DB=postgres`, `KC_DB_URL=jdbc:postgresql://<prefix>-db:5432/keycloak`, and `KC_DB_USERNAME=keycloak`.
- **Split Front-Channel / Back-Channel**: Set `KC_HTTP_ENABLED=true`, `KC_HEALTH_ENABLED=true`, `KC_PROXY_HEADERS=xforwarded`, `KC_HOSTNAME=https://auth.songketmail.internal:8443`, and **`KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true`** so browsers use HTTPS via BunkerWeb while Dovecot and Roundcube use internal Podman HTTP (`http://keycloak.songketmail.internal:8080`).
- **UBI9 Minimal Healthcheck (No `curl`)**: `quay.io/keycloak/keycloak:26.1.4` has no `curl`; probe management port `9000` using Bash `/dev/tcp`:
  ```ini
  HealthCmd=bash -c 'exec 3<>/dev/tcp/127.0.0.1/9000 && printf "GET /health/ready HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n" >&3 && grep -q UP <&3' || exit 1
  HealthStartPeriod=60s
  ```
- **Zero Hardcoded Secrets**: Store `keycloak_db_password`, `keycloak_admin_password`, `keycloak_dovecot_secret`, and `keycloak_roundcube_secret` strictly in rootless `podman secret` objects (injected via Quadlet `Secret=...,type=env`).

---

## 2. Dovecot 2.3 OAuth2 & Keycloak 26 Critical Rules
1. **RFC-1123 Hostname Rule (No Underscores)**: Dovecot's strict HTTP client rejects hostnames containing `_` (e.g., `skm_test-keycloak`) with `Error 9001 Invalid HTTP URL: Invalid host identifier` and aborts `dovecot/auth`. Always point `introspection_url` and `grant_url` to an underscore-free Pod `NetworkAlias` (e.g., `keycloak.songketmail.internal:8080`).
2. **Keycloak 26 Strict Audience Validation (`oidc-audience-mapper`)**: Keycloak 26 rejects token introspection unless `dovecot` appears in the JWT `aud` claim. Declaratively attach an `oidc-audience-mapper` (`included.client.audience: dovecot`, `access.token.claim: true`, `introspection.token.claim: true`) to **both** `roundcube` and `dovecot` clients via `playbooks/bootstrap_keycloak_sso.yml`.
3. **Dual Passdb Architecture**:
   - **Primary SSO (`mechanisms = xoauth2 oauthbearer`, `dovecot-oauth2.conf.ext`, mode `0600`)**: `introspection_mode = post`, `force_introspection = yes`, `active_attribute = active`, `active_value = true`, `username_attribute = email`, and Basic Auth credentials embedded in `introspection_url` (keep `dovecot_oauth2_debug: "no"` in production so embedded credentials never appear in logs).
   - **Secondary TLS ROPC (`mechanisms = plain login`, `dovecot-oauth2-grant.conf.ext`, mode `0600`)**: `use_grant_password = yes`, `grant_url` → `/protocol/openid-connect/token`, **`scope = openid email profile`**, `introspection_mode = auth`, `introspection_url` → `/protocol/openid-connect/userinfo`, and `username_attribute = email`. Do **not** set `active_attribute = active` on the ROPC config (`/token` and `/userinfo` do not emit an `active` claim).
   - Keep `use_grant_password` allowlisted in `scripts/check_secrets.sh` while blocking real hardcoded passwords.
4. **TLS & Mailbox Ownership**: Enforce `ssl = yes`, `ssl_min_protocol = TLSv1.2`, `disable_plaintext_auth = yes`, and {% raw %}`login_trusted_networks = {{ podman_network_subnet }}`{% endraw %}; ensure `vmail:vmail` owns `/var/vmail/indexes` and `/var/vmail/cache` inside `dovecot` so `SELECT INBOX` creates maildirs cleanly.

---

## 3. Roundcube 1.6 Generic OIDC / XOAUTH2 Wiring
- Mount {% raw %}`{{ storage_base_path }}/roundcube/custom:/var/roundcube/config:ro,Z`{% endraw %} containing `oauth.inc.php` (`oauth_provider = 'generic'`, `oauth_auth_type = 'XOAUTH2'`, `oauth_scope = 'openid email profile'`, `oauth_identity_fields = ['email']`).
- Split browser `oauth_auth_uri` (`https://auth.songketmail.internal:8443/...`) from backchannel `oauth_token_uri` and `oauth_identity_uri` (`http://keycloak.songketmail.internal:8080/...`).
- Inject the Roundcube client secret via {% raw %}`Secret={{ cluster_prefix }}_keycloak_roundcube_secret,type=env,target=ROUNDCUBEMAIL_OAUTH_CLIENT_SECRET`{% endraw %} and point {% raw %}`ROUNDCUBEMAIL_DEFAULT_HOST=ssl://{{ cluster_prefix }}-dovecot`{% endraw %} (`ROUNDCUBEMAIL_DEFAULT_PORT=993`).

---

## 4. End-to-End Verification Ritual
1. **PostgreSQL Storage Check**: Query `realm`, `client`, and `user_entity` in cluster PostgreSQL (`-d keycloak`) to verify realm `songketmail`, clients `dovecot`/`roundcube`, and mail users persist in PostgreSQL.
2. **JWT & Introspection Check**: Acquire a token from `/protocol/openid-connect/token` via `roundcube`, introspect via `dovecot`, and verify `active: true`, `email`, and `'dovecot' in aud`.
3. **Live IMAPS `993` Probes**: Connect over TLS to `skm_test-dovecot:993`, verify `AUTHENTICATE XOAUTH2` → `OK Logged in` + `SELECT INBOX` → `OK`, verify ROPC `LOGIN` valid → `OK`, and verify invalid password → `[AUTHENTICATIONFAILED]`.
4. **BunkerWeb HTTPS `:8443` Probes**: Confirm `https://mail.songketmail.internal:8443/` returns **HTTP 200** (rendering `SongketMail Keycloak SSO`) and `https://auth.songketmail.internal:8443/realms/songketmail/.well-known/openid-configuration` returns **HTTP 200**.

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
