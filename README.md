# Video Processing Studio

Aplikasi praktikum Teknik Pengolahan Multimedia untuk membaca satu video MP4, mengolah frame, dan mengekspor video baru. Antarmuka berjalan di browser melalui Streamlit. Gunakan satu MP4 yang sama saat menguji semua fitur agar hasilnya mudah dibandingkan.

## Instalasi di Windows

Panduan ini menggunakan PowerShell dan Python 3.13. Jalankan perintah dari folder yang berisi `projek.py` dan `requirements.txt`.

1. Pasang [Python 3.13](https://www.python.org/downloads/windows/) dan aktifkan opsi untuk menambahkan Python ke PATH.
2. Unduh [FFmpeg untuk Windows](https://ffmpeg.org/download.html#build-windows) yang mendukung libx264 dan AAC. Ekstrak arsip, lalu tambahkan folder yang berisi `ffmpeg.exe` (biasanya `bin`) ke **Environment Variables → Path** pengguna. Buka kembali terminal.
3. Di halaman GitHub proyek, pilih **Code → Download ZIP**, ekstrak arsip, lalu buka folder hasil ekstraksi di VS Code. Pilih **Terminal → New Terminal**. Jika sudah memiliki folder proyek, gunakan folder itu langsung.

Periksa versi Python dan FFmpeg, lalu buat lingkungan Python khusus proyek dan pasang library.

```powershell
python --version
ffmpeg -version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

| Library | Fungsi |
| --- | --- |
| Streamlit | Menampilkan pilihan file, kontrol, pratinjau, dan tombol unduh. |
| OpenCV (opencv-python) | Membaca metadata dan frame, mengubah warna, menghitung selisih, dan membuat PNG. |
| NumPy | Mengatur kecerahan dan kontras serta membatasi intensitas piksel ke 0–255. |
| Pillow | Menggambar teks watermark pada lapisan transparan. |

FFmpeg adalah program terpisah yang diperlukan untuk transformasi, pemotongan, dan ekspor video dengan watermark. Versi library Python tercantum di [requirements.txt](requirements.txt).

## Menjalankan aplikasi

Setiap kali ingin membuka aplikasi, jalankan perintah ini dari folder proyek.

```powershell
.\.venv\Scripts\python.exe -m streamlit run projek.py
```

Buka **Local URL** yang muncul di terminal jika browser belum terbuka otomatis. Biarkan terminal aktif selama aplikasi digunakan. Tekan **Ctrl+C** di terminal untuk menghentikannya.

## Cara menggunakan sembilan fitur

### 1. Input video

Klik **Pilih satu video MP4** dan pilih satu berkas. Untuk mencoba seluruh contoh di bawah, gunakan video berdurasi lebih dari 5 detik yang memuat gerakan. Jika video gagal dibuka, periksa apakah berkas dapat diputar dan memiliki format MP4 yang valid.

### 2. Informasi video

Baca resolusi (lebar × tinggi), FPS (frame per detik), jumlah frame, dan durasi. Aplikasi membagi jumlah frame dengan FPS untuk memperkirakan durasi. Misalnya, 380 frame pada 30 FPS menghasilkan sekitar 12,67 detik.

### 3. Ekstraksi frame

Periksa tiga cuplikan di sekitar 10%, 50%, dan 90% urutan frame. Keterangan di bawah gambar menunjukkan nomor frame dan perkiraan waktunya. Untuk menyimpan cuplikan asli, klik **Unduh frame** pada masing-masing gambar di menu Ekstraksi Frame.

### 4. Pengolahan frame

Pilih satu cuplikan dan bandingkan gambar asli di kiri dengan hasil di kanan. Coba setiap pengaturan secara terpisah agar perubahannya terlihat jelas.

| Kontrol | Contoh pengujian | Hasil yang diharapkan |
| --- | --- | --- |
| Grayscale | Centang kotak grayscale. | Warna berubah menjadi tingkat abu-abu. |
| Kecerahan (brightness) | Matikan grayscale dan ubah dari 0 ke +30. | Intensitas piksel naik sehingga gambar lebih terang. |
| Kontras (contrast) | Kembalikan kecerahan ke 0 dan naikkan kontras dari 1,0 ke 1,5. | Perbedaan intensitas terhadap abu-abu tengah (128) membesar. |

Unduh tiap variasi sebelum mengganti pengaturan. Beri nama berbeda, misalnya `grayscale.png`, `cerah_30.png`, dan `kontras_1_5.png`.

### 5. Perbedaan dua frame berurutan

Masukkan **Nomor frame pertama** pada bagian yang memiliki gerakan. Misalnya, pilih 30 untuk membandingkan frame 30 dan 31. Gambar ketiga menunjukkan selisih absolut intensitas grayscale tiap piksel. Hitam berarti intensitas sama. Semakin terang piksel, semakin besar perubahannya. Klik **Unduh selisih sebagai PNG**.

### 6. Transformasi video

Pilih **Jenis transformasi**, atur parameternya, lalu klik **Proses video**. Putar pratinjau dan klik **Unduh MP4 hasil** sebelum mencoba pilihan berikutnya.

| Pilihan | Pengaturan dan cara memeriksa hasil |
| --- | --- |
| Resize | Pilih 50%, 75%, atau 150%. Pada 50%, video 576 × 1024 menjadi 288 × 512 piksel. |
| Rotasi | Pilih 90°, 180°, atau 270° searah jarum jam. Lebar dan tinggi bertukar pada 90° dan 270°. |
| Flip | Horizontal menukar kiri dan kanan. Vertikal menukar atas dan bawah. |

### 7. Pemotongan video (slicing)

Atur **Waktu mulai** dan **Waktu selesai** dalam detik. Waktu mulai harus lebih kecil dari waktu selesai dan keduanya harus berada dalam durasi video. Misalnya, pilih detik 2 sampai 5, klik **Potong video**, lalu periksa apakah hasilnya sekitar 3 detik. Klik **Unduh MP4 potongan**.

### 8. Watermark teks

Masukkan teks, pilih salah satu dari empat sudut, dan atur ukuran huruf antara 8 dan 96 piksel. Coba teks “Kelompok TPM” di bawah kanan dengan ukuran 32 piksel. Klik **Tambahkan watermark**, periksa posisinya selama pemutaran, lalu klik **Unduh MP4 watermark**. Jika tulisan terlalu lebar, pendekkan teks atau perkecil ukurannya.

### 9. Penyimpanan dan pemeriksaan hasil

Setiap operasi video memakai MP4 yang dipilih di bagian atas halaman. Tombol unduh menyimpan berkas baru melalui browser. Simpan hasil sebelum mengganti video atau parameter. Buka kembali PNG dan putar setiap MP4 sampai selesai untuk memastikan hasilnya sesuai dan video asli tetap utuh.

Jika ekspor gagal, jalankan `ffmpeg -version` di terminal yang digunakan untuk menjalankan aplikasi. Jika perintah belum dikenali, periksa PATH, buka ulang VS Code, lalu jalankan aplikasi kembali.

## Navigasi antarmuka

Gunakan sidebar untuk membuka Beranda, Ekstraksi Frame, Pengolahan Frame, Frame Difference, Transformasi Video, Video Slicing, dan Video Watermark. Tombol unduh tersedia pada halaman hasil masing-masing. Tema putih-biru berada di `.streamlit/config.toml`. Jika library sudah terpasang langsung pada Python, jalankan `python -m streamlit run projek.py` tanpa virtual environment.
