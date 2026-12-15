# KIKO CLIPPER AI — Backend MVP

Backend awal untuk menganalisis video berbahasa Indonesia, memilih hingga 5 highlight, memotong video, membuat subtitle SRT, dan membakar subtitle ke MP4.

## Persyaratan
- Docker (disarankan) atau Python 3.11+
- FFmpeg + FFprobe (jika menjalankan tanpa Docker)
- OpenAI API key dengan akses audio transcription dan chat completions

## Menjalankan dengan Docker
1. Salin `.env.example` menjadi `.env` dan isi `OPENAI_API_KEY`.
2. Jalankan:

```bash
docker build -t kiko-clipper-backend .
docker run --rm -p 8000:8000 --env-file .env -v kiko-outputs:/app/outputs kiko-clipper-backend
```

Cek `http://localhost:8000/health` dan dokumentasi API di `http://localhost:8000/docs`.

## Endpoint
`POST /api/clip` sebagai multipart form:
- `video`: file video
- `max_duration`: 15, 30, 45, 60, 90, atau 120
- `aspect_ratio`: `9:16`, `16:9`, atau `1:1`

Respons mengandung `clips[]` dengan `video_url` dan `subtitle_url`. Gunakan base URL server untuk membentuk URL penuh.

## Penting sebelum produksi
- Jangan pernah menaruh API key di APK. Simpan hanya di environment server.
- Atur autentikasi, rate limit, kuota, kebijakan retensi/penghapusan video, dan batas biaya sebelum dibuka untuk publik.
- Tambahkan penyimpanan objek (misalnya S3-compatible) dan worker antrean untuk video panjang/banyak pengguna.
- Endpoint ini MVP sinkron; koneksi bisa timeout untuk video besar. Batasi upload dan gunakan job queue untuk produksi.
- AI memilih momen berdasarkan transkrip; momen visual tanpa dialog, musik, dan aksi visual belum dinilai secara khusus.
- Hasil auto-crop sederhana memakai crop tengah. Face tracking / active speaker framing belum disertakan.


## Catatan untuk mode tautan YouTube
Endpoint `/api/youtube/inspect` hanya memeriksa URL dan membaca metadata publik dari oEmbed. Endpoint tersebut sengaja mengembalikan `processable: false`, karena API publik YouTube tidak memberikan file video yang dapat dipotong. Jangan menambahkan pengunduh tidak resmi, mengambil cookie pengguna, atau melewati pembatasan akses. Untuk pemrosesan MP4, integrasikan sumber media yang diberikan secara sah oleh pemilik konten melalui API/storage yang memang menyediakan akses file. Endpoint `/api/clip` saat ini hanya untuk pengujian internal dengan file yang diunggah langsung; UI Android tidak menampilkan fitur upload.
