import { MEDICAL_DISCLAIMER_TEXT } from "@/types";

export function MedicalDisclaimerBanner() {
  return (
    <aside
      role="note"
      aria-label="Disclaimer Medis"
      className="border-b border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950"
    >
      <div className="mx-auto flex max-w-5xl items-start gap-2">
        <span className="mt-0.5 inline-block rounded bg-amber-200 px-1.5 py-0.5 text-xs font-semibold uppercase tracking-wide text-amber-900">
          Edukasi &amp; Skrining Awal
        </span>
        <p className="leading-relaxed">{MEDICAL_DISCLAIMER_TEXT}</p>
      </div>
    </aside>
  );
}
