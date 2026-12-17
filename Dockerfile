FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD python 1_create_large_dataset.py && \
    python 2_performance_analysis.py && \
    python 3_save_to_sqlite.py && \
    python 4_plot_performance.py

