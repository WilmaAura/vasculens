import type { Metadata } from "next";
import type { ReactNode } from "react";
import { MedicalDisclaimerBanner } from "@/components/MedicalDisclaimerBanner";
import "./globals.css";

export const metadata: Metadata = {
  title: "VascuLens — Skrining Awal Risiko Penyakit Jantung Multimodal",
  description:
    "Sistem skrining awal risiko kardiovaskular berbasis data klinis tabular dan foto fundus retina.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  return (
    <html lang="id">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <MedicalDisclaimerBanner />
        <main className="mx-auto max-w-5xl px-4 py-10">{children}</main>
      </body>
    </html>
  );
}
