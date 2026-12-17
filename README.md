# Böyük Həcmli Məlumatların Emalı və Performans Analizi

Bu layihə **Data Engineering** fənni üzrə sərbəst iş (**Mövzu 2**) çərçivəsində hazırlanmışdır. Layihənin məqsədi **120 000+ sətirdən** ibarət onlayn çatdırılma və kuryer sifarişləri bazasını Python vasitəsilə **CSV** və **Parquet** formatlarında oxumaq, Pandas `chunksize` mexanizmi ilə hissə-hissə emal etmək, **NumPy** massivləri ilə statistik hesablamalar aparmaq, oxunma müddəti və yaddaş istifadəsini ölçmək, nəticələri **SQLite** bazasına ötürərək **SQL** sorğuları, **Docker** mühiti və **Matplotlib** qrafikləri ilə təqdim etməkdir.

---

## Layihənin Strukturu

```text
boyuk-hecmli-melumatlar/
├── 1_create_large_dataset.py     # 120 400 sətirlik CSV və Parquet xam datasetinin yaradılması
├── 2_performance_analysis.py     # CSV vs Parquet oxunma sürəti, chunksize, RAM ölçümü və NumPy statistikası
├── 3_save_to_sqlite.py           # SQLite verilənlər bazası (4 cədvəl) və 4 analitik SQL sorğusu
├── 4_plot_performance.py         # Matplotlib ilə 4 ədəd performans və analitika qrafiki
├── sql/
│   ├── schema.sql                # Cities, Services, Orders və PerformanceMetrics cədvəlləri (PK / FK)
│   └── queries.sql               # 4 ədəd analitik SQL sorğusu
├── data/
│   ├── raw/                      # Xam fayllar (orders_large.csv, orders_large.parquet)
│   └── cleaned/                  # Təmizlənmiş fayllar və benchmark_results.json
├── database/
│   └── delivery_analytics.db     # SQLite verilənlər bazası (119 733 təmiz sifariş)
├── charts/                       # Performans və dövriyyə qrafikləri (PNG)
├── Dockerfile                    # Layihənin Docker konteynerində işə salınması üçün fayl
├── .dockerignore                 # Docker build zamanı istisna edilən fayllar
├── requirements.txt              # Lazımi Python kitabxanaları
├── .gitignore                    # Git tərəfindən izlənməyən fayllar
└── README.md                     # Layihənin texniki sənədləşdirilməsi
```

---

## Quraşdırma və İşə Salma

### 1. Lokal Python mühitində
```bash
pip install -r requirements.txt
python 1_create_large_dataset.py
python 2_performance_analysis.py
python 3_save_to_sqlite.py
python 4_plot_performance.py
```

### 2. Docker konteyneri ilə
```bash
docker build -t big-data-performance .
docker run --rm big-data-performance
```

---

## Əsas Performans Nəticələri və Müqayisəli Təhlil

### 1. CSV vs `chunksize` vs Parquet Müqayisəsi (120 400 xam sətir)
| Üsul / Format | Fayl ölçüsü (MB) | Oxunma vaxtı (san) | Pik yaddaş / RAM (MB) |
| :--- | :---: | :---: | :---: |
| **CSV (Tam oxuma)** | 7.66 MB | 0.0463 s | 9.65 MB |
| **CSV (`chunksize=20000`)** | 7.66 MB | 0.1024 s | 3.07 MB |
| **Parquet (Tam oxuma)** | **1.53 MB** | **0.0358 s** | **0.54 MB** |

- **Disk həcmi:** Xam Parquet faylı (1.53 MB) CSV faylından (7.66 MB) **5.0 dəfə** kiçikdir; təmizlənmiş mərhələdə isə fərq **6.1 dəfədir** (1.40 MB vs 8.54 MB).
- **Yaddaş (RAM) qənaəti:** `chunksize=20000` istifadəsi tam CSV oxunması ilə müqayisədə pik yaddaş istifadəsini **3.1 dəfə** azaldır (9.65 MB → 3.07 MB).
- **Oxunma sürəti:** Sütun yönümlü (columnar) quruluşuna görə Parquet ən sürətli oxunma nəticəsini göstərir.

### 2. NumPy Statistikası və Hesablama Sürəti (119 733 təmiz sifariş)
- **Orta sifariş məbləği (`mean`):** 51.18 AZN | **Median:** 42.49 AZN
- **Standart kənarlaşma (`std`):** 34.72 AZN | **Dispersiya (`var`):** 1 205.48
- **Orta çatdırılma müddəti:** 28.7 dəqiqə | **Orta məsafə:** 11.49 km
- **Python `for` dövrü vs NumPy massivi:** 10.52 ms vs **1.46 ms** (**7.2 dəfə daha sürətli!**)

### 3. SQLite Verilənlər Bazası və Analitik Nəticələr
- **Ümumi illik dövriyyə:** 6 127 361.19 AZN (119 733 təmiz sifariş, 8 şəhər, 5 xidmət növü)
- **Ən yüksək dövriyyəli şəhərlər:** Bakı (2 067 211.87 AZN), Sumqayıt (866 986.12 AZN), Gəncə (802 848.95 AZN)
- **Ən gəlirli xidmət növləri:** Market Sifarişi (1 955 590.66 AZN), Yemək Çatdırılması (1 665 940.62 AZN — ən çox sifariş sayı: 43 184), Geyim və Mağaza (1 362 706.35 AZN — ən yüksək orta çek: 112.69 AZN)

---

## Performans və Analitika Qrafikləri

![CSV və Parquet performans müqayisəsi](charts/1_format_speed_size.png)
![Yaddaş və NumPy effektivliyi](charts/2_memory_and_numpy.png)
![Şəhərlər üzrə dövriyyə](charts/3_city_revenue.png)
![Xidmət növləri üzrə gəlir](charts/4_service_revenue.png)

---

## İstifadə Olunmuş Elmi Mənbələr

1. Abadi, D. J., Boncz, P. A., & Harizopoulos, S. (2009). *Column-Oriented Database Systems*. Proceedings of the VLDB Endowment, 2(2), 1664–1665.
2. Harris, C. R., Millman, K. J., van der Walt, S. J., et al. (2020). *Array programming with NumPy*. Nature, 585(7825), 357–362.
3. McKinney, W. (2011). *pandas: a Foundational Python Library for Data Analysis and Statistics*. Python for High Performance and Scientific Computing (PyHPC), 1–9.
4. Merkel, D. (2014). *Docker: Lightweight Linux Containers for Consistent Development and Deployment*. Linux Journal, 2014(239), 2.
5. Kleppmann, M. (2017). *Designing Data-Intensive Applications: The Big Ideas Behind Reliable, Scalable, and Maintainable Systems*. O'Reilly Media.
