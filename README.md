# content-pipeline

Pipeline produksi konten short-form yang dijalankan sebagai graph deterministik dari CLI lokal. Satu **Episode** = satu **Thread** = satu run: model mengerjakan bagian yang butuh penalaran, sedangkan kode memegang urutan, percabangan, batas retry, dan titik persetujuan manusia.

## Masalah yang diselesaikan

Produksi satu video pendek menuntut delapan langkah yang saling bergantung: riset, penentuan angle, penulisan script, varian hook, cover, caption/SEO, QA, dan publish. Kalau dikerjakan manual, hasilnya tersebar di antara tool chat, tidak tersimpan per video, dan keputusan editorial maupun keputusan berisiko tidak punya titik henti yang jelas.

Pipeline ini membuat langkah-langkah itu eksplisit dan tersimpan per **Thread**, sehingga satu Episode bisa ditinggal, dilanjutkan, dan ditinjau ulang tanpa mengulang pekerjaan.

## Alur

`research` → `outline` → **Gate outline** → `script` → `hooks` → `cover` → `seo` → `checks` → `qa` → `finalize` → **Gate publish** → `publish`

- **research** — Deep Agent membaca **Brief**, menyusun catatan riset, dan menandai setiap **Claim** sebagai didukung, perlu verifikasi, atau bertentangan.
- **outline** — panggilan model terstruktur memilih satu angle dan menyusun **Beat** beserta durasi target.
- **Gate outline** — manusia menyetujui, mengedit dengan catatan, atau menolak proposal. Jumlah putaran edit dibatasi.
- **script**, **hooks**, **cover**, **seo** — panggilan model terstruktur yang mengisi **Script** per Beat, tiga varian hook, prompt cover, dan caption/SEO.
- **checks** — kode murni memeriksa durasi total, panjang caption, dan jumlah hashtag; pelanggaran menjadi temuan blocking.
- **qa** — Deep Agent memeriksa klaim faktual dan gaya, dengan satu putaran perbaikan. Kalau blocking tetap ada, Episode berakhir `needs_revision` tetapi **Paket** tetap diekspor.
- **finalize** — menggabungkan revisi dan mengekspor Paket markdown.
- **Gate publish** — manusia menyetujui, mengedit argumen, atau menolak satu tool publish yang berdampak.
- **publish** — menulis berkas publish dummy di dalam workspace; tidak menyentuh platform sungguhan.

## Arsitektur

Tiga lapis, dengan batas tegas antara keputusan kode dan penalaran model:

- **Runtime** — `graph.py` + `StateGraph`: urutan, percabangan, retry, dan Gate. Model tidak pernah memilih rute.
- **Harness per node** — Deep Agent, `create_agent`, panggilan model terstruktur (`Stage`), atau kode murni, dipilih seperlunya.
- **Modul domain** — `gates.py`, `qa.py`, `context.py`, `publish.py`, `stages.py`, `threads.py`, dan `workspace.py`; `nodes/` hanya wiring.

```mermaid
flowchart TD
  CLI["CLI<br/>run · show · resume"] --> APP["service.py<br/>start_episode / resume_episode"]
  APP --> G["graph.py<br/>StateGraph"]
  G --> R["research<br/>Deep Agent"]
  R --> O["outline<br/>Stage"]
  O --> G1{"Gate outline"}
  G1 -->|approve| S["script<br/>Stage"]
  G1 -->|edit| O
  G1 -->|reject| REJ["rejected"]
  S --> H["hooks<br/>Stage"]
  H --> C["cover<br/>Stage"]
  C --> SEO["seo<br/>Stage"]
  SEO --> CH["checks<br/>kode murni"]
  CH --> QA["qa<br/>Deep Agent"]
  QA -->|blocking + retry| S
  QA -->|lolos / retry habis| F["finalize<br/>kode murni"]
  F --> G2{"Gate publish"}
  G2 -->|approve / edit| P["publish<br/>create_agent + HITL"]
  G2 -->|reject| PREJ["publish_rejected"]
  P --> DONE["published"]
  classDef gate fill:#fef3c7,stroke:#d97706,color:#92400e;
  classDef deep fill:#0f172a,color:#ffffff,stroke:#0f172a;
  class G1,G2 gate;
  class R,QA,P deep;
```

| Node | Harness | Tanggung jawab |
|---|---|---|
| `research` | Deep Agent | baca Brief, catat Claim, delegasi `fact_checker` |
| `outline` | Stage | pilih angle dan Beat |
| `gate_outline` | kode + `interrupt()` | meminta keputusan manusia |
| `script` | Stage | narasi dan teks layar per Beat |
| `hooks` | Stage | tiga varian hook |
| `cover` | Stage | prompt visual dan teks overlay |
| `seo` | Stage | judul, caption, hashtag |
| `checks` | kode murni | durasi, panjang caption, jumlah hashtag |
| `qa` | Deep Agent | laporan blocking/advisory dan revisi gaya |
| `finalize` | kode murni | ekspor Paket markdown |
| `publish` | `create_agent` + HITL | menulis berkas publish dummy |

**Batas dan invariant**

- Otorisasi Gate ditegakkan di kode: keputusan datang dari payload resume CLI, bukan dari argumen yang dikarang model.
- `PipelineState` adalah sumber kebenaran; disk hanya ekspor. Brand voice adalah berkas read-only.
- Seam test: satu seam aplikasi (`service.start_episode` / `resume_episode`) plus pure seam (`checks.check_episode`, `context.render_context`, `publish.read_publish_outcome`).
- Invariant pemanggilan agent: `agents.ask_agent` memberi Thread id baru agar resume tidak memutar ulang checkpoint agent.
- Modul dalam: `context.render_context`, `publish.read_publish_outcome`, `agents.ask_agent`, `Stage`/`make_stage_node`, serta accessor `gates.gate_state` dan `qa.blocking_issues`.

## Pembagian peran

`StateGraph` memegang urutan, percabangan, retry, dan Gate. Model tidak pernah memutuskan rute. Harness dipilih seperlunya:

- `create_deep_agent` hanya untuk `research` dan `qa`, karena keduanya butuh perencanaan dan delegasi ke subagent.
- Stage teks (`outline`, `script`, `hooks`, `cover`, `seo`) memakai panggilan model terstruktur lewat satu `Stage` spec; bukan agent otonom.
- `publish` memakai `create_agent` karena hanya menjalankan satu tool berdampak dengan persetujuan manusia.

Komposisi dua arah diwujudkan lewat `fact_checker`: Deep Agent memanggil subgraph LangGraph dua langkah (`extract` → `classify`) sebagai subagent, sementara node graph sendiri berisi Deep Agent.

## Agent dan subagent

- `research` — Deep Agent dengan tool `read_brief` dan subagent `fact_checker`.
- `qa` — Deep Agent dengan subagent `fact_checker` dan `style_editor`.
- `publish` — agent kecil dengan satu tool `publish_episode` dan middleware human-in-the-loop.
- `fact_checker` — subgraph LangGraph yang mengekstrak klaim lalu mengklasifikasikannya.
- `style_editor` — subagent deklaratif berisi prompt gaya dan model strong, tanpa tool.

## State dan persistensi

`PipelineState` adalah sumber kebenaran dan di-checkpoint per Thread dengan `SqliteSaver`. Disk hanya menyimpan checkpoint, `package.md` hasil `finalize`, dan `publish/episode.md` hasil publish; tidak ada node yang membaca kembali berkas ekspor ke dalam state.

Data transien seperti prompt terakit dan pesan model mentah tidak masuk state. **Brand voice** dibaca dari `brand/voice.md` saat graph dibangun, disuntikkan ke prompt, dan tidak pernah ditulis oleh kode maupun agent.

## Rute dan status

Status yang mungkin: `running`, `awaiting_outline`, `awaiting_publish`, `published`, `publish_rejected`, `rejected`, `needs_revision`.

- Gate outline: `approve` lanjut ke script; `edit` kembali ke outline selama batas edit belum tercapai; `reject` mengakhiri Episode tanpa efek samping.
- QA: blocking dan retry belum terpakai → script ditulis ulang dengan temuan QA; blocking setelah retry → finalize dengan `needs_revision`; tanpa blocking → finalize lalu Gate publish.
- Resume pada Thread yang sudah terminal tidak memanggil graph dan tidak menulis ulang apa pun.

## Kosakata domain

Istilah kanonik ada di `GLOSSARY.md`: **Episode**, **Thread**, **Gate**, **Brand voice**, **Brief**, **Beat**, **Script**, **Claim**, **Cover**, **Episode context**, dan **Paket**. Kode, output, dan dokumentasi memakai istilah yang sama.

## Struktur modul

- `graph.py` — orkestrasi node dan rute.
- `agents.py` — pembangun agent dan `ask_agent` untuk invariant Thread terisolasi.
- `subagents.py` — subgraph `fact_checker`.
- `stages.py` — `Stage` spec dan `make_stage_node` untuk stage teks.
- `context.py` — perakit **Episode context** dari section bernama.
- `gates.py`, `qa.py` — logika domain Gate dan siklus QA.
- `publish.py` — kontrak tool publish, validasi argumen, dan pembacaan outcome.
- `threads.py` — pembacaan Thread dan payload Gate dari checkpoint.
- `nodes/` — wiring tiap node.
- `workspace.py` — ekspor Paket markdown.
- `cli.py` — antarmuka `run`, `show`, dan `resume`.

## Status dan verifikasi

Versi v1 selesai. Seluruh test berjalan dengan model palsu (tanpa panggilan API berbayar), dan `scripts/check.sh` menjalankan ruff, mypy, serta pytest. Smoke test terhadap API DeepSeek asli sudah dijalankan ulang setelah refactor: seluruh node terstruktur dan kedua Deep Agent lolos, begitu pula node publish.

Keputusan arsitektur yang sulit dibalik dicatat di `docs/adr/`:

- `0001` — batas harness per node,
- `0002` — state sebagai sumber kebenaran dan disk hanya ekspor,
- `0003` — brand voice sebagai berkas read-only milik manusia.

## Di luar scope

Publish ke platform nyata, UI/web server, pencarian web atau API tren, eksekusi node paralel, percabangan per platform, memori lintas Episode yang bisa ditulis agent, multi-tenant, dan pruning Thread otomatis.

## Dokumentasi

- Spesifikasi dan keputusan implementasi: `.scratch/content-pipeline/spec.md`
- ADR: `docs/adr/`
- Kosakata domain: `GLOSSARY.md`
- Perilaku LangGraph/DeepAgents yang tidak terbaca dari API: `docs/agents/langgraph-internals.md`
