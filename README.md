# Borealis

Klien musik web gratis dan sumber terbuka. Satu berkas, tanpa build, tanpa pelacak.

## Cara pakai
1. Unggah `index.html` ke hosting statis apa pun (GitHub Pages, Cloudflare Pages, Netlify), atau jalankan lokal: `python3 -m http.server`.
2. Buka halaman, cari lagu, ketuk untuk memutar.
3. Tidak perlu pengaturan. Borealis memilih server Piped publik yang aktif secara otomatis dan berpindah ke server lain jika satu gagal. Pengguna lanjutan bisa mengisi server sendiri di Pengaturan.

## Server lokal (paling andal)
Server Piped publik sering mati atau memblokir akses dari browser. Untuk pencarian yang stabil, jalankan server kecil bawaan (butuh Python 3):

```
pip install -U yt-dlp
python server.py
```
Lalu buka `http://localhost:8000`. Borealis mendeteksinya otomatis dan tidak lagi memakai Piped. Di Android bisa dijalankan lewat Termux (`pkg install python`). Server hanya mendengarkan `127.0.0.1` secara default.

## Fitur
- Beranda: jelajahi genre, terakhir didengar, artis dan saran musik.
- Halaman artis: ketuk nama artis di pemutar, atau avatar artis di beranda.
- Lirik: tombol lirik di pemutar. Sumber LRCLIB (lrclib.net). Waktu per kata diperkirakan dari stempel waktu per baris.
- `python server.py --music` memakai pencarian YouTube Music (artis, durasi, dan sampul persegi).

## Cara kerja
- Pencarian: API Piped (`/search?filter=music_songs`). Daftar server diambil dari `piped-instances.kavin.rocks` (disimpan 6 jam), dengan daftar cadangan bawaan.
- Pemutaran: pemutar resmi YouTube (IFrame API), atau audio langsung via Piped (opsional).
- Data (lagu disukai, pengaturan) tersimpan di localStorage perangkat Anda.

## Screenshot
![Beranda](screenshot/Screenshot_2026-12-06-15-16-23-805_com.brave.browser.jpg)
![Player](screenshot/Screenshot_2026-12-06-15-17-36-583_com.brave.browser.jpg)
![Lirik](screenshot/Screenshot_2026-12-06-15-17-41-221_com.brave.browser.jpg)

## Catatan
Mode pemutar resmi mengikuti ketentuan YouTube, termasuk iklan yang mungkin ditampilkan YouTube. Mode aliran audio tidak memakai pemutar YouTube; periksa ketentuan layanan dan hukum setempat sebelum memakainya.

## Rencana lanjutan
Antrean yang bisa diurutkan ulang, playlist kustom, pencarian album dan artis, PWA offline, ~lirik~. 
