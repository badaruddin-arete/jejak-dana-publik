"""Lembar gaya laporan HTML (mode terang dan gelap)."""

GAYA = """
:root {
  color-scheme: light dark;
  --kertas: #fbf8f3;
  --permukaan: #ffffff;
  --tinta: #1b1a17;
  --tinta-2: #5c574f;
  --tinta-3: #8a8378;
  --garis: #e7e1d7;
  --aksen: #ff8787;
  --aksen-teks: #a63a2b;
  --aksen-latar: #fdebe6;
  --sedang-teks: #7a4d00;
  --sedang-latar: #fbefd6;
  --seri-1: #257de0;
  --serif: "Charter", "Bitstream Charter", "Iowan Old Style", "Sitka Text", Georgia, serif;
  --sans: "Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --mono: ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root {
    --kertas: #161513;
    --permukaan: #1f1d1a;
    --tinta: #ede8e0;
    --tinta-2: #b5ada1;
    --tinta-3: #8d857a;
    --garis: #34312c;
    --aksen-teks: #ff9d94;
    --aksen-latar: #3a2320;
    --sedang-teks: #f2c46d;
    --sedang-latar: #33291a;
    --seri-1: #338ced;
  }
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0; background: var(--kertas); color: var(--tinta);
  font: 16px/1.6 var(--sans); font-feature-settings: "tnum" 1, "cv11" 1;
}
.wadah { max-width: 1080px; margin: 0 auto; padding: 0 24px; }
a { color: var(--aksen-teks); text-underline-offset: 2px; }
a:focus-visible, summary:focus-visible, .titik-data:focus-visible {
  outline: 2px solid var(--seri-1); outline-offset: 2px; border-radius: 4px;
}
code { font: 0.9em var(--mono); }
h1, h2 { font-family: var(--serif); font-weight: 600; letter-spacing: -0.01em; }
h1 { font-size: clamp(2.2rem, 5vw, 3.4rem); line-height: 1.05; margin: 0.2em 0 0.3em; }
h2 { font-size: 1.6rem; line-height: 1.2; margin: 0 0 0.4em; }

.kepala { border-bottom: 1px solid var(--garis); padding: 56px 0 40px; }
.alis {
  margin: 0; font-size: 0.78rem; font-weight: 600; letter-spacing: 0.12em;
  text-transform: uppercase; color: var(--aksen-teks);
  display: flex; align-items: center; gap: 12px;
}
.alis::before { content: ""; width: 28px; height: 2px; background: var(--aksen); }
.lede { max-width: 62ch; font-size: 1.15rem; color: var(--tinta-2); margin: 0 0 16px; }
.meta { margin: 0; font-size: 0.85rem; color: var(--tinta-3); }

main section { padding: 48px 0 8px; }
.pengantar { max-width: 72ch; color: var(--tinta-2); margin: 0 0 24px; }
.peringatan {
  margin: 32px 0 0; padding: 16px 20px; border-left: 3px solid var(--aksen);
  background: var(--aksen-latar); border-radius: 0 8px 8px 0; font-size: 0.95rem;
}

.kartu-baris {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px;
  padding-top: 32px !important;
}
.kartu { background: var(--permukaan); border: 1px solid var(--garis); border-radius: 12px; padding: 20px; }
.kartu p { margin: 0; }
.kartu-angka { font-family: var(--serif); font-size: 2.4rem; line-height: 1.1; }
.kartu-label { font-weight: 600; margin-top: 6px !important; }
.kartu-catatan { font-size: 0.85rem; color: var(--tinta-3); }

.legenda { display: flex; gap: 20px; font-size: 0.85rem; color: var(--tinta-2); margin-bottom: 12px; }
.legenda span { display: inline-flex; align-items: center; gap: 8px; }
.kunci-batang { width: 12px; height: 12px; border-radius: 3px; background: var(--seri-1); }
.kunci-acuan { width: 18px; border-top: 1.5px dashed var(--tinta-2); }
.panel-baris { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }
.panel { margin: 0; background: var(--permukaan); border: 1px solid var(--garis); border-radius: 12px; padding: 16px; }
.panel figcaption { font-weight: 600; font-size: 0.92rem; margin-bottom: 8px; }
.panel-catatan { margin: 8px 0 0; font-size: 0.82rem; color: var(--tinta-3); }
.grafik { width: 100%; height: auto; display: block; }
.grafik .kisi { stroke: var(--garis); stroke-width: 1; }
.grafik .dasar { stroke: var(--tinta-3); stroke-width: 1; }
.grafik .sumbu { fill: var(--tinta-3); font: 10.5px var(--sans); }
.grafik .batang { fill: var(--seri-1); }
.grafik .acuan { stroke: var(--tinta-2); stroke-width: 1.5; stroke-dasharray: 6 4; }
.grafik .sasaran { fill: transparent; }
.grafik .titik-data:hover .sasaran, .grafik .titik-data:focus .sasaran { fill: var(--garis); opacity: 0.5; }

details { margin-top: 20px; }
summary { cursor: pointer; color: var(--tinta-2); font-weight: 600; font-size: 0.92rem; }
.gulir { overflow-x: auto; margin-top: 12px; border: 1px solid var(--garis); border-radius: 12px; background: var(--permukaan); }
table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
th, td { padding: 10px 14px; text-align: right; border-bottom: 1px solid var(--garis); white-space: nowrap; }
th:first-child, td.indikator, td:nth-child(2) { text-align: left; }
thead th { font-size: 0.76rem; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: var(--tinta-3); }
tbody th { font-weight: 500; font-family: var(--mono); font-size: 0.85rem; }
tbody tr:last-child > * { border-bottom: 0; }
td.indikator { white-space: normal; min-width: 220px; color: var(--tinta-2); }
.padat th, .padat td { padding: 8px 12px; }
.label {
  display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 0.78rem;
  font-weight: 600; background: var(--garis); color: var(--tinta-2);
}
.label-tinggi { background: var(--aksen-latar); color: var(--aksen-teks); }
.label-sedang { background: var(--sedang-latar); color: var(--sedang-teks); }

.rujukan { padding-left: 20px; color: var(--tinta-2); font-size: 0.92rem; }
.rujukan li { margin-bottom: 8px; }
.kaki { margin-top: 56px; border-top: 1px solid var(--garis); padding: 24px 0 40px; font-size: 0.85rem; color: var(--tinta-3); }
@media print { .peringatan { break-inside: avoid; } details { display: block; } }
"""
