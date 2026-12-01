---
okf_version: "0.2"
type: "how-to"
title: "Gitea & Percona PostgreSQL 18.4 Podman Deployment with End-to-End TLS & Automation"
timestamp: "2026-10-11T05:25:00Z"
topics: ["gitea", "postgresql", "podman", "wsl2", "tls", "backup", "systemd"]
description: "Panduan dan dokumentasi teknikal komprehensif pemasangan Gitea menggunakan Percona PostgreSQL 18.4 di atas Podman Rootless (WSL2 Ubuntu / Windows 11) lengkap dengan TLS penuh, persistensi systemd, dan automasi sandaran berkala."
resource: "file:///docs/how-to/GITEA-POSTGRESQL-PODMAN-SETUP.md"
status: stable
---
# Panduan Pemasangan Gitea & Percona PostgreSQL 18.4 di Podman Rootless

> **Status:** Beroperasi & Diuji (Active)  
> **Persekitaran:** Windows 11 -> WSL2 Ubuntu 24.04 (Kernel 6.6.87.2)  
> **Enjin Kontena:** Podman v4.9.3 (Rootless)  
> **Rangkaian Dalaman:** `gitea-net` (Bridge)  

---

## 1. Seni Bina Sistem (Architecture Overview)

Sistem ini direkabentuk sebagai platform Git kendiri (*sovereign self-hosted forge*) yang berkongsi pangkalan data PostgreSQL berprestasi tinggi bagi memudahkan eksplorasi data secara berpusat:

![Seni Bina Sistem Gitea dan Percona PostgreSQL](assets/gitea_postgresql_architecture.svg)

---

## 2. Butiran Enkripsi Penuh (End-to-End TLS)

Penyulitan end-to-end dikuatkuasakan di dua peringkat menggunakan LinuxMalaysia Sovereign Internal Root CA:

### A. Sijil & Kunci Keselamatan (`/home/haris/services/gitea-stack/certs/`)
- **Root CA:** `rootCA.crt` & `rootCA.key` (RSA 4096-bit, Sah sehingga 2036).
- **PostgreSQL SSL:** `pg_server.crt` & `pg_server.key` (CN: `postgresql-1`).
- **Gitea HTTPS:** `gitea_web.crt` & `gitea_web.key` (CN: `localhost`, SAN: `DNS:localhost, DNS:gitea, IP:127.0.0.1`).

### B. Status Sambungan TLS Semasa:
- **HTTPS Gitea Web:** Beroperasi pada `https://localhost:3000/`.
- **Database Connection:** Disahkan selamat dengan cCipher `TLS_AES_256_GCM_SHA384` (`ssl=t` disahkan melalui `pg_stat_ssl`).

---

## 3. Butiran Pangkalan Data PostgreSQL 18.4

Pangkalan data Percona PostgreSQL 18.4 menggunakan semula volume data sedia ada tanpa memadam rekod terdahulu:
- **Pengguna Database:** `gitea`
- **Pangkalan Data Gitea:** `gitea` (Pemilik: `gitea`)
- **Pangkalan Data Lain (Kekal terpelihara):** `app_production_mock`, `postgres`
- **Konfigurasi Akses Tempatan:**
  ```bash
  # Sambung terus melalui CLI dalam kontena
  podman exec -it postgresql-1 psql -U postgres
  
  # Atau sambung ke database gitea
  podman exec -it postgresql-1 psql -U gitea -d gitea
  ```

---

## 4. Ketahanan Selepas Reboot Windows (Persistence via systemd)

Bagi memastikan kontena `postgresql-1` dan `gitea` dimulakan secara automatik setiap kali Windows 11 / WSL2 dihidupkan:
1. **Systemd User Linger:** Diaktifkan melalui `loginctl enable-linger haris` (`Linger=yes`).
2. **Unit Servis Systemd Pengguna (`~/.config/systemd/user/`):**
   - `container-postgresql-1.service`
   - `container-gitea.service`
3. **Status Pautan:**
   ```bash
   systemctl --user status container-postgresql-1.service
   systemctl --user status container-gitea.service
   ```

---

## 5. Pelan dan Automasi Sandaran (Backup & Disaster Recovery)

Skrip sandaran automasi tersedia di `/home/haris/services/gitea-stack/backup-gitea-stack.sh`.

### A. Komponen Yang Disandarkan:
1. **Seluruh Pangkalan Data PostgreSQL (`pg_dumpall`):** Termasuk database `gitea`, `app_production_mock`, roles, dan grants (`postgresql_all_<timestamp>.sql.gz`).
2. **Repositori & Konfigurasi Gitea (`gitea dump`):** Semua repositori Git, lampiran, avatar, dan rekod SQLite/pengindeksan (`gitea-dump-<timestamp>.zip`).
3. **Sijil & Kunci TLS:** Arkib sijil keselamatan (`certs_and_conf_<timestamp>.tar.gz`).
4. **Polisi Pengekalan (Retention Policy):** Menghapuskan salinan melebihi 7 hari secara automatik.

### B. Jadual Automasi Cron:
Telah dimasukkan ke dalam crontab pengguna `haris` untuk dijalankan setiap hari pada jam 2:00 pagi:
```cron
0 2 * * * /home/haris/services/gitea-stack/backup-gitea-stack.sh >> /home/haris/services/gitea-stack/backups/backup.log 2>&1
```

### C. Menjalankan Sandaran Manual:
```bash
/home/haris/services/gitea-stack/backup-gitea-stack.sh
```

---

## 6. Akses & Maklumat Log Masuk Gitea

- **URL Web Antara Muka:** `https://localhost:3000/`
- **Dokumentasi REST API Swagger:** `https://localhost:3000/api/swagger`
- **Port SSH Git:** `2222` (Contoh klon: `git clone ssh://git@localhost:2222/harisfazillah/opensource-software-consultant-linuxmalaysia.git`)
- **Akaun Pentadbir (Admin):**
  - **Username:** `harisfazillah`
  - **Email:** `haris@linuxmalaysia.com`
  - **Password Awal:** `LinuxMalaysia2026!`
  - *(Boleh ditukar bila-bila masa melalui Web UI atau terminal).*

---

## 7. Kawalan Melalui Command Line (tea CLI) & REST API

Semua operasi pengurusan kod, repositori, dan isu boleh dikawal terus dari terminal Linux WSL2 tanpa membuka pelayar web.

### A. Penggunaan CLI Rasmi (`tea`)
Fail binari `tea` dipasang di `~/.local/bin/tea` (versi 0.9.2):
```bash
# 1. Konfigurasi login sesi tempatan (sekali sahaja)
tea logins add \
  --name local-gitea \
  --url https://localhost:3000 \
  --token 371fee16afee8fbe14254f40e4459eea508babc5 \
  --insecure

# 2. Senaraikan repositori
tea repos list

# 3. Cipta repositori baharu
tea repo create --name nama-repo --description "Penerangan repo" --private

# 4. Senaraikan atau buka isu baharu
tea issues list
tea issues create --title "Tajuk Isu" --body "Penerangan isu"
```

### B. Penggunaan cURL REST API (v1)
Semua titik akhir REST API v1 disokong menggunakan Token Akses Peribadi:
```bash
GITEA_TOKEN="371fee16afee8fbe14254f40e4459eea508babc5"
GITEA_URL="https://localhost:3000/api/v1"

# Semak profil pengguna semasa
curl -k -s -H "Authorization: token $GITEA_TOKEN" "$GITEA_URL/user" | jq .

# Cipta repositori melalui REST API
curl -k -s -X POST "$GITEA_URL/user/repos" \
  -H "Authorization: token $GITEA_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "projek-api", "private": true}' | jq .
```

---

## 8. Penyelarasan Cermin Berdaulat (Sovereign Dual-Remote Mirror)

Repositori ini kini menyokong tolak serentak (*dual-remote push*) ke GitLab (Hulu / Upstream) dan Gitea Tempatan (Cermin Mandiri / Sovereign Local Mirror):

```bash
# 1. Tambah remote gitea
git remote add gitea https://harisfazillah:371fee16afee8fbe14254f40e4459eea508babc5@localhost:3000/harisfazillah/opensource-software-consultant-linuxmalaysia.git

# 2. Tolak kod ke Gitea tempatan
GIT_SSL_NO_VERIFY=true git push gitea main

# 3. Tolak ke GitLab
git push origin main
```
Pautan repositori di Gitea:
👉 `https://localhost:3000/harisfazillah/opensource-software-consultant-linuxmalaysia`

---

## 9. Penyelarasan Isu Dwi-Tapak (Dual-Site Issue Maintenance)

Bagi memastikan pengurusan tugasan selari di kedua-dua persekitaran (GitLab hulu dan Gitea tempatan), isu-isu diselaraskan secara automatik:

| ID | Status | Tajuk Tugasan / Isu | GitLab (Remote) | Gitea (Local Mirror) |
| :--- | :--- | :--- | :--- | :--- |
| **#1** | Open | Investigate MySSM e-Compound ROB result failure vs SSM4U | `#1` | `#1` |
| **#2** | Open | Event Preparation: Tech Tarik Think Tank – EOL Infrastructure | `#2` | `#2` |
| **#3** | Closed | [MCP Test] Verification of GitLab MCP integration | `#3` | `#3` |
| **#4** | Open | [DR Ops] Pengesahan Aliran DNS & Konfigurasi VIP Keepalived Bunkerweb DR | `#4` | `#4` |
| **#5** | Open | [TODO] Rekod & Panduan Binaan Semula Kontena Podman | `#5` | `#5` |

### Melihat Isu Melalui CLI:
```bash
# Senaraikan semua isu tempatan melalui tea CLI
tea issues list --repo harisfazillah/opensource-software-consultant-linuxmalaysia --state all
```

---
*Deep State of Mind (DSOM) For My AI Protocol | Harisfazillah Jamel (LinuxMalaysia) | 2026-12-01*
*Standard: UK English | DBP-standard Bahasa Melayu Malaysia (Piawai) | GNU General Public License v3.0*
