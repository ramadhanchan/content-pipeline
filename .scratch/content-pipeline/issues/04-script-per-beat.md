# 04: Script per Beat

**What to build:** Node `script` menulis narasi Episode yang terikat pada outline yang disetujui: setiap Beat menghasilkan satu segmen berisi narasi dan teks layar. Segmen tidak boleh mengarang Beat baru, dan node harus bisa menerima catatan perbaikan dari QA sebagai masukan ketika nanti diminta menulis ulang.

**Catatan implementasi:** satu unit script per Beat, dengan kontrak JSON `{"script": [{beat, vo, on_screen}]}`. Saat ini umpan balik yang masuk ke prompt berasal dari `gate1.feedback` (manusia mengedit outline sebelum approve). Jalur "dipanggil ulang dengan laporan QA" baru dieksekusi penuh di ticket 06; node hanya perlu menambah satu sumber umpan balik di sana. Setelah script, graph berakhir dengan `status: running` karena rantai berikutnya (hook/cover/seo) baru ada di ticket 05.

**Blocked by:** 03

**Status:** done

- [x] Jumlah unit script sama dengan jumlah Beat pada outline yang disetujui, dan setiap unit menunjuk Beat-nya
- [x] Setiap unit memuat narasi dan teks layar
- [x] Node memakai tier model strong
- [x] Node menerima catatan perbaikan sebagai masukan opsional dan memakainya saat dipanggil ulang
- [x] Struktur masukan dan keluaran node dipatok di tipe, sehingga test memeriksa isi state, bukan bentuk teks bebas
- [x] Test berjalan dengan model palsu tanpa jaringan
