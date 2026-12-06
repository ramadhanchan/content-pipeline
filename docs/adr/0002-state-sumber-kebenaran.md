# State adalah sumber kebenaran; disk hanya ekspor

`PipelineState` yang di-checkpoint per **Thread** adalah satu-satunya sumber kebenaran. Disk hanya menyimpan tiga hal: file checkpoint SQLite (persistensi state), `package.md` hasil `finalize`, dan `publish/episode.md` hasil tool publish. Tidak ada node yang membaca kembali file ekspor ke dalam state, dan data transien (prompt terakit, pesan model mentah, hasil cek) tidak pernah masuk state. Dengan begitu resume selalu memutar ulang dari checkpoint, ekspor bisa direproduksi, dan idempotensi publish cukup diperiksa dari keberadaan file per Thread.

**Considered Options**

- Membaca `package.md` kembali sebagai sumber untuk publish/QA: state dan disk bisa berbeda, dan resume jadi ambigu.
- Menyimpan prompt terakit atau pesan model mentah di state: checkpoint membengkak karena state disimpan setiap node.
- Memakai LangGraph `Store` untuk memori lintas Episode: sistem persistensi kedua tanpa manfaat di v1.

**Consequences**

- State harus selalu serializable dan tidak boleh memuat data besar atau transien.
- Menghapus `.data/` berarti kehilangan riwayat Thread; tidak ada pruning otomatis (di luar scope).
- Ekspor adalah artefak turunan, bukan input; menghapusnya tidak mengubah jalannya pipeline.
