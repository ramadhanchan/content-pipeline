# 05: Hook, Cover, SEO, dan cek deterministik

**What to build:** Tiga node generasi melengkapi Paket: `hooks` menghasilkan tiga varian pembuka, `cover` menghasilkan prompt visual beserta teks overlay pendek, `seo` menghasilkan judul, caption, dan hashtag. Bersamaan dengan itu masuk cek deterministik yang mengukur panjang caption, jumlah hashtag, jumlah Beat, dan total durasi; hasil cek menjadi masalah blocking di state, bukan angka yang dipercayakan ke model.

**Blocked by:** 04

**Status:** ready-for-agent

- [ ] Tiga varian hook tersimpan di state
- [ ] Cover berisi prompt visual dan teks overlay dengan batas kata yang ditegakkan kode, bukan hanya prompt
- [ ] SEO berisi judul, caption, dan hashtag
- [ ] Cek deterministik murni: nilai masuk, nilai keluar, tanpa model dan tanpa IO
- [ ] Caption kelewat panjang, hashtag berlebih, atau durasi di luar rentang menghasilkan masalah blocking yang terlihat di state
- [ ] Test unit untuk cek, test graph untuk ketiga node; semuanya tanpa jaringan

