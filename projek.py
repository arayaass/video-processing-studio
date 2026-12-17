from math import isfinite
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageDraw, ImageFont


def baca_video(path):
    video = cv2.VideoCapture(str(path))
    try:
        if not video.isOpened():
            raise ValueError("Video gagal dibuka. Coba pilih file MP4 lain.")

        lebar = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
        tinggi = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = video.get(cv2.CAP_PROP_FPS)
        jumlah = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
        if not isfinite(fps) or fps <= 0 or min(lebar, tinggi, jumlah) <= 0:
            raise ValueError("Informasi video tidak lengkap. Coba pilih MP4 lain.")

        # Indeks dimulai dari nol. Untuk video pendek, ambil semua frame yang ada.
        indeks = range(jumlah) if jumlah < 3 else [
            round((jumlah - 1) * bagian) for bagian in (0.1, 0.5, 0.9)
        ]
        sampel = []
        for i in indeks:
            if not video.set(cv2.CAP_PROP_POS_FRAMES, i):
                raise ValueError(f"Posisi frame ke-{i + 1} tidak dapat ditemukan.")
            berhasil, frame = video.read()
            if not berhasil:
                raise ValueError(f"Frame ke-{i + 1} gagal dibaca. Coba MP4 lain.")
            sampel.append((i, cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
        return lebar, tinggi, fps, jumlah, sampel
    finally:
        video.release()


def olah_frame(gambar, grayscale, kecerahan, kontras):
    if grayscale:
        gambar = cv2.cvtColor(gambar, cv2.COLOR_RGB2GRAY)
    # Atur kontras terhadap abu-abu tengah, lalu geser kecerahan.
    nilai = (gambar.astype(np.float32) - 128) * kontras + 128 + kecerahan
    return np.clip(np.rint(nilai), 0, 255).astype(np.uint8)


def tampilkan_perbedaan(path, jumlah):
    st.subheader("Perbedaan dua frame berurutan")
    if jumlah < 2:
        st.info("Pilih video dengan minimal dua frame untuk melihat perbedaannya.")
        return

    nomor = st.number_input("Nomor frame pertama", min_value=1, max_value=jumlah - 1,
                            value=1, step=1)
    video = cv2.VideoCapture(str(path))
    try:
        if not video.set(cv2.CAP_PROP_POS_FRAMES, nomor - 1):
            st.error("Posisi frame pertama gagal ditemukan.")
            return
        ok_a, frame_a = video.read()
        ok_b, frame_b = video.read()
    finally:
        video.release()
    if not (ok_a and ok_b):
        st.error("Pasangan frame ini gagal dibaca. Coba nomor yang lebih kecil.")
        return

    abu_a = cv2.cvtColor(frame_a, cv2.COLOR_BGR2GRAY)
    abu_b = cv2.cvtColor(frame_b, cv2.COLOR_BGR2GRAY)
    selisih = cv2.absdiff(abu_a, abu_b)
    kiri, tengah, kanan = st.columns(3)
    kiri.image(frame_a, channels="BGR", caption=f"Frame ke-{nomor}")
    tengah.image(frame_b, channels="BGR", caption=f"Frame ke-{nomor + 1}")
    kanan.image(selisih, caption="Selisih intensitas")
    st.caption("Semakin terang suatu bagian, semakin besar perubahan intensitasnya.")
    berhasil, png = cv2.imencode(".png", selisih)
    if berhasil:
        st.download_button("Unduh selisih sebagai PNG", png.tobytes(),
                           file_name=f"selisih_{nomor}_{nomor + 1}.png", mime="image/png")


def buat_watermark(path, teks, posisi, ukuran, lebar, tinggi):
    gambar = Image.new("RGBA", (lebar, tinggi))
    pena = ImageDraw.Draw(gambar)
    try:
        font = ImageFont.truetype("arial.ttf", ukuran)
    except OSError:
        font = ImageFont.load_default(size=ukuran)
    kiri, atas, kanan, bawah = pena.textbbox((0, 0), teks, font=font, stroke_width=1)
    w, h = kanan - kiri, bawah - atas
    tepi = min(12, min(lebar, tinggi) // 20)
    if w + 2 * tepi > lebar or h + 2 * tepi > tinggi:
        raise ValueError("Teks melebihi ukuran video. Pendekkan teks atau perkecil huruf.")
    x = tepi if posisi.endswith("kiri") else lebar - tepi - w
    y = tepi if posisi.startswith("Atas") else tinggi - tepi - h
    pena.text((x - kiri, y - atas), teks, fill="white", font=font,
              stroke_width=1, stroke_fill="black")
    gambar.save(path)


def ekspor_video(path, tujuan, filter_video="null", rentang=None, watermark=None):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("FFmpeg diperlukan untuk ekspor MP4. Pasang FFmpeg dan tambahkan ke PATH.")
    # H.264 dengan format yuv420p memerlukan ukuran genap di kedua sisi.
    argumen = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n"]
    if rentang:
        mulai, selesai = rentang
        argumen += ["-ss", str(mulai)]
    argumen += ["-i", str(path)]
    pad = "pad=ceil(iw/2)*2:ceil(ih/2)*2"
    if watermark:
        lapisan = path.with_name("watermark.png")
        buat_watermark(lapisan, *watermark)
        argumen += ["-i", str(lapisan), "-filter_complex", f"[0:v:0][1:v:0]overlay,{pad}[v]",
                    "-map", "[v]"]
    else:
        argumen += ["-map", "0:v:0", "-vf", f"{filter_video},{pad}"]
    if rentang:
        argumen += ["-t", str(selesai - mulai)]
    proses = subprocess.run(argumen + [
        "-map", "0:a:0?",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
        "-movflags", "+faststart", str(tujuan),
    ], capture_output=True)
    if proses.returncode or not tujuan.is_file() or tujuan.stat().st_size == 0:
        raise ValueError("Ekspor MP4 gagal. Periksa apakah video dapat diputar dan ruang penyimpanan cukup.")


def tampilkan_transformasi(path, unggahan):
    st.subheader("Transformasi video")
    jenis = st.selectbox("Jenis transformasi", ["Resize", "Rotasi", "Flip"])
    if jenis == "Resize":
        persen = st.selectbox("Ukuran terhadap video asli", [50, 75, 150],
                              format_func=lambda nilai: f"{nilai}%")
        skala = persen / 100
        filter_video = f"scale=max(2\\,round(iw*{skala}/2)*2):max(2\\,round(ih*{skala}/2)*2)"
        label = f"resize_{persen}persen"
    elif jenis == "Rotasi":
        sudut = st.selectbox("Sudut searah jarum jam", [90, 180, 270],
                             format_func=lambda nilai: f"{nilai}°")
        filter_video = {90: "transpose=clock", 180: "hflip,vflip", 270: "transpose=cclock"}[sudut]
        label = f"rotasi_{sudut}"
    else:
        arah = st.selectbox("Arah flip", ["Horizontal", "Vertikal"])
        filter_video = "hflip" if arah == "Horizontal" else "vflip"
        label = f"flip_{arah.lower()}"

    kontrol_ekspor(path, unggahan, "transformasi", label, "Proses video",
                   "Unduh MP4 hasil", filter_video=filter_video)


def kontrol_ekspor(path, unggahan, kunci, label, tombol, unduh, **parameter):
    identitas = (unggahan.file_id, label, parameter)
    hasil = st.session_state.get(kunci)
    if hasil and hasil[0] != identitas:
        del st.session_state[kunci]
        hasil = None
    if st.button(tombol, type="primary"):
        tujuan = path.with_name(f"{kunci}.mp4")
        with st.spinner("Memproses video…"):
            try:
                ekspor_video(path, tujuan, **parameter)
            except ValueError as pesan:
                st.error(str(pesan))
                return
            hasil = (identitas, tujuan.read_bytes())
            st.session_state[kunci] = hasil
    if hasil:
        nama = f"{Path(unggahan.name).stem}_{label}.mp4"
        st.success("Video berhasil diproses.")
        kiri, kanan = st.columns(2)
        with kiri:
            st.markdown("**Video asli**")
            st.video(unggahan.getvalue())
        with kanan:
            st.markdown("**Hasil pengolahan**")
            st.video(hasil[1])
        st.download_button(unduh, hasil[1], file_name=nama, mime="video/mp4", type="primary")


def tampilkan_slicing(path, unggahan, durasi):
    st.subheader("Potong video")
    kiri, kanan = st.columns(2)
    mulai = kiri.number_input("Waktu mulai (detik)", min_value=0.0, max_value=durasi,
                              value=0.0, step=0.1, format="%.3f")
    selesai = kanan.number_input("Waktu selesai (detik)", min_value=0.0, max_value=durasi,
                                  value=durasi, step=0.1, format="%.3f")
    if mulai < selesai:
        st.caption(f"Durasi potongan: {selesai - mulai:.3f} detik")
        kontrol_ekspor(path, unggahan, "potongan", f"potong_{mulai:g}s_{selesai:g}s",
                       "Potong video", "Unduh MP4 potongan", rentang=(mulai, selesai))
    else:
        st.warning("Waktu selesai harus lebih besar daripada waktu mulai.")



def tampilkan_watermark(path, unggahan, lebar, tinggi):
    st.subheader("Watermark teks")
    teks = st.text_input("Teks watermark", value="Video Processing Studio", max_chars=120).strip()
    posisi = st.selectbox("Posisi watermark", ["Bawah kanan", "Bawah kiri", "Atas kanan", "Atas kiri"])
    ukuran = st.slider("Ukuran huruf (piksel)", 8, 96, 24)
    if teks:
        label = f"watermark_{posisi.lower().replace(' ', '_')}_{ukuran}px"
        kontrol_ekspor(path, unggahan, "tanda_teks", label, "Tambahkan watermark",
                       "Unduh MP4 watermark", watermark=(teks, posisi, ukuran, lebar, tinggi))
    else:
        st.info("Isi teks watermark untuk melanjutkan.")


def main():
    st.set_page_config(page_title="Video Processing Studio", layout="wide", initial_sidebar_state="expanded")
    st.markdown("""<style>
    .block-container {max-width: 1200px; padding-top: 2.4rem; padding-bottom: 3rem;}
    [data-testid="stSidebar"] {border-right: 1px solid #dbe5f0;}
    [data-testid="stMetric"] {border: 1px solid #dbe5f0; border-radius: 10px; padding: 14px; background: #ffffff;}
    [data-testid="stFileUploaderDropzone"] {background: #EFF6FF; border: 1px dashed #93C5FD; border-radius: 10px;}
    .st-key-navigasi_studio [data-testid="stVerticalBlock"] {gap: .35rem;}
    .st-key-navigasi_studio button {justify-content: flex-start; text-align: left; min-height: 2.7rem; border-radius: 8px; padding: .55rem .75rem; box-shadow: none;}
    .st-key-navigasi_studio button[kind="secondary"] {background: transparent; border: 1px solid transparent; color: #1E293B;}
    .st-key-navigasi_studio button[kind="secondary"]:hover {background: #DBEAFE; border-color: #DBEAFE; color: #1E293B;}
    .st-key-navigasi_studio button[kind="primary"] {background: #2563EB; border-color: #2563EB; color: white;}
    .st-key-navigasi_studio button {justify-content: flex-start !important; text-align: left !important; gap: .65rem; padding-left: .8rem !important;}
    .st-key-navigasi_studio button > div {justify-content: flex-start !important; text-align: left !important; flex: 0 1 auto;}
    .st-key-navigasi_studio button [data-testid="stMarkdownContainer"] {text-align: left !important; width: auto !important;}
    .st-key-navigasi_studio button p {text-align: left !important; margin: 0;}
    .studio-brand {display:flex; align-items:center; gap:10px; margin: 0 0 6px;}
    .studio-brand svg {flex-shrink:0;}
    .studio-brand-name {font-size:1rem; font-weight:700; line-height:1.3; color:#1E293B;}
    .studio-brand-name span, .studio-heading span {color:#2563EB;}
    .studio-heading {font-size:2rem; font-weight:700; letter-spacing:-.035em; line-height:1.2; color:#1E293B; margin:0 0 .4rem;}
    h1 {letter-spacing: -0.035em; font-size: 2.1rem;}
    </style>""", unsafe_allow_html=True)
    with st.sidebar:
        st.markdown("""<div class="studio-brand">
        <svg width="38" height="38" viewBox="0 0 38 38" aria-hidden="true">
          <rect width="38" height="38" rx="9" fill="#2563EB"/>
          <rect x="7" y="10" width="24" height="18" rx="3" fill="none" stroke="white" stroke-width="1.7"/>
          <path d="M16 15 L23 19 L16 23 Z" fill="white"/>
        </svg>
        <div class="studio-brand-name">Video Processing<br><span>Studio</span></div>
        </div>""", unsafe_allow_html=True)
        st.caption("Ruang kerja pengolahan video")
        st.divider()
        daftar_menu = [
            ("Beranda", ":material/home:"),
            ("Ekstraksi Frame", ":material/imagesmode:"),
            ("Pengolahan Frame", ":material/tune:"),
            ("Frame Difference", ":material/compare:"),
            ("Transformasi Video", ":material/transform:"),
            ("Video Slicing", ":material/content_cut:"),
            ("Video Watermark", ":material/text_fields:"),
        ]
        if "menu_aktif" not in st.session_state:
            st.session_state.menu_aktif = "Beranda"
        with st.container(key="navigasi_studio"):
            for nama, ikon in daftar_menu:
                st.button(nama, icon=ikon, key=f"nav_{nama}",
                          type="primary" if st.session_state.menu_aktif == nama else "secondary",
                          use_container_width=True,
                          on_click=lambda pilihan=nama: st.session_state.update(menu_aktif=pilihan))
        menu = st.session_state.menu_aktif
        st.divider()
        st.caption("Pendidikan Komputer | FKIP ULM")
    st.markdown('<div class="studio-heading">Video Processing <span>Studio</span></div>', unsafe_allow_html=True)
    st.caption("Aplikasi pengolahan video digital berbasis Python dan OpenCV.")
    st.divider()
    with st.container(border=True):
        st.markdown("**Input video**")
        unggahan = st.file_uploader("Pilih satu video MP4", type=["mp4"], key="video_input")
    if unggahan is None:
        st.info("Unggah video MP4 untuk memulai pengolahan.")
        if menu == "Beranda":
            st.subheader("Informasi video")
            for kolom, label in zip(st.columns(4), ["Resolusi", "FPS", "Jumlah frame", "Durasi"]):
                kolom.metric(label, "—")
        return
    try:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "input.mp4"
            path.write_bytes(unggahan.getbuffer())
            lebar, tinggi, fps, jumlah, sampel = baca_video(path)
            durasi = jumlah / fps
            if menu == "Beranda":
                tampilkan_info(lebar, tinggi, fps, jumlah)
                st.subheader("Video asli")
                kiri, kanan = st.columns([2, 1])
                kiri.video(unggahan.getvalue())
                kanan.markdown("**Video siap digunakan**")
                kanan.caption("Pilih menu di sebelah kiri untuk mulai mengolah video. Hasil dapat diunduh pada setiap halaman fitur.")
            elif menu == "Ekstraksi Frame":
                tampilkan_ekstraksi(sampel, jumlah, fps)
            elif menu == "Pengolahan Frame":
                tampilkan_pengolahan(sampel)
            elif menu == "Frame Difference":
                tampilkan_perbedaan(path, jumlah)
            elif menu == "Transformasi Video":
                tampilkan_transformasi(path, unggahan)
            elif menu == "Video Slicing":
                tampilkan_slicing(path, unggahan, durasi)
            elif menu == "Video Watermark":
                tampilkan_watermark(path, unggahan, lebar, tinggi)
    except ValueError as pesan:
        st.error(str(pesan))
    except (OSError, cv2.error):
        st.error("Video gagal diproses. Periksa file MP4 dan ruang penyimpanan.")


def tampilkan_info(lebar, tinggi, fps, jumlah):
    st.subheader("Informasi video")
    resolusi, laju, total, durasi = st.columns(4)
    resolusi.metric("Resolusi", f"{lebar} × {tinggi}")
    laju.metric("FPS", f"{fps:.2f}")
    total.metric("Jumlah frame", jumlah)
    durasi.metric("Durasi", f"{jumlah / fps:.2f} detik")



def tampilkan_ekstraksi(sampel, jumlah, fps):
    st.subheader("Frame dari waktu berbeda")
    if jumlah < 3:
        st.warning(f"Video hanya memiliki {jumlah} frame. Pilih video dengan minimal tiga frame untuk pengujian.")
    for kolom, (i, gambar) in zip(st.columns(len(sampel)), sampel):
        kolom.image(gambar, caption=f"Frame ke-{i + 1} · ≈ {i / fps:.3f} detik")
        berhasil, png = cv2.imencode(".png", cv2.cvtColor(gambar, cv2.COLOR_RGB2BGR))
        if berhasil:
            kolom.download_button("Unduh frame", png.tobytes(), file_name=f"frame_{i+1}.png", mime="image/png", key=f"unduh_frame_{i}")



def tampilkan_pengolahan(sampel):
    st.subheader("Pengolahan frame")
    pilihan = st.selectbox("Pilih frame", range(len(sampel)),
                           format_func=lambda n: f"Frame ke-{sampel[n][0] + 1}")
    indeks, asli = sampel[pilihan]
    grayscale = st.checkbox("Grayscale (hitam putih)")
    kecerahan = st.slider("Kecerahan (brightness)", -100, 100, 0)
    kontras = st.slider("Kontras (contrast)", 0.0, 3.0, 1.0, 0.1)
    hasil = olah_frame(asli, grayscale, kecerahan, kontras)
    kiri, kanan = st.columns(2)
    kiri.image(asli, caption="Frame asli")
    kanan.image(hasil, caption="Hasil pengolahan")
    untuk_png = cv2.cvtColor(hasil, cv2.COLOR_RGB2BGR) if hasil.ndim == 3 else hasil
    berhasil, png = cv2.imencode(".png", untuk_png)
    if berhasil:
        st.download_button("Unduh hasil sebagai PNG", png.tobytes(),
                           file_name=f"frame_{indeks + 1}_hasil.png", mime="image/png")


if __name__ == "__main__":
    main()
