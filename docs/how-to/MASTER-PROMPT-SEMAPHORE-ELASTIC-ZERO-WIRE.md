---
okf_version: "0.2"
type: "how-to"
title: "Master Execution Prompt: Cloudflare Zero Wire CVE Feed to Elastic & Kibana Dashboard via SemaphoreUI Cron"
timestamp: "2026-11-24T12:18:00Z"
topics: ["elasticsearch", "kibana", "semaphoreui", "cloudflare-radar", "cve", "cron", "ansible"]
description: "Production-ready prompt to deploy automated 10-minute Cloudflare Radar Zero Wire CVE ingestion into Elasticsearch and render a Top 5 Critical CVE Lens table on Kibana dashboard."
resource: "file:///docs/how-to/MASTER-PROMPT-SEMAPHORE-ELASTIC-ZERO-WIRE.md"
status: stable
---
# Master Execution Prompt: Cloudflare Zero Wire CVE to Elastic/Kibana Dashboard via SemaphoreUI

Gunakan prompt di bawah dalam sesi perbualan projek Elasticsearch/Kibana anda (contohnya: `elasticsearch-kibana-podman`, `logstash-kafka-podman`, atau `portal2.cybersoc.my`).

---

## 📋 The Copy-Paste Master Prompt

```markdown
### TASK INSTRUCTION: Integrate Cloudflare Radar Zero Wire CVE Feed into Elastic Ingestion Backbone & Kibana Dashboard via SemaphoreUI Cron

You are acting as an expert Elastic Stack (Elasticsearch/Kibana), DevSecOps, and Infrastructure Automation Engineer.
We need to integrate the **Cloudflare Radar Zero Wire CVE Feed** into our live cluster so that the **Top 5 Critical CVEs (CVSS >= 9.0)** are continuously indexed into Elasticsearch and displayed as a Lens Table panel directly below the "Master Time Series Telemetry" graph on our Kibana Dashboard: **"CSM Sovereign Ingestion Backbone: 8-Node Multi-Tier Telemetry"**.

The automation must run **every 10 minutes** using an **Ansible Playbook triggered by SemaphoreUI Cron**.

---

### Source & Target Architecture:
1. **Source Vulnerability Feed:**
   - URL: `https://radar.cloudflare.com/zero-wire/cves/feed` (RSS 2.0 / XML)
   - Data points: CVE ID, title, publication date, description/summary, link, and computed CVSS score / severity rating.
2. **Persistence Target:**
   - Cluster: Elasticsearch Cluster (e.g. `http://127.0.0.1:9200` or production ES fabric).
   - Index Target: `cloudflare-zero-wire-cves`
3. **Visualization Target:**
   - Kibana Dashboard: `CSM Sovereign Ingestion Backbone: 8-Node Multi-Tier Telemetry` (at `portal2.cybersoc.my` or local Kibana `5601`).
   - Widget placement: A Lens Data Table placed directly below the fleet throughput time-series line graph.
4. **Execution & Scheduling:**
   - Tool: Ansible Playbook running via **SemaphoreUI** task schedule.
   - Frequency: Every 10 minutes (`*/10 * * * *`).

---

### Key Requirements & Deliverables:

#### 1. Zero-Dependency Python Ingestion Script (`tools/security/ingest_zero_wire_to_elasticsearch.py`):
- Pure Python 3 standard library (`urllib.request`, `xml.etree.ElementTree`, `json`, `datetime`, `re`, `os`, `sys`). Zero pip packages.
- Creates index template/mapping if missing with:
  * `@timestamp` (date)
  * `cve_id` (keyword)
  * `title` (text + `title.keyword`)
  * `link` (keyword)
  * `summary` (text)
  * `cvss_score` (float)
  * `severity` (keyword, e.g. CRITICAL, HIGH)
  * `is_critical` (boolean, true if CVSS >= 9.0)
  * `threat_source` (keyword, "Cloudflare Radar Zero Wire")
- Parses the RSS feed, extracts CVSS score / severity keywords, formats ISO 8601 timestamps, and indexes documents into Elasticsearch using the efficient `_bulk` API (`application/x-ndjson`).
- Supports configuration via environment variables: `ES_URL`, `ES_INDEX`, `ES_USER`, `ES_PASSWORD`, `ES_API_KEY`.

#### 2. Kibana Lens Saved Object Package (`tools/security/kibana/export_cloudflare_top5_cves.ndjson`):
- Generate a standard Kibana Saved Object `.ndjson` file containing:
  1. `index-pattern` (Data View): `cloudflare-zero-wire-cves*` with time field `@timestamp`.
  2. `lens` Visualisation: A Data Table showing:
     * Rows: `cve_id` (Top 5 values, sorted by `max(cvss_score)` descending).
     * Columns/Metrics: `severity` (Top 1), `max(cvss_score)`, `title.keyword` (Top 1), `max(@timestamp)`.
     * KQL Filter: `is_critical: true OR cvss_score >= 9.0`
     * Enforces the Kibana Lens Schema with an explicit `visualization` block.

#### 3. Dedicated Ansible Playbook for SemaphoreUI (`ansible/playbooks/ingest-zero-wire-cve-cron-10m.yml`):
- Standalone playbook suitable for SemaphoreUI execution:
  * Targets `localhost` or target orchestrator node.
  * Runs the ingestion script with proper credentials passed from environment variables.
  * Verifies index document count after execution (`/_count`).
  * Provides clean, non-blocking task output for SemaphoreUI logs.

#### 4. SemaphoreUI & Kibana Setup Runbook:
- Clear, concise steps to:
  * Configure the Task Template in SemaphoreUI and set the Cron Expression to `*/10 * * * *`.
  * Import the `.ndjson` object into Kibana Saved Objects.
  * Position the new Lens table widget directly below the Master Telemetry graph on the active dashboard.

Please inspect this repository, align with existing Elastic and SemaphoreUI conventions, and implement all components idempotently.
```

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-01*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
