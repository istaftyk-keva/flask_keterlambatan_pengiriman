from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
from mysql.connector import Error
import pandas as pd
import numpy as np
from datetime import date, timedelta
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from config import DB_CONFIG

app = Flask(__name__)
app.secret_key = "ganti-dengan-secret-key-anda"

NUMERIC_FEATURES = ["jarak_km", "berat_kg", "pengalaman_kurir_tahun", "jam_pengiriman"]
CATEGORICAL_FEATURES = ["cuaca", "kondisi_lalu_lintas", "jenis_layanan"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "status_pengiriman"

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS pengiriman (
            id INT AUTO_INCREMENT PRIMARY KEY,
            kode_pesanan VARCHAR(30) NOT NULL UNIQUE,
            tanggal_kirim DATE NOT NULL,
            kota_asal VARCHAR(80) NOT NULL,
            kota_tujuan VARCHAR(80) NOT NULL,
            jarak_km FLOAT NOT NULL,
            berat_kg FLOAT NOT NULL,
            cuaca VARCHAR(20) NOT NULL,
            kondisi_lalu_lintas VARCHAR(20) NOT NULL,
            pengalaman_kurir_tahun FLOAT NOT NULL,
            jam_pengiriman INT NOT NULL,
            jenis_layanan VARCHAR(30) NOT NULL,
            status_pengiriman VARCHAR(20) NOT NULL
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

def fetch_dataframe():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM pengiriman ORDER BY id", conn)
    conn.close()
    return df

def generate_simulated_rows(total=1000):
    """Membuat data simulasi yang polanya masuk akal untuk latihan."""
    rng = np.random.default_rng(42)
    cities = ["Jakarta", "Bandung", "Cirebon", "Semarang", "Yogyakarta",
              "Surabaya", "Tegal", "Purwokerto", "Tasikmalaya", "Bekasi"]
    weather_values = ["Cerah", "Berawan", "Hujan"]
    traffic_values = ["Rendah", "Sedang", "Tinggi"]
    service_values = ["Reguler", "Kilat", "Ekonomi"]
    rows = []
    start = date.today() - timedelta(days=365)

    for i in range(total):
        origin = str(rng.choice(cities))
        destination = str(rng.choice([c for c in cities if c != origin]))
        distance = round(float(rng.uniform(5, 650)), 2)
        weight = round(float(rng.uniform(0.2, 25)), 2)
        weather = str(rng.choice(weather_values, p=[0.50, 0.30, 0.20]))
        traffic = str(rng.choice(traffic_values, p=[0.35, 0.40, 0.25]))
        experience = round(float(rng.uniform(0.2, 15)), 1)
        hour = int(rng.integers(6, 22))
        service = str(rng.choice(service_values, p=[0.55, 0.25, 0.20]))

        # Skor ini hanya aturan pembentuk label data simulasi, bukan rumus operasional nyata.
        delay_score = (
            distance / 180
            + (0.9 if weather == "Hujan" else 0.25 if weather == "Berawan" else 0)
            + (1.0 if traffic == "Tinggi" else 0.45 if traffic == "Sedang" else 0)
            + weight / 30
            - experience / 18
            + (0.5 if hour in range(7, 10) or hour in range(16, 20) else 0)
            - (0.8 if service == "Kilat" else 0.15 if service == "Reguler" else 0)
            + rng.normal(0, 0.35)
        )
        status = "Terlambat" if delay_score > 1.65 else "Tepat Waktu"
        ship_date = start + timedelta(days=int(rng.integers(0, 366)))
        rows.append((
            f"ORD-SIM-{i+1:04d}", ship_date, origin, destination, distance,
            weight, weather, traffic, experience, hour, service, status
        ))
    return rows

@app.route("/")
def index():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT COUNT(*) AS total FROM pengiriman")
    total = cur.fetchone()["total"]
    cur.execute("SELECT COUNT(*) AS total FROM pengiriman WHERE status_pengiriman='Terlambat'")
    terlambat = cur.fetchone()["total"]
    cur.execute("SELECT COUNT(*) AS total FROM pengiriman WHERE status_pengiriman='Tepat Waktu'")
    tepat = cur.fetchone()["total"]
    cur.execute("SELECT * FROM pengiriman ORDER BY id DESC LIMIT 100")
    data = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("index.html", data=data, total=total, terlambat=terlambat, tepat=tepat)

@app.route("/generate-data", methods=["POST"])
def generate_data():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM pengiriman")
    count = cur.fetchone()[0]
    if count > 0:
        cur.close()
        conn.close()
        flash(f"Data belum dibuat karena tabel sudah berisi {count} baris. Kosongkan tabel terlebih dahulu jika ingin membuat ulang.", "warning")
        return redirect(url_for("index"))
    rows = generate_simulated_rows(1000)
    cur.executemany("""
        INSERT INTO pengiriman
        (kode_pesanan, tanggal_kirim, kota_asal, kota_tujuan, jarak_km, berat_kg,
         cuaca, kondisi_lalu_lintas, pengalaman_kurir_tahun, jam_pengiriman,
         jenis_layanan, status_pengiriman)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows)
    conn.commit()
    cur.close()
    conn.close()
    flash("Berhasil membuat 1.000 data simulasi pengiriman.", "success")
    return redirect(url_for("index"))

def read_form():
    return {
        "kode_pesanan": request.form.get("kode_pesanan", "").strip(),
        "tanggal_kirim": request.form.get("tanggal_kirim", ""),
        "kota_asal": request.form.get("kota_asal", "").strip(),
        "kota_tujuan": request.form.get("kota_tujuan", "").strip(),
        "jarak_km": float(request.form.get("jarak_km", 0)),
        "berat_kg": float(request.form.get("berat_kg", 0)),
        "cuaca": request.form.get("cuaca", ""),
        "kondisi_lalu_lintas": request.form.get("kondisi_lalu_lintas", ""),
        "pengalaman_kurir_tahun": float(request.form.get("pengalaman_kurir_tahun", 0)),
        "jam_pengiriman": int(request.form.get("jam_pengiriman", 0)),
        "jenis_layanan": request.form.get("jenis_layanan", ""),
        "status_pengiriman": request.form.get("status_pengiriman", "")
    }

def validate_form(d):
    if not d["kode_pesanan"] or not d["kota_asal"] or not d["kota_tujuan"]:
        return "Kode pesanan, kota asal, dan kota tujuan wajib diisi."
    if d["jarak_km"] <= 0 or d["berat_kg"] <= 0:
        return "Jarak dan berat harus lebih besar dari 0."
    if not 0 <= d["jam_pengiriman"] <= 23:
        return "Jam pengiriman harus antara 0 sampai 23."
    if d["cuaca"] not in ["Cerah", "Berawan", "Hujan"]:
        return "Pilihan cuaca tidak valid."
    if d["kondisi_lalu_lintas"] not in ["Rendah", "Sedang", "Tinggi"]:
        return "Kondisi lalu lintas tidak valid."
    if d["jenis_layanan"] not in ["Reguler", "Kilat", "Ekonomi"]:
        return "Jenis layanan tidak valid."
    if d["status_pengiriman"] not in ["Tepat Waktu", "Terlambat"]:
        return "Status pengiriman tidak valid."
    return None

@app.route("/tambah", methods=["GET", "POST"])
def tambah():
    if request.method == "POST":
        try:
            d = read_form()
            error = validate_form(d)
            if error:
                flash(error, "danger")
                return render_template("form.html", title="Tambah Pengiriman", item=d, action="tambah")
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO pengiriman
                (kode_pesanan,tanggal_kirim,kota_asal,kota_tujuan,jarak_km,berat_kg,cuaca,
                 kondisi_lalu_lintas,pengalaman_kurir_tahun,jam_pengiriman,jenis_layanan,status_pengiriman)
                VALUES (%(kode_pesanan)s,%(tanggal_kirim)s,%(kota_asal)s,%(kota_tujuan)s,%(jarak_km)s,
                 %(berat_kg)s,%(cuaca)s,%(kondisi_lalu_lintas)s,%(pengalaman_kurir_tahun)s,
                 %(jam_pengiriman)s,%(jenis_layanan)s,%(status_pengiriman)s)
            """, d)
            conn.commit()
            cur.close()
            conn.close()
            flash("Data pengiriman berhasil ditambahkan.", "success")
            return redirect(url_for("index"))
        except (ValueError, Error) as e:
            flash(f"Gagal menyimpan data. Periksa input atau kode pesanan harus unik. Detail: {e}", "danger")
    return render_template("form.html", title="Tambah Pengiriman", item={}, action="tambah")

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM pengiriman WHERE id=%s", (id,))
    item = cur.fetchone()
    if not item:
        cur.close(); conn.close()
        flash("Data tidak ditemukan.", "danger")
        return redirect(url_for("index"))
    if request.method == "POST":
        try:
            d = read_form()
            error = validate_form(d)
            if error:
                flash(error, "danger")
                cur.close(); conn.close()
                return render_template("form.html", title="Edit Pengiriman", item=d, action="edit")
            cur2 = conn.cursor()
            d["id"] = id
            cur2.execute("""
                UPDATE pengiriman SET kode_pesanan=%(kode_pesanan)s, tanggal_kirim=%(tanggal_kirim)s,
                kota_asal=%(kota_asal)s, kota_tujuan=%(kota_tujuan)s, jarak_km=%(jarak_km)s,
                berat_kg=%(berat_kg)s, cuaca=%(cuaca)s, kondisi_lalu_lintas=%(kondisi_lalu_lintas)s,
                pengalaman_kurir_tahun=%(pengalaman_kurir_tahun)s, jam_pengiriman=%(jam_pengiriman)s,
                jenis_layanan=%(jenis_layanan)s, status_pengiriman=%(status_pengiriman)s
                WHERE id=%(id)s
            """, d)
            conn.commit()
            cur2.close(); cur.close(); conn.close()
            flash("Data pengiriman berhasil diperbarui.", "success")
            return redirect(url_for("index"))
        except (ValueError, Error) as e:
            flash(f"Gagal memperbarui data: {e}", "danger")
    cur.close(); conn.close()
    return render_template("form.html", title="Edit Pengiriman", item=item, action="edit")

@app.route("/hapus/<int:id>", methods=["POST"])
def hapus(id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM pengiriman WHERE id=%s", (id,))
    conn.commit()
    cur.close(); conn.close()
    flash("Data pengiriman berhasil dihapus.", "success")
    return redirect(url_for("index"))

@app.route("/visualisasi")
def visualisasi():
    df = fetch_dataframe()
    if df.empty:
        flash("Belum ada data. Buat 1.000 data simulasi terlebih dahulu.", "warning")
        return redirect(url_for("index"))

    status_counts = df["status_pengiriman"].value_counts()
    bar_labels = status_counts.index.tolist()
    bar_values = status_counts.values.tolist()

    service_counts = df["jenis_layanan"].value_counts()
    pie_labels = service_counts.index.tolist()
    pie_values = service_counts.values.tolist()

    df["bulan"] = pd.to_datetime(df["tanggal_kirim"]).dt.to_period("M").astype(str)
    monthly = df.groupby("bulan").size().sort_index()
    line_labels = monthly.index.tolist()
    line_values = monthly.values.tolist()

    # Histogram: distribusi jarak pengiriman dalam kelompok (bins).
    hist_counts, hist_edges = np.histogram(df["jarak_km"], bins=10)
    hist_labels = [f"{hist_edges[i]:.0f}-{hist_edges[i+1]:.0f} km" for i in range(len(hist_counts))]
    hist_values = hist_counts.tolist()

    return render_template("visualisasi.html", total=len(df),
        bar_labels=bar_labels, bar_values=bar_values,
        pie_labels=pie_labels, pie_values=pie_values,
        line_labels=line_labels, line_values=line_values,
        hist_labels=hist_labels, hist_values=hist_values)

def build_pipeline(model):
    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])
    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore"))
    ])
    preprocess = ColumnTransformer([
        ("num", numeric_pipeline, NUMERIC_FEATURES),
        ("cat", categorical_pipeline, CATEGORICAL_FEATURES)
    ])
    return Pipeline([("preprocess", preprocess), ("model", model)])

def train_and_evaluate():
    df = fetch_dataframe()
    if len(df) < 20 or df[TARGET].nunique() < 2:
        raise ValueError("Minimal perlu 20 data dan dua kelas status (Tepat Waktu serta Terlambat).")
    X = df[FEATURES]
    y = df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    models = {
        "Logistic Regression": build_pipeline(LogisticRegression(max_iter=1000, class_weight="balanced")),
        "Random Forest": build_pipeline(RandomForestClassifier(n_estimators=150, random_state=42, class_weight="balanced"))
    }
    results = []
    fitted = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        results.append({
            "name": name,
            "accuracy": round(accuracy_score(y_test, pred) * 100, 2),
            "precision": round(precision_score(y_test, pred, pos_label="Terlambat", zero_division=0) * 100, 2),
            "recall": round(recall_score(y_test, pred, pos_label="Terlambat", zero_division=0) * 100, 2),
            "f1": round(f1_score(y_test, pred, pos_label="Terlambat", zero_division=0) * 100, 2),
            "matrix": confusion_matrix(y_test, pred, labels=["Tepat Waktu", "Terlambat"]).tolist()
        })
        fitted[name] = model
    best = max(results, key=lambda x: x["f1"])
    return results, best, fitted[best["name"]]

@app.route("/machine-learning")
def machine_learning():
    try:
        results, best, _ = train_and_evaluate()
        return render_template("machine_learning.html", results=results, best=best, prediction=None)
    except (ValueError, Error) as e:
        flash(str(e), "warning")
        return redirect(url_for("index"))

@app.route("/prediksi", methods=["POST"])
def prediksi():
    try:
        _, best, model = train_and_evaluate()
        sample = pd.DataFrame([{
            "jarak_km": float(request.form["jarak_km"]),
            "berat_kg": float(request.form["berat_kg"]),
            "pengalaman_kurir_tahun": float(request.form["pengalaman_kurir_tahun"]),
            "jam_pengiriman": int(request.form["jam_pengiriman"]),
            "cuaca": request.form["cuaca"],
            "kondisi_lalu_lintas": request.form["kondisi_lalu_lintas"],
            "jenis_layanan": request.form["jenis_layanan"]
        }])
        if sample.iloc[0]["jarak_km"] <= 0 or sample.iloc[0]["berat_kg"] <= 0:
            raise ValueError("Jarak dan berat harus lebih besar dari 0.")
        result = model.predict(sample)[0]
        probability = model.predict_proba(sample)[0]
        classes = model.named_steps["model"].classes_
        prob_late = float(probability[list(classes).index("Terlambat")]) * 100
        results, best_info, _ = train_and_evaluate()
        prediction = {"status": result, "probability": round(prob_late, 2), "model": best_info["name"]}
        return render_template("machine_learning.html", results=results, best=best_info, prediction=prediction)
    except (ValueError, KeyError, Error) as e:
        flash(f"Prediksi gagal: {e}", "danger")
        return redirect(url_for("machine_learning"))

if __name__ == "__main__":
    try:
        init_db()
        print("Tabel pengiriman siap digunakan.")
    except Error as e:
        print("Gagal menghubungkan ke MySQL:", e)
        print("Periksa MySQL dan konfigurasi pada config.py.")
    app.run(debug=True)
