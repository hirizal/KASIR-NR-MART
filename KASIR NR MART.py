from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Aplikasi Kasir POS",
    page_icon="🛒",
    layout="wide",
)

# --- GAYA TAMPILAN RINGKAS PROPORSIONAL KERTAS A5 (PYTHON + STREAMLIT MURNI) ---
st.markdown(
    """
    <style>
        .block-container {
            max-width: 780px;
            margin-left: auto;
            margin-right: auto;
            padding-top: 2.25rem;
            padding-bottom: 0.65rem;
            padding-left: 0.9rem;
            padding-right: 0.9rem;
            font-size: 0.78rem;
        }
        section[data-testid="stSidebar"] {
            width: 210px !important;
        }
        section[data-testid="stSidebar"] .block-container {
            padding-top: 1rem;
            padding-left: 0.7rem;
            padding-right: 0.7rem;
            font-size: 0.78rem;
        }
        .header-card {
            background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
            color: #ffffff;
            padding: 0.34rem 0.6rem;
            border-radius: 7px;
            border: 1px solid #334155;
            display: flex;
            align-items: center;
            gap: 0.4rem;
        }
        .header-title {
            font-size: 0.86rem;
            font-weight: 700;
            margin: 0;
            line-height: 1.1;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .header-sub {
            font-size: 0.64rem;
            color: #cbd5e1;
            margin: 0;
            line-height: 1.1;
        }
        .top-meta-box {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            padding: 0.25rem 0.48rem;
            line-height: 1.18;
        }
        .top-meta-label {
            font-size: 0.6rem;
            color: #64748b;
            font-weight: 700;
            text-transform: uppercase;
        }
        .top-meta-val {
            font-size: 0.74rem;
            color: #0f172a;
            font-weight: 700;
        }
        .section-caption {
            font-size: 0.7rem;
            font-weight: 700;
            color: #334155;
            margin-bottom: 0.2rem;
            text-transform: uppercase;
            letter-spacing: 0.25px;
        }
        div[data-testid="stMetric"] {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 0.2rem 0.45rem;
            border-radius: 6px;
        }
        div[data-testid="stMetricLabel"] p {
            font-size: 0.65rem;
        }
        div[data-testid="stMetricValue"] {
            font-size: 0.9rem;
            font-weight: 700;
            color: #0f172a;
        }
        div[data-testid="stCodeBlock"] pre {
            font-size: 0.68rem !important;
            padding: 0.45rem 0.6rem !important;
            max-height: 155px;
            overflow-y: auto;
        }
        hr {
            margin-top: 0.22rem;
            margin-bottom: 0.32rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- INISIALISASI STATE PALING ATAS ---
if "nama_toko" not in st.session_state or not isinstance(st.session_state.nama_toko, str):
    st.session_state.nama_toko = "NR MART"

if "alamat_toko" not in st.session_state or not isinstance(st.session_state.alamat_toko, str):
    st.session_state.alamat_toko = "Jl. Utama No. 1"

if "katalog" not in st.session_state or not isinstance(st.session_state.katalog, dict):
    st.session_state.katalog = {
        "PLU001": {"nama": "Beras Ramos 5kg", "harga": 72000, "warehouse": 30, "display": 10},
        "PLU002": {"nama": "Minyak Goreng 2L", "harga": 36000, "warehouse": 40, "display": 12},
        "PLU003": {"nama": "Gula Pasir 1kg", "harga": 17000, "warehouse": 50, "display": 15},
        "PLU004": {"nama": "Telur Ayam 1kg", "harga": 28000, "warehouse": 25, "display": 8},
        "PLU005": {"nama": "Kopi Instan Sachet", "harga": 10000, "warehouse": 60, "display": 20},
    }
else:
    for _kode, _info in st.session_state.katalog.items():
        if isinstance(_info, dict):
            _info.setdefault("warehouse", 0)
            _info.setdefault("display", 0)

if "order_list" not in st.session_state or not isinstance(st.session_state.order_list, list):
    st.session_state.order_list = []

if "order_editor_version" not in st.session_state or not isinstance(st.session_state.order_editor_version, int):
    st.session_state.order_editor_version = 0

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


def buat_teks_nota(nota: dict, nama_toko: str, alamat_toko: str) -> str:
    toko_bersih = (nama_toko.strip() or "TOKO KASIR").upper()[:38]
    alamat_bersih = (alamat_toko.strip() or "")[:38]
    garis = "=" * 44
    lines = [
        garis,
        toko_bersih.center(44),
    ]
    if alamat_bersih:
        lines.append(alamat_bersih.center(44))
    lines.extend(
        [
            "BUKTI NOTA PEMBAYARAN".center(44),
            garis,
            f"No. INV   : {nota['no_pesanan']}",
            f"Tanggal   : {nota['tanggal']}",
            f"Pelanggan : {nota['pelanggan']}",
            "-" * 44,
            f"{'Item':<20} {'Qty':>4} {'Harga':>8} {'Sub':>9}",
            "-" * 44,
        ]
    )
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
            "Terima kasih telah berbelanja!".center(44),
            garis,
        ]
    )
    return "\n".join(lines)


# --- SIDEBAR: IDENTITAS TOKO & MENU ---
st.sidebar.markdown("### 🏪 MENU APLIKASI")

nama_toko_input = st.sidebar.text_input(
    "Nama Toko",
    value=st.session_state.nama_toko,
    max_chars=38,
)
if nama_toko_input.strip():
    st.session_state.nama_toko = nama_toko_input.strip()

alamat_toko_input = st.sidebar.text_input(
    "Alamat / Catatan Nota",
    value=st.session_state.alamat_toko,
    max_chars=45,
)
st.session_state.alamat_toko = alamat_toko_input.strip()

nama_toko_aktif = st.session_state.nama_toko or "TOKO KASIR"
alamat_toko_aktif = st.session_state.alamat_toko

menu = st.sidebar.radio(
    "Pilih Halaman",
    [
        "Kasir Utama",
        "Stok Penyimpanan",
        "Daftar Barang Masuk",
        "Riwayat Transaksi",
        "Daftar Pelanggan",
    ],
    label_visibility="collapsed",
)

total_display_all = sum(int(v.get("display", 0)) for v in st.session_state.katalog.values())
total_wh_all = sum(int(v.get("warehouse", 0)) for v in st.session_state.katalog.values())
st.sidebar.divider()
st.sidebar.caption(f"Display: **{total_display_all}** | WH: **{total_wh_all}**")

# ==========================================
# 1. HALAMAN KASIR UTAMA
# ==========================================
if menu == "Kasir Utama":
    waktu_sekarang = datetime.now().strftime("%d-%m-%Y %H:%M")
    kode_pesanan = f"INV-{st.session_state.no_pesanan:04d}"

    # Header Toko + No. INV + Tanggal + Pelanggan
    h1, h2, h3, h4 = st.columns([2.7, 1.8, 2.2, 3.3], vertical_alignment="center")
    with h1:
        st.markdown(
            f"""
            <div class="header-card">
                <span style="font-size: 0.95rem;">🛒</span>
                <div style="min-width: 0;">
                    <p class="header-title">{nama_toko_aktif}</p>
                    <p class="header-sub">Kasir &amp; Stok</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h2:
        st.markdown(
            f"""
            <div class="top-meta-box">
                <div class="top-meta-label">No. Invoice</div>
                <div class="top-meta-val">{kode_pesanan}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h3:
        st.markdown(
            f"""
            <div class="top-meta-box">
                <div class="top-meta-label">Tanggal &amp; Waktu</div>
                <div class="top-meta-val">{waktu_sekarang}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with h4:
        st.markdown('<div class="section-caption">Pelanggan</div>', unsafe_allow_html=True)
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
        teks_nota = buat_teks_nota(nota, nama_toko_aktif, alamat_toko_aktif)
        with st.expander("🧾 Bukti Nota Pembayaran (Siap Cetak)", expanded=True):
            st.code(teks_nota, language="text")
            nc1, nc2, nc3 = st.columns([3.0, 2.0, 5.0])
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

    st.divider()

    # Bagian 1: Input Barang ke Daftar Order
    st.markdown('<div class="section-caption">1. Input Barang (Batas Stok Display)</div>', unsafe_allow_html=True)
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

        qty_di_order = sum(
            it["QTY"] for it in st.session_state.order_list if it["Kode PLU"] == plu_aktif
        )
        sisa_bisa_ditambah = max(0, stok_display_tersedia - qty_di_order)
        status_brg = status_stok_display(sisa_bisa_ditambah)

        i1, i2, i3, i4, i5 = st.columns([2.9, 1.6, 1.9, 1.3, 2.3], vertical_alignment="bottom")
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
                    f"QTY (Max {sisa_bisa_dit
