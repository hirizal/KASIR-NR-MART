from datetime import datetime
import hashlib
import json
import os
import textwrap
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Aplikasi Kasir POS",
    page_icon="🛒",
    layout="wide",
)

ALAMAT_NOTA_TETAP = "JALAN JUANDA TIMUR, DESA BETRO KECAMATAN KEMLAGI KABUPATEN MOJOKERTO"
TELP_NOTA_TETAP = "085704616998"
DATA_FILE = "toko_data.json"


def hash_sandi(sandi: str) -> str:
    return hashlib.sha256(sandi.encode("utf-8")).hexdigest()


def data_awal_akun(nama_toko: str = "NR MART") -> dict:
    return {
        "nama_toko": nama_toko,
        "katalog": {
            "PLU001": {"nama": "Beras Ramos 5kg", "harga": 72000, "warehouse": 30, "display": 10},
            "PLU002": {"nama": "Minyak Goreng 2L", "harga": 36000, "warehouse": 40, "display": 12},
            "PLU003": {"nama": "Gula Pasir 1kg", "harga": 17000, "warehouse": 50, "display": 15},
            "PLU004": {"nama": "Telur Ayam 1kg", "harga": 28000, "warehouse": 25, "display": 8},
            "PLU005": {"nama": "Kopi Instan Sachet", "harga": 10000, "warehouse": 60, "display": 20},
        },
        "order_list": [],
        "no_pesanan": 1,
        "riwayat_transaksi": [],
        "riwayat_hutang": [],
        "daftar_pelanggan": [
            {"ID": "PLG01", "Nama": "Pelanggan Umum", "No. HP": "-"},
            {"ID": "PLG02", "Nama": "Budi Santoso", "No. HP": "081234567890"},
        ],
    }


def muat_database() -> dict:
    default_db = {
        "users": {
            "nrmart": {
                "password_hash": hash_sandi("1234"),
                "nama_toko": "NR MART",
            }
        },
        "accounts": {
            "nrmart": data_awal_akun("NR MART"),
        },
    }
    if not os.path.exists(DATA_FILE):
        return default_db
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if not isinstance(loaded, dict):
            return default_db
        loaded.setdefault("users", default_db["users"])
        loaded.setdefault("accounts", default_db["accounts"])
        for uname, uinfo in loaded["users"].items():
            if uname not in loaded["accounts"]:
                loaded["accounts"][uname] = data_awal_akun(uinfo.get("nama_toko", uname.upper()))
        return loaded
    except Exception:
        return default_db


def simpan_database(db: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)


# --- GAYA TAMPILAN SEIMBANG, HEMAT RUANG & RAPI ---
st.markdown(
    """
    <style>
        .block-container {
            max-width: 820px;
            margin-left: auto;
            margin-right: auto;
            padding-top: 2.75rem;
            padding-bottom: 1.1rem;
            padding-left: 1.0rem;
            padding-right: 1.0rem;
            font-size: 0.78rem;
        }
        section[data-testid="stSidebar"] {
            width: 215px !important;
        }
        section[data-testid="stSidebar"] .block-container {
            padding-top: 1.1rem;
            padding-left: 0.75rem;
            padding-right: 0.75rem;
            font-size: 0.78rem;
        }
        .header-card {
            background: linear-gradient(90deg, #0f172a 0%, #1e293b 100%);
            color: #ffffff;
            padding: 0.36rem 0.65rem;
            border-radius: 7px;
            border: 1px solid #334155;
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }
        .header-title {
            font-size: 0.86rem;
            font-weight: 700;
            margin: 0;
            line-height: 1.15;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .header-sub {
            font-size: 0.64rem;
            color: #cbd5e1;
            margin: 0;
            line-height: 1.15;
        }
        .top-meta-box {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            padding: 0.28rem 0.5rem;
            line-height: 1.2;
        }
        .top-meta-label {
            font-size: 0.6rem;
            color: #64748b;
            font-weight: 700;
            text-transform: uppercase;
            margin-bottom: 0.08rem;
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
            margin-bottom: 0.22rem;
            text-transform: uppercase;
            letter-spacing: 0.25px;
        }
        div[data-testid="stMetric"] {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 0.22rem 0.48rem;
            border-radius: 6px;
        }
        div[data-testid="stMetricLabel"] p {
            font-size: 0.66rem;
        }
        div[data-testid="stMetricValue"] {
            font-size: 0.92rem;
            font-weight: 700;
            color: #0f172a;
        }
        div[data-testid="stCodeBlock"] pre {
            font-size: 0.68rem !important;
            padding: 0.45rem 0.6rem !important;
            max-height: 165px;
            overflow-y: auto;
        }
        hr {
            margin-top: 0.28rem;
            margin-bottom: 0.38rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- INISIALISASI DATABASE & SESI ---
if "db" not in st.session_state or not isinstance(st.session_state.db, dict):
    st.session_state.db = muat_database()
    simpan_database(st.session_state.db)

if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None

if "order_editor_version" not in st.session_state or not isinstance(st.session_state.order_editor_version, int):
    st.session_state.order_editor_version = 0

if "nota_terakhir" not in st.session_state:
    st.session_state.nota_terakhir = None


def status_stok_display(qty_display: int) -> str:
    if qty_display <= 0:
        return "KOSONG"
    if qty_display <= 3:
        return "MENIPIS"
    return "TERSEDIA"


def buat_teks_nota(nota: dict, nama_toko: str) -> str:
    lebar = 44
    toko_bersih = (nama_toko.strip() or "TOKO KASIR").upper()[:lebar]
    garis = "=" * lebar
    lines = [
        garis,
        toko_bersih.center(lebar),
    ]
    for baris_alamat in textwrap.wrap(ALAMAT_NOTA_TETAP, width=lebar):
        lines.append(baris_alamat.center(lebar))
    lines.extend(
        [
            f"Telp: {TELP_NOTA_TETAP}".center(lebar),
            "BUKTI NOTA PEMBAYARAN".center(lebar),
            garis,
            f"No. INV   : {nota['no_pesanan']}",
            f"Tanggal   : {nota['tanggal']}",
            f"Pelanggan : {nota['pelanggan']}",
            f"Metode    : {nota.get('metode_bayar', 'Cash')}",
            "-" * lebar,
            f"{'Item':<20} {'Qty':>4} {'Harga':>8} {'Sub':>9}",
            "-" * lebar,
        ]
    )
    for it in nota["items"]:
        nama_pendek = it["Nama Barang"][:20]
        lines.append(
            f"{nama_pendek:<20} {it['QTY']:>4} {it['Harga']:>8,.0f} {it['Subtotal']:>9,.0f}"
        )
    lines.extend(
        [
            "-" * lebar,
            f"TOTAL BELANJA : Rp {nota['total']:>12,.0f}",
            f"DIBAYAR       : Rp {nota['tunai']:>12,.0f}",
        ]
    )
    if nota.get("metode_bayar") == "Hutang":
        lines.append(f"SISA HUTANG   : Rp {nota.get('sisa_hutang', 0):>12,.0f}")
    else:
        lines.append(f"UANG KEMBALI  : Rp {nota['kembali']:>12,.0f}")
    lines.extend(
        [
            garis,
            "Terima kasih telah berbelanja!".center(lebar),
            garis,
        ]
    )
    return "\n".join(lines)


# ==========================================
# HALAMAN LOGIN / DAFTAR AKUN (KOMPUTER & HP)
# ==========================================
if st.session_state.logged_in_user is None:
    st.markdown(
        """
        <div class="header-card" style="margin-bottom: 0.8rem;">
            <span style="font-size: 1.05rem;">🔐</span>
            <div>
                <p class="header-title">LOGIN APLIKASI KASIR POS</p>
                <p class="header-sub">Bisa jalan offline di Komputer &amp; HP dengan Username yang sama</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_login, tab_daftar = st.tabs(["🔑 Masuk (Username & Sandi)", "➕ Daftar Akun Toko Baru"])

    with tab_login:
        with st.form("form_login_kasir"):
            u_login = st.text_input("Username", placeholder="Contoh: nrmart").strip().lower()
            p_login = st.text_input("Kata Sandi / PIN", type="password", placeholder="Masukkan sandi")
            btn_login = st.form_submit_button("Masuk Aplikasi", use_container_width=True, type="primary")

            if btn_login:
                users = st.session_state.db.get("users", {})
                if u_login in users and users[u_login].get("password_hash") == hash_sandi(p_login):
                    if u_login not in st.session_state.db["accounts"]:
                        st.session_state.db["accounts"][u_login] = data_awal_akun(
                            users[u_login].get("nama_toko", u_login.upper())
                        )
                        simpan_database(st.session_state.db)
                    st.session_state.logged_in_user = u_login
                    st.session_state.nota_terakhir = None
                    st.rerun()
                else:
                    st.error("Username atau kata sandi salah.")

        st.caption("Akun uji coba bawaan: Username **`nrmart`** | Sandi **`1234`**")

    with tab_daftar:
        with st.form("form_daftar_akun"):
            u_baru = st.text_input("Buat Username Baru", placeholder="Contoh: toko_jaya").strip().lower()
            toko_baru = st.text_input("Nama Toko", placeholder="Contoh: TOKO JAYA").strip()
            p_baru = st.text_input("Buat Kata Sandi / PIN", type="password", placeholder="Minimal 3 karakter")
            btn_daftar = st.form_submit_button("Daftar & Masuk", use_container_width=True, type="primary")

            if btn_daftar:
                users = st.session_state.db.get("users", {})
                if not u_baru or len(p_baru) < 3:
                    st.error("Username wajib diisi dan sandi minimal 3 karakter.")
                elif u_baru in users:
                    st.error("Username sudah digunakan. Silakan pilih username lain.")
                else:
                    nama_t = toko_baru or u_baru.upper()
                    st.session_state.db["users"][u_baru] = {
                        "password_hash": hash_sandi(p_baru),
                        "nama_toko": nama_t,
                    }
                    st.session_state.db["accounts"][u_baru] = data_awal_akun(nama_t)
                    simpan_database(st.session_state.db)
                    st.session_state.logged_in_user = u_baru
                    st.session_state.nota_terakhir = None
                    st.rerun()

    st.stop()


# ==========================================
# DATA AKTIF BERDASARKAN USERNAME LOGIN
# ==========================================
active_user = st.session_state.logged_in_user
akun = st.session_state.db["accounts"].setdefault(active_user, data_awal_akun(active_user.upper()))
akun.setdefault("nama_toko", active_user.upper())
akun.setdefault("katalog", {})
akun.setdefault("order_list", [])
akun.setdefault("no_pesanan", 1)
akun.setdefault("riwayat_transaksi", [])
akun.setdefault("riwayat_hutang", [])
akun.setdefault("daftar_pelanggan", [])

for _kode, _info in akun["katalog"].items():
    if isinstance(_info, dict):
        _info.setdefault("warehouse", 0)
        _info.setdefault("display", 0)

# --- SIDEBAR: AKUN, NAMA TOKO & MENU ---
st.sidebar.markdown("### 🏪 MENU APLIKASI")
st.sidebar.caption(f"Akun: **`{active_user}`**")

nama_toko_input = st.sidebar.text_input(
    "Nama Toko",
    value=akun["nama_toko"],
    max_chars=38,
)
if nama_toko_input.strip() and nama_toko_input.strip() != akun["nama_toko"]:
    akun["nama_toko"] = nama_toko_input.strip()
    if active_user in st.session_state.db["users"]:
        st.session_state.db["users"][active_user]["nama_toko"] = akun["nama_toko"]
    simpan_database(st.session_state.db)

nama_toko_aktif = akun["nama_toko"] or active_user.upper()

menu = st.sidebar.radio(
    "Pilih Halaman",
    [
        "Kasir Utama",
        "Stok Penyimpanan",
        "Daftar Barang Masuk",
        "Riwayat Transaksi",
        "Riwayat Hutang Pelanggan",
        "Daftar Pelanggan",
    ],
    label_visibility="collapsed",
)

total_display_all = sum(int(v.get("display", 0)) for v in akun["katalog"].values())
total_wh_all = sum(int(v.get("warehouse", 0)) for v in akun["katalog"].values())
total_hutang_aktif = sum(int(h.get("Sisa Hutang", 0)) for h in akun["riwayat_hutang"])
st.sidebar.divider()
st.sidebar.caption(f"Display: **{total_display_all}** | WH: **{total_wh_all}**")
st.sidebar.caption(f"Hutang Aktif: **Rp {total_hutang_aktif:,.0f}**")

if st.sidebar.button("🚪 Keluar (Logout)", use_container_width=True):
    st.session_state.logged_in_user = None
    st.session_state.nota_terakhir = None
    st.rerun()

# ==========================================
# 1. HALAMAN KASIR UTAMA
# ==========================================
if menu == "Kasir Utama":
    waktu_sekarang = datetime.now().strftime("%d-%m-%Y %H:%M")
    kode_pesanan = f"INV-{int(akun['no_pesanan']):04d}"

    h1, h2, h3, h4 = st.columns([2.7, 1.7, 2.2, 3.4], vertical_alignment="center")
    with h1:
        st.markdown(
            f"""
            <div class="header-card">
                <span style="font-size: 0.95rem;">🛒</span>
                <div style="min-width: 0;">
                    <p class="header-title">{nama_toko_aktif}</p>
                    <p class="header-sub">User: {active_user}</p>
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
        st.markdown('<div class="top-meta-label">Pelanggan</div>', unsafe_allow_html=True)
        if akun["daftar_pelanggan"]:
            opsi_pelanggan = [f"{p['ID']} - {p['Nama']}" for p in akun["daftar_pelanggan"]]
        else:
            opsi_pelanggan = ["UMUM - Pelanggan Umum"]
        pelanggan_terpilih = st.selectbox(
            "Pelanggan",
            opsi_pelanggan,
            label_visibility="collapsed",
        )

    if st.session_state.nota_terakhir is not None:
        nota = st.session_state.nota_terakhir
        if nota.get("metode_bayar") == "Hutang":
            st.success(
                f"Transaksi Hutang {nota['no_pesanan']} tersimpan! "
                f"Total: Rp {nota['total']:,.0f} | DP/Bayar: Rp {nota['tunai']:,.0f} | "
                f"Sisa Hutang: Rp {nota.get('sisa_hutang', 0):,.0f}"
            )
        else:
            st.success(
                f"Pembayaran {nota.get('metode_bayar', 'Cash')} {nota['no_pesanan']} berhasil! "
                f"Total: Rp {nota['total']:,.0f} | Bayar: Rp {nota['tunai']:,.0f} | "
                f"Kembali: Rp {nota['kembali']:,.0f}"
            )
        teks_nota = buat_teks_nota(nota, nama_toko_aktif)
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

    st.markdown('<div class="section-caption">1. Input Barang (Batas Stok Display)</div>', unsafe_allow_html=True)
    if akun["katalog"]:
        plu_keys = list(akun["katalog"].keys())
        nama_to_plu = {v["nama"]: k for k, v in akun["katalog"].items()}
        nama_list = list(nama_to_plu.keys())

        if st.session_state.get("selected_plu") not in akun["katalog"]:
            st.session_state.selected_plu = plu_keys[0]

        def on_nama_change():
            st.session_state.selected_plu = nama_to_plu[st.session_state.sb_nama]

        def on_plu_change():
            st.session_state.selected_plu = st.session_state.sb_plu

        plu_aktif = st.session_state.selected_plu
        info_aktif = akun["katalog"][plu_aktif]
        default_nama = info_aktif["nama"]
        default_harga = int(info_aktif["harga"])
        stok_display_tersedia = int(info_aktif.get("display", 0))

        qty_di_order = sum(
            it["QTY"] for it in akun["order_list"] if it["Kode PLU"] == plu_aktif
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
                for item in akun["order_list"]:
                    if item["Kode PLU"] == plu_aktif:
                        item["QTY"] += int(qty_input)
                        item["Harga"] = int(harga_input)
                        item["Subtotal"] = item["QTY"] * item["Harga"]
                        ditemukan = True
                        break

                if not ditemukan:
                    akun["order_list"].append(
                        {
                            "Kode PLU": plu_aktif,
                            "Nama Barang": default_nama,
                            "QTY": int(qty_input),
                            "Harga": int(harga_input),
                            "Subtotal": int(qty_input) * int(harga_input),
                        }
                    )
                simpan_database(st.session_state.db)
                st.session_state.order_editor_version += 1
                st.rerun()
    else:
        st.warning("Katalog barang kosong. Tambahkan barang di menu 'Daftar Barang Masuk'.")

    st.divider()

    kol_tabel, kol_bayar = st.columns([6.3, 3.7])

    with kol_tabel:
        st.markdown('<div class="section-caption">2. Daftar Order (Edit QTY / Harga di Tabel)</div>', unsafe_allow_html=True)
        if akun["order_list"]:
            df_tampil = pd.DataFrame(
                [
                    {
                        "No": idx + 1,
                        "Kode PLU": it["Kode PLU"],
                        "Nama Barang": it["Nama Barang"],
                        "QTY": int(it["QTY"]),
                        "Harga": int(it["Harga"]),
                        "Subtotal": int(it["QTY"]) * int(it["Harga"]),
                    }
                    for idx, it in enumerate(akun["order_list"])
                ]
            )

            edited_df = st.data_editor(
                df_tampil,
                use_container_width=True,
                hide_index=True,
                height=185,
                num_rows="dynamic",
                disabled=["No", "Kode PLU", "Nama Barang", "Subtotal"],
                column_config={
                    "No": st.column_config.NumberColumn("No", width="small"),
                    "Kode PLU": st.column_config.TextColumn("Kode PLU", width="small"),
                    "Nama Barang": st.column_config.TextColumn("Nama Barang", width="medium"),
                    "QTY": st.column_config.NumberColumn("QTY", min_value=1, step=1, width="small"),
                    "Harga": st.column_config.NumberColumn("Harga", min_value=0, step=500, width="small"),
                    "Subtotal": st.column_config.NumberColumn("Subtotal", width="small"),
                },
                key=f"editor_order_{active_user}_{st.session_state.order_editor_version}",
            )

            order_baru = []
            ada_perubahan = False
            for idx_row, row in edited_df.iterrows():
                kode_plu = str(row.get("Kode PLU") or "").strip()
                if not kode_plu:
                    ada_perubahan = True
                    continue

                item_lama = akun["order_list"][idx_row] if idx_row < len(akun["order_list"]) else None
                nama_brg = str(row.get("Nama Barang") or (item_lama["Nama Barang"] if item_lama else kode_plu))

                stok_max = int(akun["katalog"].get(kode_plu, {}).get("display", 999999))
                qty_lama = int(item
