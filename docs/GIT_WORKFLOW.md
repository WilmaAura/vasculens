# GIT_WORKFLOW.md — Panduan Alur Kerja Git VascuLens

Dokumen ini mengatur standar operasional Git (`init`, `pull`, `branch`, `add`, `commit`, `push`, `PR`, hingga pembersihan branch) untuk menjaga kebersihan histori, keamanan data medis, dan sinkronisasi kontrak pada monorepo **VascuLens**.

---

## 1. Inisialisasi Awal Repository (Sekali di Awal Proyek)

Jika repository Git lokal belum diinisialisasi di root `/mnt/volume2/dataMining`:

```bash
# 1. Inisialisasi repository dengan branch utama 'main'
git init -b main

# 2. Pastikan .gitignore aktif sebelum menambah file apa pun
git status

# 3. Stage dokumen fondasi awal & .gitignore
git add .gitignore README.md PRD.md CONTRACTS.md AGENTS.md TASKS.md docs/GIT_WORKFLOW.md

# 4. Commit perdana
git commit -m "docs(contracts): initialize VascuLens foundation docs and git workflow"

# 5. Hubungkan ke remote repository dan push awal
git remote add origin <URL_REPO_ANDA>
git push -u origin main
```

---

## 2. Strategi Branching 3 Lapis & Alur Tim

VascuLens menggunakan alur **3 Lapis Branch** agar setiap anggota tim bebas bereksperimen tanpa merusak kode stabil, sekaligus menyediakan area uji gabungan sebelum masuk ke `main`:

```text
dev/wilma  ──┐
dev/andi   ──┼──(Pull Request)──▶ staging (uji coba gabungan) ──(Pull Request)──▶ main (final & stabil)
dev/budi   ──┘
```

### 2.1 Peran Masing-Masing Branch
| Branch | Fungsi & Aturan |
| :--- | :--- |
| **`main`** | Branch **final, stabil, dan siap demo/deploy**. Hanya menerima merge/PR dari `staging` yang sudah lolos seluruh pengujian. **Dilarang** direct commit & `git push --force`. |
| **`staging`** | Branch **uji coba gabungan (*integration sandbox*)** untuk mengetes apakah kode backend, frontend, database, dan ML dari seluruh anggota tim berjalan mulus bersama-sama. **Dilarang** direct commit & `git push --force`; hanya menerima PR dari branch anggota tim. |
| **`dev/wilma`** | Branch pribadi milik Lead (`wilma`). Bisa membuat sub-branch fitur sementara seperti `dev/wilma/fusion` bila mengerjakan lebih dari satu tugas paralel. |
| **`dev/<nama>`** | Branch pribadi milik masing-masing anggota tim (contoh: `dev/andi`, `dev/budi`, `dev/siti`), atau sub-branch spesifik `dev/<nama>/<topik>` untuk fitur tertentu. |

### 2.2 Setup Awal Branch `staging` & Branch Pribadi (Sekali di Awal)
Setelah `main` di-push ke `origin`:
```bash
# 1. Lead membuat branch staging dari main lalu push ke origin
git switch main
git switch -c staging
git push -u origin staging

# 2. Setiap anggota tim membuat branch pribadinya dari origin/staging
git fetch origin
git switch -c dev/<nama> origin/staging
git push -u origin dev/<nama>
# Contoh untuk lead:
git switch -c dev/wilma origin/staging
git push -u origin dev/wilma
```

---

## 3. Siklus Kerja Harian (Sync -> Code -> Add -> Test -> Commit -> Push)

### 3.1 Sinkronisasi Sebelum Mulai (`git pull`)
Sebelum mulai ngoding setiap hari (atau sebelum membuat PR ke `staging`), tarik pembaruan terbaru dari `origin/staging` ke branch pribadi Anda:

```bash
git switch dev/<nama>
git pull origin staging
# atau:
git fetch origin && git merge origin/staging
```

> **Catatan:** Untuk branch pribadi jangka panjang (`dev/<nama>`), gunakan `merge` dari `origin/staging` (bukan rebase berulang) agar tidak perlu force-push dan histori antar anggota tetap aman. Jika membuat sub-branch fitur pendek (`dev/<nama>/<topik>`), pastikan sumbernya selalu dari `origin/staging` terbaru.

---

### 3.2 Staging Perubahan yang Aman (`git add`)
**Dilarang membiasakan `git add .` secara membabi buta.** Data medis uji coba, `.env`, foto fundus retina lokal, atau artifact model `.onnx`/`.joblib` tidak boleh bocor ke commit.

Urutan wajib sebelum `git add`:
```bash
# 1. Cek file yang berubah atau untracked
git status

# 2. Tinjau diff sebelum staging
git diff

# 3. Stage secara selektif per file/direktori (atau interaktif dengan -p)
git add backend/app/services/fusion.py tests/backend/test_fusion.py
# atau interaktif per hunk:
git add -p
```

Periksa ulang isi staging sebelum commit:
```bash
git diff --cached --stat
git diff --cached
```

---

### 3.3 Pre-Commit Gate VascuLens (Wajib Sebelum `git commit`)
Pastikan 4 hal berikut terpenuhi sebelum menjalankan `git commit`:
1. **Aturan Contract-First:** Jika ada perubahan API, JSON payload, schema Pydantic, TypeScript types, formula fusion, atau tabel PostgreSQL, pastikan `CONTRACTS.md` sudah diperbarui dalam branch yang sama.
2. **Bebas PII & Secret:** Pastikan tidak ada `.env`, token, log medis, foto fundus (`storage/`), atau binary besar (`*.onnx`, `*.joblib`, `*.pt`) di `git diff --cached --stat`.
3. **Lulus Quality Checks Sesuai Area Perubahan:**
   - **Backend / Fusion / DB:**
     ```bash
     cd backend && ruff check app ../tests/backend && mypy app && pytest ../tests/backend -v
     ```
   - **Machine Learning:**
     ```bash
     cd ml && pytest ../tests/ml -v
     ```
   - **Frontend:**
     ```bash
     cd frontend && npm run typecheck && npm run lint && npm run build
     ```
4. **Checklist `TASKS.md`:** Hanya centang (`- [x]`) apabila seluruh **Definition of Done (DoD)** fase terkait sudah tercapai dan terverifikasi.

---

### 3.4 Aturan Commit (`git commit` — Conventional Commits)
Mengacu pada `AGENTS.md`, seluruh commit wajib mengikuti format:

```text
<type>(<scope>): <ringkasan singkat imperatif dalam bahasa Inggris/Indonesia>
```

**Daftar `type` resmi:**
- `feat`: Penambahan fitur baru (API, UI, engine fusion, storage).
- `fix`: Perbaikan bug atau kerentanan.
- `docs`: Perubahan dokumentasi (`PRD.md`, `CONTRACTS.md`, `README.md`, `docs/`).
- `ml`: Perubahan pipeline dataset, training, evaluasi, kalibrasi, atau `manifest.json`.
- `refactor`: Perbaikan struktur kode tanpa mengubah perilaku eksternal.
- `test`: Penambahan/perbaikan unit, integration, ML leakage, atau E2E tests.
- `chore`: Pembaruan konfigurasi build, dependencies, linter, atau tooling.

**Daftar `scope` resmi:**
`frontend`, `backend`, `ml`, `fusion`, `storage`, `db`, `contracts`, `infra`

**Contoh Commit yang Benar:**
- `feat(fusion): implement intra-condition weighted logit pooling`
- `fix(storage): enforce canonical regex check on assetKey`
- `ml(ml): add patient-level StratifiedGroupKFold split for diabetes fundus`
- `docs(contracts): add hypertensive crisis red-flag escalation rule`
- `test(backend): add missing modality integration tests for screenings API`

**Contoh Commit yang Dilarang:**
- `update code` *(tidak ada type/scope, tidak jelas)*
- `wip` / `fix bug` *(terlalu umum)*
- `feat(all): finish fase 1, 2, and 3` *(mencampur banyak perubahan lintas fase sekaligus)*

**Aturan *Atomic Commit*:**
- Satu commit = satu perubahan logis yang utuh (misal: implementasi fungsi + unit test terkait).
- Jika ada perubahan yang memutus kompatibilitas kontrak, wajib tambahkan footer `BREAKING CHANGE:` di body commit dan perbarui versi di `CONTRACTS.md`.

---

### 3.5 Mengirim Perubahan (`git push`)
```bash
# Push ke branch pribadi masing-masing
git push -u origin dev/<nama>

# Push lanjutan di branch pribadi yang sama
git push
```

**Aturan Keras `git push`:**
- **DILARANG** `git push --force` ke branch `main` maupun `staging`.
- Gunakan `--force-with-lease` **hanya** pada sub-branch fitur pribadi yang belum di-merge ke `staging` apabila Anda baru melakukan rebase lokal.

---

## 4. Pull Request (PR), Uji di `staging`, & Promosi ke `main`

1. **Sinkronisasi Akhir Sebelum PR ke `staging`:**
   ```bash
   git switch dev/<nama>
   git pull origin staging
   ```
   Selesaikan konflik (jika ada) di branch `dev/<nama>`, jalankan ulang test, lalu `git push`.

2. **Buat PR ke `staging` (`dev/<nama>` -> `staging`):**
   Deskripsi PR wajib memuat:
   - Referensi fase/task di `TASKS.md`.
   - Ringkasan perubahan teknis & apakah ada pembaruan `CONTRACTS.md`.
   - Bukti verifikasi lokal (`pytest`, `ruff`, `mypy`, `npm run typecheck`/`build`, atau screenshot UI).

3. **Uji Coba Gabungan di `staging`:**
   - Setelah PR di-merge ke `staging`, tim menguji integrasi penuh di `staging` (`docker compose up -d`, migrasi `alembic upgrade head`, backend + frontend + ML inference).
   - **Jika ditemukan bug/error di `staging`:** jangan perbaiki langsung di `staging`; perbaiki di branch `dev/<nama>`, commit, push, lalu buat PR perbaikan ke `staging`.

4. **Promosi ke `main` (`staging` -> `main`):**
   - Setelah `staging` terbukti berjalan lancar dan seluruh kriteria **Definition of Done (DoD)** pada fase terkait di `TASKS.md` lulus, Lead membuat PR dari `staging` ke `main`.
   - Jika menggunakan sub-branch sementara (`dev/<nama>/<topik>`), hapus setelah masuk ke `staging`:
     ```bash
     git branch -d dev/<nama>/<topik>
     git fetch --prune
     ```

---

## 5. Aturan Khusus ML & Privasi VascuLens

1. **Model Registry & Dataset:**
   - File binary model (`*.onnx`, `*.joblib`, `*.pt`) dan dataset mentah (`ml/data/raw/`, `ml/data/splits/`) di-ignore oleh `.gitignore` agar repository tetap ringan.
   - Yang **wajib di-commit** adalah skrip reproducible (`ml/data/`, `ml/training/`, `ml/export/`), konfigurasi training, dan metadata `ml/registry/**/manifest.json` (berisi `sha256`, versi dataset, `randomSeed: 42`, dan metrik evaluasi).
2. **Gambar Uji & Local Storage:**
   - Gambar fundus uji otomatis disimpan di folder `storage/` yang di-ignore. Untuk kebutuhan *automated testing*, gunakan hanya gambar sintetis berukuran kecil di `tests/fixtures/` tanpa data pasien asli.

---

## 6. Cheatsheet Pemulihan & Masalah Umum

| Situasi | Perintah Aman |
| :--- | :--- |
| Membatalkan file yang telanjur di-`git add` (belum di-commit) | `git restore --staged <file>` |
| Mengembalikan perubahan file kerja ke kondisi commit terakhir | `git restore <file>` |
| Memperbaiki pesan atau isi commit terakhir (belum di-push) | `git commit --amend` |
| Menyimpan sementara perubahan yang belum siap commit saat pindah branch | `git stash push -m "catatan"` lalu `git stash pop` |
| Mengatasi konflik saat `git rebase origin/main` | Edit file konflik -> `git add <file>` -> `git rebase --continue` (atau `git rebase --abort` untuk batal) |
| **Darurat:** file `.env` atau gambar sensitif telanjur ter-commit sebelum push | `git reset --soft HEAD~1` -> `git restore --staged <file_sensitif>` -> pastikan masuk `.gitignore` -> commit ulang |
