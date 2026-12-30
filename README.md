# VascuLens

**Platform Web Skrining Awal Risiko Penyakit Jantung Berbasis Multimodal Machine Learning**

> **Status Proyek:** Tahap Dokumentasi Fondasi Selesai (`PRD.md`, `CONTRACTS.md`, `AGENTS.md`, `TASKS.md`). Siap memasuki **Fase 0 — Inisialisasi Monorepo & Infrastruktur** sesuai [`TASKS.md`](./TASKS.md).

---

## Ringkasan Proyek

**VascuLens** berfokus mendeteksi kondisi dan faktor pemicu penyakit jantung (*precursors / cardiovascular risk factors*) melalui pendekatan **Multimodal Late Fusion** yang modular dan fleksibel. Pengguna tidak dipaksa melengkapi seluruh modalitas; sistem mendukung *graceful degradation* untuk tiga mode skrining:

- `tabular_only`: Data form klinis, lab dasar, gaya hidup, dan gejala subjektif.
- `image_only`: Foto fundus retina saja (*non-invasive microvascular screening*).
- `multimodal`: Gabungan data form klinis dan foto fundus retina.

---

## Fitur Utama & Arsitektur

1. **Skrining Multimodal Fleksibel (F1):** Web wizard bertahap dengan validasi rentang medis wajar serta upload foto fundus retina opsional yang dilindungi *Quality & OOD Gate* (`fundus_ood_gate`, pengecekan magic bytes, blur Laplacian variance `>= 45.0`, dan exposure luminance).
2. **Modul Deteksi Kondisi Pemicu Modular (F2):**
   - `diabetes`: Skrining diabetes tabular + indikator *Diabetic Retinopathy* pada fundus retina (menggunakan spesifikasi standar terbuka dengan adapter *pluggable*).
   - `hypertension`: Skrining hipertensi tabular + indikator *hypertensive retinopathy* pada fundus retina.
   - `cardio_risk_factors`: Evaluasi dislipidemia/kolesterol, BMI/obesitas, kebiasaan merokok, gaya hidup, dan klaster gejala kardiopulmoner.
   - Slot *extensible* untuk modalitas masa depan (`ecg_image`, `cxr_image`).
3. **Late Fusion Risk Aggregation Engine (F3):** Menggabungkan probabilitas modul aktif melalui *weighted logit pooling* intra-kondisi dan renormalisasi dinamis inter-kondisi untuk menghasilkan `cardioRiskScore` (`0.00–100.00`), `riskLevel` (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`), `confidenceLevel` (`LOW`, `MEDIUM`, `HIGH`), serta *Clinical Red-Flag Escalation*.
4. **Explainability Visual & Faktor Risiko (F4):** Grafik kontribusi faktor tabular (**SHAP**) dalam bahasa awam yang non-diagnostik dan overlay heatmap (**Grad-CAM**) pada foto fundus retina.
5. **Riwayat & Ringkasan Konsultasi (F5):** Penyimpanan riwayat skrining anonim di PostgreSQL 16 serta tampilan ramah cetak untuk dibawa saat konsultasi dokter.

---

## Tech Stack

| Layer | Teknologi |
| :--- | :--- |
| **Frontend** | Next.js (App Router), TypeScript, Tailwind CSS, Recharts |
| **Backend & Inference API** | Python `>= 3.11`, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic |
| **Machine Learning (Tabular)** | `scikit-learn` / `LightGBM` / `XGBoost` + `SHAP` |
| **Machine Learning (Vision)** | `PyTorch` / `timm` -> export ke `ONNX Runtime` + `Grad-CAM` |
| **Database** | PostgreSQL 16 (`UUID`, `JSONB`, index B-Tree & GIN via Docker Compose) |
| **Storage Aset** | Abstraksi `StorageService` (Local Filesystem untuk dev; S3-compatible seperti MinIO / Cloudflare R2 / Supabase Storage untuk prod). **Dilarang menyimpan BLOB di PostgreSQL.** |

---

## Peta Dokumen Fondasi

Sebelum menulis atau mengubah kode, seluruh developer dan coding agent wajib merujuk dokumen berikut:

| Dokumen | Fungsi |
| :--- | :--- |
| [`PRD.md`](./PRD.md) | Spesifikasi produk, ruang lingkup fitur F1–F5, alur UI Next.js, metrik keberhasilan ML/sistem, dan batasan medis. |
| [`CONTRACTS.md`](./CONTRACTS.md) | *Single Source of Truth* untuk skema input, kontrak model & `manifest.json`, formula Late Fusion, REST API `/api/v1`, dan DDL PostgreSQL 16. |
| [`AGENTS.md`](./AGENTS.md) | Struktur monorepo, aturan *Contract-First*, perintah standar, *safety guardrails*, dan konvensi Git commit. |
| [`TASKS.md`](./TASKS.md) | Roadmap implementasi bertahap (Fase 0–6) beserta checklist dan *Definition of Done (DoD)*. |
| [`docs/TEAM_WORKFLOW.md`](./docs/TEAM_WORKFLOW.md) | Panduan ringkas alur kerja tim (branch 3 lapis, cara buat branch, dan siklus harian). |
| [`docs/GIT_WORKFLOW.md`](./docs/GIT_WORKFLOW.md) | Panduan teknis Git lengkap (`init`, `pull`, `add`, `commit`, `push`, PR) & proteksi data medis. |

---

## Struktur Monorepo Target & Ringkasan API

```text
vasculens/
├── PRD.md
├── CONTRACTS.md
├── AGENTS.md
├── TASKS.md
├── README.md
├── .gitignore
├── docker-compose.yml
├── .env.example
├── frontend/          # Next.js App Router + TypeScript + Tailwind CSS
├── backend/           # FastAPI + SQLAlchemy 2.x + Alembic + Inference + Fusion + StorageService
├── ml/                # Data splits, training, evaluation, ONNX/joblib export, registry
├── tests/             # Unit, integration, ML leakage/parity, dan E2E tests
└── docs/              # Model cards & panduan deployment
```

### Endpoint REST API (`/api/v1`)
- `GET /api/v1/health` — Status layanan, koneksi database, storage backend, dan jumlah model aktif.
- `GET /api/v1/models` — Daftar model aktif dari `model_registry`.
- `POST /api/v1/screenings` — Skrining multimodal (`multipart/form-data`: `payload` JSON opsional + `fundusImage` opsional).
- `GET /api/v1/screenings` — Daftar riwayat skrining dengan pagination dan filter (`riskLevel`, `screeningMode`, `sessionToken`).
- `GET /api/v1/screenings/{id}` — Detail lengkap hasil skrining beserta `explainability` dan `activeModalities`.
- `GET /api/v1/assets/{assetKey}` — Akses aman gambar fundus tersanitasi & overlay Grad-CAM.

---

## Panduan Singkat Pengembangan (Quickstart)

> *Catatan: Perintah berikut berlaku setelah struktur kode diinisialisasi pada **Fase 0** di [`TASKS.md`](./TASKS.md).*

### 1. Infrastruktur Lokal (PostgreSQL 16)
```bash
docker compose up -d postgres
# Opsional dengan MinIO (uji S3StorageService):
docker compose --profile s3 up -d
```

### 2. Backend & Migrasi Database
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Machine Learning Pipeline
```bash
cd ml
python -m data.prepare_splits --config configs/diabetes.yaml
python -m training.train_tabular --condition diabetes
python -m training.train_vision --condition diabetes
python -m evaluation.evaluate --condition diabetes
python -m export.export_model --condition diabetes --modality fundus_image
```

### 4. Frontend Next.js
```bash
cd frontend
npm ci
npm run dev
```

### 5. Verifikasi & Pengujian
```bash
# Backend & ML tests
cd backend && ruff check app ../tests/backend && mypy app && pytest ../tests/backend -v
cd ml && pytest ../tests/ml -v

# Frontend checks
cd frontend && npm run typecheck && npm run lint && npm run build
```

---

## Prinsip Keamanan & Privasi

- **Anti Data Leakage:** Dataset dengan banyak sampel per pasien (mata kiri/kanan) wajib di-split berdasarkan `patient_id` (`GroupKFold` / `StratifiedGroupKFold`), dan preprocessing hanya di-fit pada split train.
- **Keamanan Upload Gambar:** Validasi magic bytes (`JPEG`/`PNG`), batas maksimal `10 MB`, pencegahan decompression bomb (`MAX_IMAGE_PIXELS = 67_108_864`), serta sanitasi/strip seluruh metadata EXIF sebelum penyimpanan (`exif_stripped = TRUE`).
- **Storage Aman & Tanpa BLOB DB:** Validasi regex `storageKey` anti path-traversal pada `StorageService` dan larangan keras menyimpan file biner gambar di PostgreSQL.
- **PII-Safe Logging:** Dilarang mencatat isi `tabular_input` mentah, `session_token`, atau raw file bytes ke server log.

---

## Disclaimer Medis (`SCREENING_NOT_DIAGNOSIS_V1`)

> **PENTING:** Hasil **VascuLens** merupakan estimasi skrining awal berbasis Machine Learning untuk tujuan edukasi, **bukan diagnosis medis** dan **bukan pengganti konsultasi dokter**. Apabila sistem mendeteksi tanda bahaya (*clinical red flags*) atau Anda mengalami gejala akut berat (seperti nyeri dada hebat atau sesak napas saat istirahat), segera cari pertolongan medis darurat.
