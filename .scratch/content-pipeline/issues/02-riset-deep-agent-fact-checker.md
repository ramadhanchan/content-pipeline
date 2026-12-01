# 02: Riset sebagai Deep Agent dengan `fact_checker`

**What to build:** Node `research` menerima Brief lalu menghasilkan catatan riset dan daftar Claim. Node ini berjalan sebagai Deep Agent: ia memutuskan apa yang perlu diperiksa, membaca Brief lewat tool sempit (tanpa argumen path, sehingga tidak bisa membuka file lain), dan mendelegasikan verifikasi ke subagent `fact_checker` yang didaftarkan lewat `subagents=`. `fact_checker` adalah `CompiledSubAgent` berisi subgraph LangGraph dua langkah — inilah arah kedua komposisi diuji secara nyata, bukan sekadar didokumentasikan.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] Node `research` menghasilkan catatan riset dan daftar Claim di state
- [ ] Setiap Claim punya status salah satu dari `didukung`, `perlu_verifikasi`, `bertentangan`; hasil delegasi yang gagal diparse diturunkan ke `perlu_verifikasi`, bukan menggagalkan run
- [ ] Tool `read_brief` mengembalikan Brief yang diikat saat tool dibuat dan tidak menerima argumen path
- [ ] `fact_checker` terdaftar sebagai subagent dan benar-benar terpanggil dalam test lewat model palsu
- [ ] Isi Brand voice muncul di system prompt yang diterima model pada node ini
- [ ] Test berjalan tanpa jaringan dan tidak memakai tool filesystem host

