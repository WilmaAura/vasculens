# TEAM_WORKFLOW.md — Panduan Alur Kerja Tim VascuLens

Panduan singkat ini dibuat agar seluruh anggota tim bisa langsung memahami cara bekerja bersama di repository **VascuLens** tanpa merusak kode orang lain.

> **Dokumen Terkait:** [`PRD.md`](../PRD.md) (fitur) · [`CONTRACTS.md`](../CONTRACTS.md) (aturan API/DB/ML) · [`TASKS.md`](../TASKS.md) (daftar tugas) · [`GIT_WORKFLOW.md`](./GIT_WORKFLOW.md) (detail teknis Git)

---

## 1. Struktur 3 Lapis Branch

Kita memakai **3 lapis branch** agar tiap orang bebas ngoding di tempatnya sendiri, lalu diuji bersama di `staging` sebelum masuk ke `main`:

```text
dev/wilma  ──┐
dev/rama   ──┼──(Pull Request)──▶ staging (uji coba gabungan) ──(Pull Request)──▶ main (final & stabil)
dev/roni   ──┘
```

| Branch | Fungsi | Siapa yang Boleh Push Langsung? |
| :--- | :--- | :--- |
| **`main`** | Kode **final, stabil, dan siap demo/deploy**. | **Tidak ada** (hanya lewat PR dari `staging`). |
| **`staging`** | Tempat **uji coba gabungan** (cek apakah Backend + Frontend + DB + ML berjalan mulus saat digabung). | **Tidak ada** (hanya lewat PR dari branch anggota). |
| **`dev/wilma`** | Branch pribadi milik Lead (`wilma`). | `wilma` |
| **`dev/<nama>`** | Branch pribadi milik tiap anggota tim (contoh: `dev/andi`, `dev/budi`, `dev/siti`). | Pemilik branch masing-masing |

---

## 2. Cara Membuat & Pindah Branch

### A. Untuk Lead (Sekali di Awal Proyek)
Setelah `main` ada di GitHub, buat branch `staging` dan `dev/wilma`:
```bash
# 1. Buat branch staging dari main, lalu kirim ke GitHub
git switch main
git switch -c staging
git push -u origin staging

# 2. Buat branch pribadi Lead dari staging
git switch -c dev/wilma
git push -u origin dev/wilma
```

### B. Untuk Anggota Tim (Pertama Kali Bergabung)
```bash
# 1. Clone repo (jika belum)
git clone <URL_REPO_GITHUB>
cd vasculens

# 2. Ambil info branch terbaru dari GitHub
git fetch origin

# 3. Buat branch pribadi Anda dari origin/staging (ganti <nama> dengan nama panggilan Anda)
git switch -c dev/<nama> origin/staging

# 4. Daftarkan branch Anda ke GitHub
git push -u origin dev/<nama>
```

### C. Perintah Branch yang Sering Dipakai
- **Cek posisi branch saat ini & semua branch yang ada:**
  ```bash
  git branch -a
  ```
- **Pindah ke branch lain:**
  ```bash
  git switch dev/<nama>
  ```
- **Buat sub-branch sementara** (opsional, jika ingin mengerjakan 2 fitur terpisah):
  ```bash
  git switch -c dev/<nama>/<nama-fitur> origin/staging
  ```

---

## 3. Alur Kerja Harian (5 Langkah)

1. **Sync dulu sebelum ngoding:**
   Tarik kode gabungan terbaru dari `staging` ke branch pribadi Anda:
   ```bash
   git switch dev/<nama>
   git pull origin staging
   ```
2. **Kerjakan tugas Anda:**
   Ambil task dari [`TASKS.md`](../TASKS.md). Jika mengubah endpoint API, JSON, atau tabel database, pastikan [`CONTRACTS.md`](../CONTRACTS.md) juga diperbarui.
3. **Test di komputer sendiri:**
   - Backend/ML: jalankan `pytest`, `ruff`, `mypy`.
   - Frontend: jalankan `npm run typecheck`, `npm run lint`, `npm run build`.
4. **Add, Commit & Push ke branch pribadi:**
   ```bash
   git status
   git add <file_yang_diubah>
   git commit -m "feat(frontend): tambah preview upload foto fundus"
   git push
   ```
5. **Buka Pull Request (PR) ke `staging`:**
   - Di GitHub, buat PR dari `dev/<nama>` → **`staging`**.
   - Setelah di-merge, tim mengetes hasilnya di `staging`. Jika ada error, perbaiki di `dev/<nama>` lalu PR ulang ke `staging`.
   - Jika `staging` sudah aman dan lulus uji, Lead akan mempromosikan `staging` → **`main`**.

---

## 4.Aturan Tim

1. **Dilarang commit langsung atau `git push --force` ke `main` dan `staging`.**
2. **Dilarang meng-upload/commit `.env`, foto fundus uji (`storage/`), dataset mentah, atau file model binary (`.onnx`, `.joblib`, `.pt`).** Selalu cek `git status` sebelum `git add` (hindari `git add .` tanpa mengecek daftar file).
3. **Patuhi [`CONTRACTS.md`](../CONTRACTS.md):** JSON/TypeScript wajib `camelCase`, PostgreSQL/Python wajib `snake_case`, dan disclaimer medis tidak boleh dihapus.
4. **Gunakan format pesan commit standar:** `<type>(<scope>): <ringkasan singkat>`
   - `type`: `feat`, `fix`, `docs`, `ml`, `refactor`, `test`, `chore`
   - `scope`: `frontend`, `backend`, `ml`, `fusion`, `storage`, `db`, `contracts`, `infra`
   - Contoh: `fix(backend): validasi magic bytes gambar upload`
