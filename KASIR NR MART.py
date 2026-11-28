from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Aplikasi Kasir NR Mart",
    page_icon="🛒",
    layout="wide",
)

# --- GAYA TAMPILAN HEMAT RUANG & MODERN (PYTHON + STREAMLIT MURNI) ---
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2.2rem;
            padding-bottom: 0.9rem;
            padding-left: 1.4rem;
            padding-right: 1.4rem;
        }
        .header-card {
            background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
            color: #ffffff;
            padding: 0.65rem 1rem;
            border-radius: 10px;
            margin-bottom: 0.6rem;
            border: 1px solid #334155;
        }
        .header-title {
            font-size: 1.2rem;
            font-weight: 700;
            letter-spacing: 0.4px;
            margin: 0;
        }
        .header-sub {
            font-size: 0.82rem;
            color: #cbd5e1;
            margin: 0;
        }
        div[data-testid="stMetric"] {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 0.35rem 0.65rem;
            border-radius: 8px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.18rem;
            font-weight: 700;
            color: #0f172a;
        }
        hr {
            margin-top: 0.35rem;
            margin-bottom: 0.5rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- INISIALISASI STATE PALING ATAS (AMAN DARI KeyError & AttributeError) ---
if "katalog" not in st.session_state or not isinstance(st.session_state.katalog, dict):
    st.session_state.katalog = {
        "PLU001": {"nama": "Beras Ramos 5kg", "harga": 72000, "warehouse": 30, "display": 10},
        "PLU002": {"nama": "Minyak Goreng 2L", "harga": 36000, "warehouse": 40, "display": 12},
        "PLU003": {"nama": "Gula Pasir 1kg", "harga": 17000, "warehouse": 50, "display": 15},
        "PLU004": {"nama": "Telur Ayam 1kg", "harga": 28000, "warehouse": 25, "display": 8},
        "PLU005": {"nama": "Kopi Instan Sachet", "harga": 10000, "warehouse": 60, "display": 20},
    }
else:
    # Pastikan tiap item lama tetap memiliki field warehouse & display
    for kode, info in st.session_state.katalog.items():
        if isinstance(info, dict):
            info.setdefault("warehouse", 0)
            info.setdefault("display", 0)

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

if "nota_terakhir" not in st.session_state:
    st.session_state.nota_terakhir = None


def status_stok_display(qty_display: int) -> str:
    if qty_display <= 0:
        return "KOSONG"
    if qty_display <= 3:
        return "MENIPIS"
    return "TERSEDIA"


def buat_teks_nota(nota: dict) -> str:
    garis = "=" * 44
    lines = [
        garis,
        "              NR MART - BUKTI NOTA",
        garis,
        f"No. INV   : {nota['no_pesanan']}",
        f"Tanggal   : {nota['tanggal']}",
        f"Pelanggan : {nota['pelanggan']}",
        "-" * 44,
        f"{'Item':<20} {'Qty':>4} {'Harga':>8} {'Sub':>9}",
        "-" * 44,
    ]
    for it in nota["items"]:
        nama_pendek = it["Nama Barang"][:20]
        lines.append(
            f"{nama_pendek:<20} {it['QTY']:>4} {it['Harga']:>8,.0f} {it['Subtotal']:>9,.0f}"
        )
    lines.extend(
        [
            "-" * 44,
            f"TOTAL BELANJA : Rp {nota['total']:>12,.0f}",
            f"UANG TUNAI    : Rp {nota['tunai']:>12,.0f}",
            f"UANG KEMBALI  : Rp {nota['kembali']:>12,.0f}",
            garis,
            "     Terima kasih telah berbelanja di NR MART",
            garis,
        ]
    )
    return "\n".join(lines)


# --- SIDEBAR: MENU APLIKASI ---
st.sidebar.markdown("### 🏪 MENU APLIKASI")
menu = st.sidebar.radio(
    "Navigasi",
    [
        "Kasir Utama",
        "Stok Penyimpanan",
        "Daftar Barang Masuk",
        "Riwayat Transaksi",
        "Daftar Pelanggan",
    ],
    label_visibility="collapsed",
)

# Ringkasan cepat di sidebar
total_display_all = sum(int(v.get("display", 0)) for v in st.session_state.katalog.values())
total_wh_all = sum(int(v.get("warehouse", 0)) for v in st.session_state.katalog.values())
st.sidebar.divider()
st.sidebar.caption(f"Stok Display: **{total_display_all}** | Warehouse: **{total_wh_all}**")

# ==========================================
# 1. HALAMAN KASIR UTAMA
# ==========================================
if menu == "Kasir Utama":
    waktu_sekarang = datetime.now().strftime("%d-%m-%Y %H:%M")
    kode_pesanan = f"INV-{st.session_state.no_pesanan:04d}"

    # Header Toko + No. INV + Tanggal + Pelanggan
    h1, h2, h3, h4 = st.columns([3.0, 2.0, 2.2, 2.8])
    with h1:
        st.markdown(
            """
            <div class="header-card">
                <p class="header-title">🛒 NR MART</p>
                <p class="header-sub">Point of Sale &amp; Kasir</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h2:
        st.markdown(f"**NO. INV:** `{kode_pesanan}`")
        st.caption("Nomor transaksi aktif")
    with h3:
        st.markdown(f"**TGL:** {waktu_sekarang}")
        st.caption("Waktu sistem")
    with h4:
        st.caption("Pelanggan")
        if st.session_state.daftar_pelanggan:
            opsi_pelanggan = [f"{p['ID']} - {p['Nama']}" for p in st.session_state.daftar_pelanggan]
        else:
            opsi_pelanggan = ["UMUM - Pelanggan Umum"]
        pelanggan_terpilih = st.selectbox(
            "Pelanggan",
            opsi_pelanggan,
            label_visibility="collapsed",
        )

    # Notifikasi Sukses Pembayaran + Bukti Nota & Tombol Cetak
    if st.session_state.nota_terakhir is not None:
        nota = st.session_state.nota_terakhir
        st.success(
            f"Pembayaran {nota['no_pesanan']} berhasil! "
            f"Total: Rp {nota['total']:,.0f} | Tunai: Rp {nota['tunai']:,.0f} | "
            f"Kembali: Rp {nota['kembali']:,.0f}"
        )
        teks_nota = buat_teks_nota(nota)
        with st.expander("🧾 Bukti Nota Pembayaran (Siap Cetak)", expanded=True):
            st.code(teks_nota, language="text")
            nc1, nc2, nc3 = st.columns([2.5, 2.5, 5])
            with nc1:
                st.download_button(
                    label="🖨️ Cetak / Unduh Nota (.txt)",
                    data=teks_nota,
                    file_name=f"{nota['no_pesanan']}_nota.txt",
                    mime="text/plain",
                    use_container_width=True,
                    type="primary",
                )
            with nc2:
                if st.button("Tutup Nota", use_container_width=True):
                    st.session_state.nota_terakhir = None
                    st.rerun()

    # Input Barang + Batas Stok Display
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
        info_aktif = st.session_state.katalog[plu_aktif]
        default_nama = info_aktif["nama"]
        default_harga = int(info_aktif["harga"])
        stok_display_tersedia = int(info_aktif.get("display", 0))

        # Hitung sisa stok display jika sebagian sudah masuk order_list
        qty_di_order = sum(
            it["QTY"] for it in st.session_state.order_list if it["Kode PLU"] == plu_aktif
        )
        sisa_bisa_ditambah = max(0, stok_display_tersedia - qty_di_order)
        status_brg = status_stok_display(sisa_bisa_ditambah)

        i1, i2, i3, i4, i5 = st.columns([3.0, 1.6, 1.9, 1.3, 2.2])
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
            harga_input = st.number_input("Harga (Rp)", min_value=0, value=default_harga, step=500)
        with i4:
            if sisa_bisa_ditambah > 0:
                qty_input = st.number_input(
                    f"QTY (Max {sisa_bisa_ditambah})",
                    min_value=1,
                    max_value=sisa_bisa_ditambah,
                    value=1,
                    step=1,
                )
            else:
                qty_input = 0
                st.number_input("QTY (Habis)", min_value=0, max_value=0, value=0, disabled=True)
        with i5:
            st.caption(f"Display: **{sisa_bisa_ditambah}** ({status_brg})")
            if st.button(
                "+ Tambah",
                use_container_width=True,
                type="primary",
                disabled=(sisa_bisa_ditambah <= 0),
            ):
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

    # Area Utama: Kiri = Tabel Order | Kanan = Pembayaran & Simpan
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

            hp1, hp2 = st.columns([2.5, 3.5])
            with hp1:
                hapus_no = st.selectbox(
                    "Pilih No. Item",
                    options=list(range(1, len(st.session_state.order_list) + 1)),
                    label_visibility="collapsed",
                )
            with hp2:
                if st.button("🗑️ Hapus Item Order", use_container_width=True):
                    st.session_state.order_list.pop(hapus_no - 1)
                    st.rerun()
        else:
            st.info("Belum ada item dalam daftar order. Pilih barang dan klik **+ Tambah**.")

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
            if st.button("Bayar & Simpan", use_container_width=True, type="primary"):
                if not st.session_state.order_list:
                    st.warning("Daftar order masih kosong.")
                elif uang_tunai < total_belanja:
                    st.error("Uang tunai kurang dari total belanja.")
                else:
                    # Validasi ulang stok display sebelum memotong stok
                    stok_cukup = True
                    for it in st.session_state.order_list:
                        brg = st.session_state.katalog.get(it["Kode PLU"])
                        if not brg or int(brg.get("display", 0)) < int(it["QTY"]):
                            st.error(f"Stok display '{it['Nama Barang']}' tidak mencukupi.")
                            stok_cukup = False
                            break

                    if stok_cukup:
                        for it in st.session_state.order_list:
                            st.session_state.katalog[it["Kode PLU"]]["display"] -= int(it["QTY"])

                        waktu_simpan = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
                        items_copy = [dict(x) for x in st.session_state.order_list]

                        st.session_state.riwayat_transaksi.append(
                            {
                                "No. Pesanan": kode_pesanan,
                                "Tanggal & Waktu": waktu_simpan,
                                "Pelanggan": pelanggan_terpilih,
                                "Jumlah Item": sum(i["QTY"] for i in items_copy),
                                "Total": total_belanja,
                                "Tunai": uang_tunai,
                                "Kembali": uang_kembali,
                            }
                        )
                        st.session_state.nota_terakhir = {
                            "no_pesanan": kode_pesanan,
                            "tanggal": waktu_simpan,
                            "pelanggan": pelanggan_terpilih,
                            "items": items_copy,
                            "total": total_belanja,
                            "tunai": uang_tunai,
                            "kembali": uang_kembali,
                        }
                        st.session_state.no_pesanan += 1
                        st.session_state.order_list = []
                        st.rerun()

# ==========================================
# 2. STOK PENYIMPANAN (WAREHOUSE & DISPLAY)
# ==========================================
elif menu == "Stok Penyimpanan":
    st.markdown("#### 📦 Stok Penyimpanan (Warehouse & Display)")

    if st.session_state.katalog:
        rows_stok = []
        for kode, info in st.session_state.katalog.items():
            wh = int(info.get("warehouse", 0))
            disp = int(info.get("display", 0))
            rows_stok.append
