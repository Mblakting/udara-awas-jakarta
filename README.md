# UDARA-AWAS Jakarta

Dashboard analitik untuk mengeksplorasi kualitas udara Jakarta dan pola risikonya dari data historis ISPU dan meteorologi. Produk ini menggabungkan eksplorasi tren, perbandingan stasiun, asosiasi cuaca, segmentasi deskriptif, dan prototipe simulasi risiko t+1.

**Nama Tim:** Rafa Jaya  
**Asal Sekolah:** SMKN 2 Klaten  
**Subtema:** Lingkungan

Dashboard menggunakan artefak analisis yang disediakan di repositori dan tidak membangun ulang pipeline atau mengganti angka sumber.

## Konteks dan tujuan

ISPU dapat berubah menurut waktu dan lokasi pemantauan. Dashboard ini membantu pengguna memahami pola dari data yang tersedia tanpa menyamakan asosiasi statistik dengan sebab-akibat atau hasil model dengan peringatan aktual.

Tujuan analisis:

1. Mendeskripsikan perubahan ISPU, kategori, dan parameter kritis di Jakarta.
2. Membandingkan sebaran ISPU dan proporsi hari berisiko antarstasiun.
3. Menguji asosiasi meteorologi dan ISPU, termasuk korelasi lag.
4. Menampilkan segmentasi K-Means secara deskriptif dan mengevaluasi prototipe simulasi risiko t+1.

## Dataset dan cakupan

- **Periode:** 1 Januari 2021–30 November 2023.
- **ISPU:** data DKI Jakarta yang bersumber dari [Portal Satu Data Jakarta](https://data.jakarta.go.id/).
- **Meteorologi historis:** Open-Meteo Historical Weather API ([dokumentasi](https://open-meteo.com/en/docs/historical-weather-api)).
- **Stasiun:** DKI1 Bundaran HI, DKI2 Kelapa Gading, DKI3 Jagakarsa, DKI4 Lubang Buaya, dan DKI5 Kebon Jeruk.
- **Artefak harian kota:** 1.064 baris; 1.063 nilai `max_ispu` valid.
- **Artefak harian stasiun:** 3.650 baris.
- **Variabel utama:** PM10, PM2.5, SO2, CO, O3, NO2, `max_ispu`, kategori, parameter kritis, suhu, kelembapan, curah hujan, dan variabel angin.

Nilai kosong dipertahankan sebagai missing, bukan diubah menjadi nol secara umum. Ambang risiko yang digunakan dashboard adalah ISPU > 100. Rincian audit dan evaluasi model tersedia di halaman **Data & Metode**.

## Fitur dashboard

- Filter rentang tanggal, stasiun, kategori ISPU, dan musim.
- Tren ISPU harian/mingguan, perbandingan musim, distribusi kategori, dan tren parameter.
- Perbandingan distribusi dan persentase hari berisiko antarstasiun.
- Korelasi cuaca lag 0–3 hari, scatter plot cuaca–ISPU, dan plot cluster.
- Simulator risiko t+1 berbasis artefak model yang tersedia.
- Ringkasan data, metode, audit, evaluasi model, dan deklarasi bantuan AI.

## Catatan ilmiah dan batasan

- Data bersifat historis sampai 30 November 2023; dashboard bukan pemantauan real-time.
- Korelasi cuaca–ISPU menunjukkan asosiasi statistik, bukan bukti sebab-akibat.
- K-Means adalah segmentasi deskriptif, bukan kategori kualitas udara resmi.
- Simulator t+1 merupakan prototipe edukatif, bukan sistem operasional, pengukuran aktual, atau peringatan resmi pemerintah.
- Evaluasi model berasal dari artefak yang disertakan; skor model eksperimen dengan cuaca t+1 bukan prediksi operasional.
- Rekomendasi perlu dibaca bersama cakupan, kelengkapan, dan keterbatasan data.

## AI Assistance Disclosure

| Tools AI | Tujuan penggunaan | Bagian karya terkait |
|---|---|---|
| Google Gemini | Perancangan pipeline pembersihan data ISPU, uji statistik non-parametrik, dan pemodelan prediksi t+1 | `UDARA_AWAS_Jakarta_Pipeline_Final.ipynb` |
| OpenAI ChatGPT | Perancangan konsep tata letak UI/UX dashboard, penyusunan struktur narasi ilmiah, dan draf ringkasan proyek | `app.py` dan dokumen ringkasan |
| AI Coding Agent VS Code | Implementasi antarmuka Streamlit, penyempurnaan responsivitas, dan debugging aplikasi | `app.py`, `udara_core.py`, dan `.streamlit/config.toml` |

## Menjalankan secara lokal

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Entry point aplikasi adalah `app.py`. Logika pemuatan artefak, KPI, filter, insight, dan simulator berada di `udara_core.py`. Seluruh path data dibangun relatif dari lokasi modul agar dapat dijalankan lokal maupun di Streamlit Community Cloud.

## Isi repositori

`data/processed/` menyertakan delapan artefak analisis: ringkasan audit, data harian kota, korelasi lag, ringkasan evaluasi model, koefisien bootstrap, model logistik, data harian stasiun, dan ringkasan stasiun.
