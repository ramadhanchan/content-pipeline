# 05: Hook, Cover, SEO, dan cek deterministik

**What to build:** Tiga node generasi melengkapi Paket: `hooks` menghasilkan tiga varian pembuka, `cover` menghasilkan prompt visual beserta teks overlay pendek, `seo` menghasilkan judul, caption, dan hashtag. Bersamaan dengan itu masuk cek deterministik yang mengukur panjang caption, jumlah hashtag, dan total durasi; hasil cek menjadi masalah blocking di state, bukan angka yang dipercayakan ke model.

**Catatan implementasi:** cek deterministik dijalankan node `checks` sendiri (kode murni, tanpa model) setelah `seo`, sehingga masalah blocking sudah terlihat di state sebelum node QA lahir di ticket 06. Batas overlay cover ditegakkan parser (lebih dari lima kata = jawaban ditolak), sedangkan panjang caption, jumlah hashtag, dan durasi dilaporkan sebagai blocking agar bisa dibaca manusia. Batas yang dipakai: caption 300 karakter, 5 hashtag, durasi 30-60 detik.

**Blocked by:** 04

**Status:** done

- [x] Tiga varian hook tersimpan di state
- [x] Cover berisi prompt visual dan teks overlay dengan batas kata yang ditegakkan kode, bukan hanya prompt
- [x] SEO berisi judul, caption, dan hashtag
- [x] Cek deterministik murni: nilai masuk, nilai keluar, tanpa model dan tanpa IO
- [x] Caption kelewat panjang, hashtag berlebih, atau durasi di luar rentang menghasilkan masalah blocking yang terlihat di state
- [x] Test unit untuk cek, test graph untuk ketiga node; semuanya tanpa jaringan
