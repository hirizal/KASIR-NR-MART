from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Aplikasi Kasir NR Mart", layout="wide")

# CSS agar padding/jarak antar elemen lebih hemat ruang (compact)
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1rem;
            padding-bottom: 1rem;
            padding-left: 1.5rem;
            padding-right: 1.5rem;
        }
        div[data-testid="stMetric"] {
            padding: 0.35rem 0.6rem;
            border-radius: 6px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.25rem;
        }
        hr {
            margin-top: 0.4rem;
            margin-bottom: 0.5rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- INISIALISASI STATE AMAN ---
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
    st.write("Debug riwayat:", st.session_state.riwayat_transaksi)

if "daftar_pelanggan" not in st.session_state or not isinstance(st.session_state.daftar_pelanggan, list):
    st.session_state.daftar_pelanggan = [
        {"ID": "PLG01", "Nama": "Pelanggan Umum", "No. HP": "-"},
        {"ID": "PLG02", "Nama": "Budi Santoso", "No. HP": "081234567890"},
    ]

# --- SIDEBAR: MENU APLIKASI ---
st.sidebar.markdown("### MENU APLIKASI")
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

# ==========================================
# 1. HALAMAN KASIR UTAMA (HEMAT RUANG)
# ==========================================
if menu == "Kasir Utama":
    waktu_sekarang = datetime.now().strftime("%d-%m-%Y %H:%M")
    kode_pesanan = f"INV-{st.session_state.no_pesanan:04d}"

    # Baris 1: Judul + Info Tanggal/No. Pesanan + Pelanggan dalam 1 baris padat
    h1, h2, h3, h4 = st.columns([3, 2, 2, 2.5])
    with h1:
        st.markdown("#### APLIKASI KASIR NR MART")
    with h2:
        st.caption(f"Tanggal: **{waktu_sekarang}**")
    with h3:
        st.caption(f"No. Order: **{kode_pesanan}**")
    with h4:
        opsi_pelanggan = [f"{p['ID']} - {p['Nama']}" for p in st.session_state.daftar_pelanggan]
        pelanggan_terpilih = st.selectbox(
            "Pelanggan",
            opsi_pelanggan,
            label_visibility="collapsed",
        )

    st.divider()

    # Baris 2: Input Barang Ringkas (Nama, PLU, Harga, QTY, Tombol Tambah)
    plu_keys = list(st.session_state.katalog.keys())
    nama_to_plu = {v["nama"]: k for k, v in st.session_state.katalog.items()}
    nama_list = list(nama_to_plu.keys())

    if "selected_plu" not in st.session_state or st.session_state.selected_plu not in st.session_state.katalog:
        st.session_state.selected_plu = plu_keys[0]

    def on_nama_change():
        st.session_state.selected_plu = nama_to_plu[st.session_state.sb_nama]

    def on_plu_change():
        st.session_state.selected_plu = st.session_state.sb_plu

    default_nama = st.session_state.katalog[st.session_state.selected_plu]["nama"]
    default_harga = int(st.session_state.katalog[st.session_state.selected_plu]["harga"])

    i1, i2, i3, i4, i5 = st.columns([3.2, 1.8, 2, 1.2, 1.8])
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
        harga_input = st.number_input("Harga", min_value=0, value=default_harga, step=500)
    with i4:
        qty_input = st.number_input("QTY", min_value=1, value=1, step=1)
    with i5:
        st.markdown("<div style='height: 1.75rem;'></div>", unsafe_allow_html=True)
        if st.button("+ Tambah", use_container_width=True, type="primary"):
            ditemukan = False
            for item in st.session_state.order_list:
                if item["Kode PLU"] == st.session_state.selected_plu:
                    item["QTY"] += int(qty_input)
                    item["Harga"] = int(harga_input)
                    item["Subtotal"] = item["QTY"] * item["Harga"]
                    ditemukan = True
                    break

            if not ditemukan:
                st.session_state.order_list.append(
                    {
                        "Kode PLU": st.session_state.selected_plu,
                        "Nama Barang": st.session_state.katalog[st.session_state.selected_plu]["nama"],
                        "QTY": int(qty_input),
                        "Harga": int(harga_input),
                        "Subtotal": int(qty_input) * int(harga_input),
                    }
                )
            st.rerun()

    # Baris 3: Kiri = Tabel Order (lebar) | Kanan = Pembayaran, Total & Simpan (ringkas)
    kol_tabel, kol_bayar = st.columns([6.3, 3.7])
    total_belanja = sum(item["Subtotal"] for item in st.session_state.order_list)

    with kol_tabel:
        if st.session_state.order_list:
            df_order = pd.DataFrame(st.session_state.order_list)
            df_order.index = range(1, len(df_order) + 1)
            df_order.index.name = "No"
            st.dataframe(
                df_order[["Kode PLU", "Nama Barang", "QTY", "Harga", "Subtotal"]],
                use_container_width=True,
                height=220,
            )

            hp1, hp2 = st.columns([2, 3])
            with hp1:
                hapus_no = st.selectbox(
                    "Pilih No. Item",
                    options=list(range(1, len(st.session_state.order_list) + 1)),
                    label_visibility="collapsed",
                )
            with hp2:
                if st.button("Hapus Item Terpilih", use_container_width=True):
                    st.session_state.order_list.pop(hapus_no - 1)
                    st.rerun()
        else:
            st.info("Belum ada item dalam daftar order.")

    with kol_bayar:
        st.metric("TOTAL BELANJA", f"Rp {total_belanja:,.0f}")
        uang_tunai = st.number_input("Uang Tunai (Rp)", min_value=0, value=0, step=5000)
        uang_kembali = uang_tunai - total_belanja
        st.metric("UANG KEMBALI", f"Rp {uang_kembali:,.0f}")

        b1, b2 = st.columns(2)
        with b1:
            if st.button("Reset", use_container_width=True):
                st.session_state.order_list = []
                st.rerun()
        with b2:
            if st.button("Simpan Transaksi", use_container_width=True, type="primary"):
                if not st.session_state.order_list:
                    st.warning("Order masih kosong.")
                elif uang_tunai < total_belanja:
                    st.error("Uang tunai kurang.")
                else:
                    st.session_state.riwayat_transaksi.append(
                        {
                            "No. Pesanan": kode_pesanan,
                            "Tanggal & Waktu": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
                            "Pelanggan": pelanggan_terpilih,
                            "Jumlah Item": sum(i["QTY"] for i in st.session_state.order_list),
                            "Total": total_belanja,
                            "Tunai": uang_tunai,
                            "Kembali": uang_kembali,
                        }
                    )
                    st.session_state.no_pesanan += 1
                    st.session_state.order_list = []
                    st.success(f"{kode_pesanan} tersimpan! Kembali: Rp {uang_kembali:,.0f}")

# ==========================================
# 2. DAFTAR BARANG MASUK (TAMBAH, EDIT & HAPUS)
# ==========================================
elif menu == "Daftar Barang Masuk":
    st.markdown("#### Daftar Barang Masuk & Katalog")

    # Form Tambah Barang Baru
    with st.expander("+ Tambah Barang Baru", expanded=True):
        with st.form("form_barang_masuk", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns([2, 3.5, 2.5, 2])
            kode_baru = c1.text_input("Kode PLU", placeholder="PLU006")
            nama_baru = c2.text_input("Nama Barang", placeholder="Sabun Mandi")
            harga_baru = c3.number_input("Harga (Rp)", min_value=0, step=500)
            with c4:
             with c4:
                st.write("")
                st.write("")
                simpan_barang = st.form_submit_button("Simpan", use_container_width=True)
