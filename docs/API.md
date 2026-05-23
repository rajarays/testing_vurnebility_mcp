# Dokumentasi REST API

REST API disediakan agar hasil analisis dapat diakses secara programatik selain melalui dashboard.

Base URL lokal:

```text
http://127.0.0.1:5000
```

## 1. Analyze Repository

Menganalisis repository GitHub dan mengembalikan hasil lengkap.

```http
GET /api/analyze?url=https://github.com/owner/repo
```

Parameter:

| Nama | Wajib | Deskripsi |
| --- | --- | --- |
| `url` | Ya | URL repository GitHub publik |
| `force` | Tidak | Isi `1` untuk memaksa analisis ulang dan mengabaikan cache |

Contoh:

```http
GET /api/analyze?url=https://github.com/modelcontextprotocol/servers&force=1
```

Response sukses:

```json
{
  "id": 1,
  "github_url": "https://github.com/owner/repo",
  "owner": "owner",
  "repo_name": "repo",
  "primary_language": "Python",
  "stars_count": 120,
  "forks_count": 20,
  "open_issues_count": 5,
  "total_issues_count": 5,
  "last_commit_date": "2026-05-20T10:00:00+00:00",
  "contributor_count": 4,
  "has_ci": true,
  "license_name": "MIT",
  "security_score": 90.0,
  "maintainability_score": 75.0,
  "documentation_score": 82.5,
  "composite_score": 82.88,
  "quality_label": "Excellent",
  "analyzed_at": "2026-05-23T14:30:00+00:00",
  "security_issues": [],
  "maintainability_issues": []
}
```

Response error:

```json
{
  "error": "Repository hanya memiliki 3 stars; minimum 10."
}
```

Status code:

| Status | Arti |
| --- | --- |
| 200 | Analisis berhasil |
| 400 | Input tidak valid atau repository tidak memenuhi kriteria |
| 500 | Error internal saat analisis |

## 2. List Repositories

Mengambil daftar semua repository yang pernah dianalisis.

```http
GET /api/repos
```

Response:

```json
[
  {
    "id": 1,
    "github_url": "https://github.com/owner/repo",
    "owner": "owner",
    "repo_name": "repo",
    "primary_language": "Python",
    "security_score": 90.0,
    "maintainability_score": 75.0,
    "documentation_score": 82.5,
    "composite_score": 82.88,
    "quality_label": "Excellent"
  }
]
```

## 3. Repository Detail

Mengambil detail satu repository berdasarkan ID database.

```http
GET /api/repo/<id>
```

Contoh:

```http
GET /api/repo/1
```

Response:

```json
{
  "id": 1,
  "github_url": "https://github.com/owner/repo",
  "owner": "owner",
  "repo_name": "repo",
  "security_score": 90.0,
  "maintainability_score": 75.0,
  "documentation_score": 82.5,
  "composite_score": 82.88,
  "quality_label": "Excellent",
  "security_issues": [
    {
      "issue_type": "transport_security",
      "severity": "CRITICAL",
      "file_path": "server.py",
      "line_number": 20,
      "description": "TLS verification dimatikan.",
      "cwe_id": "CWE-295"
    }
  ],
  "maintainability_issues": [
    {
      "issue_type": "high_cognitive_complexity",
      "file_path": "server.py",
      "function_name": "handle_request",
      "metric_value": 18.0,
      "threshold": 15.0
    }
  ]
}
```

Status code:

| Status | Arti |
| --- | --- |
| 200 | Data ditemukan |
| 404 | Repository ID tidak ditemukan |

## 4. Catatan Cache

Secara default, hasil analisis repository yang sama akan digunakan ulang selama 24 jam. Nilai ini dikontrol oleh:

```env
CACHE_TTL_HOURS=24
```

Gunakan `force=1` jika ingin analisis ulang:

```http
GET /api/analyze?url=https://github.com/owner/repo&force=1
```
