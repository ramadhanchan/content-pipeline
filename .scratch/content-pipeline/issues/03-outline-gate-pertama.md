# 03: Outline dan Gate pertama

**What to build:** Setelah riset, pipeline mengusulkan angle dan outline kepada manusia dan berhenti di **Gate** pertama. Pengguna menjawab lewat CLI: approve melanjutkan, edit mengembalikan ke penyusunan outline dengan catatan perbaikan (maksimal dua putaran, setelah itu edit tidak ditawarkan lagi), reject mengakhiri Episode tanpa artefak dan tanpa efek samping. Tidur di antara gate lalu melanjutkan tetap berjalan karena keputusan disimpan sebagai checkpoint.

**Catatan implementasi:** riwayat catatan perbaikan disimpan di `gate1.feedback`. Node `script` yang dikerjakan di ticket 04 membaca riwayat itu, sehingga approve meneruskan ke penulisan script.

**Blocked by:** 02

**Status:** done

- [x] Gate menyodorkan angle, outline, dan daftar keputusan yang diizinkan
- [x] Approve melanjutkan ke penulisan script; reject mengakhiri dengan status `rejected` dan tidak menghasilkan artefak apa pun
- [x] Edit mengembalikan ke penyusunan outline dengan catatan perbaikan; setelah dua edit, gate hanya menawarkan approve/reject
- [x] Resume setelah proses berhenti melanjutkan dari Gate, bukan mengulang riset
- [x] Node Gate tidak menulis file sebelum jeda, dan satu keputusan tidak menaikkan hitungan edit dua kali karena replay saat resume
- [x] Test mencakup approve, reject, dan batas edit; semuanya lewat seam aplikasi
