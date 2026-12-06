# Content Pipeline

Alur produksi konten short-form (niche AI tools & tutorial) yang dijalankan sebagai graph: satu **Episode** = satu **Thread** = satu run.

## Language

**Episode**:
Satu unit konten short-form lengkap (script, hook, caption, cover) yang diproduksi oleh satu pipeline run.
_Avoid_: Video, item, post, piece

**Thread**:
Identitas satu run pipeline untuk satu **Episode**; checkpoint dan posisi **Gate** disimpan per **Thread** sehingga run bisa dilanjutkan setelah jeda.
_Avoid_: Session, conversation, job

**Gate**:
Titik jeda eksplisit di dalam pipeline yang menunggu keputusan manusia (approve, edit, reject) sebelum tahap berikutnya boleh berjalan.
_Avoid_: Review, checkpoint, breakpoint

**Brand voice**:
Pedoman gaya penulisan yang berlaku lintas **Episode** dan tidak ikut berubah saat satu **Episode** diedit.
_Avoid_: Tone of voice, style guide, persona

**Brief**:
Masukan awal seorang **Episode** berisi topik dan bahan pendukung yang dibawa manusia ke pipeline.
_Avoid_: Prompt, request, input

**Episode context**:
Rakitan section bernama (Brief, riset, klaim, angle, Beat, Script, temuan QA) yang diberikan ke model pada satu tahap pipeline.
_Avoid_: Konteks, input model, prompt gabungan

**Beat**:
Satu unit struktur **Episode** dengan durasi target dan tujuan naratif, misalnya pembuka, setup, isi, ajakan.
_Avoid_: Scene, segmen, bagian

**Script**:
Naskah seorang **Episode** yang memecah setiap **Beat** menjadi narasi dan teks layar.
_Avoid_: Segmen, naskah, bagian

**Claim**:
Satu pernyataan faktual di dalam **Episode** beserta derajat dukungannya: didukung, perlu verifikasi, atau bertentangan.
_Avoid_: Fakta, asumsi, poin

**Cover**:
Gambar sampul seorang **Episode** beserta teks overlay pendek yang menyertainya.
_Avoid_: Thumbnail, banner, poster

**Paket**:
Kumpulan artefak satu **Episode** yang siap ditinjau dan dipublikasikan.
_Avoid_: Output, hasil, bundle

