export default function HomePage() {
  return (
    <section className="space-y-6 rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
      <div className="space-y-2">
        <span className="inline-flex items-center rounded-full bg-teal-50 px-3 py-1 text-xs font-medium text-teal-800">
          VascuLens • Fase 0 Foundation
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">
          Skrining Awal Risiko Penyakit Jantung Berbasis Multimodal ML
        </h1>
        <p className="max-w-2xl text-base leading-relaxed text-slate-600">
          VascuLens menggabungkan data klinis tabular dan foto fundus retina
          opsional melalui Late Fusion Risk Aggregation Engine untuk mendeteksi
          faktor pemicu kardiovaskular secara modular dan transparan.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 p-4">
          <h2 className="font-semibold text-slate-900">1. Fleksibel</h2>
          <p className="mt-1 text-sm text-slate-600">
            Mendukung mode form saja, foto fundus saja, maupun gabungan
            keduanya.
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 p-4">
          <h2 className="font-semibold text-slate-900">2. Precursor-First</h2>
          <p className="mt-1 text-sm text-slate-600">
            Mendeteksi diabetes, hipertensi, dan faktor risiko kardiovaskular
            pendukung.
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 p-4">
          <h2 className="font-semibold text-slate-900">3. Explainable</h2>
          <p className="mt-1 text-sm text-slate-600">
            Menyediakan kontribusi faktor SHAP dan visualisasi heatmap Grad-CAM.
          </p>
        </div>
      </div>
    </section>
  );
}
