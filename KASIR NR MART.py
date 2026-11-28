from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(page_title="NR Mart POS", page_icon="🛒", layout="wide")

# --- TAMPILAN HEMAT RUANG & MODERN (PYTHON + STREAMLIT MURNI) ---
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2.1rem;
            padding-bottom: 0.7rem;
            padding-left: 1.3rem;
            padding-right: 1.3rem;
        }
        [data-testid="stSidebar"] .block-container {
            padding-top: 1.2rem;
        }
        div[data-testid="stMetric"] {
            background-color: rgba(15, 23, 42, 0.04);
            border: 1px solid rgba(148, 163, 184, 0.25);
            padding: 0.35rem 0.65rem;
            border-radius: 8px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.18rem;
            font-weight: 700;
        }
        hr {
            margin-top: 0.3rem;
            margin-bottom: 0.45rem;
        }
        .pos-header {
            background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
            color: #ffffff;
            padding: 0.55rem 0.9rem;
            border-radius: 8px;
            margin-bottom: 0.4rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.5rem;
        }
        .pos-brand {
            font-size: 1.15rem;
            font-weight: 800;
            letter-spacing: 0.5px;
        }
        .pos-inv {
            background-color: #f59e0b;
            color: #0f172a;
            font-weight: 800;
            padding: 0.15rem 0.55rem;
            border-radius: 6px;
            font-size: 0.9rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- INISIALISASI STATE PALING ATAS (AMAN DARI ERROR) ---
if "katalog" not in st.session_state or not isinstance(st.session_state.katalog, dict):
    st.session_state.katalog = {
        "PLU001": {"nama": "Beras Ramos 5kg", "harga": 72000, "warehouse": 30, "display": 12},
        "PLU002": {"nama": "Minyak Goreng 2L", "harga": 36000, "warehouse": 24, "display": 8},
        "PLU003": {"nama": "Gula Pasir 1kg", "harga": 17000, "warehouse": 40, "display": 15},
        "PLU004": {"nama": "Telur Ayam 1kg", "harga": 28000, "warehouse": 18, "display": 6},
        "PLU005": {"nama": "Kopi Instan Sachet", "harga": 10000, "warehouse": 50, "display": 20},
    }
else:
    for _k, _v in st.session_state.katalog.items():
        if isinstance(_v, dict):
            _v.setdefault("warehouse", 0)
            _v.setdefault("display", 0)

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


def status_stok(wh: int, disp: int) -> str:
    total = int(wh) + int(disp)
    if total <= 0:
        return "KOSONG"
    if int(disp) <= 0:
        return "DISPLAY KOSONG"
    if total <= 5:
        return "MENIPIS"
    return "TERSEDIA"


# --- SIDEBAR: MENU APLIKASI ---
st.sidebar.markdown("### 🏪 NR MART")
menu = st.sidebar.radio(
    "Menu Aplikasi",
    [
        "Kasir Utama",
        "Daftar Barang Masuk",
        "Stok Penyimpanan",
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

    if st.session_state.pesan_sukses:
        st.success(st.session_state.pesan_sukses)
        st.session_state.pesan_sukses = ""

    # Header Jelas: Logo/Nama Toko + No. INV + Tanggal + Pelanggan
    h1, h2 = st.columns([7.2, 2.8])
    with h1:
        st.markdown(
            f"""
            <div class="pos-header">
                <span class="pos-brand">🛒 NR MART</span>
                <span>📅 {waktu_sekarang}</span>
                <span class="pos-inv">{kode_pesanan}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h2:
        opsi_pelanggan = [f"{p['ID']} - {p['Nama']}" for p in st.session_state.daftar_pelanggan]
        pelanggan_terpilih = st.selectbox(
            "Pelanggan",
            opsi_pelanggan if opsi_pelanggan else ["PLG01 - Pelanggan Umum"],
            label_visibility="collapsed",
        )

    # Baris Input Barang + Info Stok Display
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

        plu_aktif = st.session_state.selected_plu
        item_aktif = st.session_state.katalog[plu_aktif]
        default_nama = item_aktif["nama"]
        default_harga = int(item_aktif["harga"])
        stok_disp_aktif = int(item_aktif["display"])
        stok_wh_aktif = int(item_aktif["warehouse"])
        label_status = status_stok(stok_wh_aktif, stok_disp_aktif)

        i1, i2, i3, i4, i5 = st.columns([3.0, 1.6, 1.9, 1.2, 2.3])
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
                index=plu_keys.index(plu_aktif),
                key="sb_plu",
                on_change=on_plu_change,
            )
        with i3:
            harga_input = st.number_input("Harga", min_value=0, value=default_harga, step=500)
        with i4:
            qty_input = st.number_input("QTY", min_value=1, value=1, step=1)
        with i5:
            st.caption(f"Display: **{stok_disp_aktif}** | WH: **{stok_wh_aktif}** ({label_status})")
            if st.button("+ Tambah Order", use_container_width=True, type="primary"):
                sudah_di_order = sum(
                    x["QTY"] for x in st.session_state.order_list if x["Kode PLU"] == plu_aktif
                )
                total_qty_diminta = sudah_di_order + int(qty_input)

                if stok_disp_aktif <= 0:
                    st.error(f"Stok Display '{default_nama}' KOSONG! Pindahkan stok dari Warehouse dulu.")
                elif total_qty_diminta > stok_disp_aktif:
                    st.warning(
                        f"Stok Display '{default_nama}' hanya tersisa {stok_disp_aktif} (sudah di order: {sudah_di_order})."
                    )
                else:
                    ditemukan = False
                    for item in st.session_state.order_list:
                        if item["Kode PLU"] == plu_aktif:
                            item["QTY"] += int(qty_input)
                            item["Harga"] = int(harga_input)
                            item["Subtotal"] = item["QTY"] * item["Harga"]
                            ditemukan = True
                            break
                    if not ditemukan:
                        st.session_state.order_list.append(
                            {
                                "Kode PLU": plu_aktif,
                                "Nama Barang": default_nama,
                                "QTY": int(qty_input),
                                "Harga": int(harga_input),
                                "Subtotal": int(qty_input) * int(harga_input),
                            }
                        )
                    st.rerun()
    else:
        st.warning("Katalog barang kosong. Tambahkan barang di menu 'Daftar Barang Masuk'.")

    st.divider()

    # Area Bawah: Kiri = Tabel Order + Hapus Item | Kanan = Total, Bayar, Kembalian & Simpan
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
                height=195,
            )

            hp1, hp2 = st.columns([2, 3])
            with hp1:
                hapus_no = st.selectbox(
                    "Pilih No. Item",
                    options=list(range(1, len(st.session_state.order_list) + 1)),
                    label_visibility="collapsed",
                )
            with hp2:
                if st.button("🗑️ Hapus Item Terpilih", use_container_width=True):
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
            if st.button("Reset Order", use_container_width=True):
                st.session_state.order_list = []
                st.rerun()
        with b2:
            if st.button("Simpan Transaksi", use_container_width=True, type="primary"):
                if not st.session_state.order_list:
                    st.warning("Order masih kosong.")
                elif uang_tunai < total_belanja:
                    st.error("Uang tunai kurang.")
                else:
                    # Cek ulang ketersediaan stok Display sebelum potong
                    stok_cukup = True
                    for brg in st.session_state.order_list:
                        k_plu = brg["Kode PLU"]
                        if k_plu not in st.session_state.katalog:
                            stok_cukup = False
                            st.error(f"Barang {brg['Nama Barang']} sudah tidak ada di katalog.")
                            break
                        if st.session_state.katalog[k_plu]["display"] < brg["QTY"]:
                            stok_cukup = False
                            st.error(
                                f"Stok Display '{brg['Nama Barang']}' tidak mencukupi "
                                f"(tersisa {st.session_state.katalog[k_plu]['display']})."
                            )
                            break

                    if stok_cukup:
                        for brg in st.session_state.order_list:
                            st.session_state.katalog[brg["Kode PLU"]]["display"] -= int(brg["QTY"])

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
                        st.session_state.pesan_sukses = (
                            f"Transaksi {kode_pesanan} tersimpan! Kembali: Rp {uang_kembali:,.0f}"
                        )
                        st.rerun()

# ==========================================
# 2. DAFTAR BARANG MASUK (TAMBAH, EDIT & HAPUS)
# ==========================================
elif menu == "Daftar Barang Masuk":
    st.markdown("#### 📦 Daftar Barang Masuk & Katalog")

    with st.expander("+ Tambah Barang Baru", expanded=True):
        with st.form("form_barang_masuk", clear_on_submit=True):
            c1, c2, c3, c4, c5, c6 = st.columns([1.5, 2.8, 1.8, 1.3, 1.3, 1.3])
            kode_baru = c1.text_input("Kode PLU", placeholder="PLU006")
            nama_baru = c2.text_input("Nama Barang", placeholder="Sabun Mandi")
            harga_baru = c3.number_input("Harga", min_value=0, step=500)
            wh_baru = c4.number_input("Stok WH", min_value=0, value=10, step=1)
            disp_baru = c5.number_input("Stok Disp", min_value=0, value=5, step=1)
            with c6:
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
                        "warehouse": int(wh_baru),
                        "display": int(disp_baru),
                    }
                    st.success(f"Barang '{nama_bersih}' ({kode_bersih}) disimpan.")
                    st.rerun()
                else:
                    st.error("Kode PLU dan Nama Barang wajib diisi.")

    if st.session_state.katalog:
        df_katalog = pd.DataFrame(
            [
                {
                    "Kode PLU": k,
                    "Nama Barang": v["nama"],
                    "Harga": v["harga"],
                    "Warehouse": v["warehouse"],
                    "Display": v["display"],
                    "Total Stok": v["warehouse"] + v["display"],
                    "Status": status_stok(v["warehouse"], v["display"]),
                }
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
                f"(Rp {st.session_state.katalog[k]['harga']:,.0f} | "
                f"WH:{st.session_state.katalog[k]['warehouse']} / Disp:{st.session_state.katalog[k]['display']})"
            ),
        )

        data_plu = st.session_state.katalog[pilihan_plu]
        e1, e2, e3, e4, e5 = st.columns([2.0, 2.8, 2.0, 1.6, 1.6])
        with e1:
            edit_kode = st.text_input("Kode PLU", value=pilihan_plu, key="edit_kode_input")
        with e2:
            edit_nama = st.text_input("Nama Barang", value=data_plu["nama"], key="edit_nama_input")
        with e3:
            edit_harga = st.number_input(
                "Harga (Rp)", min_value=0, value=int(data_plu["harga"]), step=500, key="edit_harga_input"
            )
        with e4:
            edit_wh = st.number_input(
                "Warehouse", min_value=0, value=int(data_plu["warehouse"]), step=1, key="edit_wh_input"
            )
        with e5:
            edit_disp = st.number_input(
                "Display", min_value=0, value=int(data_plu["display"]), step=1, key="edit_disp_input"
            )

        act_edit, act_hapus = st.columns(2)
        with act_edit:
            if st.button("✏️ Update Barang", use_container_width=True, type="primary"):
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
                        "warehouse": int(edit_wh),
                        "display": int(edit_disp),
                    }
                    if st.session_state.get("selected_plu") == pilihan_plu:
                        st.session_state.selected_plu = kode_update
                    st.success(f"Barang '{kode_update}' diperbarui.")
                    st.rerun()

        with act_hapus:
            if st.button("🗑️ Hapus Barang", use_container_width=True):
                del st.session_state.katalog[pilihan_plu]
                if st.session_state.get("selected_plu") == pilihan_plu:
                    sisa = list(st.session_state.katalog.keys())
                    st.session_state.selected_plu = sisa[0] if sisa else None
                st.success(f"Barang '{pilihan_
