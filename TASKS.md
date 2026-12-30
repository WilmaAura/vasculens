# TASKS.md — Roadmap & Checklist Implementasi VascuLens

Checklist ini menjadi acuan eksekusi bertahap dari fondasi infrastruktur hingga audit akhir. Sebuah item hanya boleh dicentang (`[x]`) setelah diverifikasi dan memenuhi **Definition of Done (DoD)** masing-masing fase.

---

## Fase 0 — Inisialisasi Monorepo, Infrastruktur & Validasi Kontrak
- [x] Inisialisasi struktur direktori monorepo sesuai `AGENTS.md` (`frontend/`, `backend/`, `ml/`, `tests/`, `docs/`).
- [x] Buat `docker-compose.yml` (service `postgres:16` dengan healthcheck & volume persisten, serta profil opsional `minio` untuk uji S3) dan `.env.example`.
- [x] Setup project `backend/` (Python `>= 3.11`, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, `ruff`, `mypy`, `pytest`).
- [x] Setup project `frontend/` (Next.js App Router, TypeScript strict, Tailwind CSS, Recharts, ESLint).
- [x] Implementasikan kerangka `StorageService` (`LocalStorageService` & `S3StorageService` interface) serta validasi regex `storageKey` anti path-traversal.
- [x] Buat script/test validasi sinkronisasi schema Pydantic + TypeScript types terhadap `CONTRACTS.md`.

**Definition of Done (DoD) Fase 0:**
- `docker compose up -d postgres` berjalan sehat (`healthy`).
- `uvicorn app.main:app` merespons `GET /api/v1/health` (`200 OK`) dan `npm run build` di `frontend/` sukses tanpa error TypeScript.
- Seluruh enum & tipe di `CONTRACTS.md` terdefinisi identik di `backend/app/schemas/` dan `frontend/src/types/`.

---

## Fase 1 — Integrasi Modul Diabetes (Tabular & Fundus Retina)
*Catatan: Mengikuti spesifikasi standar skrining diabetes multimodal di `CONTRACTS.md` dengan adapter modular (`BaseConditionModule`) agar pluggable.*
- [ ] Implementasikan `BaseConditionModule` di `backend/app/services/inference/` dan loader `manifest.json` dengan verifikasi SHA-256.
- [ ] Siapkan pipeline dataset & group split (`seed=42`) untuk **Diabetes Tabular** di `ml/data/`.
- [ ] Latih, kalibrasi (Isotonic/Platt), dan evaluasi model **Diabetes Tabular** (`scikit-learn`/`LightGBM`/`XGBoost`) + konfigurasi `SHAP`.
- [ ] Export artifact `.joblib` dan `manifest.json` ke `ml/registry/diabetes/tabular/1.0.0/`.
- [ ] Siapkan pipeline dataset & *patient-level group split* untuk **Diabetes Fundus (*Diabetic Retinopathy*)** di `ml/data/`.
- [ ] Latih & kalibrasi model **Diabetes Vision** (`PyTorch`/`timm`), export dual-output ONNX (`logits`, `feature_maps`) + `classifier_weights.npy` + `manifest.json`.
- [ ] Implementasikan adapter `DiabetesTabularModule` & `DiabetesVisionModule` beserta unit test SHAP & Grad-CAM.

**Definition of Done (DoD) Fase 1:**
- Model `diabetes` (tabular & fundus) lulus target gate di `PRD.md` (`Sensitivity >= 0.85`, `AUROC >= 0.82` tabular / `>= 0.88` vision, `Brier <= 0.16` / `0.15`).
- Test `tests/ml/` memverifikasi tidak ada *data leakage* dan output `ONNX Runtime` + `Grad-CAM` ekuivalen dengan referensi PyTorch (toleransi `< 1e-4`).

---

## Fase 2 — Pipeline Modul Hipertensi, Faktor Risiko Kardio & OOD Gate
- [ ] Bangun & evaluasi model **Fundus OOD Gate (`fundus_ood_gate`)** (`AUROC >= 0.95`) untuk membedakan foto fundus retina valid dari gambar non-fundus.
- [ ] Implementasikan `image_gate.py`: validasi magic bytes, batas `10 MB`, dimensi `512–8192 px`, aspect ratio `0.65–1.55`, EXIF stripping wajib, blur check (`>= 45.0`), exposure check (`[25.0, 235.0]`), dan OOD check (`>= 0.70`).
- [ ] Siapkan dataset, training, kalibrasi, dan export `.joblib` + SHAP untuk **Hipertensi Tabular (`hypertension`)**.
- [ ] Siapkan dataset (*patient-level split*), training, kalibrasi, dan export dual-output ONNX + `classifier_weights.npy` untuk **Hipertensi Fundus (*Hypertensive Retinopathy*)**.
- [ ] Siapkan dataset, training, kalibrasi, dan export `.joblib` + SHAP untuk **Faktor Risiko Kardiovaskular Pendukung (`cardio_risk_factors`)**.
- [ ] Registrasikan seluruh `manifest.json` ke `ml/registry/` dan siapkan seed/sync script ke tabel `model_registry`.

**Definition of Done (DoD) Fase 2:**
- Seluruh 6 slot model aktif (`diabetes` tabular/vision, `hypertension` tabular/vision, `cardio_risk_factors` tabular, `fundus_ood_gate`) terexport dengan SHA-256 valid dan lulus target metrik `PRD.md`.
- Gambar buram, terlalu gelap/terang, resolusi `< 512px`, atau non-fundus otomatis ditolak dengan kode error yang sesuai di `CONTRACTS.md`.

---

## Fase 3 — Late Fusion Risk Aggregation Engine & Uji Missing Modality
- [ ] Implementasikan **Tahap 1 (Intra-Condition Weighted Logit Pooling)** dengan penyesuaian reliabilitas (`featureCoverage`, `imageQualityScore`) sesuai `CONTRACTS.md` Bagian 5.1.
- [ ] Implementasikan **Tahap 2 (Inter-Condition Aggregation)** dengan renormalisasi bobot dinamis untuk kondisi `EXECUTED` dan bonus sinergi komorbiditas ($\Delta_{\text{synergy}}$).
- [ ] Implementasikan **Tahap 3 (Clinical Red-Flag Escalation)** (`HYPERTENSIVE_CRISIS`, `ACUTE_CARDIOPULMONARY_SYMPTOMS`, `SEVERE_HYPERGLYCEMIA`) yang memaksa `cardioRiskScore >= 80.00` dan `riskLevel = "CRITICAL"`.
- [ ] Implementasikan perhitungan `dataCompletenessScore`, `confidenceScore`, dan `confidenceLevel` (`LOW`/`MEDIUM`/`HIGH`).
- [ ] Implementasikan & uji lengkap `LocalStorageService` dan `S3StorageService` (dengan MinIO di Docker Compose).
- [ ] Tulis unit test komprehensif di `tests/backend/test_fusion.py` untuk skenario: `tabular_only`, `image_only`, `multimodal`, form parsial (`SKIPPED_INSUFFICIENT_DATA`), dan seluruh kasus *red-flag*.

**Definition of Done (DoD) Fase 3:**
- Seluruh formula di `CONTRACTS.md` Bagian 5 terverifikasi cocok dengan toleransi numerik `<= 1e-4` pada unit test.
- `StorageService` dapat menyimpan & mengambil gambar tersanitasi serta Grad-CAM overlay baik di mode `local` maupun `s3` tanpa menyimpan BLOB di database.

---

## Fase 4 — Backend FastAPI, Migrasi PostgreSQL 16 & Integrasi API
- [ ] Implementasikan model SQLAlchemy 2.x dan migrasi awal Alembic sesuai DDL `CONTRACTS.md` Bagian 7 (`model_registry`, `screenings`, `screening_conditions`, `media_assets`).
- [ ] Implementasikan router `/api/v1/health` dan `/api/v1/models`.
- [ ] Implementasikan `POST /api/v1/screenings` (`multipart/form-data`: `payload` opsional + `fundusImage` opsional, validasi cross-field, orkestrasi modul, fusion, persistensi DB & storage).
- [ ] Implementasikan `GET /api/v1/screenings` (pagination + filter `riskLevel`, `screeningMode`, `sessionToken`) dan `GET /api/v1/screenings/{id}`.
- [ ] Implementasikan `GET /api/v1/assets/{assetKey}` dengan validasi path aman dan header `X-Content-Type-Options: nosniff`.
- [ ] Terapkan standard error envelope (`4xx`/`5xx`), `medicalDisclaimer` (`SCREENING_NOT_DIAGNOSIS_V1`) di semua respons, serta PII-safe structured logging.
- [ ] Tulis integration tests di `tests/backend/test_api_screenings.py` menggunakan PostgreSQL test database.

**Definition of Done (DoD) Fase 4:**
- `alembic upgrade head` sukses bersih di PostgreSQL 16.
- Seluruh endpoint `/api/v1/*` mengembalikan schema `camelCase` yang 100% sesuai `CONTRACTS.md`.
- `pytest tests/backend` lulus `100%`, `ruff` & `mypy` bersih tanpa error.

---

## Fase 5 — Frontend Next.js (App Router + TypeScript + Tailwind CSS)
- [ ] Implementasikan layout utama, sistem desain bersih/medis, dan banner `medicalDisclaimer` permanen (`SCREENING_NOT_DIAGNOSIS_V1`).
- [ ] Bangun **Landing & Edukasi (`/`)**: penjelasan VascuLens, alur multimodal fleksibel, informasi kondisi pemicu, dan tombol mulai skrining.
- [ ] Bangun **Wizard Skrining (`/screen`)**: 4 langkah bertahap dengan validasi rentang medis real-time, auto-kalkulasi BMI, dukungan field opsional (`null`), preview upload fundus retina, tombol lewati gambar, dan tampilan pesan error kualitas gambar yang actionable.
- [ ] Bangun **State Loading & Analisis**: feedback progres tahap pemrosesan saat submit ke `POST /api/v1/screenings`.
- [ ] Bangun **Dashboard Hasil & Explainability (`/results/[id]`)**:
  - Gauge `cardioRiskScore` (`0–100`), badge `riskLevel`, `activeModalities`, dan `confidenceLevel`.
  - Banner peringatan darurat apabila `clinicalRedFlags` tidak kosong.
  - Kartu rincian kondisi (`diabetes`, `hypertension`, `cardio_risk_factors`) termasuk status jika ada kondisi yang `SKIPPED_*`.
  - Grafik batang horizontal **SHAP** (Recharts) + penjelasan bahasa awam.
  - Viewer **Grad-CAM** dengan slider opacity dan toggle overlay.
  - Fitur **Cetak Ringkasan untuk Dokter** (`@media print`).
- [ ] Bangun **Halaman Riwayat (`/history`)**: daftar riwayat dari `GET /api/v1/screenings` dengan filter `riskLevel`, `screeningMode`, dan pagination.

**Definition of Done (DoD) Fase 5:**
- `npm run typecheck`, `npm run lint`, dan `npm run build` di `frontend/` lulus tanpa warning/error kritis.
- Seluruh alur (`tabular_only`, `image_only`, `multimodal`, dan cetak ringkasan) berfungsi end-to-end terhubung ke backend FastAPI.

---

## Fase 6 — Pengujian End-to-End, Audit Model, Audit Keamanan & Dokumentasi
- [ ] Jalankan pengujian E2E otomatis (`tests/e2e/`) mencakup 3 mode skrining, penolakan gambar invalid/OOD, red-flag escalation, dan akses aset.
- [ ] Lakukan **Audit Performa & Kalibrasi Model**: verifikasi metrik agregat & subgroup (usia, jenis kelamin biologis), reliability diagram, dan benchmark latency API p95 (`< 800 ms` tabular, `< 2500 ms` multimodal CPU).
- [ ] Lakukan **Audit Keamanan Upload & Privasi**:
  - Uji file spoofing (ekstensi `.jpg` berisi script/non-image -> ditolak magic bytes).
  - Verifikasi metadata EXIF/GPS pada file tersimpan di `StorageService` benar-benar kosong.
  - Uji path traversal pada `GET /api/v1/assets/{assetKey}` -> ditolak `400 INVALID_ASSET_KEY`.
  - Audit server logs untuk memastikan `0` kebocoran data medis/PII.
  - Verifikasi tidak ada kolom `BYTEA`/BLOB di skema PostgreSQL.
- [ ] Lengkapi dokumentasi di `docs/`: Model Cards (termasuk catatan keterbatasan & penyesuaian modul Diabetes), panduan deployment produksi (Docker, PostgreSQL, S3-compatible storage), dan panduan operasional.

**Definition of Done (DoD) Fase 6:**
- Seluruh test suite (`tests/ml`, `tests/backend`, `tests/e2e`) lulus `100%`.
- Laporan audit keamanan, kalibrasi, dan benchmark latency terdokumentasi di `docs/` dan memenuhi seluruh KPI di `PRD.md`.
