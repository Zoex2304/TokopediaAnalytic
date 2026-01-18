"""
Script Preprocessing Data Tokopedia untuk Looker Studio
=====================================================
Tujuan: Mengubah data level 'Review' menjadi level 'Produk'
Output: CSV bersih yang siap untuk visualisasi bisnis
"""

import pandas as pd
import numpy as np
from pathlib import Path
import os
import sys

def main():
    # 1. Setup Path
    # Menggunakan path absolut atau relatif yang eksplisit agar aman
    base_dir = Path(os.getcwd())
    input_file = base_dir / "data/temp/tokopedia/tokopedia-product-reviews-2019.csv"
    output_dir = base_dir / "data/processed"
    output_file = output_dir / "tokopedia_products_clean.csv"
    # Pastikan folder output ada
    output_dir.mkdir(parents=True, exist_ok=True)

    # 2. Load Data
    if not input_file.exists():
        sys.exit(1)
    try:
        df = pd.read_csv(input_file)
        print(f" Data berhasil dimuat: {len(df):,} baris review.")
    except Exception as e:
        sys.exit(1)

    # 3. Cleaning Awal
    # Standarisasi nama kolom: lowercase, strip spasi
    df.columns = df.columns.str.lower().str.strip()

    # Cek kolom penting
    required_cols = ['product_id', 'product_name', 'category', 'sold', 'rating']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        sys.exit(1)

    # Clean HTML entities pada Product Name
    import html
    print(" -> Decoding HTML entities (contoh: &#40; -> ( )")
    df['product_name'] = df['product_name'].apply(lambda x: html.unescape(str(x)) if pd.notnull(x) else x)

    # Opsional: Hapus karakter aneh non-ascii jika perlu
    # df['product_name'] = df['product_name'].str.encode('ascii', 'ignore').str.decode('ascii')

    # 4. Agregasi Level Produk (INTI PROSES)
    print("\n Melakukan Agregasi Data (Review -> Produk)...")
    print(" - Sold -> MAX (ambil nilai tertinggi karena akumulatif)")
    print(" - Rating -> MEAN (rata-rata rating)")
    print(" - Review Count -> COUNT (jumlah ulasan)")

    # Konversi tipe data numerik
    df['sold'] = pd.to_numeric(df['sold'], errors='coerce').fillna(0)
    df['rating'] = pd.to_numeric(df['rating'], errors='coerce').fillna(0)

    # Definisikan logika agregasi
    agg_logic = {
        'product_name': 'first', # Ambil nama pertama yang muncul
        'category': 'first', # Ambil kategori pertama
        'sold': 'max', # PENTING: Sold adalah cumulative, ambil max
        'rating': 'mean', # Rata-rata kepuasan
        'text': 'count' # Hitung jumlah review (sebagai proxy popularitas)
    }

    # Jika ada shop_id, kita ambil juga
    if 'shop_id' in df.columns:
        agg_logic['shop_id'] = 'first'

    # Eksekusi GroupBy
    df_product = df.groupby('product_id').agg(agg_logic).reset_index()

    # Rename kolom agar lebih jelas di Looker Studio
    df_product.rename(columns={
        'product_name': 'Product Name',
        'category': 'Category',
        'sold': 'Total Sold',
        'rating': 'Average Rating',
        'text': 'Review Count',
        'shop_id': 'Shop ID',
        'product_id': 'Product ID'
    }, inplace=True)

    # Pembulatan rating agar rapi (2 desimal)
    df_product['Average Rating'] = df_product['Average Rating'].round(2)

    # 5. Review Hasil
    print(f" Jumlah Produk Unik: {len(df_product):,}")

    # Cek Konsistensi Data 'Sold'
    # Bandingkan total sold sebelum vs sesudah (Logika: Jika kita sum(raw) pasti salah)
    raw_sold_sum = df['sold'].sum() # Ini angka salah (inflated)
    clean_sold_sum = df_product['Total Sold'].sum() # Ini angka benar
    print(f" - Total Sold (Raw/Salah): {raw_sold_sum:,.0f} (Terhitung ganda)")
    print(f" - Total Sold (Clean/Benar): {clean_sold_sum:,.0f} (Real count)")
    print(f" - Reduksi Data: {len(df):,} baris -> {len(df_product):,} baris")

    # 6. Simpan Output
    df_product.to_csv(output_file, index=False)
if __name__ == "__main__":
    main()
