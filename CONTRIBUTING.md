# Panduan Kontribusi - MCP Quality Evaluator

Terima kasih atas ketertarikan Anda untuk berkontribusi pada proyek **MCP Quality Evaluator**! Proyek ini dirancang sebagai sistem penilaian kualitas otomatis untuk MCP (Model Context Protocol) Server.

Untuk menjaga integritas kode dan struktur proyek, silakan ikuti panduan berikut sebelum mengirimkan kontribusi Anda.

## 🛠️ Alur Kontribusi

1. **Fork Repositori**: Lakukan fork pada repositori ini ke akun GitHub Anda.
2. **Clone Lokal**: Unduh hasil fork ke komputer lokal Anda:
   ```bash
   git clone https://github.com/username/testing_skripsi.git
   ```
3. **Buat Branch Baru**: Buat branch kerja baru dengan nama yang deskriptif:
   ```bash
   git checkout -b fitur/nama-fitur-anda
   # atau
   git checkout -b perbaikan/deskripsi-bug
   ```
4. **Terapkan Perubahan**: Lakukan perubahan kode atau dokumentasi yang diinginkan.
5. **Jalankan Pengujian**: Pastikan semua unit test berjalan dengan sukses sebelum melakukan commit (lihat bagian Pengujian di bawah).
6. **Commit & Push**: Commit perubahan Anda dengan pesan commit yang jelas, lalu push branch tersebut:
   ```bash
   git commit -m "Menambahkan fitur X untuk analisis..."
   git push origin fitur/nama-fitur-anda
   ```
7. **Buat Pull Request (PR)**: Kirim pull request dari branch Anda ke branch utama (`main` / `master`) repositori ini.

---

## 🎨 Standar Kode & Gaya Penulisan

Proyek ini ditulis menggunakan bahasa pemrograman Python 3.11+ dan beberapa komponen JavaScript/TypeScript. Untuk Python, harap ikuti standar berikut:

* **Format Kode**: Gunakan formatter standar PEP 8. Disarankan menggunakan tool seperti **Black** untuk auto-formatting.
* **Tipe Data**: Sangat disarankan untuk menambahkan *type hints* pada parameter fungsi dan nilai kembalian untuk menjaga keterbacaan (*readability*).
* **Docstring**: Tuliskan penjelasan singkat (docstring) pada setiap kelas dan fungsi publik baru menggunakan standar Google Style atau Sphinx.
* **Struktur File**: Ikuti pemisahan tanggung jawab yang telah ada:
  * Analyzer statis diletakkan di dalam folder [app/analyzers](file:///c:/Users/ASUS%20Vivobook/OneDrive/Documents/testing_skripsi/app/analyzers).
  * Layanan dan engine scoring diletakkan di dalam [app/services](file:///c:/Users/ASUS%20Vivobook/OneDrive/Documents/testing_skripsi/app/services).

---

## 🧪 Panduan Pengujian (Testing)

Sebelum membuat Pull Request, jalankan suite pengujian menggunakan `pytest` untuk memastikan tidak ada fungsionalitas yang rusak (*regression*):

1. Aktifkan virtual environment Anda terlebih dahulu.
2. Jalankan perintah berikut di terminal root proyek:
   ```bash
   python -m pytest
   ```
3. Jika Anda menambahkan modul analyzer baru, harap sertakan unit test yang sesuai di dalam folder [tests/](file:///c:/Users/ASUS%20Vivobook/OneDrive/Documents/testing_skripsi/tests) untuk memverifikasi fungsionalitasnya.

---

## 🚀 Rencana Pengembangan Masa Depan (Roadmap)

Jika Anda bingung ingin berkontribusi di bagian mana, berikut adalah beberapa area pengembangan yang saat ini sedang direncanakan (sesuai roadmap penelitian):

1. **Integrasi Tool Statis Eksternal**:
   * Panggilan sub-process langsung ke **Bandit** untuk analisis keamanan Python dengan output JSON.
   * Integrasi **Radon** untuk perhitungan kompleksitas kognitif Python yang lebih akurat.
   * Integrasi **ESLint** sebagai runner untuk file JavaScript/TypeScript.
2. **Kustomisasi Semgrep Rules**: Membuat file konfigurasi Semgrep YAML khusus untuk pola kerentanan MCP Server.
3. **Ekspor Laporan**: Dukungan ekspor laporan analisis tambahan ke format CSV atau PDF.

Jika Anda memiliki pertanyaan lebih lanjut, silakan buka **Issue** di repositori ini. Terima kasih atas kontribusi Anda!
