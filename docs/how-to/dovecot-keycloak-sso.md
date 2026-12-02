---
okf_version: "0.2"
type: "how-to"
title: "Configure Dovecot and Roundcube SSO with PostgreSQL-Backed Keycloak"
description: "Operational guide for SongketMail OIDC/OAuth2 SSO authenticating Dovecot (XOAUTH2/OAUTHBEARER + ROPC) and Roundcube against Keycloak backed by PostgreSQL."
resource: "file:///docs/how-to/dovecot-keycloak-sso.md"
timestamp: "2026-12-02T15:25:00+08:00"
topics: [how-to, keycloak, dovecot, oauth2, oidc, sso, postgresql, roundcube]
status: stable
---

# Configure Dovecot & Roundcube SSO with PostgreSQL-Backed Keycloak

This guide documents how SongketMail integrates **Keycloak 26** (backed by **PostgreSQL 16** for all realms, clients, users, and access policies) with **Dovecot 2.3** (`XOAUTH2` / `OAUTHBEARER` token introspection + TLS-guarded ROPC grant) and **Roundcube 1.6** webmail, adopting the pattern from Nicu Jalba's [*SSO with Dovecot and Keycloak*](https://medium.com/@nicu.jalba/sso-with-dovecot-and-keycloak-83b1c530fce0).

---

## 1. Architecture & Authentication Flow

```mermaid
sequenceDiagram
    participant Browser as Firefox / Mail Client
    participant Proxy as BunkerWeb (:8443 TLS)
    participant Web as Roundcube (:80)
    participant KC as Keycloak 26 (:8080)
    participant PG as PostgreSQL 16 (:5432)
    participant DC as Dovecot 2.3 (:143 / :993)

    Browser->>Proxy: GET https://mail.songketmail.internal:8443/
    Proxy->>Web: Reverse proxy (aardvark-dns)
    Browser->>Proxy: Click "SongketMail Keycloak SSO"
    Proxy->>KC: Redirect to https://auth.songketmail.internal:8443/realms/songketmail/...
    KC->>PG: Verify user credentials & realm policy (keycloak DB)
    KC-->>Browser: Authorization code -> Roundcube /index.php/login/oauth
    Web->>KC: Backchannel token exchange (client=roundcube, aud includes dovecot)
    Web->>DC: IMAPS :993 AUTHENTICATE XOAUTH2 <base64 JWT>
    DC->>KC: POST /token/introspect (client=dovecot, introspection_mode=post)
    KC-->>DC: {"active": true, "email": "user@songketmail.internal", "aud": ["dovecot"]}
    DC-->>Web: OK Logged in -> SELECT INBOX
```

### Critical Keycloak 26 + Dovecot 2.3 Invariants
1. **PostgreSQL Storage**: Keycloak connects to `jdbc:postgresql://<prefix>-db:5432/keycloak` (`KC_DB=postgres`), storing every user, credential, client, and session persistently in PostgreSQL.
2. **Zero Hardcoded Secrets**: All 4 Keycloak credentials (`keycloak_db_password`, `keycloak_admin_password`, `keycloak_dovecot_secret`, `keycloak_roundcube_secret`) live exclusively in rootless `podman secret` objects (injected via Quadlet `Secret=` or rendered `0600` inside host sovereign storage).
3. **Keycloak 26 Audience Mapper (`dovecot-audience`)**: Keycloak 26 enforces strict audience validation during OIDC token introspection. `playbooks/bootstrap_keycloak_sso.yml` automatically attaches an `oidc-audience-mapper` to the `roundcube` client injecting `dovecot` into `aud`, preventing `Client is not in the token audience` failures.
4. **Split Front-Channel / Back-Channel URLs**: `KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true` lets browsers authenticate against `https://auth.songketmail.internal:8443` while Roundcube and Dovecot validate tokens over the isolated Podman bridge (`http://<prefix>-keycloak:8080`).

---

## 2. Deploy & Bootstrap Commands

### Step 1: Deploy Mail + Keycloak Quadlets
```bash
NO_PROXY=127.0.0.1,localhost ansible-playbook -i inventory/hosts.yml \
  playbooks/deploy_quadlets.yml --limit localhost \
  -e "cluster_prefix=skm_test podman_network_name=skm_test-net podman_network_subnet=10.91.0.0/16 \
      songketmail_user=$USER songketmail_uid=$(id -u) songketmail_gid=$(id -g) \
      songketmail_home=$HOME storage_base_path=$HOME/var/srv/skm_test auto_generate_secrets=true"
```

### Step 2: Declaratively Bootstrap Realm, Clients, Audience Mapper & User
```bash
NO_PROXY=127.0.0.1,localhost ansible-playbook -i inventory/hosts.yml \
  playbooks/bootstrap_keycloak_sso.yml --limit localhost \
  -e "cluster_prefix=skm_test auto_generate_secrets=true"
```

### Step 3: Local DNS for Firefox Access
Add both virtual hosts to `/etc/hosts`:
```bash
echo "127.0.0.1 mail.songketmail.internal auth.songketmail.internal" | sudo tee -a /etc/hosts
```
Then open:
- **Roundcube Webmail**: `https://mail.songketmail.internal:8443/` (click **SongketMail Keycloak SSO**)
- **Keycloak Admin Console**: `https://auth.songketmail.internal:8443/` (user `admin`, password in `podman secret inspect --showsecret skm_test_keycloak_admin_password`)
- **Demo Mail Account**: `demo@songketmail.internal` (password in `podman secret inspect --showsecret skm_test_demo_mail_password`)

---

## 3. References
- Nicu Jalba, *SSO with Dovecot and Keycloak* — https://medium.com/@nicu.jalba/sso-with-dovecot-and-keycloak-83b1c530fce0
- Dovecot OAuth2 Authentication Documentation — https://doc.dovecot.org/
- Keycloak 26 Container & PostgreSQL Configuration — https://www.keycloak.org/server/containers

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-02*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
