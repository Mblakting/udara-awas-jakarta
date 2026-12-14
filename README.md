# UDARA-AWAS Jakarta: Analisis Pola Risiko Kualitas Udara dan Prototipe Peringatan Dini Berbasis Data ISPU 2021–2023

Dashboard analitik untuk mengeksplorasi kualitas udara Jakarta dan pola risikonya dari data historis ISPU dan meteorologi. Produk ini mendukung tema **Data for Better Future: From Data to Insight, From Insight to Solution** melalui eksplorasi tren, perbandingan stasiun, asosiasi cuaca, segmentasi deskriptif, dan prototipe simulasi risiko t+1.

**Nama Tim:** Rafa Jaya<br>
**Ketua Tim:** Rahmad Tegar Yurianto<br>
**Asal Sekolah:** SMKN 2 Klaten  
**Subtema:** Lingkungan

**Dashboard:** [https://udara-awas-jakarta.streamlit.app/](https://udara-awas-jakarta.streamlit.app/)
**Source code:** [https://github.com/Mblakting/udara-awas-jakarta](https://github.com/Mblakting/udara-awas-jakarta)

Dashboard menggunakan artefak analisis yang disediakan di repositori dan tidak membangun ulang pipeline atau mengganti angka sumber.

## Konteks dan tujuan

Lonjakan ISPU > 100 masuk kategori Tidak Sehat dan perlu menjadi perhatian kesehatan serta lingkungan. Data yang dianalisis bersifat historis sampai 30 November 2023; dashboard ini bukan pengukuran waktu nyata dan tidak memberi peringatan kondisi udara saat ini.

Tujuan analisis:

1. Bagaimana pola temporal dan perbedaan risiko ISPU antara musim hujan dan kemarau?
2. Bagaimana distribusi ISPU dan proporsi hari berisiko berbeda di lima stasiun DKI1–DKI5?
3. Bagaimana asosiasi statistik variabel meteorologi dengan ISPU pada lag 0–3 hari, dan bagaimana profil cluster K-Means secara deskriptif?
4. Seberapa jauh model pada artefak dapat menyimulasikan risiko hari berikutnya (t+1), dan apa batasan penggunaannya?

## Dataset dan cakupan

- **Periode:** 1 Januari 2021–30 November 2023.
- **ISPU:** data DKI Jakarta yang bersumber dari [Satu Data Provinsi DKI Jakarta / Portal Satu Data Jakarta](https://data.jakarta.go.id/).
- **Meteorologi historis:** Open-Meteo Historical Weather API ([dokumentasi](https://open-meteo.com/en/docs/historical-weather-api)).
- **Stasiun:** DKI1 Bundaran HI, DKI2 Kelapa Gading, DKI3 Jagakarsa, DKI4 Lubang Buaya, dan DKI5 Kebon Jeruk.
- **Artefak harian kota:** 1.064 baris; 1.063 nilai `max_ispu` valid.
- **Artefak harian stasiun:** 3.650 baris.
- **Variabel utama:** PM10, PM2.5, SO2, CO, O3, NO2, `max_ispu`, kategori, parameter kritis, suhu, kelembapan, curah hujan, dan variabel angin.

Nilai kosong dipertahankan sebagai missing, bukan diubah menjadi nol secara umum. Dari 1.064 hari kalender, 1.063 memiliki ISPU valid; 438 hari valid (41,2%) melampaui ambang risiko ISPU > 100. Puncak ISPU adalah 287 pada 28 September 2023. Nilai parameter kritis PM25 muncul pada 952 dari 1.062 catatan parameter terisi (89,6%).

Proporsi hari berisiko tercatat 61,2% pada musim Kemarau (Mei–Oktober; 337/551) dan 19,7% pada musim Hujan (November–April; 101/512). Ini deskripsi data teramati, bukan bukti sebab-akibat.

Pada ringkasan lima stasiun, DKI4—Lubang Buaya memiliki 287 dari 716 observasi valid yang melampaui ISPU 100 (40,08%), dan menjadi stasiun tertinggi dengan porsi tie-weighted 70,71%. Metrik tersebut tidak berarti DKI4 selalu memiliki kualitas udara terburuk. Uji Friedman pada artefak mencatat chi-square 973,7 untuk 696 observasi; artefak tidak menyertakan p-value sehingga tidak ditambahkan di sini.

Artefak korelasi lag mencatat asosiasi absolut terbesar untuk `wind_u` pada lag 0 (rho = -0,5797; CI 95% -0,6490 sampai -0,5015). Korelasi adalah asosiasi statistik, bukan sebab-akibat. Audit juga mencatat `kw_dow_p = 0,2278`; nama dan cakupan uji dipertahankan sebagaimana tercatat di artefak, tanpa menambahkan interpretasi yang tidak tersedia.

Evaluasi model yang disediakan mencatat untuk Versi A LogReg (L2): ROC-AUC 0,7748, PR-AUC 0,8793, Brier 0,1798, precision 0,8333, recall 0,8871, dan F1 0,8594. Untuk Versi A HistGB (dangkal): ROC-AUC 0,7981, PR-AUC 0,9048, Brier 0,1721, precision 0,8235, recall 0,9032, dan F1 0,8615. Versi B menggunakan cuaca t+1 dan merupakan batas atas eksperimen, bukan prediksi operasional.

Ringkasan audit dan evaluasi model tersedia di halaman **Data & Metode**. Dashboard membaca artefak hasil pemrosesan yang tersedia dan tidak mengubah angka sumber.

## Fitur dashboard

- Filter rentang tanggal, stasiun, kategori ISPU, dan musim.
- Tren ISPU harian/mingguan, perbandingan musim, distribusi kategori, dan tren parameter.
- Perbandingan distribusi dan persentase hari berisiko antarstasiun.
- Korelasi cuaca lag 0–3 hari, scatter plot cuaca–ISPU, dan plot cluster.
- Simulator risiko t+1 berbasis artefak model yang tersedia.
- Ringkasan data, metode, audit, evaluasi model, dan deklarasi bantuan AI.

## Temuan dan rekomendasi

Temuan empiris utama pada artefak:

1. 438/1.063 hari valid (41,2%) melampaui ISPU 100; maksimum 287 pada 28 September 2023.
2. Proporsi hari berisiko lebih tinggi pada Kemarau (61,2%) dibanding Hujan (19,7%); ini asosiasi deskriptif pada data periode tersebut.
3. DKI4 memiliki proporsi hari berisiko 40,08% (287/716 observasi valid) dan porsi tertinggi antarstasiun 70,71% dengan pembobotan hari tie.
4. PM25 merupakan parameter kritis pada 89,6% catatan yang memiliki parameter terisi.

Rekomendasi:

1. Prioritaskan pemeriksaan kelengkapan dan konsistensi pengukuran serta cakupan pemantauan di DKI4, mengingat 40,08% observasi valid stasiun tersebut melampaui ISPU 100; temuan ini bukan klaim bahwa stasiun selalu terburuk.
2. Siapkan komunikasi risiko masyarakat yang merujuk pada pembaruan dan panduan resmi ketika ISPU terukur melampaui 100. Statistik historis ini bukan peringatan kondisi saat ini.

## Catatan ilmiah dan batasan

- Data bersifat historis sampai 30 November 2023; dashboard bukan pemantauan real-time.
- Korelasi cuaca–ISPU menunjukkan asosiasi statistik, bukan bukti sebab-akibat.
- K-Means adalah segmentasi deskriptif, bukan kategori kualitas udara resmi.
- Simulator t+1 merupakan prototipe edukatif, bukan sistem operasional, pengukuran aktual, atau peringatan resmi pemerintah.
- Evaluasi model berasal dari artefak yang disertakan; skor model eksperimen dengan cuaca t+1 bukan prediksi operasional.
- Rekomendasi perlu dibaca bersama cakupan, kelengkapan, dan keterbatasan data.
- Data olahan yang disertakan tidak memuat variabel identitas pribadi; dashboard tidak mengklaim hasil pipeline independen baru.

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
