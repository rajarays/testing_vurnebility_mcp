# Dokumentasi Project

## Rancang Bangun Sistem Penilaian Kualitas MCP Server Open-Source

Project ini adalah aplikasi web berbasis Flask untuk menilai kualitas repositori MCP Server open-source di GitHub. Sistem menerima URL repositori GitHub, mengambil metadata dan source code, menjalankan analisis statis, lalu menghasilkan skor kualitas pada tiga dimensi utama:

- Security
- Maintainability
- Documentation

Hasil akhir berupa Composite Quality Score (CQS) dalam skala 0-100 beserta label kualitas: Excellent, Good, Fair, Poor, atau Critical.

## 1. Tujuan Sistem

Sistem ini dibuat untuk mendukung penelitian skripsi dengan tujuan:

1. Mengotomatisasi proses evaluasi kualitas MCP Server open-source.
2. Menggabungkan analisis kode statis dan metadata GitHub.
3. Menghasilkan skor kualitas yang objektif dan konsisten.
4. Menyediakan dashboard visual untuk membaca hasil analisis.
5. Menyimpan hasil analisis ke SQLite agar dapat digunakan untuk pengujian dan analisis statistik.

## 2. Ruang Lingkup

### Termasuk

- Repositori GitHub publik.
- Bahasa Python, TypeScript, dan JavaScript.
- Static analysis tanpa mengeksekusi kode target.
- Metadata GitHub seperti stars, contributor, last commit, issue, license, dan CI.
- Dashboard web dan REST API.

### Tidak Termasuk

- Repositori privat.
- Dynamic testing, fuzzing, atau runtime execution.
- Auto-fix kode.
- Integrasi CI/CD eksternal.
- Analisis mendalam untuk Go, Rust, Java, atau C#.

## 3. Teknologi

| Komponen | Teknologi |
| --- | --- |
| Backend | Python 3.11+ |
| Web framework | Flask |
| Template | Jinja2 |
| Database | SQLite |
| ORM | SQLAlchemy / Flask-SQLAlchemy |
| Git clone | GitPython |
| HTTP client | requests |
| Visualisasi | Chart.js |
| Testing | pytest |
| Konfigurasi environment | python-dotenv |

## 4. Struktur Folder

```text
testing_skripsi/
├── app/
│   ├── analyzers/
│   │   ├── documentation.py
│   │   ├── maintainability.py
│   │   └── security.py
│   ├── services/
│   │   ├── collector.py
│   │   ├── pipeline.py
│   │   └── scoring.py
│   ├── static/
│   │   └── css/
│   │       └── styles.css
│   ├── templates/
│   │   ├── base.html
│   │   ├── compare.html
│   │   ├── detail.html
│   │   └── index.html
│   ├── __init__.py
│   ├── domain.py
│   ├── models.py
│   └── routes.py
├── docs/
│   ├── DOKUMENTASI_PROJECT.md
│   ├── API.md
│   ├── ARSITEKTUR.md
│   └── PANDUAN_PENGUJIAN.md
├── tests/
│   ├── test_scoring.py
│   └── test_security.py
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
└── run.py
```

## 5. Instalasi

### 5.1 Membuat Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 5.2 Menginstal Dependency

```powershell
pip install -r requirements.txt
```

### 5.3 Membuat File Environment

```powershell
copy .env.example .env
```

Isi konfigurasi berikut di `.env`:

```env
FLASK_ENV=development
SECRET_KEY=change-me
DATABASE_URL=sqlite:///mcp_quality.db
GITHUB_TOKEN=isi_token_github
CACHE_TTL_HOURS=24
MIN_STARS=10
REPO_CACHE_DIR=.repo_cache
```

`GITHUB_TOKEN` disarankan agar GitHub API tidak terbatas pada 60 request per jam.

## 6. Menjalankan Aplikasi

```powershell
python run.py
```

Aplikasi dapat dibuka melalui:

```text
http://127.0.0.1:5000
```

## 7. Alur Kerja Sistem

1. Pengguna memasukkan URL repositori GitHub.
2. Sistem memvalidasi format URL dan mengambil metadata dari GitHub API.
3. Sistem memeriksa kriteria minimal, terutama jumlah stars.
4. Sistem melakukan clone source code ke folder cache lokal.
5. Sistem mendeteksi file Python, TypeScript, dan JavaScript.
6. Security Analyzer memeriksa potensi credential exposure, tool poisoning, akses kontrol, TLS bypass, input validation, dan CORS/resource issue.
7. Maintainability Analyzer memeriksa kompleksitas, struktur fungsi, type safety, duplikasi kode, dan metadata kesehatan repo.
8. Documentation Analyzer memeriksa README, instalasi, tool description, komentar kode, license, dan versioning.
9. Composite Scoring Engine menghitung CQS dan menerapkan hard penalty.
10. Hasil disimpan ke SQLite dan ditampilkan di dashboard.

## 8. Modul Utama

### 8.1 Data Collector

File:

```text
app/services/collector.py
```

Tanggung jawab:

- Parsing URL GitHub.
- Mengambil metadata repository.
- Mengambil README.
- Mengecek CI/CD.
- Clone atau update repository.
- Enumerasi file `.py`, `.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, dan `.cjs`.

Output utama:

```python
RepoData
```

### 8.2 Security Analyzer

File:

```text
app/analyzers/security.py
```

Sub-metrik yang diperiksa:

| Sub-metrik | Contoh deteksi |
| --- | --- |
| Credential Exposure | Hardcoded API key, token, password |
| Tool Poisoning | Instruksi tersembunyi di docstring atau deskripsi tool |
| Lack of Access Control | Tool sensitif tanpa auth check |
| Transport Security | `verify=False`, `rejectUnauthorized: false` |
| Input Validation | `eval()`, `exec()` |
| CORS / Resource Management | Wildcard CORS |

Security score dihitung dari penalti berbobot. Skor akhir dikap pada 0-100.

### 8.3 Maintainability Analyzer

File:

```text
app/analyzers/maintainability.py
```

Sub-metrik:

| Kelompok | Sub-metrik |
| --- | --- |
| Code Quality | Cognitive complexity |
| Code Quality | Code duplication |
| Code Quality | Function structure |
| Code Quality | Type safety |
| Repo Health | Recency of updates |
| Repo Health | CI/CD adoption |
| Repo Health | Contributor diversity |
| Repo Health | Issue responsiveness |

Saat ini implementasi menggunakan fallback berbasis AST Python dan regex. Tool eksternal seperti Radon, ESLint, Semgrep, dan Bandit dapat ditambahkan pada tahap pengembangan berikutnya.

### 8.4 Documentation Analyzer

File:

```text
app/analyzers/documentation.py
```

Sub-metrik:

| Sub-metrik | Bobot |
| --- | --- |
| README Completeness | 25% |
| Installation Guide | 25% |
| Tool Descriptions | 25% |
| Code Comments | 10% |
| License Presence | 10% |
| Changelog / Versioning | 5% |

Analyzer mendeteksi MCP tool dengan pola:

- Python: `@mcp.tool`, `@server.tool`, `@app.tool`
- TypeScript/JavaScript: `server.tool(...)`, `server.setRequestHandler(...)`

### 8.5 Composite Scoring Engine

File:

```text
app/services/scoring.py
```

Formula:

```text
CQS = (0.40 * Security) + (0.35 * Maintainability) + (0.25 * Documentation)
```

Hard penalty:

| Kondisi | Dampak |
| --- | --- |
| Credential exposure | CQS maksimum 30 |
| Tool poisoning | CQS maksimum 25 |
| TLS verification bypass | CQS dikurangi 15 |
| Repository stale > 1 tahun | CQS dikurangi 10 |

Label kualitas:

| Rentang CQS | Label |
| --- | --- |
| >= 80 | Excellent |
| 60-79 | Good |
| 40-59 | Fair |
| 20-39 | Poor |
| < 20 | Critical |

## 9. Database

Database menggunakan SQLite dengan tabel utama:

### 9.1 repositories

Menyimpan identitas repository, metadata GitHub, skor per dimensi, CQS, label kualitas, dan waktu analisis.

Kolom penting:

- `github_url`
- `owner`
- `repo_name`
- `primary_language`
- `stars_count`
- `last_commit_date`
- `contributor_count`
- `security_score`
- `maintainability_score`
- `documentation_score`
- `composite_score`
- `quality_label`
- `analyzed_at`

### 9.2 security_issues

Menyimpan detail temuan keamanan.

Kolom penting:

- `issue_type`
- `severity`
- `file_path`
- `line_number`
- `description`
- `cwe_id`

### 9.3 maintainability_issues

Menyimpan detail temuan maintainability.

Kolom penting:

- `issue_type`
- `file_path`
- `function_name`
- `metric_value`
- `threshold`

## 10. Dashboard

### 10.1 Halaman Dashboard

URL:

```text
/
```

Fitur:

- Form input URL GitHub.
- Checkbox force re-analysis.
- Statistik ringkas.
- Tabel riwayat repository yang pernah dianalisis.

### 10.2 Halaman Detail Repository

URL:

```text
/repo/<id>
```

Fitur:

- Identitas repository.
- Composite Quality Score.
- Label kualitas.
- Radar chart tiga dimensi.
- Ringkasan metadata.
- Tabel isu keamanan dan maintainability.
- Rekomendasi perbaikan otomatis.

### 10.3 Halaman Comparison

URL:

```text
/compare
```

Fitur:

- Memilih beberapa repository.
- Membandingkan security, maintainability, documentation, dan CQS.
- Visualisasi bar chart.

## 11. REST API

Detail endpoint tersedia di:

```text
docs/API.md
```

Ringkasan:

- `GET /api/analyze?url=<github_url>`
- `GET /api/repos`
- `GET /api/repo/<id>`

## 12. Pengujian

Menjalankan test:

```powershell
python -m pytest -q
```

Test yang tersedia:

- Boundary label kualitas.
- Hard penalty credential exposure.
- Deteksi secret sederhana pada security analyzer.

Dokumentasi pengujian lebih lengkap tersedia di:

```text
docs/PANDUAN_PENGUJIAN.md
```

## 13. Batasan Implementasi Saat Ini

Implementasi saat ini sudah runnable dan modular, tetapi beberapa bagian masih berupa fallback internal:

- Bandit belum dipanggil langsung.
- Semgrep custom rules belum dibuat sebagai file YAML terpisah.
- Radon belum dipanggil langsung.
- ESLint belum dipanggil langsung.
- Total issue count GitHub masih menggunakan nilai open issues karena GitHub REST API standar tidak langsung memberi total semua issue tanpa pagination/search tambahan.

Batasan ini wajar untuk versi awal. Struktur project sudah disiapkan agar tool eksternal dapat diintegrasikan pada iterasi berikutnya tanpa mengubah arsitektur utama.

## 14. Rencana Pengembangan Lanjutan

1. Tambahkan integrasi Bandit dengan output JSON.
2. Tambahkan custom Semgrep rules untuk MCP security.
3. Tambahkan Radon untuk kompleksitas Python yang lebih akurat.
4. Tambahkan ESLint runner untuk TypeScript/JavaScript.
5. Tambahkan export hasil analisis ke CSV.
6. Tambahkan halaman statistik penelitian untuk 83 sampel repository.
7. Tambahkan autentikasi admin jika aplikasi akan di-deploy publik.
8. Tambahkan queue/background job untuk analisis repository besar.
