# 08: Publish lewat persetujuan manusia

**What to build:** Langkah terakhir adalah satu tool berdampak yang hanya berjalan setelah manusia menyetujuinya. Node `publish` memakai harness agent kecil dengan persetujuan di tingkat tool: approve mengeksekusi sekali, edit mengeksekusi argumen hasil review setelah validasi ulang, reject tidak mengeksekusi apa pun. Tool publish terkurung di dalam workspace Thread, idempoten per Thread, dan tidak menyentuh jaringan. `resume` menolak Thread yang sudah berstatus terminal. README dan contoh alur memakai data dummy ikut diselesaikan di ticket ini.

**Blocked by:** 07

**Status:** ready-for-agent

- [ ] Approve mengeksekusi tool publish tepat sekali dan hasilnya tercatat di state
- [ ] Edit menjalankan argumen hasil review, dan payload hasil edit tetap divalidasi di dalam tool
- [ ] Reject tidak menulis apa pun dan Episode berakhir dengan status `publish_rejected`
- [ ] Tool publish tidak menerima path dari model, hanya menulis di workspace Thread, dan tidak membuka jaringan
- [ ] Memanggil publish kedua kali untuk Thread yang sama tidak menulis ulang
- [ ] `resume` pada Thread berstatus terminal tidak memanggil graph dan keluar dengan kode 0
- [ ] README menjelaskan instalasi, cara menjalankan, dan cara mengganti kredensial/model; contoh memakai topik netral dan berkas dummy

