# Aplikasi CRUD, Visualisasi, dan Machine Learning — Keterlambatan Pengiriman

Aplikasi latihan berbasis Flask + Python + MySQL. Fitur: CRUD, 1.000 data simulasi, Bar Chart, Pie Chart, Line Chart, Histogram, serta klasifikasi dengan Logistic Regression dan Random Forest.

> Catatan: data dibuat secara sintetis untuk pembelajaran. Pola label dibentuk dari aturan simulasi, bukan data perusahaan ekspedisi. Hasil model tidak boleh dianggap sebagai ukuran performa operasional nyata.

## 1. Persiapan
Pastikan sudah terpasang:
- Python 3.10 atau lebih baru
- MySQL Server (bisa melalui XAMPP/Laragon)
- Browser

Buka MySQL atau phpMyAdmin, lalu jalankan SQL:

```sql
CREATE DATABASE db_pengiriman;
```

Tabel akan dibuat otomatis oleh aplikasi ketika `app.py` dijalankan.

## 2. Ekstrak ZIP dan buka terminal
Ekstrak folder `flask_keterlambatan_pengiriman`, lalu buka terminal/CMD di dalam folder tersebut.

## 3. Buat virtual environment

Windows PowerShell/CMD:

```bash
python -m venv venv
venv\Scripts\activate
```

Jika PowerShell menolak aktivasi, gunakan CMD atau jalankan Python dari environment tanpa aktivasi.

## 4. Install library

```bash
pip install -r requirements.txt
```

## 5. Atur koneksi MySQL
Buka `config.py`. Pengaturan bawaan:

```python
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "db_pengiriman",
    "port": 3306
}
```

Sesuaikan `user`, `password`, dan `port` dengan MySQL di komputer. Database `db_pengiriman` harus sudah dibuat.

## 6. Jalankan aplikasi

```bash
python app.py
```

Buka alamat berikut di browser:

http://127.0.0.1:5000

Saat pertama dijalankan, tabel `pengiriman` dibuat otomatis.

## 7. Buat 1.000 data simulasi
Pada halaman utama, klik **Generate 1.000 Data**. Aplikasi hanya mengizinkan generate saat tabel masih kosong supaya data tidak terduplikasi karena tombol diklik berkali-kali.

Data simulasi mempunyai kolom:
- kode_pesanan
- tanggal_kirim
- kota_asal dan kota_tujuan
- jarak_km dan berat_kg
- cuaca dan kondisi_lalu_lintas
- pengalaman_kurir_tahun
- jam_pengiriman
- jenis_layanan
- status_pengiriman (Tepat Waktu / Terlambat)

## 8. Coba fitur CRUD
- **Create:** klik Tambah Data, isi formulir, lalu Simpan.
- **Read:** daftar pengiriman tampil di halaman utama.
- **Update:** klik Edit pada salah satu baris, ubah data, lalu Simpan.
- **Delete:** klik Hapus dan konfirmasi.

Daftar halaman utama menampilkan maksimal 100 data terbaru. Angka total di kartu ringkasan tetap menghitung seluruh isi tabel.

## 9. Coba visualisasi
Klik menu **Visualisasi**:
- Bar Chart: jumlah pengiriman Tepat Waktu dan Terlambat.
- Pie Chart: proporsi jenis layanan.
- Line Chart: jumlah pengiriman per bulan.
- Histogram: sebaran jarak pengiriman dalam 10 rentang.

Grafik menggunakan Chart.js dan data dibaca dari MySQL.

## 10. Coba Machine Learning
Klik **Machine Learning**. Sistem:
1. Mengambil data dari MySQL.
2. Memisahkan fitur dan target.
3. Melakukan preprocessing: imputasi nilai kosong, standardisasi fitur numerik, dan One-Hot Encoding fitur kategori.
4. Membagi data menjadi 80% training dan 20% testing.
5. Melatih Logistic Regression dan Random Forest.
6. Membandingkan Accuracy, Precision, Recall, F1-score, dan Confusion Matrix.
7. Memilih model dengan F1-score kelas Terlambat tertinggi.
8. Menggunakan model terpilih untuk memprediksi data baru dari formulir.

Fitur (X): jarak, berat, pengalaman kurir, jam pengiriman, cuaca, kondisi lalu lintas, dan jenis layanan.
Target (y): status pengiriman.

## 11. Alur sistem

```text
Data simulasi / input pengguna
             |
             v
          MySQL
             |
             v
        Flask + CRUD
             |
       +-----+------+
       |            |
       v            v
 Visualisasi    Machine Learning
 Bar/Pie/Line/  Preprocessing
 Histogram      Train-Test Split
                    |
             Logistic Regression
               Random Forest
                    |
             Evaluasi & Prediksi
```

## 12. Jika terjadi error
- **Can't connect to MySQL:** pastikan MySQL sedang berjalan dan cek `config.py`.
- **Unknown database:** jalankan `CREATE DATABASE db_pengiriman;`.
- **ModuleNotFoundError:** aktifkan virtual environment dan jalankan `pip install -r requirements.txt`.
- **Address already in use:** port Flask 5000 sedang digunakan; tutup aplikasi lain yang memakai port tersebut.
- **Data belum cukup untuk ML:** klik Generate 1.000 Data terlebih dahulu.
- **Grafik tidak muncul:** pastikan koneksi internet tersedia karena Chart.js dimuat dari CDN.

Untuk menghentikan server, tekan `Ctrl + C` di terminal.
