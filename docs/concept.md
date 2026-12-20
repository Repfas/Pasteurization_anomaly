# Konsep Tiga Data Mart

Catatan untuk memahami indikator di tiap data mart. Teori di sini bersifat umum dan perlu dicek ulang ke sumber resmi sebelum dipakai di dokumen formal.

## Data singkat
Satu `batch_id` adalah satu siklus proses dengan enam tahap: Idle, Fill, HeatUp, Hold, Cool, Discharge. Tiap detik ada pembacaan sensor:
- `T`: suhu (Idle sekitar 9°C, Hold sekitar 72°C)
- `pH`: keasaman (sekitar 6,65)
- `Kappa`: konduktivitas, jumlah ion (sekitar 4,8)
- `Mu`: viskositas, kekentalan (sekitar 2,2 saat dingin, 1,6 saat panas)
- `Tau`: turbiditas, kekeruhan (sekitar 0,2 saat Idle, 1,0 setelahnya)
- `Q_in`, `Q_out`: aliran masuk dan keluar
- `P`: tekanan (sekitar 1,2)

Angka di atas diambil dari cuplikan batch 1. Satuan sensor belum terkonfirmasi.

## QA, QC, dan produksi
- QA (Quality Assurance): sistem dan proses, mencegah masalah sebelum terjadi
- QC (Quality Control): produk, memeriksa hasil untuk menemukan cacat
- Sistem ini mendeteksi batch yang sudah selesai, bukan memprediksi masa depan

## 1. process_safety_dmart (QA)
Pertanyaan: apakah prosesnya memenuhi aturan keamanan?

Teori: pasteurisasi membunuh mikroba berbahaya lewat kombinasi suhu dan waktu. Makin tinggi suhu, makin pendek waktu yang dibutuhkan. Acuan: 72°C minimal 15 detik (21 CFR 1240.61, SNI 01-3951-1995).

Indikator:
- hold_temp_min_c: suhu terendah saat Hold. Satu momen yang kurang panas berarti sebagian susu kurang matang
- hold_temp_mean_c: gambaran umum suhu Hold
- hold_duration_second: lama susu ditahan panas. Kurang dari 15 detik berarti mikroba belum cukup terbunuh. Di data ini sekitar 900 detik, mirip proses batch
- longest_below_limit_second: detik berturut-turut suhu di bawah batas. Dip 1-2 detik biasanya noise, dip lama berarti masalah. Toleransi 5 detik
- discharge_temp_c: suhu saat keluar. Pendinginan cepat menahan mikroba yang selamat. Batas maksimal 10°C
- heatup_rate: laju pemanasan. Melambat bisa berarti pemanas melemah atau kerak di alat
- pressure_max: tekanan tertinggi. Naik terus bisa berarti sumbatan atau kerak
- flow_in_mean, flow_out_mean: kestabilan aliran. Aliran nol saat Hold di data ini
- longest_frozen_second: sensor asli selalu punya noise. Nilai persis sama puluhan detik berarti sensor macet
- is_ccp_violation: suhu drop atau Hold terlalu pendek (CCP pemanasan)
- is_cooling_violation: pendinginan kurang, suhu discharge di atas batas (bukan CCP)
- is_sensor_fault: ada sensor yang macet

## 2. product_quality_dmart (mirip QC)
Pertanyaan: adakah tanda masalah pada produk?

Teori: susu campuran lemak, protein (kasein), laktosa, dan mineral. Jika komposisi atau kondisinya berubah (diencerkan, asam, tercemar), sensor ikut bergeser. Ini indikator, bukan bukti. Pembuktian tetap lewat uji lab.

Indikator:
- ph_mean, ph_min: susu segar sekitar 6,5-6,8 (SNI 3141.1:2011 menyebut 6,3-6,8). Bakteri asam laktat mengubah laktosa jadi asam laktat sehingga pH turun. pH naik jika ada sisa deterjen basa dari CIP, bikarbonat yang ditambahkan, atau susu dari sapi mastitis
- conductivity_mean, conductivity_max: jumlah ion. Naik jika ada kontaminasi (sisa larutan CIP, susu mastitis), turun jika diencerkan air
- viscosity_mean: tergantung lemak, protein, dan suhu. Turun jika diencerkan, bisa naik jika protein menggumpal. Bandingkan di tahap yang sama
- turbidity_mean: dari globula lemak dan kasein. Berubah jika diencerkan atau protein terdenaturasi
- anomaly_score: model Isolation Forest mencari kombinasi yang aneh. Batch yang mudah diisolasi dari mayoritas mendapat skor tinggi
- is_suspect: pH melanggar batas, atau model menandai aneh

Pola dari anomali yang disuntik:
- Kappa naik dan pH turun: kontaminasi asam
- Kappa naik dan pH naik: kontaminasi basa

## 3. efficiency_monitoring_dmart (produksi)
Pertanyaan: apakah prosesnya efisien?

Teori: dari semua tahap, Hold yang bernilai tambah karena mikroba terbunuh di situ. Tahap lain adalah waktu pendukung. Makin besar porsi waktu pendukung, makin boros.

Indikator:
- durasi tiap tahap: tahap mana yang memanjang
- total_batch_second: lama satu siklus
- hold_share_pct: persentase waktu di Hold dari total
- idle_gap_second: jeda sampai batch berikutnya. Konsep availability (komponen OEE), tapi angkanya buatan dari kalender simulasi
- start_time, end_time: untuk pengelompokan per hari dan per bulan

Ini bukan OEE penuh karena tidak ada data output dan reject.

## Perbedaan safety dan quality
- Safety: mengecek langkah pengendalian proses. Sifatnya pencegahan. Aturan tegas, hasil ya atau tidak. Akibatnya produk ditahan
- Quality: mengecek bukti dari produk. Sifatnya verifikasi. Aturan hanya untuk pH, sisanya model. Akibatnya cek lab
- Contoh A: suhu Hold 69°C, kualitas normal. Safety gagal, quality lolos
- Contoh B: suhu 72°C, pH 7,0 dan Kappa tinggi. Safety lolos, quality mencurigakan

## Cara baca satu batch
Misal batch 37: hold_temp_min_c = 68,9, longest_below_limit_second = 55, is_ccp_violation = 1. Artinya suhu Hold jatuh ke 68,9°C selama 55 detik. Batch ditahan dan QA mengecek penyebabnya.
