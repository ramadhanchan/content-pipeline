# 04: Script per Beat

**What to build:** Node `script` menulis narasi Episode yang terikat pada outline yang disetujui: setiap Beat menghasilkan satu segmen berisi narasi dan teks layar. Segmen tidak boleh mengarang Beat baru, dan node harus bisa menerima catatan perbaikan dari manusia sebagai masukan ketika outline diedit sebelum disetujui.

**Blocked by:** 03

**Status:** done

- [x] Jumlah segmen sama dengan jumlah Beat pada outline yang disetujui, dan setiap segmen menunjuk Beat-nya
- [x] Setiap segmen memuat narasi dan teks layar
- [x] Node memakai tier model strong
- [x] Node menerima catatan perbaikan sebagai masukan opsional dan memakainya saat dipanggil ulang
- [x] Struktur masukan dan keluaran node dipatok di tipe, sehingga test memeriksa isi state, bukan bentuk teks bebas
- [x] Test berjalan dengan model palsu tanpa jaringan
