from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Aplikasi Kasir NR Mart", layout="wide")

# --- INISIALISASI STATE ---
if "katalog" not in st.session_state or not isinstance(st.session_state.katalog, dict):
    st.session_state.katalog = {
        "PLU001": {"nama": "Beras Ramos 5kg", "harga": 72000},
        "PLU002": {"nama": "Minyak Goreng 2L", "harga": 36000},
        "PLU003": {"nama": "Gula Pasir 1kg", "harga": 17000},
        "PLU004": {"nama": "Telur Ayam 1kg", "harga": 28000},
        "PLU005": {"nama": "Kopi Instan Sachet", "harga": 10000},
    }

if "order_list" not in st.session_state:
    st.session_state.order_list = []

if "no_pesanan" not in st.session_state:
    st.session_state.no_pesanan = 1

if "riwayat_transaksi" not in st.session_state:
    st.session_state.riwayat_transaksi = []

if "daftar_pelanggan" not in st.session_state:
    st.session_state.daftar_pelanggan = [
        {"ID": "PLG01", "Nama": "Pelanggan Umum", "No. HP": "-"},
        {"ID": "PLG02", "Nama": "Budi Santoso", "No. HP": "081234567890"},
    ]

# --- SIDEBAR: MENU APLIKASI ---
st.sidebar.title("MENU APLIKASI")
menu = st.sidebar.radio(
    "Pilih Halaman:",
    [
        "Kasir Utama",
        "Daftar Barang Masuk",
        "Riwayat Transaksi",
        "Daftar Pelanggan",
    ],
)

# ==========================================
# 1. HALAMAN KASIR UTAMA
# ==========================================
if menu == "Kasir Utama":
    st.markdown("<h1 style='text-align: center;'>APLIKASI KASIR NR MART</h1>", unsafe_allow_html=True)
    st.divider()

    # Info Tanggal/Waktu & No. Pesanan
    col_info1, col_info2, col_info3 = st.columns([2, 2, 2])
    waktu_sekarang = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    kode_pesanan = f"INV-{st.session_state.no_pesanan:04d}"

    with col_info1:
        st.info(f"**TANGGAL & WAKTU:** {waktu_sekarang}")
    with col_info2:
        st.info(f"**NO. PESANAN:** {kode_pesanan}")
    with col_info3:
        opsi_pelanggan = [f"{p['ID']} - {p['Nama']}" for p in st.session_state.daftar_pelanggan]
        pelanggan_terpilih = st.selectbox("Pelanggan", opsi_pelanggan)

    st.subheader("Input Barang")

    # Sinkronisasi pilihan Nama Barang <-> Kode PLU
    plu_keys = list(st.session_state.katalog.keys())
    nama_to_plu = {v["nama"]: k for k, v in st.session_state.katalog.items()}
    nama_list = list(nama_to_plu.keys())

    if "selected_plu" not in st.session_state:
        st.session_state.selected_plu = plu_keys[0]

    def on_nama_change():
        st.session_state.selected_plu = nama_to_plu[st.session_state.sb_nama]

    def on_plu_change():
        st.session_state.selected_plu = st.session_state.sb_plu

    default_nama = st.session_state.katalog[st.session_state.selected_plu]["nama"]
    default_harga = int(st.session_state.katalog[st.session_state.selected_plu]["harga"])

    c1, c2 = st.columns([3, 2])
    with c1:
        st.selectbox(
            "Nama Barang",
            options=nama_list,
            index=nama_list.index(default_nama),
            key="sb_nama",
            on_change=on_nama_change,
        )
    with c2:
        st.selectbox(
            "Kode PLU",
            options=plu_keys,
            index=plu_keys.index(st.session_state.selected_plu),
            key="sb_plu",
            on_change=on_plu_change,
        )

    c3, c4, c5 = st.columns([2, 1, 2])
    with c3:
        harga_input = st.number_input("Harga (Rp)", min_value=0, value=default_harga, step=500)
    with c4:
        qty_input = st.number_input("QTY", min_value=1, value=1, step=1)
    with c5:
        st.write("")
        st.write("")
        if st.button("+ Tambah ke Order", use_container_width=True, type="primary"):
            # Cek apakah barang sudah ada di order_list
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

    st.divider()
    st.subheader("Daftar Order")

    total_belanja = sum(item["Subtotal"] for item in st.session_state.order_list)

    if st.session_state.order_list:
        df_order = pd.DataFrame(st.session_state.order_list)
        df_order.index = range(1, len(df_order) + 1)
        df_order.index.name = "No"
        st.dataframe(
            df_order[["Nama Barang", "QTY", "Harga", "Subtotal"]],
            use_container_width=True,
        )

        col_act1, col_act2 = st.columns([2, 6])
        with col_act1:
            hapus_no = st.selectbox(
                "Hapus item ke-",
                options=list(range(1, len(st.session_state.order_list) + 1)),
            )
        with col_act2:
            st.write("")
            st.write("")
            if st.button("Hapus Item"):
                st.session_state.order_list.pop(hapus_no - 1)
                st.rerun()
    else:
        st.info("Belum ada item dalam daftar order.")

    # Bagian Pembayaran & Total
    st.divider()
    bayar_col1, bayar_col2, bayar_col3 = st.columns(3)
    with bayar_col1:
        uang_tunai = st.number_input("UANG TUNAI (Rp)", min_value=0, value=0, step=5000)
    with bayar_col2:
        uang_kembali = uang_tunai - total_belanja
        st.metric("UANG KEMBALI", f"Rp {uang_kembali:,.0f}")
    with bayar_col3:
        st.metric("TOTAL", f"Rp {total_belanja:,.0f}")

    btn_col1, btn_col2 = st.columns([1, 1])
    with btn_col1:
        if st.button("Reset Order", use_container_width=True):
            st.session_state.order_list = []
            st.rerun()
    with btn_col2:
        if st.button("SIMPAN DAN SELESAIKAN TRANSAKSI", use_container_width=True, type="primary"):
            if not st.session_state.order_list:
                st.warning("Daftar order masih kosong!")
            elif uang_tunai < total_belanja:
                st.error("Uang tunai kurang dari total belanja!")
            else:
                st.session_state.riwayat_transaksi.append(
                    {
                        "No. Pesanan": kode_pesanan,
                        "Tanggal & Waktu": waktu_sekarang,
                        "Pelanggan": pelanggan_terpilih,
                        "Jumlah Item": sum(i["QTY"] for i in st.session_state.order_list),
                        "Total": total_belanja,
                        "Tunai": uang_tunai,
                        "Kembali": uang_kembali,
                    }
                )
                st.session_state.no_pesanan += 1
                st.session_state.order_list = []
                st.success(f"Transaksi {kode_pesanan} berhasil disimpan! Kembalian: Rp {uang_kembali:,.0f}")

# ==========================================
# 2. DAFTAR BARANG MASUK
# ==========================================
elif menu == "Daftar Barang Masuk":
    st.header("Daftar Barang Masuk & Katalog")

    with st.form("form_barang_masuk", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        kode_baru = c1.text_input("Kode PLU", placeholder="Contoh: PLU006")
        nama_baru = c2.text_input("Nama Barang", placeholder="Contoh: Sabun Mandi")
        harga_baru = c3.number_input("Harga (Rp)", min_value=0, step=500)
        simpan_barang = st.form_submit_button("Simpan Barang")

        if simpan_barang:
            if kode_baru.strip() and nama_baru.strip():
                st.session_state.katalog[kode_baru.strip().upper()] = {
                    "nama": nama_baru.strip(),
                    "harga": int(harga_baru),
                }
                st.success(f"Barang '{nama_baru.strip()}' berhasil ditambahkan/diperbarui.")
            else:
                st.error("Kode PLU dan Nama Barang wajib diisi.")

    df_katalog = pd.DataFrame(
        [
            {"Kode PLU": k, "Nama Barang": v["nama"], "Harga": v["harga"]}
            for k, v in st.session_state.katalog.items()
        ]
    )
    st.dataframe(df_katalog, use_container_width=True, hide_index=True)

# ==========================================
# 3. RIWAYAT TRANSAKSI
# ==========================================
elif menu == "Riwayat Transaksi":
    st.header("Riwayat Transaksi")
    if st.session_state.riwayat_transaksi:
        df_riwayat = pd.DataFrame(st.session_state.riwayat_transaksi)
        st.dataframe(df_riwayat, use_container_width=True, hide_index=True)
        st.metric("Total Omzet Tercatat", f"Rp {df_riwayat['Total'].sum():,.0f}")
    else:
        st.info("Belum ada transaksi yang tersimpan.")

# ==========================================
# 4. DAFTAR PELANGGAN
# ==========================================
elif menu == "Daftar Pelanggan":
    st.header("Daftar Pelanggan")
    with st.form("form_pelanggan", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        id_plg = c1.text_input("ID Pelanggan", placeholder="Contoh: PLG03")
        nama_plg = c2.text_input("Nama Pelanggan", placeholder="Contoh: Siti Aminah")
        hp_plg = c3.text_input("No. HP", placeholder="Contoh: 081298765432")
        simpan_plg = st.form_submit_button("Tambah Pelanggan")

        if simpan_plg and id_plg.strip() and nama_plg.strip():
            st.session_state.daftar_pelanggan.append(
                {
                    "ID": id_plg.strip().upper(),
                    "Nama": nama_plg.strip(),
                    "No. HP": hp_plg.strip() or "-",
                }
            )
            st.success("Pelanggan berhasil ditambahkan.")

    st.dataframe(pd.DataFrame(st.session_state.daftar_pelanggan), use_container_width=True, hide_index=True)
