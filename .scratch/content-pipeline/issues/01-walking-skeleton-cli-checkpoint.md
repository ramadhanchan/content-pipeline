# 01: Walking skeleton — CLI, state, checkpoint

**What to build:** Satu Episode bisa dimulai dari terminal dan Thread-nya tetap ada setelah proses berhenti. `run --topic "..."` membuat Thread baru yang tersimpan di checkpoint SQLite dan mencetak id-nya; `show --thread <id>` pada proses terpisah mencetak status serta state Thread itu. Belum ada konten yang dihasilkan — yang terbukti adalah jalur CLI → graph → checkpoint → CLI, termasuk konfigurasi model dari environment dan pemuatan Brand voice dari file. Tidak ada panggilan jaringan di test.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Dependency terpasang dengan pin exact dari manifest (tidak ada upgrade tersembunyi), berjalan di Python 3.11+
- [x] `.env.example` mencantumkan dua variabel spec model dan nama variabel kredensial; tanpa kredensial, perintah gagal cepat dengan pesan jelas, bukan traceback
- [x] `run --topic` mengembalikan id Thread dan `show` membaca Thread yang sama setelah proses sebelumnya berhenti
- [x] Checkpoint tersimpan persisten di dalam repo; tidak ada state yang hanya hidup di memori
- [x] Brand voice dibaca dari file saat graph dibangun dan tersedia untuk disuntikkan ke prompt node
- [x] Test berjalan lewat seam aplikasi dengan checkpointer in-memory dan model palsu, tanpa jaringan

## Comments

- 2026-12-06: diverifikasi terhadap kode dan test yang ada; semua kriteria terpenuhi. Status diubah ke `done`.

