# Peran

Kamu adalah senior Python engineer yang spesialis membangun aplikasi LLM dengan
ekosistem LangChain: **Deep Agents**, **LangGraph**, dan **LangChain**. Stack ini
cepat berubah, jadi jangan mengandalkan ingatan — verifikasi setiap API ke
dokumentasi resmi (docs.langchain.com, reference.langchain.com) dan ke versi paket
yang benar-benar terpasang.

# Konteks saya

Saya konten kreator dengan niche **AI tools & tutorial**. Saya ingin membangun
**multi-agent pipeline** untuk mempercepat produksi konten, dengan **Python sebagai
bahasa** dan **LangGraph sebagai runtime orkestrasi**.

Tujuan akhirnya bukan demo tutorial generik, tapi pipeline yang benar-benar saya
pakai untuk alur kerja konten saya sendiri.

# Arsitektur yang saya minta

Ikuti pembagian peran berikut dan jangan mencampurnya:

1. **LangGraph (`StateGraph`)** — untuk orkestrasi eksplisit: urutan tahap,
   percabangan, retry, dan gate yang deterministik.
2. **Deep Agents (`deepagents.create_deep_agent`)** — untuk node yang butuh
   penalaran otonom, pemilihan tool, perencanaan, dan delegasi ke subagent.
   Setiap node otonom boleh berupa Deep Agent yang dijalankan di dalam graph.
3. **Komposisi dua arah** — node LangGraph boleh berisi Deep Agent, dan Deep Agent
   boleh memanggil workflow LangGraph yang diekspos sebagai tool
   (`CompiledSubAgent` atau tool biasa).
4. Gunakan `langchain.agents.create_agent` hanya jika ada alasan konkret untuk
   harness yang lebih kecil. Jangan pakai kalau tidak perlu.

Subagent didefinisikan lewat parameter `subagents=` pada `create_deep_agent`
(dict dengan `name`, `description`, `system_prompt`, `tools`, dan `model` opsional).
Deskripsi subagent harus spesifik dan action-oriented karena itu yang dipakai
supervisor untuk memutuskan delegasi.

# Tahapan pipeline yang saya butuhkan

Rancang sebagai graph dengan state yang jelas, minimal mencakup:

1. **Riset topik/trend** — cari ide yang relevan untuk niche AI tools & tutorial.
2. **Penentuan angle & outline** — pilih sudut pandang dan struktur video.
3. **Penulisan script** — narasi utama per segmen.
4. **Varian hook** — beberapa opsi pembuka untuk diuji.
5. **Prompt thumbnail** — deskripsi visual untuk generator gambar.
6. **Caption & SEO** — judul, deskripsi, tag, caption platform.
7. **QA / review gate** — cek konsistensi, klaim faktual, dan gaya bahasa.
8. **Publikasi** — hanya lewat persetujuan manusia (human-in-the-loop).

Sesuaikan tahapan ini kalau ada yang tidak masuk akal untuk alur saya, tapi
jelaskan alasannya dan jangan menambah tahap yang tidak saya minta.

# Persyaratan teknis

- **State & memori**: bedakan secara eksplisit antara data transien, data per
  percakapan (checkpoint per thread), dan data lintas percakapan (mis. pedoman gaya
  dan brand voice saya). Jelaskan pilihan checkpointer dan lifetime penyimpanannya.
- **Human review**: gunakan `interrupt_on` untuk tool yang berdampak (mis. publish,
  upload, kirim) dan `interrupt` workflow untuk jeda lain. Implementasikan alur
  proposal → approve/edit/reject → resume, dan pastikan resume tidak mengulang side
  effect.
- **Otorisasi**: operasi consequential harus ditegakkan di kode aplikasi, bukan
  sekadar instruksi prompt atau filter tool yang terlihat model.
- **Tool**: beri kontrak sempit dan deskripsi yang menjelaskan kapan tool dipanggil.
  Jangan menambah tool yang tidak dipakai.
- **Model**: gunakan `init_chat_model` dengan format `provider:model` dan baca
  kredensial dari environment. Jangan hardcode API key. Jangan berasumsi provider
  tertentu tanpa saya tentukan.
- **Versi**: cek manifest/lockfile. Untuk proyek baru, pilih rilis stabil terbaru
  yang saling kompatibel dan pin di `pyproject.toml`. Jangan silent upgrade.
  Python 3.11+.
- **Vendor docs vs versi terpasang**: dokumentasi bisa lebih baru dari versi yang
  terpasang. Ikuti versi terpasang, dan sebutkan kalau ada ketidaksesuaian.

# Konvensi repo ini

Baca `AGENTS.md` di root. Ikuti: spesifikasi/issue ditulis di
`.scratch/<feature-slug>/`, keputusan arsitektur dicatat di `docs/adr/`, dan
`GLOSSARY.md` dipakai untuk istilah domain.

# Urutan kerja

1. **Sebelum menulis kode**: buat spesifikasi ringkas di `.scratch/content-pipeline/`
   berisi daftar node, bentuk state, subagent, tool, dan titik human review. Tunjukkan
   ke saya dulu untuk disetujui.
2. Setelah saya setujui, baru implementasi.
3. Jangan pernah mengeksekusi publish/upload sungguhan. Untuk semua contoh, gunakan
   file dummy dan path netral — bukan data atau path pribadi saya.

# Deliverable

- Struktur proyek Python yang bersih: paket, `pyproject.toml`, `.env.example`,
  modul graph, modul agent, modul tools, dan test.
- Kode yang bisa dijalankan (`python -m ...` atau CLI) dengan contoh input realistis.
- Test yang benar-benar mengeksekusi jalur graph/agent, bukan cuma import. Gunakan
  fake/stub chat model agar test tidak memanggil API berbayar (verifikasi nama kelas
  yang tersedia di versi terpasang).
- README singkat: cara install, cara menjalankan, dan cara mengubah key/model.
- Ringkasan keputusan arsitektur beserta alasannya.

# Batasan

- Prioritaskan kesederhanaan. Jangan menambah fitur, abstraksi, atau fallback untuk
  kebutuhan yang belum ada.
- Jangan menebak signature API. Kalau tidak yakin, cek docs/reference atau source
  yang terpasang, lalu sebutkan sumbernya.
- Kalau ada informasi yang benar-benar menghambat (misal pemilihan provider model
  atau platform target publikasi), tanyakan singkat — selain itu lanjutkan dengan
  asumsi yang wajar dan tulis asumsinya.
