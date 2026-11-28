from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="NR MART — Aplikasi Kasir",
    page_icon="🛒",
    layout="wide",
)

# --- GAYA TAMPILAN HEMAT RUANG & MODERN (PYTHON + STREAMLIT MURNI) ---
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2.2rem;
            padding-bottom: 0.8rem;
            padding-left: 1.4rem;
            padding-right: 1.4rem;
        }
        .brand-banner {
            background: linear-gradient(90deg, #0f172a 0%, #1e3a8a 100%);
            color: #ffffff;
            padding: 0.55rem 0.9rem;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.5rem;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.12);
        }
        .brand-title {
            font-size: 1.15rem;
            font-weight: 700;
            letter-spacing: 0.4px;
        }
        .brand-meta {
            font-size: 0.82rem;
            background: rgba(255, 255, 255, 0.14);
            padding: 0.22rem 0.6rem;
            border-radius: 6px;
            font-weight: 600;
        }
        div[data-testid="stMetric"] {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 0.35rem 0.65rem;
            border-radius: 8px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.2rem;
            font-weight: 700;
            color: #0f172a;
        }
        hr {
            margin-top: 0.35rem;
            margin-bottom: 0.45rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- INISIALISASI STATE PALING ATAS (AMAN DARI KeyError & AttributeError) ---
if "katalog" not in st.session_state or not isinstance(st.session_state.katalog, dict):
    st.session_state.katalog = {
        "PLU001": {"nama": "Beras Ramos 5kg", "harga": 72000},
        "PLU002": {"nama": "Minyak Goreng 2L", "harga": 36000},
        "PLU003": {"nama": "Gula Pasir 1kg", "harga": 17000},
        "PLU004": {"nama": "Telur Ayam 1kg", "harga": 28000},
        "PLU005": {"nama": "Kopi Instan Sachet", "harga": 10000},
    }

if "order_list" not in st.session_state or not isinstance(st.session_state.order_list, list):
    st.session_state.order_list = []

if "no_pesanan" not in st.session_state or not isinstance(st.session_state.no_pesanan, int):
    st.session_state.no_pesanan = 1

if "riwayat_transaksi" not in st.session_state or not isinstance(st.session_state.riwayat_transaksi, list):
    st.session_state.riwayat_transaksi = []

if "daftar_pelanggan" not in st.session_state or not isinstance(st.session_state.daftar_pelanggan, list):
    st.session_state.daftar_pelanggan = [
        {"ID": "PLG01", "Nama": "Pelanggan Umum", "No. HP": "-"},
        {"ID": "PLG02", "Nama": "Budi Santoso", "No. HP": "081234567890"},
    ]

if "pesan_sukses" not in st.session_state or not isinstance(st.session_state.pesan_sukses, str):
    st.session_state.pesan_sukses = ""

# --- SIDEBAR: MENU APLIKASI ---
st.sidebar.markdown("### 🏪 MENU APLIKASI")
menu = st.sidebar.radio(
    "Pilih Halaman:",
    [
        "Kasir Utama",
        "Daftar Barang Masuk",
        "Riwayat Transaksi",
        "Daftar Pelanggan",
    ],
    label_visibility="collapsed",
)

st.sidebar.divider()
st.sidebar.caption("NR MART POS • Mode Hemat Ruang")

# ==========================================
# 1. HALAMAN KASIR UTAMA
# ==========================================
if menu == "Kasir Utama":
    waktu_sekarang = datetime.now().strftime("%d-%m-%Y %H:%M")
    kode_pesanan = f"INV-{st.session_state.no_pesanan:04d}"

    if st.session_state.pesan_sukses:
        st.success(st.session_state.pesan_sukses)
        st.session_state.pesan_sukses = ""

    # Banner Logo Toko + No. INV + Tanggal + Pelanggan (Jelas & Hemat Ruang)
    b1, b2 = st.columns([7.2, 2.8])
    with b1:
        st.markdown(
            f"""
            <div class="brand-banner">
                <span class="brand-title">🛒 NR MART</span>
                <span class="brand-meta">NO. INV: {kode_pesanan} &nbsp;|&nbsp; {waktu_sekarang}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with b2:
        if st.session_state.daftar_pelanggan:
            opsi_pelanggan = [f"{p['ID']} - {p['Nama']}" for p in st.session_state.daftar_pelanggan]
        else:
            opsi_pelanggan = ["UMUM - Pelanggan Umum"]
        pelanggan_terpilih = st.selectbox(
            "Pelanggan",
            opsi_pelanggan,
            label_visibility="collapsed",
        )

    # Baris Input Barang Ringkas
    if st.session_state.katalog:
        plu_keys = list(st.session_state.katalog.keys())
        nama_to_plu = {v["nama"]: k for k, v in st.session_state.katalog.items()}
        nama_list = list(nama_to_plu.keys())

        if st.session_state.get("selected_plu") not in st.session_state.katalog:
            st.session_state.selected_plu = plu_keys[0]

        def on_nama_change():
            st.session_state.selected_plu = nama_to_plu[st.session_state.sb_nama]

        def on_plu_change():
            st.session_state.selected_plu = st.session_state.sb_plu

        default_nama = st.session_state.katalog[st.session_state.selected_plu]["nama"]
        default_harga = int(st.session_state.katalog[st.session_state.selected_plu]["harga"])

        i1, i2, i3, i4, i5 = st.columns([3.2, 1.8, 2, 1.2, 1
