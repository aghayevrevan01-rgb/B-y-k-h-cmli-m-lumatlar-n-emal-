import json
import os
import sqlite3
import matplotlib.pyplot as plt


DB_PATH = "database/delivery_analytics.db"
BENCHMARK_JSON = "data/cleaned/benchmark_results.json"


def create_performance_charts():
    if not os.path.exists(DB_PATH) or not os.path.exists(BENCHMARK_JSON):
        print("Xəta: Baza və ya performans faylı tapılmadı. Əvvəlki skriptləri işlədin.")
        return

    os.makedirs("charts", exist_ok=True)
    with open(BENCHMARK_JSON, "r", encoding="utf-8") as f:
        bench = json.load(f)

    benchmarks = bench["benchmarks"]
    stats = bench["stats"]

    # 1-ci qrafik: CSV vs Parquet — Fayl ölçüsü (MB) və Oxunma vaxtı (saniyə)
    csv_item = benchmarks[0]
    chunk_item = benchmarks[1]
    parquet_item = benchmarks[2]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.6))

    # Sol panel: Fayl ölçüsü (MB)
    fmt_names = ["CSV", "Parquet"]
    fmt_sizes = [csv_item["file_size_mb"], parquet_item["file_size_mb"]]
    bars1 = ax1.bar(fmt_names, fmt_sizes, color=["#DC2626", "#059669"], width=0.52)
    ax1.set_title("Fayl ölçüsünün müqayisəsi (MB)", fontsize=12.5, fontweight="bold", pad=10)
    ax1.set_ylabel("Həcm (MB)", fontsize=10.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.45)
    ax1.set_ylim(0, max(fmt_sizes) * 1.22)
    for bar, val in zip(bars1, fmt_sizes):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + max(fmt_sizes) * 0.03, f"{val:.2f} MB", ha="center", va="bottom", fontsize=10.5, fontweight="bold")

    # Sağ panel: Oxunma müddəti (saniyə)
    m_names = ["CSV\n(Tam)", "CSV\n(chunksize)", "Parquet\n(Tam)"]
    m_times = [csv_item["read_time_sec"], chunk_item["read_time_sec"], parquet_item["read_time_sec"]]
    bars2 = ax2.bar(m_names, m_times, color=["#DC2626", "#D97706", "#059669"], width=0.52)
    ax2.set_title("Oxunma müddətinin müqayisəsi (saniyə)", fontsize=12.5, fontweight="bold", pad=10)
    ax2.set_ylabel("Müddət (saniyə)", fontsize=10.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    ax2.set_ylim(0, max(m_times) * 1.24)
    for bar, val in zip(bars2, m_times):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + max(m_times) * 0.03, f"{val:.3f} s", ha="center", va="bottom", fontsize=10.5, fontweight="bold")

    fig.suptitle("120 400 Sətirlik Dataset: CSV və Parquet Performans Müqayisəsi", fontsize=14, fontweight="bold", y=0.99)
    plt.tight_layout()
    plt.savefig("charts/1_format_speed_size.png", dpi=180)
    plt.close()

    # 2-ci qrafik: Pik RAM istifadəsi (MB) və Python vs NumPy sürəti
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.6))

    mem_vals = [csv_item["peak_memory_mb"], chunk_item["peak_memory_mb"], parquet_item["peak_memory_mb"]]
    bars_m = ax1.bar(m_names, mem_vals, color=["#DC2626", "#059669", "#0D9488"], width=0.52)
    ax1.set_title("Pik yaddaş (RAM) istifadəsi (MB)", fontsize=12.5, fontweight="bold", pad=10)
    ax1.set_ylabel("Pik yaddaş (MB)", fontsize=10.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.45)
    ax1.set_ylim(0, max(mem_vals) * 1.22)
    for bar, val in zip(bars_m, mem_vals):
        ax1.text(bar.get_x() + bar.get_width() / 2, val + max(mem_vals) * 0.03, f"{val:.1f} MB", ha="center", va="bottom", fontsize=10.5, fontweight="bold")

    calc_names = ["Python dövrü", "NumPy massivi"]
    calc_ms = [stats["python_loop_ms"], stats["numpy_ms"]]
    bars_c = ax2.bar(calc_names, calc_ms, color=["#D97706", "#047857"], width=0.5)
    ax2.set_title("Statistik hesablama sürəti (ms)", fontsize=12.5, fontweight="bold", pad=10)
    ax2.set_ylabel("Müddət (millisaniyə)", fontsize=10.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    ax2.set_ylim(0, max(calc_ms) * 1.24)
    for bar, val in zip(bars_c, calc_ms):
        ax2.text(bar.get_x() + bar.get_width() / 2, val + max(calc_ms) * 0.03, f"{val:.2f} ms", ha="center", va="bottom", fontsize=10.5, fontweight="bold")

    fig.suptitle("Yaddaş (chunksize) və NumPy Vektor Hesablama Effektivliyi", fontsize=14, fontweight="bold", y=0.99)
    plt.tight_layout()
    plt.savefig("charts/2_memory_and_numpy.png", dpi=180)
    plt.close()

    # 3-cü qrafik: Şəhərlər üzrə ümumi sifariş dövriyyəsi (SQLite-dən)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT Cities.city_name, ROUND(SUM(Orders.order_amount), 2)
    FROM Orders
    JOIN Cities ON Orders.city_id = Cities.city_id
    GROUP BY Cities.city_name
    ORDER BY SUM(Orders.order_amount) ASC
    """)
    city_rows = cursor.fetchall()
    cities = [r[0] for r in city_rows]
    city_rev = [r[1] / 1000 for r in city_rows]  # min AZN

    plt.figure(figsize=(9.2, 5))
    colors = ["#6EE7B7", "#34D399", "#10B981", "#059669", "#047857", "#065F46", "#064E3B", "#022C22"]
    bars3 = plt.barh(cities, city_rev, color=colors[:len(cities)])
    plt.title("Şəhərlər üzrə ümumi çatdırılma dövriyyəsi (2025)", fontsize=14, fontweight="bold", pad=12)
    plt.xlabel("Ümumi dövriyyə (min AZN)", fontsize=11)
    plt.ylabel("Şəhər", fontsize=11)
    plt.grid(axis="x", linestyle="--", alpha=0.45)
    for bar, val in zip(bars3, city_rev):
        plt.text(val + max(city_rev) * 0.015, bar.get_y() + bar.get_height() / 2, f"{val:,.0f}k AZN", va="center", fontsize=10, fontweight="bold")
    plt.xlim(0, max(city_rev) * 1.18)
    plt.tight_layout()
    plt.savefig("charts/3_city_revenue.png", dpi=180)
    plt.close()

    # 4-cü qrafik: Xidmət növləri üzrə ümumi gəlir
    cursor.execute("""
    SELECT Services.service_name, ROUND(SUM(Orders.order_amount), 2), ROUND(AVG(Orders.order_amount), 2)
    FROM Orders
    JOIN Services ON Orders.service_id = Services.service_id
    GROUP BY Services.service_name
    ORDER BY SUM(Orders.order_amount) DESC
    """)
    srv_rows = cursor.fetchall()
    srv_names = [r[0].replace(" və ", " və\n") if " və " in r[0] else r[0].replace(" ", "\n") for r in srv_rows]
    srv_rev = [r[1] / 1000 for r in srv_rows]

    plt.figure(figsize=(9.2, 5))
    bars4 = plt.bar(srv_names, srv_rev, color=["#047857", "#059669", "#D97706", "#F59E0B", "#0D9488"], width=0.58)
    plt.title("Xidmət növləri üzrə ümumi gəlir (2025)", fontsize=14, fontweight="bold", pad=12)
    plt.xlabel("Xidmət növü", fontsize=11)
    plt.ylabel("Ümumi gəlir (min AZN)", fontsize=11)
    plt.grid(axis="y", linestyle="--", alpha=0.45)
    for bar, val in zip(bars4, srv_rev):
        plt.text(bar.get_x() + bar.get_width() / 2, val + max(srv_rev) * 0.02, f"{val:,.0f}k", ha="center", va="bottom", fontsize=10.5, fontweight="bold")
    plt.ylim(0, max(srv_rev) * 1.16)
    plt.tight_layout()
    plt.savefig("charts/4_service_revenue.png", dpi=180)
    plt.close()

    conn.close()
    print("4 qrafik uğurla yaradıldı:")
    print(" - charts/1_format_speed_size.png")
    print(" - charts/2_memory_and_numpy.png")
    print(" - charts/3_city_revenue.png")
    print(" - charts/4_service_revenue.png")


if __name__ == "__main__":
    create_performance_charts()
