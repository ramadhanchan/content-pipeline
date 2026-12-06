# 09: Smoke test ke API DeepSeek asli

**What to build:** Membuktikan bahwa node terstruktur benar-benar bekerja terhadap API asli, bukan hanya terhadap model palsu. Ticket ini dijalankan manusia karena memerlukan kredensial dan membakar kredit; hasilnya dicatat sebagai keputusan implementasi, bukan kode test otomatis.

**Blocked by:** 05

**Status:** done

- [x] Setiap node terstruktur dijalankan sekali terhadap API asli dan menghasilkan keluaran yang lolos validasi tipe
- [x] Metode structured output yang bekerja dicatat; bila metode pertama tidak didukung provider, metode pengganti yang dipakai dicatat
- [x] Perilaku thinking mode dicatat, termasuk apakah mematikannya untuk tier murah benar-benar berpengaruh
- [x] Temuan yang mengubah keputusan implementasi dikembalikan ke spec, bukan dibiarkan di kepala

## Cara menjalankan

Skrip siap pakai: `scripts/smoke_deepseek.py`.

1. Isi `DEEPSEEK_API_KEY` di `.env`.
2. Jalankan node terstruktur (outline, script, hooks, cover, seo, checks):
   `uv run --env-file .env python scripts/smoke_deepseek.py`
3. Tambahkan `--deep` untuk ikut menjalankan Deep Agent research dan qa; `--probe-thinking` membandingkan seo dengan thinking dimatikan; `--publish` menguji node publish (panggilan lebih banyak).
4. Catat keluaran tabel, bagian "Metode structured output", dan bagian "Thinking mode" di bawah ini.

## Hasil

Dijalankan 2026-12-02 terhadap model asli.

- `outline`, `script`, `hooks`, `cover`, `seo` lolos validasi; `checks` lolos sebagai kode murni.
- Dengan `--deep`, `research` dan `qa` juga lolos tanpa error 400. Pemakaian subagent spesifik diverifikasi oleh test dengan model palsu, bukan oleh smoke test ini.
- Node `publish` diuji lewat `--publish` (persetujuan otomatis) dan menulis berkas publish.
- Metode structured output yang dipakai: prompt JSON + parser kode. Tidak memakai `with_structured_output`, `json_schema`, `json_mode`, atau function calling.
- Thinking mode menyala di kedua tier. Dengan `extra_body={"thinking": {"type": "disabled"}}`, `seo` turun dari sekitar 2,5 detik ke 0,9 detik, `reasoning_content` hilang, dan keluaran tetap lolos validasi.
- Temuan yang diperbaiki: model menyalin durasi ke label Beat (`Hook (3s)`); prompt kini memisahkan label dari durasi dan parser menoleransi sufiks durasi.
- Keputusan: thinking dibiarkan menyala; mematikannya untuk tier murah dicatat di spec sebagai optimisasi lanjutan.

### Ulangan setelah refactor (2026-12-06)

- `--deep` lolos 8/8 node: `research`, `outline`, `script`, `hooks`, `cover`, `seo`, `checks`, `qa`.
- `--publish` lolos dan menulis `publish/episode.md`.
- Thinking mode tetap menyala di kedua tier; tidak ada keputusan yang berubah.

