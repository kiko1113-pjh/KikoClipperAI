# KIKO CLIPPER AI — Android YouTube-link starter

Aplikasi Android native Kotlin + Jetpack Compose bertema biru gelap (versi proyek 1.2). Input sumber video dibatasi ke tautan YouTube (tidak ada upload galeri).

## Fitur Android saat ini
- Kolom tempel tautan YouTube (`youtube.com`, `youtu.be`, Shorts, dan embed URL).
- Pilihan durasi klip 15, 30, 45, 60, 90, atau 120 detik (pilihan tetap, bukan nilai slider sembarang).
- Pilihan rasio 9:16, 16:9, dan 1:1.
- Toggle subtitle otomatis bahasa Indonesia.
- Memeriksa tautan dan mengambil metadata publik video melalui backend.

## Status penting: inspeksi tautan vs. clipping
Tahap ini memvalidasi tautan dan mengambil metadata publik melalui endpoint YouTube oEmbed. **Pemotongan MP4 dari tautan YouTube belum diaktifkan.** API resmi YouTube tidak menyediakan endpoint umum untuk mengunduh file video dari URL watch. Backend sengaja tidak memakai pengunduh pihak ketiga atau mengakali pembatasan YouTube.

Agar clipping bisa benar-benar berjalan, perlu sumber media yang dapat diakses secara sah (misalnya file yang disediakan pemilik konten melalui storage/CDN miliknya atau integrasi resmi yang memberikan akses file), lalu sumber itu dapat diproses oleh pipeline transkripsi, pemilihan highlight, FFmpeg, dan subtitle. Jangan gunakan video tanpa izin/hak yang diperlukan.

## Backend
Backend FastAPI berada di `backend/`. Jalankan sesuai `backend/README.md`. Endpoint baru:
- `POST /api/youtube/inspect` — memeriksa URL dan mengambil metadata publik; tidak mengunduh video.
- `GET /health` — status layanan.

Pipeline lama `POST /api/clip` masih menerima file video yang diunggah langsung untuk pengujian backend, tetapi UI Android versi ini sengaja hanya menyediakan tautan YouTube sesuai permintaan.

## Hubungkan Android ke server
Ubah `API_BASE_URL` pada `app/build.gradle.kts` menjadi alamat HTTPS backend, misalnya `https://api.domainmu.com`.

## Build APK
1. Buka folder ini di Android Studio.
2. Pastikan JDK 17 dan Android SDK 35 tersedia.
3. Jalankan Gradle Sync.
4. Pilih **Build > Build Bundle(s) / APK(s) > Build APK(s)**.

## Batasan deployment
Ini source project, bukan server cloud yang sudah dideploy. APK belum dikompilasi di lingkungan ini karena Android SDK tidak tersedia. Sebelum penggunaan publik, tambahkan autentikasi, rate limit, batas ukuran, penghapusan file otomatis, HTTPS, dan pemantauan biaya API.


## Status pengerjaan versi 1.2
- UI Android tetap link-only sesuai permintaan: tidak ada pemilih/upload galeri.
- Pilihan durasi ditetapkan ke 15/30/45/60/90/120 detik.
- Tombol diberi label jujur “Cek Tautan YouTube”; pengecekan metadata tidak diklaim sebagai clipping.
- Versi aplikasi dinaikkan menjadi 1.2.0 (versionCode 2).

## Mengapa link YouTube saja belum bisa menghasilkan MP4?
YouTube Data API/oEmbed dapat memberi metadata publik, tetapi bukan byte video untuk diedit. Untuk alur yang benar-benar otomatis tanpa upload galeri, pemilik video perlu menghubungkan sumber media yang sah (misalnya storage/CDN miliknya atau layanan media yang memberikan akses unduh melalui API resmi). Alternatif lain adalah alur OAuth pemilik konten untuk mengambil data/caption yang memang diizinkan API, tetapi itu sendiri tetap tidak memberikan file video. Jangan meminta pengguna memasukkan cookie atau kredensial YouTube ke aplikasi.

## Build status
Source project disiapkan untuk Android Studio, JDK 17, dan Android SDK 35. APK belum dibangun atau diuji pada perangkat karena Android SDK/Gradle tidak tersedia di lingkungan penyusunan ini. Setelah mengatur `API_BASE_URL` ke backend HTTPS milikmu, lakukan Gradle Sync dan Build APK di Android Studio.

## Build APK langsung dari HP (GitHub Actions)
Proyek menyertakan workflow `.github/workflows/android-apk.yml` untuk membangun APK debug di cloud, sehingga tidak perlu memasang Android Studio di HP.

1. Buat repository baru di GitHub melalui browser HP (pilih **Add a README** boleh tidak dicentang).
2. Upload seluruh isi folder proyek ini ke repository, termasuk folder tersembunyi `.github/workflows/`.
3. Buka tab **Actions** pada repository dan pilih workflow **Build KIKO CLIPPER AI APK**.
4. Tekan **Run workflow** lalu tunggu sampai proses selesai.
5. Buka hasil run yang berhasil, cari bagian **Artifacts**, lalu unduh `KIKO-CLIPPER-AI-debug-apk`.
6. Ekstrak ZIP artifact dan instal `app-debug.apk` di Android. Android mungkin meminta izin instal aplikasi dari sumber tersebut.

APK debug ini untuk pengujian. Karena `API_BASE_URL` masih berupa placeholder, tombol pemeriksaan link akan memberi tahu bahwa server belum dipasang. Workflow ini hanya membangun APK; workflow tidak meng-host backend atau menyediakan API key.
