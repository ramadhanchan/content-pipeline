# Brand voice adalah file read-only milik manusia

`brand/voice.md` dibaca saat graph dibangun (`load_brand_voice`), divalidasi tidak kosong, lalu disuntikkan ke system prompt node riset, QA, dan stage teks lewat `with_brand_voice`. File ini tidak pernah ditulis oleh kode maupun agent, tidak masuk `PipelineState`, dan perubahan hanya berlaku pada graph build berikutnya. Ini menjaga keputusan editorial tetap di tangan manusia: agent Deep Agent punya tool tulis bawaan, tetapi tool itu bekerja di backend state Thread, bukan di disk host, sehingga tidak ada jalur untuk mengubah file brand voice.

**Considered Options**

- Memakai LangGraph `Store` sebagai memori yang bisa ditulis agent: agent bisa mengubah pedoman editorial, dan menambah sistem persistensi kedua.
- Menyimpan brand voice per Episode di state: satu Episode bisa menyimpang dari yang lain, melanggar konsistensi lintas Episode.
- Hanya mengandalkan instruksi prompt "jangan ubah": itu bukan penegakan; kode menegakkannya dengan tidak menyediakan jalur tulis.

**Consequences**

- Perubahan brand voice tidak berlaku di tengah run; harus mulai run atau graph build baru.
- Tidak ada override per Episode selain Brief dan feedback di Gate.
- File wajib ada dan tidak kosong; kalau hilang, `BrandVoiceMissing` menggagalkan run lebih awal.
