# 04: Script per Beat

**What to build:** Node `script` menulis narasi Episode yang terikat pada outline yang disetujui: setiap Beat menghasilkan satu segmen berisi narasi dan teks layar. Segmen tidak boleh mengarang Beat baru, dan node harus bisa menerima catatan perbaikan dari QA sebagai masukan ketika nanti diminta menulis ulang.

**Blocked by:** 03

**Status:** ready-for-agent

- [ ] Jumlah segmen sama dengan jumlah Beat pada outline yang disetujui, dan setiap segmen menunjuk Beat-nya
- [ ] Setiap segmen memuat narasi dan teks layar
- [ ] Node memakai tier model strong
- [ ] Node menerima catatan perbaikan sebagai masukan opsional dan memakainya saat dipanggil ulang
- [ ] Struktur masukan dan keluaran node dipatok di tipe, sehingga test memeriksa isi state, bukan bentuk teks bebas
- [ ] Test berjalan dengan model palsu tanpa jaringan

