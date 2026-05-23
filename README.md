# MCP Quality Evaluator

![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)
![Flask Version](https://img.shields.io/badge/flask-3.0.3-green.svg)
![Database](https://img.shields.io/badge/database-SQLite-lightgrey.svg)
![CI/CD Pipeline](https://img.shields.io/badge/CI%2FCD-GitHub_Actions-blueviolet.svg)
![Development Status](https://img.shields.io/badge/status-skripsi_research-orange.svg)

**MCP Quality Evaluator** adalah aplikasi berbasis Web (Flask) dan Desktop (Tkinter) yang dikembangkan untuk menilai kualitas repositori **Model Context Protocol (MCP) Server** bersifat *open-source* secara otomatis. 

Sistem ini mengevaluasi repositori berdasarkan tiga dimensi utama: **Keamanan (Security)**, **Keterpeliharaan Kode (Maintainability)**, dan **Dokumentasi (Documentation)**. Skor akhir dihitung menggunakan algoritma *Composite Quality Score (CQS)* berskala 0-100 dengan dukungan sistem penalti keras (*hard penalty*) untuk isu-isu kritis.

---

## 📸 Antarmuka Aplikasi (UI Previews)

Untuk memberikan pengalaman visual yang intuitif, sistem menyediakan dua jenis antarmuka:

### 1. Dashboard Web Utama (Flask + Chart.js)
Menampilkan daftar riwayat repositori yang diuji, detail temuan masalah, serta radar chart interaktif untuk melihat sebaran kualitas dimensi.
![Flask Web Dashboard](docs/images/dashboard_preview.png)

### 2. Desktop GUI Runner (Tkinter + Catppuccin Theme)
Dirancang untuk pengujian cepat langsung dari desktop dengan pemantauan log proses real-time dan ekspor laporan instan.
![Tkinter Desktop GUI](docs/images/gui_runner_preview.png)

---

## 📐 Arsitektur Sistem & Alur Data

Berikut adalah diagram alur bagaimana sistem mengambil, memproses, menganalisis, hingga memvisualisasikan data repositori MCP:

```mermaid
graph TD
    A[Pengguna / User] -->|Input GitHub URL| B(Antarmuka Web / Desktop GUI)
    B -->|Trigger Pipeline| C[Data Collector]
    C -->|Fetch Metadata| D[GitHub API]
    C -->|Git Clone / Pull| E[Local Repo Cache]
    C -->|Ekstraksi File Kode| F[RepoData Object]
    
    F --> G[Quality Analyzer Suite]
    subgraph Quality Analyzer Suite
        G1[Security Analyzer]
        G2[Maintainability Analyzer]
        G3[Documentation Analyzer]
    end
    
    G1 & G2 & G3 --> H[Composite Scoring Engine]
    H -->|Hitung CQS & Penalti| I[(Database SQLite)]
    I -->|Kirim Hasil| B
    B -->|Ekspor| J[Laporan Markdown]
```

---

## 🧮 Metodologi Penilaian (Scoring Methodology)

Kualitas repositori dihitung dengan memadukan skor dari tiga dimensi utama:

$$\text{CQS} = (0.40 \times \text{Security}) + (0.35 \times \text{Maintainability}) + (0.25 \times \text{Documentation})$$

### 1. Dimensi Evaluasi

| Dimensi | Bobot | Sub-metrik yang Diperiksa |
| --- | --- | --- |
| **Keamanan (Security)** | 40% | Kredensial bocor (*secret exposure*), Tool poisoning, Akses kontrol, TLS Verification Bypass, Penggunaan `eval`/`exec`, CORS wildcard. |
| **Maintainability** | 35% | Kompleksitas kognitif, Duplikasi kode, Struktur fungsi (panjang & argumen), Type safety, Keaktifan commit, CI/CD workflow, Keanekaragaman kontributor. |
| **Dokumentasi** | 25% | Kelengkapan README, Panduan instalasi, Deskripsi parameter tool MCP, Kerapian komentar kode, Keberadaan LICENSE, Changelog/Versioning. |

### 2. Aturan Penalti Keras (Hard Penalty)
Untuk melindungi pengguna dari risiko fatal, sistem menerapkan penalti langsung pada nilai akhir CQS jika ditemukan masalah berikut:
* ⚠️ **Credential Exposure Terdeteksi**: Membatasi CQS maksimal pada nilai **30** (Kategori *Poor/Critical*).
* ⚠️ **Potensi Tool Poisoning**: Membatasi CQS maksimal pada nilai **25** (Kategori *Critical*).
* ⚠️ **TLS Verification Bypass**: Mengurangi skor CQS langsung sebesar **-15 poin**.
* ⚠️ **Repositori Stale (> 1 Tahun Tanpa Commit)**: Mengurangi skor CQS langsung sebesar **-10 poin**.

### 3. Klasifikasi Kualitas
Hasil CQS dikategorikan ke dalam label berikut:
* **Excellent**: CQS $\ge 80$
* **Good**: $60 \le \text{CQS} < 80$
* **Fair**: $40 \le \text{CQS} < 60$
* **Poor**: $20 \le \text{CQS} < 40$
* **Critical**: $\text{CQS} < 20$

---

## 🚀 Panduan Setup & Instalasi

### Prasyarat
* Python 3.11 atau lebih baru
* Git terpasang di sistem PATH

### 1. Kloning & Virtual Environment
Buka terminal (PowerShell di Windows atau Bash di Unix) dan jalankan:
```powershell
# Buat virtual environment
python -m venv .venv

# Aktivasi virtual environment (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Atau aktivasi di Linux/macOS
# source .venv/bin/activate
```

### 2. Instalasi Dependency
Instal pustaka inti proyek:
```powershell
pip install -r requirements.txt
```

Untuk hasil analisis statis yang lebih akurat dan mendalam, disarankan memasang tool analisis statis eksternal berikut:
```powershell
# Pasang tool analisis statis Python
pip install bandit radon semgrep

# Pasang ESLint global untuk TypeScript/JavaScript (opsional)
npm install -g eslint
```
*Catatan: Jika alat di atas tidak terpasang, sistem akan secara otomatis beralih menggunakan internal fallback parser berbasis AST & regex.*

### 3. Konfigurasi Environment (`.env`)
Salin file template `.env.example` menjadi `.env`:
```powershell
copy .env.example .env
```
Buka file `.env` dan lengkapi konfigurasi berikut:
```env
FLASK_ENV=development
SECRET_KEY=ganti-dengan-key-rahasia
DATABASE_URL=sqlite:///mcp_quality.db
GITHUB_TOKEN=isi_token_personal_access_github_anda
CACHE_TTL_HOURS=24
MIN_STARS=10
REPO_CACHE_DIR=.repo_cache
```
> [!IMPORTANT]
> Masukkan **`GITHUB_TOKEN`** Anda untuk meningkatkan batas limit GitHub API dari 60 request/jam menjadi 5000 request/jam. Ini sangat penting agar proses pengambilan data repositori tidak terblokir limit rate.

---

## 💻 Menjalankan Aplikasi

### Menjalankan Dashboard Web (Flask)
```powershell
python run.py
```
Setelah berjalan, buka browser dan akses tautan:
[http://127.0.0.1:5000](http://127.0.0.1:5000)

### Menjalankan Desktop GUI Client (Tkinter)
```powershell
python gui_runner.py
```
Aplikasi GUI Desktop akan terbuka dan siap digunakan untuk pengujian cepat.

---

## 🧪 Menjalankan Unit Test

Untuk memverifikasi fungsionalitas dan logika penilaian sistem berjalan dengan benar:
```powershell
python -m pytest -v
```

---

## 📂 Struktur Direktori Proyek

```text
testing_skripsi/
├── .github/workflows/   # Pipeline integrasi berkelanjutan (CI/CD GitHub Actions)
│   └── ci.yml
├── app/                 # Modul utama aplikasi Flask
│   ├── analyzers/       # Parser analisis statis (Security, Maint, Doc)
│   │   ├── security.py
│   │   ├── maintainability.py
│   │   └── documentation.py
│   ├── services/        # Logika bisnis (Collector, Pipeline, Scoring)
│   │   ├── collector.py
│   │   ├── pipeline.py
│   │   └── scoring.py
│   ├── static/          # Aset static web (CSS, JS)
│   ├── templates/       # Template HTML Flask (Jinja2)
│   ├── domain.py        # Objek data domain (RepoData, RepoMeta)
│   ├── models.py        # Model data database (SQLAlchemy)
│   └── routes.py        # Pengaturan rute URL Flask
├── docs/                # Dokumentasi teknis terperinci
│   ├── images/          # File gambar preview antarmuka
│   ├── API.md
│   ├── ARSITEKTUR.md
│   ├── DOKUMENTASI_PROJECT.md
│   └── PANDUAN_PENGUJIAN.md
├── tests/               # Berkas pengujian otomatis (pytest)
├── .env.example         # Template konfigurasi environment
├── .gitignore           # File pengabaian Git
├── CONTRIBUTING.md      # Panduan kontribusi pengembang
├── requirements.txt     # Daftar dependency Python
└── run.py               # Entrypoint web server Flask
```

---

## ⚖️ Status Lisensi

Proyek ini dikembangkan khusus untuk kepentingan **Penelitian Skripsi Akademik**. Seluruh kode sumber, aset, dan metodologi yang ada di dalam repositori ini bersifat tertutup (*Proprietary*) dan tidak memiliki lisensi komersial terbuka umum. Segala bentuk modifikasi atau penyalinan harus mencantumkan sitasi penulis asli.
