from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Aplikasi Kasir NR Mart",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- STYLING MODERN & HEMAT RUANG (PYTHON + STREAMLIT MURNI) ---
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2.3rem;
            padding-bottom: 0.7rem;
            padding-left: 1.3rem;
            padding-right: 1.3rem;
            max-width: 100%;
        }
        .header-card {
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            color: #f8fafc;
            padding: 0.65rem 1rem;
            border-radius: 10px;
            border: 1px solid #334155;
            margin-bottom: 0.55rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem;
            flex-wrap: wrap;
        }
        .brand-box {
            display: flex;
            align-items: center;
            gap: 0.6rem;
        }
        .brand-logo {
            background: #f59e0b;
            color: #0f172a;
            font-weight: 800;
            font-size: 1rem;
            padding: 0.35rem 0.6rem;
            border-radius: 8px;
            letter-spacing: 0.5px;
        }
        .brand-title {
            font-size: 1.15rem;
            font-weight: 800;
            letter-spacing: 0.4px;
            color: #ffffff;
        }
        .meta-pills {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            flex-wrap: wrap;
        }
        .pill-inv {
            background: rgba(16, 185, 129, 0.18);
            color: #6ee7b7;
            border: 1px solid rgba(16, 185, 129, 0.45);
            padding: 0.25rem 0.65rem;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 700;
        }
        .pill-time {
            background: rgba(148, 163, 184, 0.16);
            color: #e2e8f0;
            border: 1px solid rgba(148, 163, 184, 0.3);
            padding: 0.25rem 0.65rem;
            border-radius: 999px;
            font-size: 0.82rem;
        }
        div[data-testid="stMetric"] {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 0.35rem 0.65rem;
            border-radius: 8px;
        }
        div[data-testid="stMetricLabel"] {
            font-size: 0.75rem;
            font-weight: 600;
            color: #475569;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.25rem;
            font-weight: 800;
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
with st.sidebar:
    st.markdown("## 🛒 NR MART POS")
    st.caption("Sistem Kasir Ringkas & Cepat")
    st.divider()
    menu = st.radio(
        "MENU APLIKASI",
        [
            "Kasir Utama",
            "Daftar Barang Masuk",
            "Riwayat Transaksi",
            "Daftar Pelanggan",
        ],
        label_visibility="collapsed",
    )

# ==========================================
# 1. HALAMAN KASIR UTAMA
# ==========================================
if menu == "Kasir Utama":
    waktu_sekarang = datetime.now().strftime("%d-%m-%Y %H:%M")
    kode_pesanan = f"INV-{st.session_state.no_pesanan:04d}"

    # Header Logo Toko + Nomor INV + Tanggal/Waktu (Terlihat Jelas & Hemat Ruang)
    st.markdown(
        f"""
        <div class="header-card">
            <div class="brand-box">
                <div class="brand-logo">NR</div>
                <div class="brand-title">APLIKASI KASIR NR MART</div>
            </div>
            <div class="meta-pills">
                <span class="pill-inv">NO. INV: {kode_pesanan}</span>
                <span class="pill-time">🕒 {waktu_sekarang}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.session_state.pesan_sukses:
        st.success(st.session_state.pesan_sukses)
        st.session_state.pesan_sukses = ""

    # Baris Pilihan Pelanggan + Input Barang dalam susunan padat
    opsi_pelanggan = [f"{p['ID']} - {p['Nama']}" for p in st.session_state.daftar_pelanggan]
    _, col_plg = st.columns([6.5, 3.5])
    with col_plg:
        pelanggan_terpilih = st.selectbox(
            "Pelanggan",
            opsi_pelanggan,
            label_visibility="collapsed",
        )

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

        i1, i2, i3, i4, i5 = st.columns([3.2, 1.8, 2.0, 1.2, 1.8])
        with i1:
            st.selectbox(
                "Nama Barang",
                options=nama_list,
                index=nama_list.index(default_nama),
                key="sb_nama",
                on_change=on_nama_change,
            )
        with i2:
            st.selectbox(
                "Kode PLU",
                options=plu_keys,
                index=plu_keys.index(st.session_state.selected_plu),
                key="sb_plu",
                on_change=on_plu_change,
            )
        with i3:
            harga_input = st.number_input("Harga (Rp)", min_value=0, value=default_harga, step=500)
        with i4:
            qty_input = st.number_input("QTY", min_value=1, value=1, step=1)
        with i5:
            st.write("")
            st.write("")
            if st.button("+ Tambah", use_container_width=True, type="primary"):
                ditemukan = False
                for item in st.session_state.order_list:
                    if item["Kode PLU"] == st.session_state.selected_plu:
                        item["QTY"] += int(qty_input)
                        item["Harga"] = int(harga_input)
                        item["Subtotal"] = item["QTY"] * item["Harga
