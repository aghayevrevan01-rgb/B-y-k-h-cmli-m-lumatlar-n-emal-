import json
import os
import sqlite3
import time
import pandas as pd


DB_PATH = "database/delivery_analytics.db"
CLEAN_PARQUET = "data/cleaned/orders_cleaned.parquet"
BENCHMARK_JSON = "data/cleaned/benchmark_results.json"


def load_to_sqlite():
    if not os.path.exists(CLEAN_PARQUET) or not os.path.exists(BENCHMARK_JSON):
        print("Xəta: Təmizlənmiş fayllar tapılmadı. Əvvəlcə 2_performance_analysis.py işə salın.")
        return

    os.makedirs("database", exist_ok=True)
    df = pd.read_parquet(CLEAN_PARQUET)

    with open(BENCHMARK_JSON, "r", encoding="utf-8") as f:
        bench_data = json.load(f)

    t0 = time.perf_counter()

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # SQLite-də Foreign Key yoxlamasını aktivləşdiririk
        cursor.execute("PRAGMA foreign_keys = ON")

        cursor.execute("DROP TABLE IF EXISTS Orders")
        cursor.execute("DROP TABLE IF EXISTS Cities")
        cursor.execute("DROP TABLE IF EXISTS Services")
        cursor.execute("DROP TABLE IF EXISTS PerformanceMetrics")

        cursor.execute("""
        CREATE TABLE Cities (
            city_id INTEGER PRIMARY KEY,
            city_name TEXT NOT NULL UNIQUE
        )
        """)

        cursor.execute("""
        CREATE TABLE Services (
            service_id INTEGER PRIMARY KEY,
            service_name TEXT NOT NULL UNIQUE
        )
        """)

        cursor.execute("""
        CREATE TABLE Orders (
            order_id INTEGER PRIMARY KEY,
            order_date TEXT NOT NULL,
            order_month TEXT NOT NULL,
            city_id INTEGER NOT NULL,
            service_id INTEGER NOT NULL,
            distance_km REAL NOT NULL,
            delivery_min REAL NOT NULL,
            order_amount REAL NOT NULL,
            rating REAL NOT NULL,
            FOREIGN KEY (city_id) REFERENCES Cities(city_id),
            FOREIGN KEY (service_id) REFERENCES Services(service_id)
        )
        """)

        cursor.execute("""
        CREATE TABLE PerformanceMetrics (
            metric_id INTEGER PRIMARY KEY,
            method_name TEXT NOT NULL,
            row_count INTEGER NOT NULL,
            file_size_mb REAL NOT NULL,
            read_time_sec REAL NOT NULL,
            peak_memory_mb REAL NOT NULL
        )
        """)

        # Şəhərləri əlavə edirik
        city_names = sorted(df["city"].unique())
        city_map = {}
        city_rows = []
        for idx, name in enumerate(city_names, start=1):
            city_map[name] = idx
            city_rows.append((idx, name))

        cursor.executemany("INSERT INTO Cities (city_id, city_name) VALUES (?, ?)", city_rows)

        # Xidmət növlərini əlavə edirik
        service_names = sorted(df["service_type"].unique())
        service_map = {}
        service_rows = []
        for idx, name in enumerate(service_names, start=1):
            service_map[name] = idx
            service_rows.append((idx, name))

        cursor.executemany("INSERT INTO Services (service_id, service_name) VALUES (?, ?)", service_rows)

        # 119 000+ sifarişi toplu şəkildə (executemany) bazaya yazırıq
        order_rows = []
        for row in df.itertuples(index=False):
            order_rows.append((
                int(row.order_id),
                str(row.order_date),
                str(row.order_month),
                city_map[row.city],
                service_map[row.service_type],
                float(row.distance_km),
                float(row.delivery_min),
                float(row.order_amount),
                float(row.rating),
            ))

        cursor.executemany("""
        INSERT INTO Orders (
            order_id, order_date, order_month, city_id, service_id,
            distance_km, delivery_min, order_amount, rating
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, order_rows)

        # Performans ölçmə nəticələrini bazaya yazırıq
        metric_rows = []
        for idx, item in enumerate(bench_data["benchmarks"], start=1):
            metric_rows.append((
                idx,
                item["method"],
                int(item["rows"]),
                float(item["file_size_mb"]),
                float(item["read_time_sec"]),
                float(item["peak_memory_mb"]),
            ))

        cursor.executemany("""
        INSERT INTO PerformanceMetrics (
            metric_id, method_name, row_count, file_size_mb, read_time_sec, peak_memory_mb
        ) VALUES (?, ?, ?, ?, ?, ?)
        """, metric_rows)

        conn.commit()
        elapsed = time.perf_counter() - t0

        print(f"SQLite bazası yaradıldı: {DB_PATH} ({elapsed:.2f} saniyə)")
        print(f" - Cities cədvəli             : {len(city_rows)} qeyd")
        print(f" - Services cədvəli           : {len(service_rows)} qeyd")
        print(f" - Orders cədvəli             : {len(order_rows):,} qeyd")
        print(f" - PerformanceMetrics cədvəli : {len(metric_rows)} qeyd\n")

        run_sql_queries(cursor)

    except sqlite3.Error as e:
        print("SQLite xətası:", e)
    finally:
        if "conn" in locals():
            conn.close()


def run_sql_queries(cursor):
    print("=== ANALİTİK SQL SORĞULARI ===\n")

    print("1) Şəhərlər üzrə sifarişlər və orta çatdırılma müddəti:")
    cursor.execute("""
    SELECT
        Cities.city_name,
        COUNT(*) AS sifaris_sayi,
        ROUND(SUM(Orders.order_amount), 2) AS umumi_dovriyye,
        ROUND(AVG(Orders.delivery_min), 1) AS orta_deqiqe
    FROM Orders
    JOIN Cities ON Orders.city_id = Cities.city_id
    GROUP BY Cities.city_name
    ORDER BY umumi_dovriyye DESC
    """)
    for row in cursor.fetchall():
        print(f"   {row[0]:12s} | Say: {row[1]:6,d} | Dövriyyə: {row[2]:12,.2f} AZN | Orta vaxt: {row[3]:4.1f} dəq")

    print("\n2) Xidmət növləri üzrə gəlir və orta reytinq:")
    cursor.execute("""
    SELECT
        Services.service_name,
        COUNT(*) AS sifaris_sayi,
        ROUND(SUM(Orders.order_amount), 2) AS umumi_gelir,
        ROUND(AVG(Orders.order_amount), 2) AS orta_mebleg,
        ROUND(AVG(Orders.rating), 2) AS orta_reytinq
    FROM Orders
    JOIN Services ON Orders.service_id = Services.service_id
    GROUP BY Services.service_name
    ORDER BY umumi_gelir DESC
    """)
    for row in cursor.fetchall():
        print(f"   {row[0]:20s} | Say: {row[1]:6,d} | Gəlir: {row[2]:12,.2f} AZN | Orta: {row[3]:5.2f} AZN | Reytinq: {row[4]:.2f}")

    print("\n3) Dövriyyəsi 250 000 AZN-dən yüksək olan şəhər–xidmət cütlükləri (HAVING):")
    cursor.execute("""
    SELECT
        Cities.city_name,
        Services.service_name,
        COUNT(*) AS sifaris_sayi,
        ROUND(SUM(Orders.order_amount), 2) AS umumi_gelir
    FROM Orders
    JOIN Cities ON Orders.city_id = Cities.city_id
    JOIN Services ON Orders.service_id = Services.service_id
    GROUP BY Cities.city_name, Services.service_name
    HAVING SUM(Orders.order_amount) > 250000
    ORDER BY umumi_gelir DESC
    LIMIT 10
    """)
    for row in cursor.fetchall():
        print(f"   {row[0]:11s} — {row[1]:19s} | Say: {row[2]:5,d} | Gəlir: {row[3]:11,.2f} AZN")

    print("\n4) Format və üsul üzrə oxunma performansı (PerformanceMetrics):")
    cursor.execute("""
    SELECT method_name, row_count, file_size_mb, read_time_sec, peak_memory_mb
    FROM PerformanceMetrics
    ORDER BY read_time_sec ASC
    """)
    for row in cursor.fetchall():
        print(f"   {row[0]:24s} | Ölçü: {row[2]:5.2f} MB | Vaxt: {row[3]:.4f} san | Pik yaddaş: {row[4]:5.2f} MB")


if __name__ == "__main__":
    load_to_sqlite()
