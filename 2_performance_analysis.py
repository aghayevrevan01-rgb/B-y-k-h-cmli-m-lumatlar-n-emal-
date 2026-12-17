import json
import os
import time
import tracemalloc
import numpy as np
import pandas as pd
import pyarrow.parquet  # İlk oxunma zamanı modul yüklənmə gecikməsi olmaması üçün


RAW_CSV = "data/raw/orders_large.csv"
RAW_PARQUET = "data/raw/orders_large.parquet"
CLEAN_CSV = "data/cleaned/orders_cleaned.csv"
CLEAN_PARQUET = "data/cleaned/orders_cleaned.parquet"
BENCHMARK_JSON = "data/cleaned/benchmark_results.json"


def measure_csv_full_read():
    tracemalloc.start()
    start = time.perf_counter()

    df = pd.read_csv(RAW_CSV, encoding="utf-8-sig")
    row_count = len(df)
    df_mem_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)

    elapsed = time.perf_counter() - start
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return df, {
        "method": "CSV (Tam oxuma)",
        "rows": row_count,
        "file_size_mb": round(os.path.getsize(RAW_CSV) / (1024 * 1024), 2),
        "read_time_sec": round(elapsed, 4),
        "peak_memory_mb": round(peak_bytes / (1024 * 1024), 2),
        "dataframe_memory_mb": round(df_mem_mb, 2),
    }


def measure_parquet_read():
    tracemalloc.start()
    start = time.perf_counter()

    df = pd.read_parquet(RAW_PARQUET)
    row_count = len(df)
    df_mem_mb = df.memory_usage(deep=True).sum() / (1024 * 1024)

    elapsed = time.perf_counter() - start
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return df, {
        "method": "Parquet (Tam oxuma)",
        "rows": row_count,
        "file_size_mb": round(os.path.getsize(RAW_PARQUET) / (1024 * 1024), 2),
        "read_time_sec": round(elapsed, 4),
        "peak_memory_mb": round(peak_bytes / (1024 * 1024), 2),
        "dataframe_memory_mb": round(df_mem_mb, 2),
    }


def process_csv_with_chunks(chunk_size=20000):
    print(f"=== 2. PANDAS CHUNKSIZE İLƏ HİSSƏ-HİSSƏ EMAL (chunksize={chunk_size}) ===")
    tracemalloc.start()
    start = time.perf_counter()

    total_rows = 0
    total_revenue = 0.0
    chunk_count = 0

    for chunk in pd.read_csv(RAW_CSV, encoding="utf-8-sig", chunksize=chunk_size):
        chunk_count += 1
        chunk = chunk.dropna(subset=["city"])
        total_rows += len(chunk)
        total_revenue += chunk["order_amount"].sum()
        print(f" - Hissə {chunk_count}: {len(chunk):,} sətir emal olundu")

    elapsed = time.perf_counter() - start
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    print(f"Hissələrlə cəmi emal olunan sətir: {total_rows:,} | Dövriyyə: {total_revenue:,.2f} AZN\n")

    return {
        "method": f"CSV (chunksize={chunk_size})",
        "rows": total_rows,
        "file_size_mb": round(os.path.getsize(RAW_CSV) / (1024 * 1024), 2),
        "read_time_sec": round(elapsed, 4),
        "peak_memory_mb": round(peak_bytes / (1024 * 1024), 2),
        "dataframe_memory_mb": 0.0,
    }


def clean_dataset(df):
    print("=== 3. MƏLUMATLARIN TƏMİZLƏNMƏSİ ===")
    print("Təmizləmədən əvvəl boş dəyərlər:")
    print(df.isnull().sum())

    dup_count = int(df.duplicated().sum())
    print(f"\nTəkrarlanan sətirlərin sayı: {dup_count}")

    df = df.drop_duplicates().copy()
    df = df.dropna(subset=["city"])

    df["delivery_min"] = df["delivery_min"].fillna(df["delivery_min"].median()).round(1)
    df["rating"] = df["rating"].fillna(df["rating"].mean()).round(1)
    df["order_month"] = df["order_date"].astype(str).str.slice(0, 7)

    df = df.sort_values("order_date").reset_index(drop=True)
    df["order_id"] = range(1, len(df) + 1)

    print(f"Təmizlənmiş yekun sətir sayı: {len(df):,}\n")
    return df


def numpy_stats_and_speed(df):
    print("=== 4. NUMPY STATİSTİKASI VƏ SÜRƏT MÜQAYİSƏSİ ===")
    amounts = df["order_amount"].to_numpy()
    minutes = df["delivery_min"].to_numpy()
    distances = df["distance_km"].to_numpy()

    # Python for dövrü vs NumPy vektor hesablaması
    amount_list = amounts.tolist()

    t0 = time.perf_counter()
    py_mean = sum(amount_list) / len(amount_list)
    py_var = sum((x - py_mean) ** 2 for x in amount_list) / len(amount_list)
    py_std = py_var ** 0.5
    py_time = time.perf_counter() - t0

    t1 = time.perf_counter()
    np_mean = float(np.mean(amounts))
    np_median = float(np.median(amounts))
    np_std = float(np.std(amounts))
    np_var = float(np.var(amounts))
    np_time = time.perf_counter() - t1

    print("Sifariş məbləği (AZN):")
    print(f" - Orta qiymət (mean)         : {np_mean:.2f}")
    print(f" - Median (median)            : {np_median:.2f}")
    print(f" - Standart kənarlaşma (std)  : {np_std:.2f}")
    print(f" - Dispersiya (var)           : {np_var:.2f}")

    print("\nÇatdırılma müddəti və məsafə:")
    print(f" - Orta çatdırılma müddəti    : {np.mean(minutes):.1f} dəqiqə (median: {np.median(minutes):.1f})")
    print(f" - Orta məsafə                : {np.mean(distances):.2f} km")

    speedup = py_time / np_time if np_time > 0 else 1.0
    print(f"\nHesablama sürəti ({len(amounts):,} element):")
    print(f" - Python dövrü : {py_time * 1000:.2f} ms")
    print(f" - NumPy massivi: {np_time * 1000:.2f} ms  ({speedup:.1f} dəfə daha sürətli!)\n")

    return {
        "amount_mean": round(np_mean, 2),
        "amount_median": round(np_median, 2),
        "amount_std": round(np_std, 2),
        "amount_var": round(np_var, 2),
        "delivery_mean": round(float(np.mean(minutes)), 1),
        "delivery_median": round(float(np.median(minutes)), 1),
        "distance_mean": round(float(np.mean(distances)), 2),
        "python_loop_ms": round(py_time * 1000, 2),
        "numpy_ms": round(np_time * 1000, 2),
        "numpy_speedup": round(speedup, 1),
    }


def main():
    for path in [RAW_CSV, RAW_PARQUET]:
        if not os.path.exists(path):
            print(f"Xəta: {path} tapılmadı. Əvvəlcə 1_create_large_dataset.py işə salın.")
            return

    print("=== 1. CSV VƏ PARQUET OXUNMA PERFORMANSI ===")
    df_csv, csv_metrics = measure_csv_full_read()
    _, parquet_metrics = measure_parquet_read()
    chunk_metrics = process_csv_with_chunks(chunk_size=20000)

    cleaned_df = clean_dataset(df_csv)
    stats_info = numpy_stats_and_speed(cleaned_df)

    # Təmizlənmiş faylları CSV və Parquet kimi saxlayırıq
    os.makedirs("data/cleaned", exist_ok=True)
    cleaned_df.to_csv(CLEAN_CSV, index=False, encoding="utf-8-sig")
    cleaned_df.to_parquet(CLEAN_PARQUET, index=False)

    results = {
        "benchmarks": [csv_metrics, chunk_metrics, parquet_metrics],
        "stats": stats_info,
        "cleaned_rows": len(cleaned_df),
        "cleaned_csv_mb": round(os.path.getsize(CLEAN_CSV) / (1024 * 1024), 2),
        "cleaned_parquet_mb": round(os.path.getsize(CLEAN_PARQUET) / (1024 * 1024), 2),
    }

    with open(BENCHMARK_JSON, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print("=== 5. PERFORMANS MÜQAYİSƏSİ XÜLASƏSİ ===")
    for item in results["benchmarks"]:
        print(
            f" - {item['method']:24s} | Ölçü: {item['file_size_mb']:5.2f} MB | "
            f"Oxunma: {item['read_time_sec']:.4f} san | Pik yaddaş: {item['peak_memory_mb']:6.2f} MB"
        )
    print(f"\nNəticələr saxlanıldı: {BENCHMARK_JSON}")


if __name__ == "__main__":
    main()
