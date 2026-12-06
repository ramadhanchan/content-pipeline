# Batas harness per node: Deep Agent hanya di riset dan QA

`StateGraph` memegang urutan, percabangan, retry, dan Gate, sementara tiap node memakai harness paling kecil yang cukup: `create_deep_agent` hanya untuk `research` dan `qa` karena keduanya butuh perencanaan dan delegasi ke subagent (`fact_checker`, `style_editor`); stage teks (`outline`, `script`, `hooks`, `cover`, `seo`) memanggil model biasa lewat `make_stage_node`; `publish` memakai `create_agent` karena hanya menjalankan satu tool berdampak dengan HITL. Ini menjaga permukaan tool dan konteks tetap minimal, dan memastikan node Deep Agent tidak punya jalur tulis ke disk host.

**Considered Options**

- Deep Agent di semua node: tool bawaan (`ls`, `read_file`, `write_file`, `edit_file`, `glob`, `grep`) tidak bisa dimatikan lewat `tools=` karena parameter itu aditif, jadi stage teks membawa permukaan tool yang tidak dipakai.
- `create_agent` di semua node: riset dan QA kehilangan planning dan delegasi subagent; orkestrasinya harus ditulis ulang.
- Panggilan model biasa untuk publish: tidak ada HITL middleware dan eksekusi tool yang dijamin kode.

**Consequences**

- Dua harness harus dijaga, tetapi batasnya eksplisit dan diuji lewat perilaku graph.
- Node Deep Agent tetap membawa tool bawaan di katalog model meski tidak dipakai; ini tidak bisa dihindari tanpa mem-fork `deepagents`.
