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

## 2. Strategi Branching (GitHub Flow)

- **`main` harus selalu dalam kondisi stabil, teruji, dan siap deploy.** Dilarang melakukan *direct commit* atau `git push --force` ke `main` setelah tahap inisialisasi awal.
- Setiap pengerjaan task atau fase wajib menggunakan branch pendek terpisah dari `main`.

### Konvensi Penamaan Branch
Format: `<type>/<fase>-<scope>-<ringkasan-kebab-case>`

- `feat/fase0-infra-docker-postgres`
- `ml/fase1-diabetes-tabular`
- `ml/fase2-hypertension-fundus`
- `feat/fase3-fusion-logit-pooling`
- `fix/fase4-assets-path-check`
- `feat/fase5-frontend-wizard`
- `docs/fase6-model-cards`

---

## 3. Siklus Kerja Harian (Pull -> Branch -> Add -> Test -> Commit -> Push)

### 3.1 Sinkronisasi Sebelum Mulai (`git pull`)
Selalu perbarui branch `main` lokal sebelum membuat branch baru agar terhindar dari konflik berkepanjangan:

```bash
git switch main
git pull --rebase origin main
git switch -c feat/fase0-infra-docker-postgres
```

Jika Anda sudah berada di branch fitur dan ingin mengambil pembaruan terbaru dari `main`:

```bash
git fetch origin
git rebase origin/main
```

> **Tips:** Gunakan `--rebase` saat `pull` agar histori commit tetap linear dan mudah ditinjau, kecuali pada branch bersama yang dipakai lebih dari satu orang.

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
# Push pertama kali untuk branch baru
git push -u origin feat/fase0-infra-docker-postgres

# Push lanjutan di branch yang sama
git push
```

**Aturan Keras `git push`:**
- **DILARANG** `git push --force` ke branch `main`.
- Jika Anda melakukan `git rebase` pada branch fitur **pribadi** yang sudah pernah di-push, gunakan `--force-with-lease` (bukan `--force`) agar tidak menimpa commit rekan lain secara tidak sengaja:
  ```bash
  git push --force-with-lease
  ```

---

## 4. Pull Request (PR), Review & Merge

1. **Sinkronisasi Akhir Sebelum PR:**
   ```bash
   git fetch origin
   git rebase origin/main
   ```
2. **Deskripsi PR Wajib Memuat:**
   - Referensi fase/task di `TASKS.md`.
   - Ringkasan perubahan teknis & apakah ada pembaruan `CONTRACTS.md`.
   - Bukti verifikasi (output `pytest`, `ruff`, `mypy`, `npm run typecheck`/`build`, atau screenshot UI untuk perubahan `frontend/`).
3. **Merge & Pembersihan Branch:**
   Setelah PR disetujui dan CI/test lulus (disarankan *Squash and Merge* atau *Rebase and Merge* agar `main` tetap bersih):
   ```bash
   git switch main
   git pull --rebase origin main

   # Hapus branch lokal yang sudah di-merge
   git branch -d feat/fase0-infra-docker-postgres

   # Bersihkan referensi remote branch yang sudah dihapus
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
