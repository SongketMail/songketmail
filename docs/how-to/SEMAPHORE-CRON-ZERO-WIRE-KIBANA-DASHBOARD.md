---
okf_version: "0.2"
type: "how-to"
title: "Integrating Cloudflare Zero Wire Top 5 Critical CVEs into Elastic/Kibana Dashboard via SemaphoreUI Cron"
timestamp: "2026-11-24T12:00:00Z"
topics: ["elasticsearch", "kibana", "semaphoreui", "cloudflare-radar", "cve", "cron", "ansible"]
description: "Step-by-step procedure to ingest Cloudflare Radar Zero Wire CVEs into Elasticsearch every 10 minutes via SemaphoreUI cron and render Top 5 Critical CVEs directly below the Kibana Master Telemetry Graph."
resource: "file:///docs/how-to/SEMAPHORE-CRON-ZERO-WIRE-KIBANA-DASHBOARD.md"
status: stable
---
# Integrating Cloudflare Zero Wire Top 5 Critical CVEs into Kibana Dashboard

## 1. Overview & Operational Alignment

Berdasarkan paparan papan pemuka **Elastic Kibana** (*CSM Sovereign Ingestion Backbone: 8-Node Multi-Tier Telemetry*):
- Bahagian atas memaparkan petunjuk status *Fleet Status* dan *Master Time Series Telemetry: End-to-End Fleet Throughput & Ingestion Flow (docs/s)*.
- Di bahagian bawah graf (sebaris dengan panel *Tier 1: Keepalived Ingress VIP* dan *Active Beats Sockets*), panel baharu **Top 5 Critical CVEs** diintegrasikan menggunakan **Kibana Lens Data Table**.
- Suapan dikemas kini secara automatik **setiap 10 minit** menggunakan **SemaphoreUI Cron** (`*/10 * * * *`) yang memanggil Ansible Playbook berdedikasi.

```
┌────────────────────────────────────────────────────────────────────────┐
│  elastic   [Dashboards / CSM Sovereign Ingestion Backbone]             │
├────────────────────────────────────────────────────────────────────────┤
│  Fleet Status: CRITICAL  │ Diagnostic Summary & Action Notice          │
├────────────────────────────────────────────────────────────────────────┤
│  Master Time Series Telemetry (Throughput & Ingestion Flow Graph)      │
│  [======================= LINE GRAPH ================================] │
├────────────────────────────────────────────────────────────────────────┤
│  ⭐ TOP 5 CRITICAL CVES (Cloudflare Radar Zero Wire)   CVSS ≥ 9.0       │
│  ┌──────────────┬──────────┬──────┬────────────────────────┬─────────┐ │
│  │ CVE ID       │ Severity │ CVSS │ Vulnerability Title    │ Time    │ │
│  ├──────────────┼──────────┼──────┼────────────────────────┼─────────┤ │
│  │ CVE-2026-... │ CRITICAL │ 9.8  │ Linux Kernel eBPF...   │ 11:30   │ │
│  │ CVE-2026-... │ CRITICAL │ 9.8  │ OpenSSL TLS Overflow   │ 11:15   │ │
│  │ CVE-2026-... │ CRITICAL │ 9.6  │ Nginx HTTP/3 Stream    │ 10:45   │ │
│  │ CVE-2026-... │ CRITICAL │ 9.1  │ PostgreSQL PL/pgSQL    │ 10:20   │ │
│  │ CVE-2026-... │ CRITICAL │ 9.0  │ OpenSSH Key Timing     │ 09:50   │ │
│  └──────────────┴──────────┴──────┴────────────────────────┴─────────┘ │
├────────────────────────────────────┬───────────────────────────────────┤
│  Tier 1: Keepalived Ingress VIP    │  Tier 1: Active Beats Sockets     │
│  VIP Status: true                  │  Active TCP Sockets: 372          │
└────────────────────────────────────┴───────────────────────────────────┘
```

---

## 2. Fail & Komponen Disediakan

| Path | Fungsi |
| :--- | :--- |
| `tools/security/ingest_zero_wire_to_elasticsearch.py` | Mengambil suapan Zero Wire, mengira skor CVSS, dan menghantar rekod ke indeks Elasticsearch `cloudflare-zero-wire-cves` menggunakan Bulk API (ndjson). |
| `tools/security/kibana/lens_top5_critical_cves.json` | Definisi Kibana Lens Data Table yang mematuhi **DSOM Constitutional Law #42** (mempunyai blok `visualization` eksplisit). |
| `ansible/playbooks/ingest-zero-wire-cve-cron-10m.yml` | Dedicated Ansible Playbook yang dijalankan oleh SemaphoreUI setiap 10 minit. |

---

## 3. Konfigurasi SemaphoreUI Cron (Setiap 10 Minit)

Bagi menjadualkan playbook ini dalam **SemaphoreUI** (berjalan pada port `3001`):

1. **Buka SemaphoreUI:**
   - URL: `http://localhost:3001` (atau alamat IP hos Semaphore anda).
   - Log masuk ke projek aktif (contohnya: *Sovereign Persistence Fabric*).

2. **Cipta / Semak Task Template:**
   - **Name:** `Cloudflare Zero Wire CVE - 10m ES Ingestion`
   - **Playbook filename:** `ansible/playbooks/ingest-zero-wire-cve-cron-10m.yml`
   - **Inventory:** Pilih inventori sasaran (contohnya: `Localhost` atau `Elastic Fabric`).
   - **Environment:**
     ```json
     {
       "ES_URL": "http://127.0.0.1:9200",
       "ES_INDEX": "cloudflare-zero-wire-cves"
     }
     ```

3. **Tetapkan SemaphoreUI Cron Schedule:**
   - Navigasi ke tab **Schedules** pada Task Template tersebut.
   - Klik **New Schedule**.
   - Masukkan Cron Expression:
     ```
     */10 * * * *
     ```
   - *Status:* **Active / Enabled**.

Setiap 10 minit, SemaphoreUI akan melancarkan tugasan Ansible, mengambil data terbaharu dari Cloudflare Radar, dan memperbaharui indeks Elasticsearch secara automatik tanpa campur tangan manual.

---

## 4. Memasukkan Panel Lens ke Dashboard Kibana

1. **Import Saved Object Lens:**
   - Pada Kibana, navigasi ke **Management** > **Saved Objects** > **Import**.
   - Muat naik fail: `tools/security/kibana/lens_top5_critical_cves.json`.
   
2. **Tambah ke Dashboard:**
   - Buka dashboard: `CSM Sovereign Ingestion Backbone: 8-Node Multi-Tier Telemetry`.
   - Klik butang **Edit** di penjuru kanan atas.
   - Klik **Add from library** dan pilih `Cloudflare Zero Wire: Top 5 Critical CVEs`.
   - Letakkan panel Lens ini **tepat di bawah panel graf Time Series Telemetry**, di atas panel baris *Tier 1: Keepalived Ingress VIP*.
   - Laraskan saiz panel selebar skrin (12-column span) supaya maklumat CVE ID, skor CVSS, Severity, dan Tajuk Kerentanan boleh dibaca dengan jelas.
   - Klik **Save** pada dashboard Kibana.

---

## 5. Ujian Manual (Manual Run)

Untuk menguji pelaksanaan skrip dan playbook secara terus di terminal:

```bash
# 1. Jalankan skrip ingestion secara terus:
python3 tools/security/ingest_zero_wire_to_elasticsearch.py

# 2. Uji playbook Ansible:
ansible-playbook ansible/playbooks/ingest-zero-wire-cve-cron-10m.yml
```

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-01*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
