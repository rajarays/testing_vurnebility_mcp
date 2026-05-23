# Panduan Pengujian

Dokumen ini menjelaskan cara menguji sistem MCP Quality Evaluator.

## 1. Menjalankan Unit Test

Pastikan dependency sudah terpasang:

```powershell
pip install -r requirements.txt
```

Jalankan test:

```powershell
python -m pytest -q
```

Output yang diharapkan:

```text
3 passed
```

## 2. Test yang Sudah Tersedia

### 2.1 Boundary Label Kualitas

File:

```text
tests/test_scoring.py
```

Memastikan fungsi `quality_label()` menghasilkan label yang benar:

| Skor | Label |
| --- | --- |
| 80 | Excellent |
| 60 | Good |
| 40 | Fair |
| 20 | Poor |
| 19.9 | Critical |

### 2.2 Hard Penalty Credential Exposure

File:

```text
tests/test_scoring.py
```

Memastikan CQS dikap maksimum 30 jika ditemukan credential exposure.

### 2.3 Deteksi Secret

File:

```text
tests/test_security.py
```

Memastikan `SecurityAnalyzer` dapat mendeteksi hardcoded API key sederhana.

## 3. Pengujian Manual Dashboard

### 3.1 Menjalankan Server

```powershell
python run.py
```

Buka:

```text
http://127.0.0.1:5000
```

### 3.2 Skenario Dashboard

| No | Skenario | Hasil yang diharapkan |
| --- | --- | --- |
| 1 | Buka halaman utama | Form input dan tabel riwayat tampil |
| 2 | Input URL GitHub valid | Sistem melakukan analisis dan redirect ke detail |
| 3 | Input URL non-GitHub | Error validasi tampil |
| 4 | Input repo dengan stars kurang dari minimum | Error kriteria minimum tampil |
| 5 | Buka halaman detail | CQS, radar chart, issue table, dan rekomendasi tampil |
| 6 | Buka comparison | Tabel dan bar chart perbandingan tampil |

## 4. Pengujian Manual API

### 4.1 Analyze API

```powershell
Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:5000/api/analyze?url=https://github.com/owner/repo"
```

Hasil yang diharapkan:

- Status `200` jika repository valid.
- JSON berisi skor dan issue.

### 4.2 List Repository API

```powershell
Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:5000/api/repos"
```

Hasil yang diharapkan:

- Status `200`.
- JSON array repository.

### 4.3 Detail Repository API

```powershell
Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:5000/api/repo/1"
```

Hasil yang diharapkan:

- Status `200` jika ID ada.
- Status `404` jika ID tidak ada.

## 5. Pengujian Fungsional yang Disarankan

Tambahkan test untuk:

1. `DataCollector.parse_url()` dengan URL valid dan invalid.
2. Documentation score untuk README kosong, pendek, dan lengkap.
3. Maintainability score untuk fungsi kompleks.
4. Security score untuk `verify=False`, `eval()`, dan tool poisoning.
5. API endpoint menggunakan Flask test client.

## 6. Pengujian Validasi Penelitian

Untuk kebutuhan skripsi, pengujian validasi dapat dilakukan dengan dataset:

- 10 repository yang diketahui berkualitas baik.
- 10 repository yang diketahui bermasalah.
- 83 repository sampel sesuai rancangan penelitian.

Indikator keberhasilan:

| Pengujian | Kriteria |
| --- | --- |
| Repo baik vs repo bermasalah | Rata-rata CQS repo baik lebih tinggi |
| Konsistensi | Analisis repo yang sama 3 kali menghasilkan selisih skor kecil |
| Skala | Sistem dapat menganalisis dataset tanpa crash |
| Waktu | Waktu analisis per repo tetap dalam batas wajar |

## 7. Pengujian Konsistensi

Langkah:

1. Pilih satu repository.
2. Jalankan analisis pertama dengan `force=1`.
3. Jalankan analisis kedua dengan `force=1`.
4. Jalankan analisis ketiga dengan `force=1`.
5. Bandingkan CQS.

Kriteria:

```text
Selisih skor antar-run < 2 poin
```

## 8. Pengujian Skala

Langkah:

1. Siapkan daftar URL repository dalam file CSV.
2. Panggil endpoint `/api/analyze` untuk setiap URL.
3. Catat waktu mulai, waktu selesai, status, dan skor.

Data yang dicatat:

- URL repository.
- Bahasa utama.
- Stars.
- Security score.
- Maintainability score.
- Documentation score.
- CQS.
- Label kualitas.
- Waktu analisis.
- Error jika ada.

## 9. Catatan Saat Pengujian

- Gunakan `GITHUB_TOKEN` agar tidak terkena rate limit.
- Jangan menguji repository privat karena sistem hanya mendukung repository publik.
- Pastikan koneksi internet stabil karena sistem memanggil GitHub API dan melakukan clone repository.
- Untuk repository besar, waktu clone dapat mendominasi waktu analisis.
