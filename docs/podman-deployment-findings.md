---
okf_version: "0.2"
type: "report"
title: "Podman 5.7.0 Quadlet Live Deployment Findings & Fixes"
description: "Team report documenting real-world bugs discovered and resolved during live rootless Podman 5.7.0 Quadlet deployment."
topics: ["podman", "quadlet", "bugs", "deployment", "findings"]
timestamp: "2026-12-01T11:56:00+08:00"
resource: "file:///docs/podman-deployment-findings.md"
status: stable
---

# Podman 5.7.0 Quadlet Live Deployment Findings & Fixes

During live rootless Podman 5.7.0 testing on a Linux workstation (`skm_test` namespace), two Quadlet conversion and dependency bugs were identified and resolved.

## 1. Bugs Discovered & Resolved

### Bug #1: `Network=` Bare Name Instead of `.network` Quadlet Unit
- **Symptom**: `skm_test_pod-pod.service` and `skm_test_db.service` failed with:
  `Error: unable to find network with name or ID skm_test-net: network not found`
- **Root Cause**: `roles/podman_quadlet/templates/skm_pod.pod` and `.container` templates used {% raw %}`Network={{ podman_network_name }}`{% endraw %} instead of {% raw %}`Network={{ cluster_prefix }}_net.network`{% endraw %}. As a result, `quadlet-generator` did not generate `*-network.service` or wire `Requires=`/`After=` dependencies.
- **Resolution**: Updated `Network=` across all `.pod` and `.container` templates to {% raw %}`Network={{ cluster_prefix }}_net.network`{% endraw %}.

### Bug #2: Unsupported `IPAM=host-local` Key in `[Network]`
- **Symptom**: `quadlet-generator` rejected `skm_test_net.network` with:
  `unsupported key 'IPAM' in group 'Network'`
- **Root Cause**: Podman 5.7.0 Quadlet `[Network]` units do not support the `IPAM=` key; `netavark` handles IPAM automatically.
- **Resolution**: Removed `IPAM=host-local` from `roles/podman_quadlet/templates/skm_network.network`.

### Bug #3: Non-Existent `postfix:3.9.0` & `dovecot:2.3.21.1` Images (Resolved)
- **Symptom**: `skm_test_postfix.service` and `skm_test_dovecot.service` failed with:
  `reading manifest ... in docker.io/library/postfix: requested access to the resource is denied`
- **Root Cause**: `Image=docker.io/library/postfix:...` and `Image=docker.io/library/dovecot:...` do not exist on Docker Hub.
- **Resolution**: Switched to `docker.io/boky/postfix:latest` and `docker.io/dovecot/dovecot:{{ dovecot_image_tag }}` (verified via `skopeo inspect`).

### Bug #4: `proxy.container` Missing `root_ca.crt` & Service Ordering (Resolved)
- **Symptom**: `skm_test_proxy.service` failed with:
  `Error: statfs .../smallstep/config/certs/root_ca.crt: no such file or directory`
- **Root Cause**: `proxy.container` bind-mounted `smallstep/config/certs/root_ca.crt` directly before `smallstep` initialized its CA, and lacked `After=` ordering on `smallstep`.
- **Resolution**: Changed mount to `smallstep/config/certs:/etc/ssl/smallstep-certs:ro,Z` and added `After=network-online.target {{ cluster_prefix }}_smallstep.service`.

### Bug #5: Rootless Port 25 (`SMTP`) Blocked by `ip_unprivileged_port_start=80`
- **Symptom**: `skm_test_proxy.service` failed with:
  `rootlessport cannot expose privileged port 25, you can add 'net.ipv4.ip_unprivileged_port_start=25' to /etc/sysctl.conf (currently 80)`
- **Root Cause**: `net.ipv4.ip_unprivileged_port_start=80` allows ports 80/443 without root, but blocks SMTP port 25.
- **Recommendation**: Set `net.ipv4.ip_unprivileged_port_start=25` in `roles/host_prepare/` for production, or parameterize `smtp_publish_port` (e.g., `2525:25`) for unprivileged/workstation testing.

## 2. Full 8-Service Bring-Up Status (`skm_test`)

| Service | Image | Status | Ports | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `db` | `docker.io/library/postgres:16-alpine` | **Up (starting/healthy)** | `5432/tcp` | Uses `podman secret` + `DropCapability=ALL` |
| `s3` | `docker.io/rustfs/rustfs:1.0.0` | **Up (healthy)** | `9000-9001/tcp` | Passes `curl -sf http://localhost:9000/health` |
| `smallstep` | `docker.io/smallstep/step-ca:0.26.1` | **Up (starting/healthy)** | `0.0.0.0:9000->9000/tcp` | CA healthcheck active |
| `rspamd` | `docker.io/rspamd/rspamd:3.9.1` | **Up (starting/healthy)** | `11332-11334/tcp` | Passes `rspamadm control stat` |
| `web` | `docker.io/roundcube/roundcubemail:1.6.8-apache` | **Up (starting)** | `80/tcp` | Roundcube webmail running |
| `postfix` | `postfix:3.9.0` | **Failed (Bug #3)** | — | Image not found on Docker Hub |
| `dovecot` | `dovecot:2.3.21.1` | **Failed (Bug #3)** | — | Image not found on Docker Hub |
| `proxy` | `docker.io/bunkerity/bunkerweb-all-in-one:1.6.13` | **Failed (Bug #4)** | — | Missing `smallstep/config/certs/root_ca.crt` |

## 3. Verification & Cleanup
- Verified `skm_test_pod` (`Running`) and `skm_test-net` (`bridge`) under rootless Podman 5.7.0.
- **Clean Reset Command**:
  ```bash
  systemctl --user stop skm_test_* && rm -f ~/.config/containers/systemd/skm_test_* && systemctl --user daemon-reload && podman network rm skm_test-net && podman secret rm skm_test_postgres_password && podman unshare rm -rf ~/var/srv/skm_test
  ```

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-01*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
