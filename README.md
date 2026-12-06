# content-pipeline

Pipeline produksi konten short-form yang dijalankan dari CLI lokal. Satu **Episode** = satu **Thread** = satu run: model mengerjakan bagian yang butuh penalaran, sedangkan kode memegang urutan, batas retry, dan titik persetujuan manusia.

## Instalasi

Prasyarat: Python 3.11+ dan [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env
```

Isi `DEEPSEEK_API_KEY` di `.env`. Kredensial hanya dibaca dari environment dan tidak pernah ditanam di repo.

## Mengganti model atau provider

`PIPELINE_MODEL` (tier default) dan `PIPELINE_MODEL_STRONG` (tier strong) memakai format `provider:model`. Untuk pindah provider, ganti kedua nilai, isi kredensial provider tersebut, lalu tambahkan paket provider LangChain yang sesuai. Tidak ada cabang kode per provider.

Brand voice dibaca dari `brand/voice.md` saat graph dibangun. Ubah berkas itu untuk mengganti gaya penulisan lintas Episode.

## Menjalankan

Contoh di bawah memakai data dummy di `examples/`:

```bash
uv run --env-file .env python -m content_pipeline run \
  --topic "Alur transkrip rapat dengan alat AI" \
  --brief examples/brief.md
```

Perintah mencetak id Thread dan berhenti di gate outline. Lihat status dan payload gate dengan:

```bash
uv run --env-file .env python -m content_pipeline show --thread <thread-id>
```

Jawab gate outline:

```bash
uv run --env-file .env python -m content_pipeline resume \
  --thread <thread-id> --decision approve
```

Gate outline menerima `approve`, `edit` (sertakan `--feedback "..."`), dan `reject`. Setelah Paket diekspor, gate publish muncul dengan tool yang akan dijalankan. Keputusan `edit` di gate publish memakai berkas JSON:

```bash
uv run --env-file .env python -m content_pipeline resume \
  --thread <thread-id> --decision edit --args-file examples/publish-args.json
```

`reject` tidak menulis apa pun. `resume` pada Thread yang sudah selesai tidak memanggil graph dan keluar dengan kode 0. Jika proses gagal di tengah run, jalankan `resume` lagi untuk mengulang node yang gagal dari checkpoint terakhir.

## Berkas yang dihasilkan

- `.data/checkpoints.sqlite` — checkpoint Thread.
- `.data/workspaces/<thread-id>/package.md` — Paket yang bisa dibaca manusia.
- `.data/workspaces/<thread-id>/publish/episode.md` — berkas publish dummy.

## Test

```bash
uv run pytest
scripts/check.sh
```

`scripts/check.sh` menjalankan ruff, mypy, dan pytest sekaligus; pre-commit hook memanggil script yang sama. Test memakai model palsu, sehingga tidak ada panggilan API berbayar.

## Smoke test API asli

Memakai kredit API. Jalankan setelah `.env` berisi kredensial. Cetak rencana dulu tanpa memanggil API:

```bash
uv run --env-file .env python scripts/smoke_deepseek.py --dry-run
```

Script tidak memanggil API tanpa `--yes`:

```bash
uv run --env-file .env python scripts/smoke_deepseek.py --yes
uv run --env-file .env python scripts/smoke_deepseek.py --deep --probe-thinking --yes
uv run --env-file .env python scripts/smoke_deepseek.py --publish --yes
```

`--deep` menambah Deep Agent `research` dan `qa`; `--probe-thinking` membandingkan `seo` dengan thinking dimatikan; `--publish` hanya menguji node publish lewat persetujuan otomatis. Tanpa `--yes`, script keluar dengan kode 2 sebelum panggilan pertama.
