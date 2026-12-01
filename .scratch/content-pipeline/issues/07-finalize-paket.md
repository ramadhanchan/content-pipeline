# 07: Finalize — Paket yang bisa dibaca manusia

**What to build:** Sebelum Gate publish, Paket nyata harus bisa dibaca. Node `finalize` menggabungkan revisi gaya ke dalam script, menormalkan seluruh artefak menjadi satu berkas markdown per Episode di dalam workspace Thread, dan menandai status menjadi menunggu publish. Ekspor juga terjadi pada Episode yang berhenti karena `needs_revision`, sehingga pekerjaan tidak hilang.

**Blocked by:** 06

**Status:** ready-for-agent

- [ ] Paket tertulis sebagai satu berkas markdown yang memuat script per Beat, varian hook, cover, dan caption beserta hashtag
- [ ] Ekspor idempoten: menjalankan ulang tidak menghasilkan berkas ganda atau isi berbeda untuk state yang sama
- [ ] Status menjadi menunggu publish pada jalur lulus, dan tetap diekspor pada jalur `needs_revision`
- [ ] Ekspor dilakukan kode, bukan oleh model, dan tidak menerima path dari model
- [ ] Test memeriksa isi berkas hasil ekspor, bukan sekadar keberadaannya

