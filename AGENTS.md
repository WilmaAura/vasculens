# AGENTS.md — Panduan Kerja & Guardrails Developer / Coding Agent

Dokumen ini mengikat seluruh developer dan AI coding agent yang bekerja di repository **VascuLens**. Sebelum menulis atau mengubah kode, wajib membaca `PRD.md`, `CONTRACTS.md`, dan `TASKS.md`.

---

## 1. Struktur Direktori Monorepo

```text
vasculens/
├── PRD.md                      # Spesifikasi produk & metrik keberhasilan
├── CONTRACTS.md                # Single source of truth: API, ML, Fusion, DB
├── AGENTS.md                   # Panduan kerja & safety guardrails (dokumen ini)
├── TASKS.md                    # Roadmap & checklist implementasi
├── .gitignore                  # Aturan ignore secrets, storage lokal, dataset & binary ML
├── docker-compose.yml          # PostgreSQL 16 (+ profil opsional MinIO S3)
├── .env.example                # Template environment variables (tanpa secret asli)
├── frontend/                   # Next.js (App Router) + TypeScript + Tailwind CSS
│   ├── src/
│   │   ├── app/                # Halaman: /, /screen, /results/[id], /history
│   │   ├── components/         # Wizard, SHAP chart, Grad-CAM viewer, Disclaimer
│   │   ├── lib/                # API client, validators, formatters
│   │   └── types/              # TypeScript interfaces sinkron dengan CONTRACTS.md
│   ├── package.json
│   └── tsconfig.json
├── backend/                    # Python >= 3.11 + FastAPI + SQLAlchemy 2.x + Alembic
│   ├── app/
│   │   ├── api/v1/             # Routers: health, models, screenings, assets
│   │   ├── core/               # Config, PII-safe logging, exception handlers
│   │   ├── db/                 # SQLAlchemy models, session, Alembic migrations
│   │   ├── schemas/            # Pydantic v2 DTOs (camelCase alias generator)
│   │   ├── services/
│   │   │   ├── storage.py      # Abstraksi StorageService (Local & S3)
│   │   │   ├── image_gate.py   # Magic bytes, EXIF strip, blur/exposure/OOD check
│   │   │   ├── inference/      # Adapter modul kondisi (tabular & ONNX vision)
│   │   │   ├── explainability/ # SHAP formatter & Grad-CAM generator
│   │   │   └── fusion.py       # Late Fusion Risk Aggregation Engine
│   │   └── main.py
│   ├── alembic.ini
│   └── pyproject.toml
├── ml/                         # Pipeline ML terpisah dari runtime serving
│   ├── data/                   # Manifest dataset & skrip split anti-leakage
│   ├── training/               # Skrip training tabular & PyTorch/timm vision
│   ├── evaluation/             # Metrik AUROC, Recall, Brier, ECE, subgroup check
│   ├── export/                 # Export ONNX + classifier_weights.npy + joblib
│   ├── notebooks/              # Eksplorasi (tidak dijalankan di production)
│   └── registry/               # Artifact model terversi + manifest.json
├── tests/                      # Pengujian terstruktur lintas layer
│   ├── backend/                # Unit & integration tests FastAPI, Fusion, Storage
│   ├── ml/                     # Leakage tests, calibration gate, ONNX parity
│   └── e2e/                    # End-to-end API + UI Playwright/integration tests
└── docs/                       # Model cards, arsitektur & panduan deployment
```

---

## 2. Aturan Contract-First (Mengikat)

1. **Dilarang keras** mengubah endpoint `/api/v1/*`, skema JSON request/response, TypeScript types di `frontend/src/types/`, Pydantic schemas di `backend/app/schemas/`, kontrak `ConditionModuleOutput`, formula Late Fusion, atau tabel PostgreSQL tanpa memperbarui `CONTRACTS.md` terlebih dahulu.
2. Setiap perubahan kontrak wajib disinkronkan serentak antara `CONTRACTS.md`, Pydantic schemas (`backend/`), migrasi Alembic (`backend/app/db/`), dan TypeScript types (`frontend/src/types/`).
3. Konvensi penamaan wajib dipatuhi:
   - JSON payload & TypeScript: `camelCase`
   - PostgreSQL & Python internal: `snake_case`

---

## 3. Perintah Standar Pengembangan & Verifikasi

### 3.1 Infrastruktur Lokal (Docker Compose)
```bash
# Jalankan PostgreSQL 16 (default development)
docker compose up -d postgres

# Opsional: jalankan PostgreSQL + MinIO untuk uji S3StorageService
docker compose --profile s3 up -d
```

### 3.2 Backend (Python >= 3.11, FastAPI, Alembic)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Migrasi database PostgreSQL 16
alembic upgrade head
# Membuat migrasi baru setelah ubah model SQLAlchemy:
alembic revision --autogenerate -m "deskripsi_singkat"

# Menjalankan API lokal
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Linting, typecheck, dan test backend
ruff check app ../tests/backend
mypy app
pytest ../tests/backend -v
```

### 3.3 Machine Learning Pipeline (`ml/`)
```bash
cd ml
# Jalankan split dataset deterministik (seed=42, group split by patient_id)
python -m data.prepare_splits --config configs/diabetes.yaml

# Training & kalibrasi
python -m training.train_tabular --condition diabetes
python -m training.train_vision --condition diabetes

# Evaluasi metrik & gate rilis (AUROC, Sensitivity, Brier, ECE)
python -m evaluation.evaluate --condition diabetes

# Export ke ONNX / joblib + generate manifest.json + sha256
python -m export.export_model --condition diabetes --modality fundus_image

# Test integritas ML (anti-leakage, ONNX parity)
pytest ../tests/ml -v
```

### 3.4 Frontend (Next.js App Router + TypeScript + Tailwind CSS)
```bash
cd frontend
npm ci
npm run dev          # Development server di http://localhost:3000
npm run typecheck    # tsc --noEmit
npm run lint         # ESLint
npm run build        # Verifikasi production build Next.js
```

---

## 4. ML, Web & Medical Safety Guardrails Wajib

### 4.1 Larangan Prediksi Palsu / Hardcode
- **Dilarang keras** mengembalikan probabilitas dummy, skor acak, atau prediksi hardcoded di kode produksi (`backend/app/`).
- Jika artifact model untuk kondisi aktif tidak ditemukan atau korup (checksum SHA-256 tidak cocok), API wajib *fail-closed* dengan HTTP `503` `MODEL_UNAVAILABLE`. Mock hanya diizinkan di dalam `tests/` dengan fixture terisolasi.

### 4.2 Anti Data Leakage & Reproducibility
- **Group Split Wajib:** Dataset dengan beberapa sampel per pasien (terutama foto fundus mata kiri & kanan) **wajib** di-split menggunakan `GroupKFold` / `StratifiedGroupKFold` berdasarkan `patient_id`.
- **Fit On Train Only:** Imputer, scaler, encoder, SMOTe/resampling, dan calibrator (Isotonic/Platt) hanya boleh di-fit pada split train/calibration, **tidak pernah** pada validation/test split.
- **Reproducibility:** Wajib menggunakan fixed random seed (`42`), mencatat versi dataset + SHA-256 artifact di `manifest.json`, dan lulus quality gate metrik (`PRD.md` Bagian 6.1) sebelum `isActive` diset `true`.

### 4.3 Keamanan Upload, Privasi & StorageService
- **Validasi Magic Bytes:** Selalu periksa header biner file (`FF D8 FF` untuk JPEG, `89 50 4E 47` untuk PNG), bukan ekstensi nama file.
- **Decompression Bomb & Batas Ukuran:** Tolak file `> 10 MB` dan set `Image.MAX_IMAGE_PIXELS = 67_108_864`.
- **Strip EXIF Wajib:** Re-encode gambar untuk menghapus seluruh metadata EXIF/IPTC/XMP/GPS sebelum disimpan ke `StorageService`. Pastikan `exif_stripped = TRUE` di `media_assets`.
- **Larangan Path Traversal:** `StorageService` wajib memvalidasi `storageKey` dengan regex kanonik (`CONTRACTS.md` Bagian 6.6) dan menormalisasi path di `LocalStorageService` agar tidak keluar dari root direktori storage.
- **Larangan BLOB di Database:** Jangan pernah menyimpan binary gambar (`BYTEA`) ke PostgreSQL; simpan hanya `storage_key` dan metadata di `media_assets`.
- **PII-Safe Logging:** **Dilarang keras** mencatat isi `tabular_input` mentah (tekanan darah, gula darah, usia, gejala), `session_token`, atau raw file bytes ke server log (`stdout`/file log). Log hanya boleh memuat `requestId`, `screeningId`, `screeningMode`, `latencyMs`, dan kode status/error.

### 4.4 Keselamatan Medis & Copywriting
- **Disclaimer Wajib:** Field `medicalDisclaimer` (`SCREENING_NOT_DIAGNOSIS_V1`) wajib hadir di setiap response API terkait skrining dan ditampilkan secara permanen (tidak dapat ditutup) pada halaman wizard, hasil, riwayat, dan versi cetak di Next.js.
- **Bahasa Non-Diagnostik:** Dilarang menggunakan kalimat seperti *"Anda menderita diabetes"* atau *"Diagnosis: Hipertensi"*. Gunakan bahasa estimasi risiko seperti *"Indikasi risiko tinggi terkait faktor diabetes — disarankan konsultasi medis"*.
- **Clinical Red-Flag:** Aturan eskalasi red-flag (`CONTRACTS.md` Bagian 5.3) tidak boleh dilewati atau diturunkan bobotnya.

---

## 5. Konvensi Git Commit, Alur Kerja & Pengelolaan Task

Panduan operasional lengkap (`init`, `pull`, `branch`, `add`, `commit`, `push`, PR ke `staging`, dan promosi ke `main`) terdokumentasi di `docs/GIT_WORKFLOW.md`. Ringkasan aturan wajib:

- **Branching 3 Lapis:**
  - `main`: branch final/stabil; hanya menerima PR dari `staging` yang sudah lolos uji.
  - `staging`: branch integrasi untuk mencoba & menguji kode gabungan tim; hanya menerima PR dari branch anggota tim.
  - Branch pribadi per anggota: `dev/wilma` (lead) dan `dev/<nama>` untuk anggota tim (opsional sub-branch `dev/<nama>/<topik>`).
- **Sync & Staging Aman:** Selalu `git pull origin staging` di branch pribadi sebelum mulai ngoding/PR. Gunakan `git status` + `git diff` lalu `git add <path>` (hindari `git add .` tanpa verifikasi agar `.env`, `storage/`, dataset, atau binary ML tidak ikut ter-stage).
- **Format Commit (Conventional Commits):** `<type>(<scope>): <ringkasan singkat>`
  - `type`: `feat`, `fix`, `docs`, `ml`, `refactor`, `test`, `chore`
  - `scope`: `frontend`, `backend`, `ml`, `fusion`, `storage`, `db`, `contracts`, `infra`
  - Contoh: `feat(fusion): implement weighted logit pooling for multimodal conditions`
- **Push & Proteksi Branch:** Dilarang direct commit dan dilarang `git push --force` ke `main` maupun `staging` (gunakan `--force-with-lease` hanya di sub-branch pribadi jika diperlukan).
- **Pengelolaan `TASKS.md`:**
  - Sebuah task hanya boleh dicentang (`- [x]`) setelah seluruh kriteria **Definition of Done (DoD)** pada fase terkait terpenuhi dan test terkait (`pytest`, `typecheck`, `lint`) lulus.
  - Jangan menggabungkan perubahan lintas fase yang belum teruji ke branch utama.
