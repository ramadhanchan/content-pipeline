# 06: QA sebagai Deep Agent dan rute retry

**What to build:** Node `qa` memeriksa satu Episode utuh — konsistensi antar artefak, klaim faktual terhadap hasil riset, dan kesesuaian dengan Brand voice — lalu mengembalikan laporan yang membedakan masalah blocking dari saran. Ia boleh mendelegasikan verifikasi klaim ke `fact_checker` dan perbaikan gaya ke `style_editor`. Kode, bukan model, yang menentukan rute: ada blocking dan retry belum terpakai → tulis ulang script sekali; ada blocking dan retry habis → Episode berhenti dengan status `needs_revision`; tidak ada blocking → lanjut, dengan revisi gaya diterapkan sebagai penggantian Beat tanpa memicu rute ulang.

**Blocked by:** 05

**Status:** ready-for-agent

- [ ] Laporan QA memisahkan masalah blocking dari saran dan memuat revisi gaya per Beat
- [ ] `fact_checker` dan `style_editor` tersedia sebagai subagent di node ini dan benar-benar dipakai dalam test
- [ ] Revisi gaya menggantikan Beat terkait tanpa memutar ulang penulisan script
- [ ] Blocking memicu penulisan ulang script tepat satu kali; blocking setelah retry menghasilkan status `needs_revision`
- [ ] Rute diputuskan kode; laporan model tidak bisa langsung menentukan status akhir
- [ ] Test mencakup jalur lulus, jalur retry, dan jalur retry habis; publish tidak pernah terpanggil di jalur gagal

