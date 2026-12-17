import os
import numpy as np
import pandas as pd


def create_folders():
    os.makedirs("data/raw", exist_ok=True)
    os.makedirs("data/cleaned", exist_ok=True)


def generate_large_orders(total_rows=120000):
    np.random.seed(2025)

    cities = ["Bakı", "Sumqayıt", "Gəncə", "Abşeron", "Mingəçevir", "Lənkəran", "Şəki", "Quba"]
    city_probs = [0.34, 0.14, 0.13, 0.11, 0.08, 0.08, 0.06, 0.06]

    services = [
        "Yemək Çatdırılması",
        "Market Sifarişi",
        "Ekspress Kuryer",
        "Aptek Çatdırılması",
        "Geyim və Mağaza",
    ]
    service_probs = [0.36, 0.24, 0.18, 0.12, 0.10]

    # 120 000 sifarişin sütunlarını NumPy ilə sürətli yaradırıq
    order_ids = np.arange(1, total_rows + 1)
    chosen_cities = np.random.choice(cities, size=total_rows, p=city_probs)
    chosen_services = np.random.choice(services, size=total_rows, p=service_probs)

    months = np.random.choice(np.arange(1, 13), size=total_rows)
    days = np.random.randint(1, 29, size=total_rows)
    order_dates = [f"2025-{m:02d}-{d:02d}" for m, d in zip(months, days)]

    distance_km = np.round(np.random.uniform(1.0, 22.0, size=total_rows), 2)
    delivery_min = np.round(12.0 + distance_km * 1.45 + np.random.normal(0, 4.5, size=total_rows), 1)
    delivery_min = np.clip(delivery_min, 8.0, 95.0)

    # Xidmət növünə görə real məbləğ aralığı (AZN)
    base_amounts = np.where(
        chosen_services == "Geyim və Mağaza",
        np.random.uniform(35, 190, size=total_rows),
        np.where(
            chosen_services == "Market Sifarişi",
            np.random.uniform(18, 120, size=total_rows),
            np.where(
                chosen_services == "Yemək Çatdırılması",
                np.random.uniform(12, 65, size=total_rows),
                np.where(
                    chosen_services == "Aptek Çatdırılması",
                    np.random.uniform(8, 75, size=total_rows),
                    np.random.uniform(6, 45, size=total_rows),
                ),
            ),
        ),
    )
    order_amount = np.round(base_amounts, 2)
    rating = np.round(np.random.choice([3.5, 4.0, 4.5, 5.0], size=total_rows, p=[0.10, 0.22, 0.33, 0.35]), 1)

    df = pd.DataFrame({
        "order_id": order_ids,
        "order_date": order_dates,
        "city": chosen_cities,
        "service_type": chosen_services,
        "distance_km": distance_km,
        "delivery_min": delivery_min,
        "order_amount": order_amount,
        "rating": rating,
    })

    # Təmizləmə mərhələsi üçün az sayda boş dəyər və təkrar sətir əlavə edirik
    df.loc[df.index % 300 == 0, "delivery_min"] = np.nan
    df.loc[df.index % 450 == 0, "city"] = None
    df.loc[df.index % 500 == 0, "rating"] = np.nan

    duplicates = df.sample(n=400, random_state=42)
    df = pd.concat([df, duplicates], ignore_index=True)

    return df


def save_raw_datasets(df):
    csv_path = "data/raw/orders_large.csv"
    parquet_path = "data/raw/orders_large.parquet"

    # Excel-də Azərbaycan hərflərinin düzgün görünməsi üçün utf-8-sig istifadə edirik
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    df.to_parquet(parquet_path, index=False)

    csv_mb = os.path.getsize(csv_path) / (1024 * 1024)
    parquet_mb = os.path.getsize(parquet_path) / (1024 * 1024)

    print("Böyük həcmli xam dataset uğurla yaradıldı:")
    print(f" - Ümumi sətir sayı : {len(df):,}")
    print(f" - CSV faylı        : {csv_path} ({csv_mb:.2f} MB)")
    print(f" - Parquet faylı    : {parquet_path} ({parquet_mb:.2f} MB)")


if __name__ == "__main__":
    create_folders()
    raw_df = generate_large_orders(120000)
    save_raw_datasets(raw_df)
