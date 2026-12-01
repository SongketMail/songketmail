---
okf_version: "0.2"
type: "report"
title: "Podman 5.7.0 Quadlet Live Deployment Findings & Fixes"
description: "Team report documenting real-world bugs discovered and resolved during live rootless Podman 5.7.0 Quadlet deployment."
topics: ["podman", "quadlet", "bugs", "deployment", "findings"]
timestamp: "2026-12-01T11:56:00+08:00"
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

## 2. Verification & Cleanup
- Verified `skm_test_pod-pod.service` and `skm_test_db.service` (`postgres:16-alpine`) started cleanly under rootless systemd.
- **Clean Reset Command**:
  ```bash
  systemctl --user stop skm_test_* && rm -f ~/.config/containers/systemd/skm_test_* && systemctl --user daemon-reload && podman network rm skm_test-net && podman secret rm skm_test_postgres_password && rm -rf ~/var/srv/skm_test
  ```

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-01*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
