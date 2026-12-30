# PRD.md — Product Requirements Document: VascuLens

**Versi Dokumen:** `1.0.0`  
**Status:** Final (Tahap Dokumentasi Fondasi)  
**Target Sistem:** Website Skrining Awal Risiko Penyakit Jantung Berbasis Multimodal Machine Learning  

---

## 1. Ringkasan Produk & Visi

**VascuLens** adalah platform web skrining awal risiko penyakit jantung (*early cardiovascular risk screening*) berbasis **Multimodal Machine Learning** yang menggabungkan **data klinis & gejala subjektif (tabular)** serta **foto fundus retina (visual, opsional)**.

### 1.1 Latar Belakang Masalah
Penyakit kardiovaskular jarang muncul secara tiba-tiba; umumnya berkembang dari kondisi pemicu (*precursors / cardiovascular risk factors*) seperti **diabetes melitus**, **hipertensi**, **dislipidemia**, **obesitas**, dan **kebiasaan merokok**. Sebagian besar masyarakat baru menyadari risiko tersebut setelah muncul komplikasi berat, sementara pemeriksaan jantung komprehensif (ekokardiografi, angiografi, atau laboratorium lengkap) berbiaya tinggi dan tidak selalu tersedia di layanan primer.

Di sisi lain, pembuluh darah mikrovaskular pada retina adalah satu-satunya jaringan vaskular manusia yang dapat diamati secara non-invasif melalui **foto fundus retina**. Perubahan mikrovaskular retina (*diabetic retinopathy*, *hypertensive retinopathy*, penyempitan arteriol) berkorelasi erat dengan risiko makrovaskular dan kejadian kardiovaskular.

### 1.2 Proposisi Nilai & Tujuan Desain Utama
VascuLens dirancang sebagai jembatan skrining awal yang mudah diakses melalui browser dengan 4 prinsip utama:
1. **Modular & Fleksibel (*Graceful Degradation*):** Pengguna tidak dipaksa melengkapi seluruh modalitas. Sistem tetap menghasilkan estimasi risiko yang terkalibrasi baik dengan **form saja (`tabular_only`)**, **gambar fundus saja (`image_only`)**, maupun **gabungan keduanya (`multimodal`)**.
2. **Precursor-First Architecture:** Alih-alih menjadi kotak hitam langsung ke "penyakit jantung", sistem mendeteksi kondisi pemicu secara independen (`diabetes`, `hypertension`, `cardio_risk_factors`), lalu menggabungkannya melalui **Late Fusion Risk Aggregation Engine**.
3. **Explainable & Empatik:** Setiap skor disertai rincian faktor risiko paling berpengaruh (**SHAP** untuk data form) dan area perhatian visual (**Grad-CAM** heatmap pada fundus retina) dalam bahasa awam yang tenang, jelas, dan non-diagnostik.
4. **Privacy-First & Siap Konsultasi:** Tanpa kewajiban menyimpan identitas resmi (NIK/EMR) di v1, metadata EXIF gambar otomatis dihapus sebelum penyimpanan, dan hasil dapat dicetak/diunduh ringkasannya untuk dibawa ke dokter.

### 1.3 Target Persona Pengguna
- **Pengguna Umum / Skrining Mandiri:** Individu usia dewasa (18+) yang ingin memantau faktor risiko jantung dari hasil cek lab/tensi rumahan atau foto fundus dari klinik optik/puskesmas.
- **Tenaga Kesehatan Primer (Perawat / Kader / Dokter Umum di Klinik/Puskesmas):** Memanfaatkan antarmuka web sebagai alat bantu edukasi pasien, triase awal non-diagnostik, dan visualisasi faktor risiko saat konseling.

---

## 2. Catatan Penyesuaian Modul Diabetes

Pada tahap penyusunan dokumentasi fondasi ini, **dokumen referensi diabetes eksternal dilewati (*skipped*)** atas arahan pemilik produk. Oleh karena itu:
- Modul **Diabetes (`diabetes`)** dalam VascuLens menggunakan **spesifikasi standar skrining multimodal terbuka** yang mencakup:
  - **Cabang Tabular:** Glukosa darah puasa / sewaktu, HbA1c, usia, BMI, tekanan darah, riwayat keluarga diabetes, serta gejala klasik (poliuria/polidipsia/mudah lelah).
  - **Cabang Visual (Opsional):** Deteksi indikator *Diabetic Retinopathy* (DR) pada foto fundus retina sebagai penguat vaskular.
- Untuk menjaga kompatibilitas di masa depan apabila dokumen spesifikasi atau model diabetes eksternal ditambahkan, modul `diabetes` wajib diimplementasikan di balik antarmuka adapter seragam (`BaseConditionModule` + `manifest.json` di `CONTRACTS.md`) agar dapat ditukar (*pluggable*) tanpa mengubah engine Late Fusion, skema API, maupun frontend.

---

## 3. Arsitektur Konseptual: Multimodal Late Fusion

```mermaid
flowchart LR
    A["Input Web Wizard<br/>(Form Klinis Opsional &<br/>Foto Fundus Opsional)"] --> B{"Validation &<br/>Quality Gate"}
    B -->|"Tabular Valid"| C1["Modul Diabetes<br/>(Tabular + SHAP)"]
    B -->|"Tabular Valid"| C2["Modul Hipertensi<br/>(Tabular + SHAP)"]
    B -->|"Tabular Valid"| C3["Modul Faktor Risiko<br/>Kardio (Tabular + SHAP)"]
    B -->|"Fundus Valid +<br/>Lulus OOD & Blur"| V1["Vision DR<br/>(ONNX + Grad-CAM)"]
    B -->|"Fundus Valid +<br/>Lulus OOD & Blur"| V2["Vision HR / Vaskular<br/>(ONNX + Grad-CAM)"]
    C1 & V1 --> F1["Intra-Condition<br/>Logit Fusion"]
    C2 & V2 --> F2["Intra-Condition<br/>Logit Fusion"]
    C3 --> F3["Tabular Score"]
    F1 & F2 & F3 --> E["Late Fusion Risk<br/>Aggregation Engine<br/>(0-100 + Red Flags)"]
    E --> DB[("PostgreSQL 16<br/>JSONB & Metadata")]
    B -->|"EXIF Stripped"| ST[("StorageService<br/>Local / S3-Compatible")]
    E --> UI["Dashboard Hasil,<br/>SHAP, Grad-CAM &<br/>Riwayat Next.js"]
```

### Karakteristik Teknis Utama
- **Frontend:** Next.js (App Router) + TypeScript + Tailwind CSS + Recharts (atau Chart.js) untuk grafik gauge risiko & kontribusi faktor SHAP.
- **Backend & Inference API:** Python `>= 3.11` + FastAPI + Pydantic v2, ORM SQLAlchemy 2.x + Alembic.
- **Machine Learning Stack:**
  - *Tabular:* `scikit-learn` / `LightGBM` / `XGBoost` + `SHAP` (`TreeExplainer`/`LinearExplainer`).
  - *Vision (Fundus Retina):* `PyTorch` / `timm` saat training -> export ke `ONNX Runtime` untuk inference produksi + `Grad-CAM`.
- **Database:** PostgreSQL 16 (dijalankan via Docker Compose untuk development lokal; memanfaatkan `JSONB`, `UUID`, `TIMESTAMPTZ`, dan index B-Tree/GIN).
- **Image & Artifact Storage:** Pola abstraksi `StorageService` (Local Filesystem saat development lokal, siap switch ke S3-compatible Object Storage seperti MinIO / Cloudflare R2 / Supabase Storage di production). **Dilarang keras menyimpan binary gambar (BLOB/`BYTEA`) di PostgreSQL.**

---

## 4. Ruang Lingkup Fitur (F1–F5)

### F1 — Skrining Multimodal Fleksibel (Web Wizard)
Antarmuka wizard bertahap yang memandu pengguna mengisi data sesuai ketersediaan informasi:
1. **Step 1 — Demografi & Antropometri:** Usia, jenis kelamin biologis, tinggi badan, berat badan (BMI dihitung otomatis).
2. **Step 2 — Tanda Vital & Lab Dasar (Opsional Parsial):** Tekanan darah sistolik/diastolik, gula darah puasa/sewaktu, HbA1c, kolesterol total/LDL/HDL/trigliserida. Field yang tidak diketahui boleh dikosongkan (`null`).
3. **Step 3 — Gaya Hidup, Riwayat & Gejala:** Status merokok, aktivitas fisik, riwayat hipertensi/diabetes/penyakit jantung keluarga, serta gejala subjektif (nyeri dada, sesak napas, mudah lelah, palpitasi/berdebar, pusing, penglihatan kabur).
4. **Step 4 — Upload Foto Fundus Retina (Opsional):**
   - Mendukung drag-and-drop JPEG/PNG hingga `10 MB`, resolusi minimal `512 × 512 px`.
   - Validasi kualitas otomatis di backend: pengecekan magic bytes, *blur check* (Laplacian variance `>= 45.0`), pencahayaan (*exposure luminance*), dan **OOD Check** (`fundus_ood_gate`) untuk menolak foto non-fundus (misal selfie/dokumen/foto buram berat) dengan pesan perbaikan yang jelas.
   - Pengguna dapat melewati langkah upload gambar kapan saja dan langsung memproses skrining berbasis form (`tabular_only`), atau hanya mengunggah gambar tanpa form (`image_only`).

### F2 — Modul Deteksi Kondisi Pemicu (Modular)
Setiap modul berjalan independen di balik kontrak `ConditionModuleOutput` (lihat `CONTRACTS.md`):
1. **Modul Diabetes (`diabetes`):**
   - Mengestimasi probabilitas risiko diabetes/disglikemia dari fitur tabular dan/atau tanda *Diabetic Retinopathy* pada fundus retina.
   - Selaras dengan struktur adapter terbuka agar kompatibel dengan pembaruan referensi diabetes di masa depan.
2. **Modul Hipertensi (`hypertension`):**
   - Mengestimasi risiko hipertensi dari tekanan darah, usia, BMI, gejala, serta indikator *hypertensive retinopathy* / kelainan mikrovaskular retina pada gambar fundus.
3. **Modul Faktor Risiko Kardiovaskular Pendukung (`cardio_risk_factors`):**
   - Mengevaluasi beban risiko dari profil lipid/dislipidemia, obesitas (BMI), paparan rokok, gaya hidup sedentari, riwayat keluarga, dan klaster gejala kardiopulmoner.
4. **Slot Extensible Masa Depan:**
   - Arsitektur registry dan fusion disiapkan menerima modalitas baru (`ecg_image`, `cxr_image`) dan kondisi baru (`dyslipidemia_isolated`, `arrhythmia_ecg`, `cardiomegaly_cxr`) tanpa memutus kompatibilitas mundur API v1.

### F3 — Late Fusion Risk Aggregation Engine
Engine deterministik yang menggabungkan output seluruh modul aktif menjadi:
- **`cardioRiskScore` (`0.00–100.00`):** Skor agregat risiko kardiovaskular awal.
- **`riskLevel`:** `LOW` (`0.00–24.99`), `MODERATE` (`25.00–49.99`), `HIGH` (`50.00–74.99`), `CRITICAL` (`75.00–100.00`).
- **Penanganan *Missing Modality*:** Renormalisasi bobot otomatis hanya pada modul/modalitas yang berstatus `EXECUTED`, tanpa menghukum pengguna dengan nilai nol palsu.
- **Efek Sinergi Komorbiditas:** Penambahan faktor interaksi terkontrol apabila dua atau lebih kondisi pemicu sama-sama berada di level `HIGH`/`VERY_HIGH`.
- **Indikator Kelengkapan & Kepercayaan:** Menampilkan `activeModalities` (`tabular`, `fundus_image`), `screeningMode` (`tabular_only`, `image_only`, `multimodal`), `dataCompletenessScore`, serta `confidenceLevel` (`LOW`, `MEDIUM`, `HIGH`).
- **Clinical Red-Flag Escalation:** Jika terdeteksi tanda bahaya akut (misal tekanan darah `>= 180/120 mmHg`, nyeri dada berat akut, atau hiperglikemia berat `>= 300 mg/dL` puasa), skor otomatis dinaikkan ke minimal `80.00` (`CRITICAL`) disertai peringatan segera mencari pertolongan medis darurat.

### F4 — Explainability Visual & Faktor Risiko
- **SHAP Feature Attribution (Tabular):** Menampilkan top-5 faktor pemicu paling berpengaruh (positif/meningkatkan risiko vs protektif/menurunkan risiko) dalam grafik batang horizontal interaktif serta terjemahan kalimat awam (contoh: *"Tekanan darah sistolik 152 mmHg berkontribusi meningkatkan estimasi risiko"*).
- **Grad-CAM Visual Overlay (Fundus Retina):** Menampilkan gambar fundus tersanitasi berdampingan atau bertumpuk (*overlay*) dengan heatmap Grad-CAM (kontrol slider opacity `0–100%` dan toggle tampil/sembunyi) beserta keterangan area vaskular yang paling memengaruhi skor visual.

### F5 — Riwayat & Ringkasan Skrining
- **Dashboard Hasil (`/results/[id]`):** Ringkasan skor, tingkat risiko, kartu rincian per kondisi (`diabetes`, `hypertension`, `cardio_risk_factors`), panel explainability SHAP & Grad-CAM, serta banner disclaimer medis permanen.
- **Riwayat Skrining (`/history`):** Daftar hasil skrining tersimpan di PostgreSQL 16 dengan filter berdasarkan `riskLevel`, `screeningMode`, rentang tanggal, dan pagination.
- **Ringkasan Siap Cetak:** Mode `@media print` / tombol *"Cetak Ringkasan untuk Dokter"* yang merangkum data input, skor tiap kondisi, indikator red-flag, dan disclaimer dalam tata letak bersih 1–2 halaman.

---

## 5. Alur Antarmuka Website Next.js

| Rute | Nama Halaman | Tujuan & Elemen Kunci |
| :--- | :--- | :--- |
| `/` | **Landing & Edukasi** | Penjelasan singkat VascuLens, cara kerja multimodal (form saja / foto fundus / keduanya), edukasi kondisi pemicu jantung, CTA *"Mulai Skrining"*, dan disclaimer medis. |
| `/screen` | **Wizard Skrining Multimodal** | Stepper 4 tahap (Demografi, Tanda Vital & Lab, Gaya Hidup & Gejala, Upload Fundus Opsional), validasi real-time rentang wajar, preview gambar, tombol *"Lewati Upload Gambar"*, dan tombol submit. |
| `/screen` (state) | **Loading & Analisis** | Indikator progres tahap pemrosesan (validasi data -> quality gate gambar -> inferensi modul aktif -> agregasi risiko & explainability). |
| `/results/[id]` | **Dashboard Hasil & Explainability** | Gauge `cardioRiskScore`, badge `riskLevel` & `confidenceLevel`, alert red-flag (jika ada), kartu kondisi pemicu, chart SHAP (Recharts), viewer Grad-CAM overlay, tombol cetak dokter, dan disclaimer permanen. |
| `/history` | **Riwayat Skrining** | Tabel/daftar skrining terdahulu dari PostgreSQL dengan filter `riskLevel` & `screeningMode`, ringkasan modalitas aktif, dan navigasi ke `/results/[id]`. |

---

## 6. Metrik Keberhasilan ML & Sistem

### 6.1 Metrik Kualitas Model Machine Learning (Target Gate Rilis v1)
| Komponen Model | Sensitivity / Recall (Threshold Skrining) | AUROC | Calibration (Brier Score) | ECE | Catatan Evaluasi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Tabular (`diabetes`, `hypertension`, `cardio_risk_factors`)** | `>= 0.85` | `>= 0.82` | `<= 0.16` | `<= 0.05` | Prioritas tinggi pada *Recall* agar risiko awal tidak terlewat (*false negative* rendah). |
| **Vision Fundus (`diabetes` DR, `hypertension` HR)** | `>= 0.85` | `>= 0.88` | `<= 0.15` | `<= 0.06` | Evaluasi wajib menggunakan *patient-level group split* (mencegah kebocoran mata kiri/kanan). |
| **Fundus OOD Gate (`fundus_ood_gate`)** | `>= 0.92` (TPR fundus) | `>= 0.95` | N/A | N/A | Menolak gambar non-fundus atau artefak rusak sebelum inferensi. |

### 6.2 Metrik Sistem, Keamanan & Usability
- **API Latency (p95):** `< 800 ms` untuk `tabular_only`; `< 2500 ms` untuk `multimodal` pada CPU ONNX Runtime (termasuk preprocessing, inferensi, SHAP, dan Grad-CAM).
- **Keandalan & Graceful Degradation:** `100%` skenario valid (`tabular_only`, `image_only`, `multimodal`) mengembalikan response terstruktur tanpa error `500`.
- **Keamanan & Privasi:** `0` data medis sensitif/PII di server log; `100%` gambar tersimpan bebas metadata EXIF; `0` binary gambar di PostgreSQL.
- **Usability:** Skor *System Usability Scale* (SUS) `>= 75` pada uji coba alur wizard hingga pembacaan dashboard hasil.

---

## 7. Non-Goals & Batasan Medis Eksplisit

1. **Bukan Alat Diagnosis Klinis:** VascuLens adalah sistem skrining awal dan edukasi risiko berbasis pola statistik/ML. Output sistem **bukan** diagnosis medis dan **tidak** mengonfirmasi maupun menyingkirkan suatu penyakit.
2. **Bukan Pengganti Dokter / Tenaga Medis:** Keputusan klinis, pemeriksaan lanjutan, maupun terapi harus selalu dilakukan bersama dokter atau fasilitas pelayanan kesehatan.
3. **Bukan Sistem Triase Gawat Darurat (IGD):** Pasien dengan gejala akut berat (nyeri dada hebat, sesak napas saat istirahat, penurunan kesadaran) harus segera menghubungi layanan gawat darurat, bukan menunggu hasil aplikasi web.
4. **Tidak Memberikan Resep atau Dosis Obat:** Sistem dilarang merekomendasikan obat, perubahan dosis, atau tindakan invasif.
5. **Bukan Sistem Rekam Medis Resmi (EMR) di v1:** VascuLens v1 tidak menyimpan NIK, nama lengkap pasien, alamat, atau autentikasi rekam medis rumah sakit; riwayat bersifat anonim berbasis `sessionToken` / ID skrining UUID.
