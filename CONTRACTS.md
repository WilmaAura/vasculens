# CONTRACTS.md — Technical & Data Contracts (Single Source of Truth)

**Versi Kontrak:** `1.0.0`  
**Status:** Mengikat Seluruh Developer & Coding Agent  

Dokumen ini adalah **Single Source of Truth** untuk seluruh skema input, kontrak model ML, aturan Late Fusion, REST API `/api/v1`, abstraksi `StorageService`, dan skema database PostgreSQL 16 pada proyek **VascuLens**. Setiap perubahan kontrak wajib diperbarui di dokumen ini terlebih dahulu sebelum mengubah kode.

---

## 1. Aturan Umum & Penyesuaian Modul Diabetes

### 1.1 Konvensi Penamaan & Format Global
- **JSON API & TypeScript:** Wajib menggunakan `camelCase` untuk seluruh properti JSON dan tipe TypeScript.
- **PostgreSQL & Python Internal:** Wajib menggunakan `snake_case` untuk nama tabel, kolom, modul, dan variabel Python.
- **Timestamp:** Format ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SS.sssZ`), disimpan sebagai `TIMESTAMPTZ` di PostgreSQL.
- **Identifier:** `UUIDv4` untuk seluruh entity ID (`screeningId`, `conditionId`, `assetId`).
- **Versioning API:** Prefix `/api/v1`.

### 1.2 Penyesuaian Modul Diabetes (Tanpa Dokumen Referensi Eksternal)
Karena dokumen referensi diabetes eksternal dilewati (*skipped*) pada fase inisiasi, modul `diabetes` mengikuti kontrak standar VascuLens:
- **Input Tabular:** Menggunakan field standar `TabularScreeningInput` (`fastingBloodGlucose`, `randomBloodGlucose`, `hba1c`, `age`, `bmi`, `systolicBp`, `diastolicBp`, `familyHistoryDiabetes`, gejala klasik).
- **Input Visual (Opsional):** Menggunakan gambar fundus retina standar (`fundusImage`) untuk mendeteksi probabilitas *Diabetic Retinopathy* (DR).
- **Kompatibilitas Masa Depan:** Modul `diabetes` dibungkus dalam antarmuka `ConditionModuleOutput` dan didaftarkan melalui `manifest.json` di `model_registry`. Jika di kemudian hari model/dokumen eksternal ditambahkan, cukup menyesuaikan adapter modul selama kontrak output `ConditionModuleOutput` dan skema `manifest.json` tetap terpenuhi.

### 1.3 Enums Kanonik
- `ConditionCode`: `"diabetes" | "hypertension" | "cardio_risk_factors"` *(slot masa depan: `"dyslipidemia_isolated" | "arrhythmia_ecg" | "cardiomegaly_cxr"`)*
- `ModalityCode`: `"tabular" | "fundus_image"` *(slot masa depan: `"ecg_image" | "cxr_image"`)*
- `InferenceModality`: `"tabular" | "fundus_image" | "fused"`
- `ScreeningMode`: `"tabular_only" | "image_only" | "multimodal"`
- `ConditionStatus`: `"EXECUTED" | "SKIPPED_NO_MODALITY" | "SKIPPED_INSUFFICIENT_DATA" | "FAILED"`
- `ConditionLabel`: `"LOW" | "MODERATE" | "HIGH" | "VERY_HIGH"`
- `RiskLevel`: `"LOW" | "MODERATE" | "HIGH" | "CRITICAL"`
- `ConfidenceLevel`: `"LOW" | "MEDIUM" | "HIGH"`
- `AssetType`: `"FUNDUS_RAW_SANITIZED" | "GRADCAM_OVERLAY"`

---

## 2. Kontrak Input Tabular (`TabularScreeningInput`)

Pada `POST /api/v1/screenings`, bagian `payload` (JSON) bersifat **opsional** apabila `fundusImage` diunggah. Namun jika `payload` dikirim untuk menjalankan modul tabular, minimal harus memenuhi **Syarat Minimum Eksekusi Tabular** (Bagian 2.3).

### 2.1 Skema Field & Rentang Medis Wajar
*Aturan Null:* Field yang tidak diisi pengguna wajib dikirim sebagai `null` (atau tidak disertakan). **Dilarang keras** mengonversi field kosong menjadi `0`.

| Kelompok | Nama Field (`camelCase`) | Tipe | Satuan | Rentang Valid | Wajib (jika tabular aktif) | Keterangan |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Root** | `sessionToken` | `string \| null` | - | max 64 char (`^[a-zA-Z0-9_-]+$`) | Opsional | Token anonim browser untuk filter riwayat. |
| **Demographics** | `demographics.age` | `integer` | tahun | `18` – `110` | **Wajib** | Usia biologis saat skrining. |
| **Demographics** | `demographics.biologicalSex` | `string` | enum | `"male" \| "female"` | **Wajib** | Jenis kelamin biologis. |
| **Demographics** | `demographics.heightCm` | `number \| null` | cm | `100.0` – `250.0` | Opsional* | *Wajib jika `bmi` tidak diisi langsung. |
| **Demographics** | `demographics.weightKg` | `number \| null` | kg | `25.0` – `300.0` | Opsional* | *Wajib jika `bmi` tidak diisi langsung. |
| **Demographics** | `demographics.bmi` | `number \| null` | kg/m² | `10.0` – `80.0` | Opsional* | Dihitung otomatis `weightKg / (heightCm/100)^2` jika tinggi & berat tersedia. |
| **Vitals** | `vitals.systolicBp` | `integer \| null` | mmHg | `60` – `280` | Opsional | Tekanan darah sistolik. |
| **Vitals** | `vitals.diastolicBp` | `integer \| null` | mmHg | `30` – `180` | Opsional | Tekanan darah diastolik (`< systolicBp`). |
| **Vitals** | `vitals.restingHeartRate` | `integer \| null` | bpm | `30` – `220` | Opsional | Denyut nadi istirahat. |
| **Labs** | `labs.fastingBloodGlucose` | `number \| null` | mg/dL | `30.0` – `800.0` | Opsional | Gula darah puasa. |
| **Labs** | `labs.randomBloodGlucose` | `number \| null` | mg/dL | `30.0` – `1000.0` | Opsional | Gula darah sewaktu. |
| **Labs** | `labs.hba1c` | `number \| null` | % | `3.0` – `20.0` | Opsional | Hemoglobin A1c. |
| **Labs** | `labs.totalCholesterol` | `number \| null` | mg/dL | `50.0` – `600.0` | Opsional | Kolesterol total. |
| **Labs** | `labs.ldlCholesterol` | `number \| null` | mg/dL | `20.0` – `450.0` | Opsional | Kolesterol LDL. |
| **Labs** | `labs.hdlCholesterol` | `number \| null` | mg/dL | `10.0` – `150.0` | Opsional | Kolesterol HDL. |
| **Labs** | `labs.triglycerides` | `number \| null` | mg/dL | `20.0` – `1500.0` | Opsional | Trigliserida. |
| **Lifestyle** | `lifestyleAndHistory.smokingStatus` | `string \| null` | enum | `"never" \| "former" \| "current"` | Opsional | Status merokok. |
| **Lifestyle** | `lifestyleAndHistory.physicalActivity` | `string \| null` | enum | `"sedentary" \| "moderate" \| "active"` | Opsional | Tingkat aktivitas fisik mingguan. |
| **Lifestyle** | `lifestyleAndHistory.familyHistoryDiabetes` | `boolean \| null` | - | `true \| false` | Opsional | Riwayat diabetes keluarga inti. |
| **Lifestyle** | `lifestyleAndHistory.familyHistoryHeartDisease` | `boolean \| null` | - | `true \| false` | Opsional | Riwayat penyakit jantung keluarga inti. |
| **Lifestyle** | `lifestyleAndHistory.knownHypertension` | `boolean \| null` | - | `true \| false` | Opsional | Riwayat diagnosis/obat hipertensi sebelumnya. |
| **Lifestyle** | `lifestyleAndHistory.knownDiabetes` | `boolean \| null` | - | `true \| false` | Opsional | Riwayat diagnosis/obat diabetes sebelumnya. |
| **Symptoms** | `symptoms.chestPain` | `string` | enum | `"none" \| "mild_exertion" \| "moderate" \| "severe_acute"` | Opsional (default `"none"`) | Nyeri/rasa tertekan di dada. |
| **Symptoms** | `symptoms.shortnessOfBreath` | `string` | enum | `"none" \| "on_exertion" \| "at_rest"` | Opsional (default `"none"`) | Sesak napas. |
| **Symptoms** | `symptoms.fatigue` | `boolean` | - | `true \| false` | Opsional (default `false`) | Mudah lelah tidak biasa. |
| **Symptoms** | `symptoms.palpitations` | `boolean` | - | `true \| false` | Opsional (default `false`) | Jantung berdebar. |
| **Symptoms** | `symptoms.dizziness` | `boolean` | - | `true \| false` | Opsional (default `false`) | Pusing / kepala terasa ringan. |
| **Symptoms** | `symptoms.blurredVision` | `boolean` | - | `true \| false` | Opsional (default `false`) | Penglihatan kabur. |
| **Symptoms** | `symptoms.excessiveThirstOrUrination` | `boolean` | - | `true \| false` | Opsional (default `false`) | Sering haus (polidipsia) / sering buang air kecil (poliuria). |

### 2.2 Validasi Cross-Field
1. Jika `systolicBp` dan `diastolicBp` keduanya terisi, wajib `systolicBp > diastolicBp` (jika tidak, tolak dengan HTTP `422` `VALIDATION_ERROR`).
2. Jika `bmi` bernilai `null` dan `heightCm` + `weightKg` keduanya terisi, backend menghitung `bmi = round(weightKg / ((heightCm / 100) ** 2), 2)` dan memvalidasi hasilnya berada di rentang `[10.0, 80.0]`.
3. Jika `payload` tidak dikirim sama sekali dan `fundusImage` juga tidak dikirim, tolak dengan HTTP `422` `MISSING_INPUT_MODALITIES`.

### 2.3 Syarat Minimum Eksekusi Modul Tabular
- Agar cabang `tabular` aktif, minimal `demographics.age` dan `demographics.biologicalSex` harus tersedia, ditambah minimal **2** sinyal klinis/gaya hidup non-null (dari `bmi`, `vitals`, `labs`, `lifestyleAndHistory`, atau gejala aktif selain nilai default).
- Jika syarat per modul tidak terpenuhi (misal pada skrining form parsial tanpa gula darah/HbA1c dan tanpa riwayat/gejala diabetes), modul tetap boleh mencatat `status = "SKIPPED_INSUFFICIENT_DATA"` bila fitur inti di bawah ambang minimum modul (`minFeatureCoverage = 0.35`).

---

## 3. Kontrak Input Gambar (`fundusImage`)

### 3.1 Validasi File, Dimensi & Keamanan Upload
| Aturan | Spesifikasi Wajib | Kode Penolakan (HTTP) |
| :--- | :--- | :--- |
| **Format Diizinkan** | JPEG (`image/jpeg`) dan PNG (`image/png`) | `INVALID_IMAGE_FORMAT` (`422`) |
| **Validasi Magic Bytes** | JPEG (`FF D8 FF`), PNG (`89 50 4E 47 0D 0A 1A 0A`) — mengabaikan ekstensi nama file | `INVALID_IMAGE_FORMAT` (`422`) |
| **Ukuran Maksimal** | `10 MB` (`10_485_760` bytes) | `IMAGE_TOO_LARGE` (`413`) |
| **Dimensi Minimum** | `512 × 512 px` | `IMAGE_RESOLUTION_TOO_LOW` (`422`) |
| **Dimensi Maksimal** | `8192 × 8192 px` dan total piksel `<= 67_108_864` (anti decompression bomb) | `IMAGE_RESOLUTION_TOO_HIGH` (`422`) |
| **Aspect Ratio** | `width / height` dalam rentang `[0.65, 1.55]` | `INVALID_IMAGE_ASPECT_RATIO` (`422`) |
| **Sanitasi Metadata** | Strip seluruh EXIF, IPTC, XMP, ICC non-sRGB dengan re-encode bersih sebelum disimpan ke `StorageService` | Wajib (`exif_stripped = TRUE`) |

### 3.2 Quality Gate & OOD Check
Sebelum gambar diteruskan ke model kondisi retina, backend wajib menjalankan *Quality & OOD Gate*:
1. **Blur Check:** Hitung *Laplacian variance* pada area *Field of View* (FoV) retina (resized ke 512px sisi terpanjang untuk konsistensi skala). Jika `blurScore < 45.0`, tolak dengan HTTP `422` `IMAGE_QUALITY_BLURRY`.
2. **Exposure / Occlusion Check:** Hitung rata-rata luminansi pada ROI non-hitam: harus berada di `[25.0, 235.0]` dan rasio piksel jenuh (`<= 5` atau `>= 250` di seluruh kanal) `< 0.40`. Jika gagal, tolak dengan HTTP `422` `IMAGE_QUALITY_EXPOSURE`.
3. **Fundus OOD Check (`fundus_ood_gate`):** Verifikasi bahwa gambar benar-benar foto fundus retina (kombinasi deteksi circular FoV + model klasifikasi biner `fundus_ood_gate`). Jika `fundusProbability < 0.70`, tolak dengan HTTP `422` `IMAGE_OOD_NOT_FUNDUS`.
4. **Skor Kualitas Gabungan (`imageQualityScore`):** Nilai `0.000–1.000` yang dihitung dari kombinasi ternormalisasi ketajaman blur, eksposur, dan `fundusProbability` untuk digunakan pada pembobotan reliabilitas Late Fusion.

### 3.3 Preprocessing Standar Fundus Retina & Grad-CAM ONNX
- **Tahap Preprocessing:**
  1. Deteksi bounding box lingkaran FoV (threshold intensitas latar belakang hitam) -> crop ketat dan pad rasio `1:1`.
  2. Resize ke `384 × 384 px` (interpolasi `BILINEAR` / `AREA`).
  3. Terapkan CLAHE (*Contrast Limited Adaptive Histogram Equalization*) pada kanal L (ruang warna LAB) **hanya jika** `manifest.json` model mencantumkan `inputSpec.applyClahe = true`.
  4. Konversi RGB `float32` skala `[0, 1]`, lalu normalisasi ImageNet (`mean = [0.485, 0.456, 0.406]`, `std = [0.229, 0.224, 0.225]`), layout `NCHW` `(1, 3, 384, 384)`.
- **Kontrak Grad-CAM Deterministik di ONNX Runtime:**
  - Model vision diekspor ke ONNX dengan **2 output tensor**:
    1. `logits`: shape `(1, num_classes)`
    2. `feature_maps`: shape `(1, C, H_f, W_f)` (aktivasi layer konvolusi terakhir sebelum Global Average Pooling).
  - Bobot layer linear klasifikasi terakhir (`W_fc` shape `(num_classes, C)`) disimpan sebagai file pendamping `classifier_weights.npy` di direktori artifact model.
  - Karena arsitektur menggunakan Global Average Pooling (GAP) sebelum linear head, gradien skor kelas target terhadap `feature_maps` adalah konstan dan ekuivalen dengan `W_fc[target_class]`. Heatmap Grad-CAM dihitung sebagai:
    `CAM = ReLU(sum_c(W_fc[target_class, c] * feature_maps[0, c]))`, dinormalisasi min-max `[0, 1]`, di-resize `384 × 384`, dipetakan ke colormap `JET` (atau `TURBO`) dengan alpha blending di atas gambar fundus ter-crop, lalu disimpan sebagai PNG di `StorageService` dengan tipe `GRADCAM_OVERLAY`.

---

## 4. Kontrak Model Registry & Interface Seragam

### 4.1 Skema Output Standar Modul (`ConditionModuleOutput`)
Setiap modul kondisi (`diabetes`, `hypertension`, `cardio_risk_factors`) wajib menghasilkan objek JSON/Pydantic berikut per modalitas yang dieksekusi:

```json
{
  "condition": "diabetes",
  "modality": "tabular",
  "status": "EXECUTED",
  "probability": 0.684,
  "label": "HIGH",
  "featureCoverage": 0.875,
  "modelId": "diabetes-tabular-lgbm",
  "modelVersion": "1.0.0",
  "explanation": {
    "method": "SHAP",
    "summaryText": "Kadar gula darah puasa dan HbA1c berada di atas rentang normal sehingga meningkatkan estimasi risiko.",
    "topFactors": [
      {
        "feature": "hba1c",
        "displayName": "HbA1c (%)",
        "value": 6.8,
        "impact": 0.241,
        "direction": "INCREASE_RISK"
      },
      {
        "feature": "fastingBloodGlucose",
        "displayName": "Gula Darah Puasa (mg/dL)",
        "value": 142.0,
        "impact": 0.185,
        "direction": "INCREASE_RISK"
      }
    ],
    "gradcamAssetKey": null
  }
}
```

Untuk modul visual (`modality: "fundus_image"`), `explanation.method` bernilai `"GRADCAM"`, `topFactors` bernilai `[]`, dan `gradcamAssetKey` berisi key aset overlay di `StorageService`.

### 4.2 Pemetaan `probability` -> `ConditionLabel`
- `probability < 0.35` -> `"LOW"`
- `0.35 <= probability < 0.60` -> `"MODERATE"`
- `0.60 <= probability < 0.80` -> `"HIGH"`
- `probability >= 0.80` -> `"VERY_HIGH"`

### 4.3 Format Artifact & `manifest.json` Wajib
- **Tabular:** `.joblib` berisi dictionary/pipeline terstandar (`imputer`, `scaler/encoder`, `estimator`, `calibrator`, `shap_explainer_config`, `feature_names`).
- **Vision:** `.onnx` + `classifier_weights.npy` (untuk Grad-CAM).
- Setiap versi model wajib memiliki `manifest.json`:

```json
{
  "modelId": "diabetes-tabular-lgbm",
  "version": "1.0.0",
  "condition": "diabetes",
  "modality": "tabular",
  "artifactFormat": "joblib",
  "artifactPath": "ml/registry/diabetes/tabular/1.0.0/model.joblib",
  "sha256": "<64-char-hex>",
  "trainingDataset": "pima-cdc-combined-v1",
  "randomSeed": 42,
  "inputSpec": {
    "requiredFeatures": ["age", "biologicalSex"],
    "optionalFeatures": ["bmi", "fastingBloodGlucose", "hba1c", "systolicBp"],
    "minFeatureCoverage": 0.35,
    "applyClahe": false,
    "imageSize": null
  },
  "calibration": {
    "method": "isotonic",
    "brierScore": 0.128,
    "ece": 0.034
  },
  "metrics": {
    "auroc": 0.864,
    "sensitivityAtScreeningThreshold": 0.882,
    "specificityAtScreeningThreshold": 0.745,
    "f1Score": 0.791
  },
  "thresholds": {
    "screeningPositive": 0.35,
    "highRisk": 0.60,
    "veryHighRisk": 0.80
  },
  "isActive": true,
  "createdAt": "2026-12-30T06:00:00.000Z"
}
```

---

## 5. Kontrak Late Fusion & Risk Scoring Engine

### 5.1 Tahap 1 — Fusi Intra-Kondisi (Per Kondisi Pemicu)
Untuk kondisi $c \in \{\text{diabetes}, \text{hypertension}, \text{cardio\_risk\_factors}\}$:
- Jika **hanya satu** modalitas $m$ yang berstatus `EXECUTED` pada kondisi $c$, maka probabilitas kondisi:
  $$P_c = p_{c,m}$$
- Jika **dua** modalitas (`tabular` dan `fundus_image`) berstatus `EXECUTED` pada kondisi $c$, digunakan **Weighted Logit Pooling** dengan penyesuaian reliabilitas:
  - Bobot dasar $(w_{\text{tab}}, w_{\text{img}})$:
    - `diabetes`: $(0.65, 0.35)$
    - `hypertension`: $(0.70, 0.30)$
  - Faktor reliabilitas:
    - $r_{\text{tab}} = \text{clip}(\text{featureCoverage}, 0.40, 1.00)$
    - $r_{\text{img}} = \text{clip}(\text{imageQualityScore}, 0.50, 1.00)$
  - Bobot ternormalisasi:
    $$\tilde{w}_m = \frac{w_m \cdot r_m}{\sum_{k \in \{\text{tab}, \text{img}\}} w_k \cdot r_k}$$
  - Probabilitas fusi:
    $$\text{logit}(p) = \ln\left(\frac{p}{1 - p}\right), \quad p' = \text{clip}(p_{c,m}, 10^{-4}, 1 - 10^{-4})$$
    $$P_c = \sigma\left(\sum_{m \in \{\text{tab}, \text{img}\}} \tilde{w}_m \cdot \text{logit}(p'_{c,m})\right)$$

### 5.2 Tahap 2 — Agregasi Inter-Kondisi ke `cardioRiskScore` (`0–100`)
- Bobot dasar tiap kondisi pemicu:
  - $W_{\text{hypertension}} = 0.38$
  - $W_{\text{diabetes}} = 0.32$
  - $W_{\text{cardio\_risk\_factors}} = 0.30$
- Misalkan $C_{\text{active}}$ adalah himpunan kondisi dengan hasil `EXECUTED` (misal pada mode `image_only`, `cardio_risk_factors` tidak berjalan sehingga $C_{\text{active}} = \{\text{diabetes}, \text{hypertension}\}$).
- Renormalisasi bobot dinamis:
  $$\tilde{W}_c = \frac{W_c}{\sum_{j \in C_{\text{active}}} W_j}$$
- Skor dasar:
  $$S_{\text{base}} = \sum_{c \in C_{\text{active}}} \tilde{W}_c \cdot P_c$$
- **Bonus Sinergi Komorbiditas ($\Delta_{\text{synergy}}$):** Misalkan $k_{\text{high}} = |\{c \in C_{\text{active}} : P_c \ge 0.60\}|$:
  - Jika $k_{\text{high}} \le 1$: $\Delta_{\text{synergy}} = 0.00$
  - Jika $k_{\text{high}} = 2$ (kondisi $a, b$): $\Delta_{\text{synergy}} = 0.08 \cdot \min(P_a, P_b)$
  - Jika $k_{\text{high}} \ge 3$: $\Delta_{\text{synergy}} = 0.14 \cdot \text{mean}(\{P_c : P_c \ge 0.60\})$
- Skor akhir sebelum eskalasi red-flag:
  $$\text{cardioRiskScore} = \text{round}\left(\text{clip}(S_{\text{base}} + \Delta_{\text{synergy}}, 0.0, 1.0) \times 100, 2\right)$$

### 5.3 Tahap 3 — Clinical Red-Flag Escalation (Aturan Keselamatan)
Apabila salah satu kondisi berikut terpenuhi pada input tabular:
1. `HYPERTENSIVE_CRISIS`: `systolicBp >= 180` atau `diastolicBp >= 120`
2. `ACUTE_CARDIOPULMONARY_SYMPTOMS`: `chestPain == "severe_acute"` atau (`chestPain == "moderate"` dan `shortnessOfBreath == "at_rest"`)
3. `SEVERE_HYPERGLYCEMIA`: `fastingBloodGlucose >= 300` atau `randomBloodGlucose >= 400`

Maka:
- $\text{cardioRiskScore} = \max(\text{cardioRiskScore}, 80.00)$
- `riskLevel` dipaksa menjadi `"CRITICAL"`
- Kode dan pesan darurat ditambahkan ke array `clinicalRedFlags`.

### 5.4 Pemetaan `cardioRiskScore` -> `riskLevel`
| Rentang `cardioRiskScore` | `riskLevel` | Interpretasi Skrining |
| :--- | :--- | :--- |
| `0.00` – `24.99` | `"LOW"` | Faktor risiko terdeteksi minimal; pertahankan gaya hidup sehat & cek berkala. |
| `25.00` – `49.99` | `"MODERATE"` | Terdapat faktor risiko awal; disarankan konsultasi rutin & perbaikan gaya hidup. |
| `50.00` – `74.99` | `"HIGH"` | Indikasi kuat kondisi pemicu kardiovaskular; jadwalkan pemeriksaan dokter segera. |
| `75.00` – `100.00` | `"CRITICAL"` | Risiko sangat tinggi atau red-flag klinis terdeteksi; segera cari evaluasi medis. |

### 5.5 Perhitungan `dataCompletenessScore` & `confidenceLevel`
- `tabularCompleteness`: rasio bobot fitur inti tabular yang terisi (`[0.0, 1.0]`).
- `imageQualityFactor`: `imageQualityScore` (`[0.0, 1.0]`) jika gambar valid, `0.0` jika tidak ada gambar.
- `confidenceScore`:
  - `multimodal`: `0.65 * tabularCompleteness + 0.35 * imageQualityFactor`
  - `tabular_only`: `0.75 * tabularCompleteness` (batas atas `0.75`)
  - `image_only`: `0.55 * imageQualityFactor` (batas atas `0.55`)
- Pemetaan `confidenceLevel`:
  - `confidenceScore < 0.50` -> `"LOW"`
  - `0.50 <= confidenceScore < 0.80` -> `"MEDIUM"`
  - `confidenceScore >= 0.80` -> `"HIGH"`

### 5.6 Contoh Worked-Out Skenario
1. **`tabular_only`:** `P_diabetes = 0.70`, `P_hypertension = 0.65`, `P_cardio = 0.50`. $S_{\text{base}} = 0.38(0.65) + 0.32(0.70) + 0.30(0.50) = 0.621$. Karena $k_{\text{high}} = 2$, $\Delta = 0.08 \times 0.65 = 0.052$. `cardioRiskScore = 67.30` (`HIGH`).
2. **`image_only`:** Hanya fundus retina diunggah (`imageQualityScore = 0.88`). `P_diabetes_img = 0.42`, `P_hypertension_img = 0.31`, `cardio_risk_factors = SKIPPED_NO_MODALITY`. Renormalisasi bobot: $\tilde{W}_{\text{htn}} = 0.38/0.70 = 0.5429$, $\tilde{W}_{\text{dm}} = 0.32/0.70 = 0.4571$. $S_{\text{base}} = 0.5429(0.31) + 0.4571(0.42) = 0.3603$. `cardioRiskScore = 36.03` (`MODERATE`), `confidenceScore = 0.484` (`LOW`).
3. **`multimodal`:** Gabungan form + fundus retina dengan kedua modalitas aktif pada `diabetes` & `hypertension`; menghasilkan skor fusi logit intra-kondisi lalu diagregasikan ke `cardioRiskScore` dengan `confidenceLevel` hingga `HIGH`.

---

## 6. Kontrak REST API (`/api/v1`)

Setiap respons API skrining dan riwayat **wajib** menyertakan field `activeModalities`, `explainability`, dan `medicalDisclaimer` dengan kode `"SCREENING_NOT_DIAGNOSIS_V1"`.

### 6.1 `GET /api/v1/health`
Response `200 OK`:
```json
{
  "status": "ok",
  "service": "vasculens-api",
  "version": "1.0.0",
  "database": "connected",
  "storage": "local",
  "activeModelsCount": 6,
  "timestamp": "2026-12-30T06:25:00.000Z"
}
```

### 6.2 `GET /api/v1/models`
Response `200 OK` mengembalikan daftar model aktif dari `model_registry` (beserta `condition`, `modality`, `version`, `metrics`, `thresholds`, `isActive`).

### 6.3 `POST /api/v1/screenings`
- **Content-Type:** `multipart/form-data`
- **Form Parts:**
  - `payload` (opsional, string JSON sesuai `TabularScreeningInput`)
  - `fundusImage` (opsional, file biner JPEG/PNG maks `10 MB`)
  - *Constraint:* Minimal salah satu dari `payload` atau `fundusImage` wajib dikirim.
- **Response `201 Created`:**

```json
{
  "screeningId": "7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60",
  "createdAt": "2026-12-30T06:30:00.000Z",
  "screeningMode": "multimodal",
  "activeModalities": ["tabular", "fundus_image"],
  "cardioRiskScore": 64.85,
  "riskLevel": "HIGH",
  "confidenceScore": 0.842,
  "confidenceLevel": "HIGH",
  "dataCompletenessScore": 0.88,
  "clinicalRedFlags": [],
  "conditions": [
    {
      "condition": "diabetes",
      "status": "EXECUTED",
      "probability": 0.662,
      "label": "HIGH",
      "inferenceModality": "fused",
      "modalityScores": {
        "tabular": 0.684,
        "fundusImage": 0.615
      }
    }
  ],
  "explainability": {
    "tabularTopFactors": [
      {
        "condition": "diabetes",
        "feature": "hba1c",
        "displayName": "HbA1c (%)",
        "value": 6.8,
        "impact": 0.241,
        "direction": "INCREASE_RISK"
      }
    ],
    "visualOverlays": [
      {
        "condition": "diabetes",
        "assetKey": "screenings/2026/12/7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60/gradcam-diabetes.png",
        "assetUrl": "/api/v1/assets/screenings%2F2026%2F12%2F7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60%2Fgradcam-diabetes.png",
        "description": "Area mikrovaskular retina dengan kontribusi aktivasi tertinggi."
      }
    ]
  },
  "assets": {
    "fundusSanitizedUrl": "/api/v1/assets/screenings%2F2026%2F12%2F7d9c2b3a-4e1f-4c8d-9a12-1b2c3d4e5f60%2Ffundus-sanitized.jpg"
  },
  "medicalDisclaimer": {
    "code": "SCREENING_NOT_DIAGNOSIS_V1",
    "text": "Hasil VascuLens merupakan estimasi skrining awal berbasis Machine Learning untuk tujuan edukasi, bukan diagnosis medis dan bukan pengganti konsultasi dokter."
  }
}
```

### 6.4 `GET /api/v1/screenings`
- **Query Params:** `page` (default `1`), `pageSize` (default `20`, maks `100`), `riskLevel` (opsional), `screeningMode` (opsional), `sessionToken` (opsional).
- **Response `200 OK`:** Mengembalikan `items` (ringkasan tiap skrining termasuk `activeModalities`, `cardioRiskScore`, `riskLevel`, `confidenceLevel`, `createdAt`), `pagination` (`page`, `pageSize`, `totalItems`, `totalPages`), dan `medicalDisclaimer`.

### 6.5 `GET /api/v1/screenings/{id}`
- Mengembalikan detail lengkap skrining dengan struktur identik `POST /api/v1/screenings` (termasuk `explainability`, `activeModalities`, `conditions`, `medicalDisclaimer`). Mengembalikan `404` `SCREENING_NOT_FOUND` jika UUID tidak ditemukan.

### 6.6 `GET /api/v1/assets/{assetKey}`
- Mengembalikan stream gambar tersanitasi atau overlay Grad-CAM dengan header keamanan `X-Content-Type-Options: nosniff` dan `Cache-Control: private, max-age=3600` (atau `302` signed URL saat `S3StorageService` diaktifkan).
- **Validasi Key:** `assetKey` wajib lolos regex `^screenings/[0-9]{4}/[0-9]{2}/[0-9a-f-]{36}/[a-z0-9-]+\.(jpg|png)$`. Segala bentuk `..`, backslash, atau null-byte wajib ditolak dengan `400` `INVALID_ASSET_KEY`.

### 6.7 Standard Error Envelope (`4xx` / `5xx`)
```json
{
  "error": {
    "code": "IMAGE_QUALITY_BLURRY",
    "message": "Foto fundus retina terlalu buram untuk dianalisis dengan akurat. Silakan unggah foto yang lebih fokus atau lanjutkan tanpa gambar.",
    "details": {
      "blurScore": 21.4,
      "minRequiredBlurScore": 45.0
    },
    "requestId": "req-91a2b3c4",
    "timestamp": "2026-12-30T06:31:00.000Z"
  },
  "medicalDisclaimer": {
    "code": "SCREENING_NOT_DIAGNOSIS_V1",
    "text": "Hasil VascuLens merupakan estimasi skrining awal berbasis Machine Learning untuk tujuan edukasi, bukan diagnosis medis dan bukan pengganti konsultasi dokter."
  }
}
```

Kode error standar: `VALIDATION_ERROR` (`422`), `MISSING_INPUT_MODALITIES` (`422`), `INVALID_IMAGE_FORMAT` (`422`), `IMAGE_TOO_LARGE` (`413`), `IMAGE_RESOLUTION_TOO_LOW` (`422`), `IMAGE_RESOLUTION_TOO_HIGH` (`422`), `INVALID_IMAGE_ASPECT_RATIO` (`422`), `IMAGE_QUALITY_BLURRY` (`422`), `IMAGE_QUALITY_EXPOSURE` (`422`), `IMAGE_OOD_NOT_FUNDUS` (`422`), `SCREENING_NOT_FOUND` (`404`), `INVALID_ASSET_KEY` (`400`), `ASSET_NOT_FOUND` (`404`), `MODEL_UNAVAILABLE` (`503`), `INTERNAL_SERVER_ERROR` (`500`).

---

## 7. Skema Database PostgreSQL 16 (DDL Lengkap)

**Aturan Keras:** Dilarang menyimpan binary gambar (`BYTEA`/BLOB) di PostgreSQL. Semua file gambar disimpan melalui `StorageService` dan hanya direferensikan melalui `storage_key` di tabel `media_assets`.

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. Registry Model ML
CREATE TABLE model_registry (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id VARCHAR(100) NOT NULL,
    version VARCHAR(32) NOT NULL,
    condition VARCHAR(64) NOT NULL,
    modality VARCHAR(32) NOT NULL CHECK (modality IN ('tabular', 'fundus_image', 'ood_gate', 'ecg_image', 'cxr_image')),
    artifact_format VARCHAR(16) NOT NULL CHECK (artifact_format IN ('onnx', 'joblib')),
    artifact_storage_key TEXT NOT NULL,
    sha256 CHAR(64) NOT NULL,
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    thresholds JSONB NOT NULL DEFAULT '{}'::jsonb,
    input_spec JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (model_id, version)
);

-- Hanya boleh ada 1 model aktif per kombinasi (condition, modality)
CREATE UNIQUE INDEX uq_model_registry_active_slot
    ON model_registry (condition, modality)
    WHERE is_active = TRUE;

-- 2. Sesi & Hasil Agregasi Skrining
CREATE TABLE screenings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_token VARCHAR(64),
    screening_mode VARCHAR(24) NOT NULL CHECK (screening_mode IN ('tabular_only', 'image_only', 'multimodal')),
    active_modalities JSONB NOT NULL,
    tabular_input JSONB,
    cardio_risk_score NUMERIC(5,2) NOT NULL CHECK (cardio_risk_score >= 0.00 AND cardio_risk_score <= 100.00),
    risk_level VARCHAR(16) NOT NULL CHECK (risk_level IN ('LOW', 'MODERATE', 'HIGH', 'CRITICAL')),
    confidence_score NUMERIC(4,3) NOT NULL CHECK (confidence_score >= 0.000 AND confidence_score <= 1.000),
    confidence_level VARCHAR(16) NOT NULL CHECK (confidence_level IN ('LOW', 'MEDIUM', 'HIGH')),
    data_completeness_score NUMERIC(4,3) NOT NULL CHECK (data_completeness_score >= 0.000 AND data_completeness_score <= 1.000),
    clinical_red_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
    explainability_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    fusion_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    disclaimer_code VARCHAR(64) NOT NULL DEFAULT 'SCREENING_NOT_DIAGNOSIS_V1',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_screenings_created_at ON screenings (created_at DESC);
CREATE INDEX idx_screenings_risk_level ON screenings (risk_level);
CREATE INDEX idx_screenings_session_token ON screenings (session_token) WHERE session_token IS NOT NULL;
CREATE INDEX idx_screenings_active_modalities_gin ON screenings USING GIN (active_modalities);

-- 3. Rincian Output Per Kondisi Pemicu
CREATE TABLE screening_conditions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    screening_id UUID NOT NULL REFERENCES screenings(id) ON DELETE CASCADE,
    condition VARCHAR(64) NOT NULL,
    inference_modality VARCHAR(32) NOT NULL CHECK (inference_modality IN ('tabular', 'fundus_image', 'fused')),
    status VARCHAR(32) NOT NULL CHECK (status IN ('EXECUTED', 'SKIPPED_NO_MODALITY', 'SKIPPED_INSUFFICIENT_DATA', 'FAILED')),
    probability NUMERIC(5,4) CHECK (probability >= 0.0000 AND probability <= 1.0000),
    label VARCHAR(16) CHECK (label IN ('LOW', 'MODERATE', 'HIGH', 'VERY_HIGH')),
    feature_coverage NUMERIC(4,3),
    modality_scores JSONB NOT NULL DEFAULT '{}'::jsonb,
    model_id VARCHAR(100),
    model_version VARCHAR(32),
    explanation JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (screening_id, condition)
);

CREATE INDEX idx_screening_conditions_screening_id ON screening_conditions (screening_id);
CREATE INDEX idx_screening_conditions_explanation_gin ON screening_conditions USING GIN (explanation);

-- 4. Metadata Aset Gambar & Overlay (Tanpa BLOB)
CREATE TABLE media_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    screening_id UUID NOT NULL REFERENCES screenings(id) ON DELETE CASCADE,
    asset_type VARCHAR(32) NOT NULL CHECK (asset_type IN ('FUNDUS_RAW_SANITIZED', 'GRADCAM_OVERLAY')),
    condition VARCHAR(64),
    storage_backend VARCHAR(16) NOT NULL CHECK (storage_backend IN ('local', 's3')),
    storage_key TEXT NOT NULL UNIQUE,
    mime_type VARCHAR(32) NOT NULL CHECK (mime_type IN ('image/jpeg', 'image/png')),
    byte_size BIGINT NOT NULL CHECK (byte_size > 0),
    sha256 CHAR(64) NOT NULL,
    width_px INTEGER NOT NULL CHECK (width_px > 0),
    height_px INTEGER NOT NULL CHECK (height_px > 0),
    quality_metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    exif_stripped BOOLEAN NOT NULL DEFAULT TRUE CHECK (exif_stripped = TRUE),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_media_assets_screening_id ON media_assets (screening_id);
```
