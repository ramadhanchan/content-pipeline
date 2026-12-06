# Spec: content-pipeline

Status: done

Pipeline produksi konten short-form (TikTok, niche AI tools & tutorial) yang dijalankan dari CLI lokal: satu **Episode** = satu **Thread** = satu run, dengan dua **Gate** manusia dan laporan QA yang menentukan rute.

## Problem Statement

Produksi satu video short-form menuntut delapan langkah yang saling bergantung: riset, angle, script, hook, cover, caption, QA, lalu publish. Dikerjakan manual, langkah-langkah ini bolak-balik antar tool chat, hasilnya tidak tersimpan per video, dan keputusan editorial (angle) serta keputusan berisiko (publish) tidak punya titik henti yang jelas. Akibatnya: script sering ditulis ulang karena angle salah, klaim faktual lolos tanpa diperiksa, dan tidak ada catatan mengapa satu Episode diputuskan begitu.

## Solution

Satu CLI lokal yang menjalankan kedelapan langkah sebagai graph deterministik, di mana model hanya mengerjakan bagian yang butuh penalaran dan kode memegang urutan, percabangan, batas retry, dan otorisasi. Setiap Episode punya **Thread** yang bisa ditinggal lalu dilanjutkan: graph berhenti di **Gate** outline untuk approve/edit/reject, berhenti lagi sebelum publish untuk approve/edit/reject, dan selalu bisa ditampilkan ulang lewat perintah `show`. Hasil akhirnya paket Episode berupa markdown yang bisa dibaca manusia plus satu file "publish" dummy — tanpa pernah menyentuh platform sungguhan.

## User Stories

1. Sebagai konten kreator, saya ingin memulai Episode dengan satu perintah dan sebuah topik, sehingga saya tidak perlu menyiapkan struktur proyek atau konfigurasi per video.
2. Sebagai konten kreator, saya ingin menempelkan catatan/link pendukung sebagai brief, sehingga riset berangkat dari bahan yang benar-benar saya punya, bukan karangan model.
3. Sebagai konten kreator, saya ingin riset menghasilkan catatan terstruktur, sehingga saya bisa membaca ulang dasar dari angle yang dipilih.
4. Sebagai konten kreator, saya ingin setiap klaim ditandai didukung/perlu_verifikasi/bertentangan, sehingga saya tahu bagian mana yang harus saya cek sendiri sebelum direkam.
5. Sebagai konten kreator, saya ingin pipeline memilih angle dan outline setelah riset, sehingga saya menerima proposal yang siap dinilai, bukan pertanyaan terbuka.
6. Sebagai konten kreator, saya ingin melihat angle dan outline sebagai proposal di Gate pertama, sehingga saya bisa menghentikan arah yang salah sebelum script ditulis.
7. Sebagai konten kreator, saya ingin menyetujui proposal dengan satu kata, sehingga pipeline lanjut tanpa gesekan.
8. Sebagai konten kreator, saya ingin mengirim catatan perbaikan pada Gate outline, sehingga putaran berikutnya memperbaiki arah, bukan mengulang dari nol.
9. Sebagai konten kreator, saya ingin jumlah putaran edit dibatasi, sehingga satu Gate tidak berubah jadi loop tanpa ujung yang membakar kredit.
10. Sebagai konten kreator, saya ingin Gate menolak proposal secara total, sehingga saya bisa berhenti dan memulai Episode baru dengan topik lain.
11. Sebagai konten kreator, saya ingin penolakan tidak meninggalkan efek samping apa pun, sehingga Thread yang ditolak aman ditinggalkan.
12. Sebagai konten kreator, saya ingin script dipecah per beat dengan narasi dan teks layar, sehingga saya bisa merekam tanpa menerjemahkan paragraf.
13. Sebagai konten kreator, saya ingin tiga varian hook, sehingga saya bisa menguji pembuka mana yang menahan penonton.
14. Sebagai konten kreator, saya ingin satu prompt cover dengan teks overlay pendek, sehingga saya bisa membuat cover tanpa menebak visual yang cocok.
15. Sebagai konten kreator, saya ingin caption dan hashtag yang sudah jadi, sehingga saya tidak menyusunnya manual di aplikasi.
16. Sebagai konten kreator, saya ingin batas panjang caption dan jumlah hashtag diperiksa otomatis, sehingga kesalahan hitung tidak lolos ke publikasi.
17. Sebagai konten kreator, saya ingin QA membedakan masalah blocking dari saran, sehingga saya tahu mana yang wajib diperbaiki.
18. Sebagai konten kreator, saya ingin QA memeriksa klaim faktual terhadap hasil riset, sehingga script tidak memuat janji fitur yang tidak benar.
19. Sebagai konten kreator, saya ingin pelanggaran gaya diperbaiki tanpa mengubah fakta, sehingga brand voice konsisten tanpa saya menulis ulang.
20. Sebagai konten kreator, saya ingin script ditulis ulang sekali ketika QA menemukan masalah blocking, sehingga perbaikan terjadi otomatis dalam batas biaya.
21. Sebagai konten kreator, saya ingin paket tetap diekspor ketika QA tetap gagal, sehingga saya punya bahan untuk diperbaiki manual alih-alih kehilangan pekerjaan.
22. Sebagai konten kreator, saya ingin paket final diekspor ke markdown sebelum Gate publish, sehingga saya bisa membaca versi yang akan dipublikasikan.
23. Sebagai konten kreator, saya ingin Gate publish menyodorkan paket final beserta tool yang akan dijalankan, sehingga persetujuan saya bermakna.
24. Sebagai konten kreator, saya ingin menyetujui publish dan melihat ke mana file ditulis, sehingga saya tahu batas nyata sistem ini.
25. Sebagai konten kreator, saya ingin bisa mengedit argumen publish saat menyetujui, sehingga koreksi kecil tidak memaksa mengulang seluruh pipeline.
26. Sebagai konten kreator, saya ingin argumen hasil edit tetap divalidasi, sehingga persetujuan manusia bukan celah untuk menulis ke luar workspace.
27. Sebagai konten kreator, saya ingin menolak publish, sehingga tidak ada file yang ditulis dan tidak ada tool berbahaya yang jalan.
28. Sebagai konten kreator, saya ingin menutup terminal di tengah Gate dan melanjutkan besok, sehingga Gate benar-benar berarti henti-sementara, bukan henti-permanen.
29. Sebagai konten kreator, saya ingin satu perintah untuk melihat status dan artefak sebuah Thread, sehingga saya tidak perlu membaca database untuk tahu di mana berhenti.
30. Sebagai konten kreator, saya ingin melanjutkan Thread yang sudah selesai tidak menulis ulang apa pun, sehingga saya tidak menghasilkan duplikat karena salah ketik perintah.
31. Sebagai konten kreator, saya ingin pedoman brand voice saya dibaca lintas Episode, sehingga gaya tulisan konsisten tanpa saya ulangi di setiap brief.
32. Sebagai konten kreator, saya ingin agent tidak bisa mengubah pedoman brand voice saya, sehingga keputusan editorial tetap milik saya.
33. Sebagai konten kreator, saya ingin mengganti provider atau nama model lewat environment, sehingga saya bisa pindah model tanpa mengubah kode.
34. Sebagai konten kreator, saya ingin kredensial hanya dibaca dari environment dan gagal cepat bila kosong, sehingga tidak ada key yang tertanam di repo.
35. Sebagai konten kreator, saya ingin test berjalan tanpa memanggil API berbayar, sehingga saya bisa mengubah pipeline tanpa biaya dan tanpa kuota.
36. Sebagai konten kreator, saya ingin semua contoh memakai file dummy dan path netral, sehingga saya bisa merekam terminal tanpa membocorkan data pribadi.
37. Sebagai konten kreator, saya ingin istilah di kode, output, dan dokumentasi memakai kosakata yang sama (Episode, Thread, Gate, Brand voice), sehingga saya dan agent tidak bicara dua bahasa berbeda.
38. Sebagai konten kreator, saya ingin hanya tool yang benar-benar dipakai yang ada di sistem, sehingga tidak ada permukaan tambahan yang harus saya pelajari atau amankan.

## Implementation Decisions

**Pembagian peran atau orkestrasi.** `StateGraph` memegang urutan, percabangan, batas retry, dan keputusan rute. Model tidak pernah memutuskan rute. `deepagents.create_deep_agent` hanya dipakai di node yang benar-benar butuh perencanaan dan delegasi; panggilan model terstruktur dipakai untuk node yang hanya menghasilkan teks. `langchain.agents.create_agent` dipakai khusus untuk node publish, dengan alasan konkret: satu tool berdampak tidak butuh planning, subagent, atau filesystem. Deep Agent tidak bisa dimatikan tool bawaannya lewat `tools=` (parameter itu aditif), jadi memakainya untuk node generasi hanya menambah permukaan.

**Peta node.** Sepuluh node, semuanya sekuensial. Kolom ID adalah nama kanonik yang dipakai di kode, status, dan test — tabel ini yang mengikat kosakata, bukan terjemahannya.

| ID | Nama | Bentuk | Tier model | Peran |
|---|---|---|---|---|
| `research` | riset | Deep Agent | default | membaca brief, menyusun catatan riset, mendelegasikan verifikasi klaim |
| `outline` | angle & outline | panggilan terstruktur | strong | memilih angle, menyusun beat |
| `gate_outline` | gate outline | kode + `interrupt()` | — | menyodorkan proposal, menerima keputusan |
| `script` | script | panggilan terstruktur | strong | narasi per beat + teks layar |
| `hooks` | hook | panggilan terstruktur | default | tiga varian pembuka |
| `cover` | cover | panggilan terstruktur | default | prompt visual + teks overlay |
| `seo` | seo | panggilan terstruktur | default | caption, hashtag, judul |
| `checks` | checks | kode murni | — | cek deterministik atas Paket; menulis masalah blocking |
| `qa` | qa | Deep Agent + cek deterministik | strong | laporan blocking/advisory, perbaikan gaya |
| `finalize` | finalize | kode murni | — | menggabungkan revisi, mengekspor paket, menandai status |
| `publish` | publish | `create_agent` + HITL middleware | default | menjalankan satu tool berdampak setelah approval |

**Permukaan tool Deep Agent, sudah diverifikasi.** Backend default Deep Agent adalah backend state (in-memory per Thread), bukan disk: tool bawaan `ls`/`read_file`/`write_file`/`edit_file`/`glob`/`grep` bekerja di atas state Thread, dan `execute` mengembalikan "Execution not available" karena backend itu tidak mengimplementasi sandbox. Jadi node Deep Agent tidak punya jalur ke disk host — tapi tool bawaan tetap ada di katalog model dan tetap memakan konteks, itulah alasan `tools=` dijaga minimal.

**Bentuk state.** Satu TypedDict per-thread, di-checkpoint setiap node. Bentuk ini adalah keputusan sentral, bukan ilustrasi:

```
brief, research_notes, claims[]           # claim: text, status, note
angle, outline[]                          # beat: label, purpose, seconds
gate1                                    # decision, edit_count, feedback
script[]                                 # segment: beat, vo, on_screen
hooks[3], cover{prompt, overlay_text}, seo{title, caption, hashtags[]}
qa{blocking_issues[], advisory_issues[], revised_beats[]}
qa_retry_count, status, publish{...}|None
```

`status` bernilai `running | awaiting_outline | awaiting_publish | published | publish_rejected | rejected | needs_revision | failed`. `failed` hanya dipakai untuk kegagalan sebelum graph berjalan (input atau environment tidak valid) dan tidak pernah menjadi status checkpoint. Kegagalan di tengah run tidak ditelan oleh `try/except` di dalam node: CLI keluar dengan kode 1, checkpoint tetap di node terakhir yang sukses, sehingga menjalankan ulang perintah resume mengulang node yang gagal.

**Tiga kelas data, dibedakan eksplisit.** (1) Transien: prompt terakit, hasil cek deterministik, pesan model mentah — tidak masuk state karena state disimpan setiap node. (2) Per-thread: seluruh state di atas, disimpan `SqliteSaver` di satu file SQLite di dalam repo, key `thread_id`, tanpa auto-GC (Thread selesai tetap bisa dibaca dan dihapus manual). (3) Lintas-Episode: pedoman **Brand voice** (gaya, audiens, kata terlarang) dibaca dari file markdown saat graph dibangun dan disuntikkan ke system prompt, read-only saat runtime. LangGraph `Store` sengaja tidak dipakai: itu sistem persistence kedua untuk manfaat nol di v1.

**Rute.** Gate outline: `approve` → script; `edit` dengan `edit_count < 2` → kembali ke angle; `edit` saat batas tercapai → gate hanya menawarkan approve/reject; `reject` → selesai tanpa efek samping. QA: ada blocking dan retry belum dipakai → script dengan laporan QA sebagai umpan balik; ada blocking dan retry habis → finalize lalu selesai dengan `needs_revision`; tidak ada blocking → finalize lalu publish. Revisi gaya dari QA diterapkan sebagai penggantian beat, tidak memicu rute ulang.

**Gate outline memakai `interrupt()`.** Payload proposal berisi kind, angle, outline, dan daftar keputusan yang diizinkan. Resume mengirim keputusan plus feedback lewat `Command(resume=...)` dengan thread yang sama. Konsekuensi replay yang diwajibkan: node dieksekusi ulang dari awal saat resume, jadi semua mutasi state (keputusan, `edit_count += 1`, feedback) terjadi setelah `interrupt()` kembali, tidak ada penulisan file sebelum `interrupt()`, dan hanya ada satu panggilan `interrupt()` per node dengan urutan stabil.

**Gate publish memakai `interrupt_on`.** Tool `publish_episode` didaftarkan dengan `allowed_decisions: [approve, edit, reject]` dan deskripsi eksplisit. Approve/executed sekali; edit menjalankan argumen hasil review setelah validasi ulang; reject tidak menjalankan tool dan node menetapkan `status = publish_rejected` serta dilarang memanggil ulang. Approval tidak pernah menjadi argumen yang bisa dikarang model: keputusan datang dari payload resume yang dibangun CLI, dan middleware memblokir eksekusi sebelum approval ada.

**Otorisasi ditegakkan di kode.** Tool publish diikat ke satu root direktori saat dibuat dan tidak menerima argumen path, sehingga path traversal tidak bisa dicoba. Tool idempoten per Thread: bila hasil publish sudah ada, ia mengembalikan hasil lama tanpa menulis ulang — inilah yang membuat "resume tidak mengulang side effect" bisa diuji. Validasi payload dilakukan di dalam tool, termasuk untuk argumen hasil `edit`. Tidak ada tool tulis-disk; ekspor markdown adalah pekerjaan kode di node finalize.

**Tool.** Hanya dua: `read_brief` (mengembalikan brief yang diikat saat tool dibuat; tanpa argumen path) dan `publish_episode` (menulis hanya ke subdirektori publish milik Thread, tanpa jaringan). Cek deterministik (panjang caption, jumlah hashtag, durasi) adalah fungsi kode yang dijalankan node `checks` tanpa model setelah `seo`, dan hasilnya ditulis ke `blocking_issues`; node `qa` nanti menambahkan temuan yang butuh penalaran. Ini deviasi sadar dari keputusan awal yang menjadikannya tool: model tidak perlu menghitung apa pun yang tetap harus dihitung ulang di kode, dan tool yang tidak dipakai harus dihapus.

**Subagent dan komposisi dua arah.** Dua subagent: `fact_checker` sebagai `CompiledSubAgent` berisi subgraph LangGraph dua langkah (ekstrak klaim → klasifikasi), dan `style_editor` sebagai subagent deklaratif berisi system prompt + model strong tanpa tool. Keduanya memakai tier strong. Deskripsi keduanya action-oriented karena deskripsi itu yang dipakai supervisor memutuskan delegasi: `fact_checker` untuk memverifikasi klaim sebelum menyatakan sesuatu sebagai fakta, `style_editor` hanya untuk pelanggaran gaya, bukan masalah faktual.

Kontrak `fact_checker` dipatok: dipanggil supervisor dengan daftar klaim sebagai teks, mengembalikan JSON array `{claim, status, note}` dengan status `didukung | perlu_verifikasi | bertentangan`. Kode memvalidasi bentuk itu; klaim yang gagal diparse diturunkan ke `perlu_verifikasi` alih-alih menggagalkan run, karena `perlu_verifikasi` adalah arti "tidak bisa dipastikan" yang memang sudah ada di model domain. Arah kedua komposisi (Deep Agent memanggil workflow LangGraph) diwujudkan lewat subagent ini; arah pertama (node graph berisi Deep Agent) lewat node `research` dan `qa`.

**Konfigurasi model.** Dua variabel: spec `provider:model` untuk tier default dan tier strong, dirakit dengan `init_chat_model`, disimpan sebagai kumpulan instance per node sehingga test bisa menyuntikkan model palsu. Kredensial hanya dari environment; bila kosong, CLI gagal cepat. Default mengarah ke DeepSeek (`deepseek-flash` untuk tier default, `deepseek-v4-pro` untuk tier strong) karena provider itu yang sudah dipakai pemilik proyek; mengganti provider cukup mengganti kedua env plus menambah paket provider, tanpa cabang kode per provider.

**Pin versi.** Python minimal 3.11. Exact pin: `deepagents 0.7.43`, `langgraph 1.2.24`, `langchain 1.5.2`, `langchain-core 1.8.5`, `langgraph-checkpoint-sqlite 3.1.3`, `langchain-deepseek 1.2.1`, `pytest 9.2.0`. Tidak ada upgrade tersembunyi. Set ini sudah diresolusi bersama tanpa konflik pada Python 3.13 dan 3.14.

**CLI.** Tiga subcommand.

- `run` — topik wajib, brief opsional. Memulai Thread baru dan berjalan sampai Gate atau selesai.
- `show` — mencetak status, artefak, dan payload Gate yang tertunda untuk satu Thread.
- `resume` — menerima `--decision approve|edit|reject`, `--feedback` untuk Gate outline, dan `--args-file` (JSON) untuk Gate publish saat keputusannya `edit`. Gate mana yang sedang menunggu ditentukan dengan membaca checkpoint, bukan diminta lewat flag.

`resume` menolak Thread yang statusnya sudah terminal (`published`, `publish_rejected`, `rejected`, `needs_revision`) dan keluar dengan kode 0 tanpa memanggil graph — ini yang membuat "melanjutkan Thread selesai tidak menulis ulang apa pun" menjadi perilaku aplikasi, bukan harapan terhadap semantik resume LangGraph. Exit code 0 untuk semua penyelesaian yang tercatat, 1 untuk kegagalan validasi/API.

**Modul.** Config/env, model registry per node, state dan status, graph dan routing, node-node, agent builder (Deep Agent riset, Deep Agent QA, agent kecil publish), prompt per node sebagai teks, cek deterministik, workspace/ekspor, tool, subgraph fact checker, serta CLI. Stage terstruktur (outline, script, hooks, cover, seo) berbagi satu `Stage` spec berisi prompt teks, section Episode context, dan fungsi update; `graph.py` memasangkan tiap stage dengan modelnya. Prompt disimpan sebagai teks, bukan string tersebar di kode.

## Testing Decisions

**Prinsip.** Test memeriksa perilaku yang terlihat dari luar graph — status akhir, artefak yang diekspor, jumlah eksekusi tool berdampak — bukan pemanggilan fungsi internal atau urutan node internal. Test yang tidak pernah bisa gagal kecuali kode berubah bentuk tidak layak ditulis.

**Seam.** Dua, dan sengaja hanya dua.

1. **Seam aplikasi (utama).** Satu fungsi tingkat atas yang dipakai CLI untuk memulai dan melanjutkan Thread, dengan tiga dependensi yang disuntikkan: kumpulan model (default dari env, di test berisi model palsu), checkpointer (di test `InMemorySaver`), dan root workspace (di test direktori sementara). Semua test graph berjalan lewat seam ini, sehingga gate, routing, retry, ekspor, dan otorisasi tool teruji tanpa jaringan dan tanpa menyentuh repo.
2. **Seam unit murni.** Fungsi nilai-masuk/nilai-keluar diuji langsung: cek deterministik, context renderer (`context.render_context`), dan pembacaan hasil publish (`publish.read_publish_outcome`). Context renderer merakit masukan model dari section bernama; reader publish memetakan trace agent ke outcome. Mengujinya langsung tidak menambah seam graph.

Tidak ada seam ketiga. Node individual tidak dites terpisah karena perilakunya hanya bermakna di dalam graph.

**Model palsu.** Wajib, agar tidak ada panggilan berbayar. Sudah diverifikasi di source terpasang: `GenericFakeChatModel` tidak mendefinisikan `bind_tools` (dipanggil oleh `create_agent`) maupun `with_structured_output` (implementasi dasarnya melempar `NotImplementedError`), jadi test memerlukan subclass kecil untuk keduanya. Fake men-chunk konten tetapi tidak men-chunk `tool_calls`, jadi semua test memakai invoke, bukan stream.

**Skenario yang diuji.**

| Test | Jalur yang dieksekusi | Yang diperiksa |
|---|---|---|
| happy path | run → gate outline approve → semua tahap → gate publish approve | status `published`, satu file publish, tool publish jalan tepat sekali |
| reject outline | sampai gate outline, reject | status `rejected`, node script tidak pernah jalan, tidak ada file publish |
| batas edit | gate outline diedit dua kali, lalu ketiga | node angle jalan tiga kali, `edit_count` berhenti di dua, keputusan edit tidak ditawarkan lagi |
| QA gagal | QA blocking di percobaan pertama dan kedua | node script jalan dua kali, status `needs_revision`, paket tetap diekspor, publish tidak pernah dipanggil |
| publish reject | gate publish reject | status `publish_rejected`, direktori publish tidak dibuat |
| resume pada status terminal | `resume` untuk Thread yang sudah `published` atau `rejected` | graph tidak dipanggil, keluar kode 0, tidak ada tulisan baru |
| publish idempoten | tool publish dipanggil dua kali untuk Thread yang sama | tulisan kedua tidak terjadi, hasil pertama dikembalikan |
| brand voice | run sampai node script | isi file brand voice muncul di system prompt yang diterima model palsu |
| cek deterministik | fungsi cek | caption kelewat panjang dan hashtag berlebih menghasilkan blocking |

**Prior art.** Tidak ada — repo ini greenfield, sehingga konvensi test ditetapkan di sini: satu file fake bersama, test per skenario perilaku, tanpa fixture yang menyembunyikan graph.

## Out of Scope

- Pencarian web atau API trend; riset hanya berangkat dari brief dan pengetahuan model.
- Upload/publish ke platform nyata, kredensial platform, penjadwalan posting.
- UI/web app dan server; hanya CLI lokal single-user.
- Eksekusi paralel node (hook/cover/seo tetap sekuensial).
- Percabangan per platform (Reels/Shorts) dan turunan konten.
- B-roll atau scene visual per beat.
- Memori lintas Episode yang bisa diperbarui agent (LangGraph `Store`).
- Multi-tenant, otorisasi per pengguna, atau isolasi data antar pengguna.
- Retensi/pruning Thread lama: file checkpoint dihapus manual di luar aplikasi, tidak ada perintah khusus.

## Further Notes

**Ketidaksesuaian doc vs versi terpasang (sudah diverifikasi di source 0.7.43).** `interrupt_on` tidak menerima `allow_accept`/`allow_edit`/`allow_respond`; key itu melempar `ValueError`. Yang berlaku: `allowed_decisions` (wajib, non-kosong), `description`, `when`. `description_prefix` hanya bisa diubah dengan membuat middleware HITL sendiri, tidak lewat `create_deep_agent`. `AsyncSqliteSaver` berada di modul `.aio`, bukan di modul utama. Nama model DeepSeek tidak divalidasi paket; `deepseek-chat`/`deepseek-reasoner` bukan nama aktif pada dokumentasi saat ini.

**Hasil smoke test API asli (2026-12-02).** Semua node terstruktur (`outline`, `script`, `hooks`, `cover`, `seo`) dan kedua Deep Agent (`research`, `qa`) berjalan terhadap model asli dan lolos parser. Metode yang dipakai adalah prompt JSON + parser kode; `with_structured_output`, `json_schema`, `json_mode`, dan function calling tidak dipakai, sehingga perbedaan dukungan provider tidak relevan. Thinking mode menyala secara default di kedua tier (`reasoning_content` muncul di `deepseek-flash` dan `deepseek-v4-pro`); mematikannya terbukti bekerja lewat `extra_body={"thinking": {"type": "disabled"}}` — pada `seo`, waktu turun dari sekitar 2,5 detik ke 0,9 detik dengan keluaran yang tetap lolos validasi. Tool calling Deep Agent tetap berhasil dengan thinking menyala, meski dokumentasi DeepSeek mewajibkan `reasoning_content` dikirim balik untuk request yang membawa `tools`; tidak ada 400 yang teramati. Node `publish` diuji terpisah lewat `--publish` dengan persetujuan otomatis; pemakaian subagent spesifik pada `research`/`qa` tetap diverifikasi oleh test dengan model palsu, bukan oleh smoke test ini. Keputusan: thinking dibiarkan menyala (terutama untuk `qa` dan `fact_checker`); mematikannya untuk tier murah dicatat sebagai optimisasi lanjutan, bukan syarat jalan. Temuan lain: model menyalin durasi ke label Beat (`Hook (3s)`), sehingga prompt sekarang memisahkan label dari durasi dan parser membandingkan label setelah membuang sufiks durasi.

**Smoke test ulang setelah refactor (2026-12-06).** Setelah context renderer, stage registry, `ask_agent`, dan publish outcome masuk, smoke test dijalankan ulang terhadap API asli. `--deep` lolos 8/8 node: research (claims=10), outline (beats=6), script (units=6), hooks (3 varian), cover (4 kata overlay), seo (5 hashtag), checks, dan qa (blocking=0, advisory=4, revised=1). `--publish` juga lolos dan menulis `episode.md`. Thinking mode tetap menyala (`reasoning_content` muncul di kedua tier). Tidak ada keputusan yang berubah: prompt dan parser hasil refactor tetap lolos terhadap model asli.

**Dependency yang ikut terpasang tanpa dipakai.** `deepagents 0.7.43` mewajibkan `langchain-anthropic` dan `langchain-google-genai`. Keduanya masuk ke environment meskipun provider yang dipakai DeepSeek, dan ini tidak bisa dihindari tanpa mem-fork paket. Konsekuensi praktisnya: paket provider untuk provider lain (openai, dst.) tetap harus ditambah manual bila env diganti, sedangkan Anthropic tidak perlu ditambah.

**Asumsi.** Tiga varian hook; teks overlay cover maksimal lima kata; durasi 30–60 detik; caption maksimal 300 karakter; hashtag maksimal 5; bahasa output Indonesia dengan istilah teknis dibiarkan Inggris bila lebih tepat; publish berupa stub yang menulis file lokal; `brand/voice.md` disediakan manusia dari template.

**ADR.** Tiga keputusan sudah ditulis: `docs/adr/0001-batas-harness-per-node.md` (Deep Agent hanya di riset dan QA), `docs/adr/0002-state-sumber-kebenaran.md` (state sebagai sumber kebenaran, disk hanya ekspor), dan `docs/adr/0003-brand-voice-read-only.md` (brand voice file read-only, bukan memori yang bisa ditulis agent).
