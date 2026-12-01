# 09: Smoke test ke API DeepSeek asli

**What to build:** Membuktikan bahwa node terstruktur benar-benar bekerja terhadap API asli, bukan hanya terhadap model palsu. Ticket ini dijalankan manusia karena memerlukan kredensial dan membakar kredit; hasilnya dicatat sebagai keputusan implementasi, bukan kode test otomatis.

**Blocked by:** 05

**Status:** needs-human

- [ ] Setiap node terstruktur dijalankan sekali terhadap API asli dan menghasilkan keluaran yang lolos validasi tipe
- [ ] Metode structured output yang bekerja dicatat; bila metode pertama tidak didukung provider, metode pengganti yang dipakai dicatat
- [ ] Perilaku thinking mode dicatat, termasuk apakah mematikannya untuk tier murah benar-benar berpengaruh
- [ ] Temuan yang mengubah keputusan implementasi dikembalikan ke spec, bukan dibiarkan di kepala

