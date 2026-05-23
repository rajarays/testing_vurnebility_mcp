# Arsitektur Sistem

Sistem menggunakan arsitektur monolith modular. Semua komponen berjalan dalam satu aplikasi Flask, tetapi dipisahkan berdasarkan tanggung jawab agar mudah diuji, dirawat, dan dikembangkan.

## 1. Layer Sistem

```text
Layer 1 - Presentation
Flask Routes, Jinja2 Templates, Chart.js, CSS

Layer 2 - Application / Pipeline
AnalysisPipeline, Composite Scoring

Layer 3 - Analyzer Modules
Security Analyzer, Maintainability Analyzer, Documentation Analyzer

Layer 4 - Data Collection
GitHub API, Git clone, file enumeration

Layer 5 - Persistence
SQLite, SQLAlchemy Models
```

## 2. Alur Data

```text
User input GitHub URL
        |
        v
Flask route menerima request
        |
        v
AnalysisPipeline.analyze()
        |
        v
DataCollector.collect()
        |
        +--> GitHub API metadata
        +--> README content
        +--> CI/license metadata
        +--> git clone repository
        +--> file enumeration
        |
        v
SecurityAnalyzer.analyze()
MaintainabilityAnalyzer.analyze()
DocumentationAnalyzer.analyze()
        |
        v
Composite Scoring Engine
        |
        v
Simpan ke SQLite
        |
        v
Tampilkan dashboard / return JSON API
```

## 3. Komponen dan Tanggung Jawab

### 3.1 Routes

File:

```text
app/routes.py
```

Tanggung jawab:

- Menerima input dari dashboard.
- Menjalankan pipeline analisis.
- Menampilkan halaman dashboard, detail, dan comparison.
- Menyediakan REST API.

### 3.2 Pipeline

File:

```text
app/services/pipeline.py
```

Tanggung jawab:

- Mengecek cache hasil analisis.
- Memanggil Data Collector.
- Memanggil seluruh analyzer.
- Menghitung CQS.
- Menyimpan hasil ke database.

### 3.3 Data Collector

File:

```text
app/services/collector.py
```

Tanggung jawab:

- Validasi URL GitHub.
- Ambil metadata GitHub.
- Ambil README.
- Deteksi CI.
- Clone repository.
- Filter file yang relevan.

### 3.4 Analyzer

Folder:

```text
app/analyzers/
```

Analyzer dibuat sebagai class terpisah agar masing-masing dimensi dapat diuji secara independen.

| Analyzer | Output |
| --- | --- |
| `SecurityAnalyzer` | `DimensionResult(score, findings, metrics)` |
| `MaintainabilityAnalyzer` | `DimensionResult(score, findings, metrics)` |
| `DocumentationAnalyzer` | `DimensionResult(score, findings, metrics)` |

### 3.5 Scoring

File:

```text
app/services/scoring.py
```

Tanggung jawab:

- Menghitung CQS.
- Menerapkan hard penalty.
- Menghasilkan label kualitas.

### 3.6 Models

File:

```text
app/models.py
```

Tanggung jawab:

- Mendefinisikan tabel database.
- Menyediakan method `to_dict()` untuk response API.

## 4. Data Model

### 4.1 RepoMeta

Lokasi:

```text
app/domain.py
```

Berisi metadata GitHub:

- URL repository
- owner
- repo name
- language
- stars
- forks
- issues
- last commit
- contributor count
- CI status
- license
- README text

### 4.2 RepoData

Berisi:

- `RepoMeta`
- path clone lokal
- daftar file Python
- daftar file TypeScript
- daftar file JavaScript
- semua file kode
- semua file repository

### 4.3 Finding

Representasi temuan analyzer:

- issue type
- severity
- file path
- line number
- description
- CWE ID
- function name
- metric value
- threshold

### 4.4 DimensionResult

Representasi hasil satu analyzer:

- score
- findings
- metrics

## 5. Strategi Cache

Sistem menggunakan dua jenis cache:

### 5.1 Cache Hasil Analisis

Hasil repository yang sudah dianalisis disimpan di SQLite. Jika repository yang sama dianalisis lagi dalam rentang `CACHE_TTL_HOURS`, sistem mengembalikan data lama.

### 5.2 Cache Clone Repository

Source code repository disimpan di folder:

```text
.repo_cache/
```

Jika repository sudah ada, sistem melakukan `git pull`.

## 6. Keputusan Desain

### 6.1 Monolith Modular

Dipilih karena:

- Cocok untuk skala skripsi S1.
- Lebih sederhana untuk diuji.
- Tidak membutuhkan message queue atau microservice.
- Modul tetap terpisah sehingga mudah dikembangkan.

### 6.2 Static Analysis

Sistem tidak menjalankan kode repository target. Hal ini penting karena repository open-source dapat mengandung kode berbahaya.

### 6.3 SQLite

Dipilih karena:

- Zero-config.
- Mudah dipindahkan.
- Cukup untuk dataset ratusan repository.
- Cocok untuk penelitian akademik dan prototipe.

## 7. Titik Pengembangan Lanjutan

Arsitektur saat ini memungkinkan integrasi tool eksternal pada titik berikut:

| Tool | Lokasi integrasi |
| --- | --- |
| Bandit | `SecurityAnalyzer` |
| Semgrep | `SecurityAnalyzer` |
| Radon | `MaintainabilityAnalyzer` |
| ESLint | `MaintainabilityAnalyzer` |
| Export CSV | `routes.py` atau service baru |
| Background job | `pipeline.py` dipindah ke worker |
