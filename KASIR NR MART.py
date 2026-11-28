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
    else:
        st.warning("Katalog barang kosong. Silakan isi di menu 'Daftar Barang Masuk'.")

    # Area Utama: Kiri = Tabel Order + Hapus Item | Kanan = Pembayaran & Simpan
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
                height=210,
            )

            hp1, hp2 = st.columns([3, 2])
            with hp1:
                hapus_no = st.selectbox(
                    "Pilih Item Order",
                    options=list(range(1, len(st.session_state.order_list) + 1)),
                    format_func=lambda idx: (
                        f"#{idx} - {st.session_state.order_list[idx - 1]['Nama Barang']} "
                        f"({st.session_state.order_list[idx - 1]['QTY']}x)"
                    ),
                    label_visibility="collapsed",
                )
            with hp2:
                if st.button("🗑 Hapus Item", use_container_width=True):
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
            if st.button("Simpan", use_container_width=True, type="primary"):
                if not st.session_state.order_list:
                    st.warning("Order masih kosong.")
                elif uang_tunai < total_belanja:
                    st.error("Uang tunai kurang.")
                else:
                    st.session_state.riwayat_transaksi.append(
                        {
                            "No. INV": kode_pesanan,
                            "Tanggal & Waktu": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
                            "Pelanggan": pelanggan_terpilih,
                            "Item": sum(i["QTY"] for i in st.session_state.order_list),
                            "Total": total_belanja,
                            "Tunai": uang_tunai,
                            "Kembali": uang_kembali,
                        }
                    )
                    st.session_state.no_pesanan += 1
                    st.session_state.order_list = []
                    st.session_state.pesan_sukses = (
                        f"Transaksi {kode_pesanan} tersimpan! Kembalian: Rp {uang_kembali:,.0f}"
                    )
                    st.rerun()

# ==========================================
# 2. DAFTAR BARANG MASUK (TAMBAH, EDIT & HAPUS)
# ==========================================
elif menu == "Daftar Barang Masuk":
    st.markdown("#### 📦 Daftar Barang Masuk & Katalog")

    with st.expander("+ Tambah Barang Baru", expanded=False):
        with st.form("form_barang_masuk", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns([2, 3.5, 2.5, 2])
            kode_baru = c1.text_input("Kode PLU", placeholder="PLU006")
            nama_baru = c2.text_input("Nama Barang", placeholder="Sabun Mandi")
            harga_baru = c3.number_input("Harga (Rp)", min_value=0, step=500)
            with c4:
                st.write("")
                st.write("")
                simpan_barang = st.form_submit_button("Simpan", use_container_width=True)

            if simpan_barang:
                kode_bersih = kode_baru.strip().upper()
                nama_bersih = nama_baru.strip()
                if kode_bersih and nama_bersih:
                    st.session_state.katalog[kode_bersih] = {
                        "nama": nama_bersih,
                        "harga": int(harga_baru),
                    }
                    st.success(f"Barang '{nama_bersih}' ({kode_bersih}) disimpan.")
                    st.rerun()
                else:
                    st.error("Kode PLU dan Nama Barang wajib diisi.")

    if st.session_state.katalog:
        df_katalog = pd.DataFrame(
            [
                {"Kode PLU": k, "Nama Barang": v["nama"], "Harga": v["harga"]}
                for k, v in st.session_state.katalog.items()
            ]
        )
        st.dataframe(df_katalog, use_container_width=True, hide_index=True, height=195)

        st.markdown("##### Edit atau Hapus Barang")
        plu_tersedia = list(st.session_state.katalog.keys())
        pilihan_plu = st.selectbox(
            "Pilih Barang",
            options=plu_tersedia,
            format_func=lambda k: (
                f"{k} - {st.session_state.katalog[k]['nama']} "
                f"(Rp {st.session_state.katalog[k]['harga']:,.0f})"
            ),
        )

        data_plu = st.session_state.katalog[pilihan_plu]
        e1, e2, e3 = st.columns([3, 3, 2])
        with e1:
            edit_kode = st.text_input("Kode PLU", value=pilihan_plu, key="edit_kode_input")
        with e2:
            edit_nama = st.text_input("Nama Barang", value=data_plu["nama"], key="edit_nama_input")
        with e3:
            edit_harga = st.number_input(
                "Harga (Rp)",
                min_value=0,
                value=int(data_plu["harga"]),
                step=500,
                key="edit_harga_input",
            )

        act_edit, act_hapus, act_kosong = st.columns([2, 2, 2])
        with act_edit:
            if st.button("Update Barang", use_container_width=True, type="primary"):
                kode_update = edit_kode.strip().upper()
                nama_update = edit_nama.strip()
                if not kode_update or not nama_update:
                    st.error("Kode PLU dan Nama Barang tidak boleh kosong.")
                elif kode_update != pilihan_plu and kode_update in st.session_state.katalog:
                    st.error(f"Kode PLU '{kode_update}' sudah dipakai barang lain.")
                else:
                    if kode_update != pilihan_plu:
                        del st.session_state.katalog[pilihan_plu]
                    st.session_state.katalog[kode_update] = {
                        "nama": nama_update,
                        "harga": int(edit_harga),
                    }
                    if st.session_state.get("selected_plu") == pilihan_plu:
                        st.session_state.selected_plu = kode_update
                    st.success(f"Barang '{kode_update}' diperbarui.")
                    st.rerun()

        with act_hapus:
            if st.button("🗑 Hapus Barang", use_container_width=True):
                del st.session_state.katalog[pilihan_plu]
                if st.session_state.get("selected_plu") == pilihan_plu:
                    sisa = list(st.session_state.katalog.keys())
                    st.session_state.selected_plu = sisa[0] if sisa else None
                st.success(f"Barang '{pilihan_plu}' dihapus.")
                st.rerun()

        with act_kosong:
            if st.button("Hapus Semua Barang", use_container_width=True):
                st.session_state.katalog.clear()
                st.session_state.selected_plu = None
                st.success("Semua barang di katalog dihapus.")
                st.rerun()
    else:
        st.info("Katalog barang kosong. Buka '+ Tambah Barang Baru' di atas untuk menambah.")

# ==========================================
# 3. RIWAYAT TRANSAKSI (LIHAT, HAPUS SATUAN & HAPUS SEMUA)
# ==========================================
elif menu == "Riwayat Transaksi":
    st.markdown("#### 🧾 Riwayat Transaksi")

    if st.session_state.riwayat_transaksi:
        df_riwayat = pd.DataFrame(st.session_state.riwayat_transaksi)
        st.dataframe(df_riwayat, use_container_width=True, hide_index=True, height=220)

        m1, m2 = st.columns(2)
        with m1:
            st.metric("Jumlah Transaksi", f"{len(st.session_state.riwayat_transaksi)} INV")
        with m2:
            st.metric("Total Omzet", f"Rp {df_riwayat['Total'].sum():,.0f}")

        st.markdown("##### Hapus Riwayat Transaksi")
        h_col1, h_col2, h_col3 = st.columns([4, 2, 2])
        with h_col1:
            idx_riwayat = st.selectbox(
                "Pilih Transaksi",
                options=list(range(len(st.session_state.riwayat_transaksi))),
                format_func=lambda i: (
                    f"{st.session_state.riwayat_transaksi[i]['No. INV']} - "
                    f"{st.session_state.riwayat_transaksi[i]['Pelanggan']} "
                    f"(Rp {st.session_state.riwayat_transaksi[i]['Total']:,.0f})"
                ),
                label_visibility="collapsed",
            )
        with h_col2:
            if st.button("🗑 Hapus Terpilih", use_container_width=True):
                dihapus = st.session_state.riwayat_transaksi.pop(idx_riwayat)
                st.success(f"Riwayat {dihapus['No. INV']} dihapus.")
                st.rerun()
        with h_col3:
            if st.button("Hapus Semua Riwayat", use_container_width=True):
                st.session_state.riwayat_transaksi.clear()
                st.success("Seluruh riwayat transaksi dihapus.")
                st.rerun()
    else:
        st.info("Belum ada transaksi yang tersimpan.")

# ==========================================
# 4. DAFTAR PELANGGAN (TAMBAH, HAPUS SATUAN & HAPUS SEMUA)
# ==========================================
elif menu == "Daftar Pelanggan":
    st.markdown("#### 👥 Daftar Pelanggan")

    with st.form("form_pelanggan", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns([2, 3, 3, 2])
        id_plg = c1.text_input("ID Pelanggan", placeholder="PLG03")
        nama_plg = c2.text_input("Nama Pelanggan", placeholder="Siti Aminah")
        hp_plg = c3.text_input("No. HP", placeholder="081298765432")
        with c4:
            st.write("")
            st.write("")
            simpan_plg = st.form_submit_button("Tambah", use_container_width=True)

        if simpan_plg and id_plg.strip() and nama_plg.strip():
            st.session_state.daftar_pelanggan.append(
                {
                    "ID": id_plg.strip().upper(),
                    "Nama": nama_plg.strip(),
                    "No. HP": hp_plg.strip() or "-",
                }
            )
            st.success("Pelanggan berhasil ditambahkan.")
            st.rerun()

    if st.session_state.daftar_pelanggan:
        st.dataframe(
            pd.DataFrame(st.session_state.daftar_pelanggan),
            use_container_width=True,
            hide_index=True,
            height=200,
        )

        st.markdown("##### Hapus Pelanggan")
        p_col1, p_col2, p_col3 = st.columns([4, 2, 2])
        with p_col1:
            idx_plg = st.selectbox(
                "Pilih Pelanggan",
                options=list(range(len(st.session_state.daftar_pelanggan))),
                format_func=lambda i: (
                    f"{st.session_state.daftar_pelanggan[i]['ID']} - "
                    f"{st.session_state.daftar_pelanggan[i]['Nama']}"
                ),
                label_visibility="collapsed",
            )
        with p_col2:
            if st.button("🗑 Hapus Pelanggan", use_container_width=True):
                plg_hapus = st.session_state.daftar_pelanggan.pop(idx_plg)
                st.success(f"Pelanggan '{plg_hapus['Nama']}' dihapus.")
                st.rerun()
        with p_col3:
            if st.button("Hapus Semua Pelanggan", use_container_width=True):
                st.session_state.daftar_pelanggan.clear()
                st.success("Semua data pelanggan dihapus.")
                st.rerun()
    else:
        st.info("Daftar pelanggan masih kosong.")
