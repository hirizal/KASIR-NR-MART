from datetime import datetime, timedelta, timezone
from fpdf import FPDF
import hashlib
import json
import textwrap
import pandas as pd
from sqlalchemy import text
import streamlit as st

st.set_page_config(
    page_title="Aplikasi Kasir POS",
    page_icon="🛒",
    layout="wide",
)

WIB = timezone(timedelta(hours=7))


def waktu_wib(fmt: str = "%d-%m-%Y %H:%M:%S") -> str:
    return datetime.now(WIB).strftime(fmt)


def hash_sandi(sandi: str) -> str:
    return hashlib.sha256(sandi.encode("utf-8")).hexdigest()


def data_awal_akun(nama_toko: str = "TOKO KASIR", pemilik: str = "Pemilik Toko") -> dict:
    # Katalog dibiarkan kosong sesuai permintaan
    return {
        "profil": {
            "nama_toko": nama_toko.strip() or "TOKO KASIR",
            "alamat": "",
            "no_telp": "",
            "nama_pemilik": pemilik.strip() or "Pemilik Toko",
        },
        "katalog": {},
        "order_list": [],
        "no_pesanan": 1,
        "riwayat_transaksi": [],
        "riwayat_hutang": [],
        "daftar_pelanggan": [
            {"ID": "PLG01", "Nama": "Pelanggan Umum", "No. HP": "-", "Alamat KTP": "-"},
        ],
    }


def normalisasi_akun(akun: dict, fallback_user: str) -> dict:
    if not isinstance(akun, dict):
        akun = data_awal_akun(fallback_user.upper(), "Pemilik Toko")

    profil_lama = akun.get("profil") if isinstance(akun.get("profil"), dict) else {}
    nama_toko_awal = profil_lama.get("nama_toko") or akun.get("nama_toko") or fallback_user.upper()
    pemilik_awal = profil_lama.get("nama_pemilik") or "Pemilik Toko"

    akun["profil"] = {
        "nama_toko": str(nama_toko_awal).strip() or "TOKO KASIR",
        "alamat": str(profil_lama.get("alamat") or "").strip(),
        "no_telp": str(profil_lama.get("no_telp") or "").strip(),
        "nama_pemilik": str(pemilik_awal).strip() or "Pemilik Toko",
    }

    if not isinstance(akun.get("katalog"), dict):
        akun["katalog"] = {}
    for _kode, _info in akun["katalog"].items():
        if isinstance(_info, dict):
            _info.setdefault("warehouse", 0)
            _info.setdefault("display", 0)

    if not isinstance(akun.get("order_list"), list):
        akun["order_list"] = []
    if not isinstance(akun.get("no_pesanan"), int):
        akun["no_pesanan"] = 1
    if not isinstance(akun.get("riwayat_transaksi"), list):
        akun["riwayat_transaksi"] = []
    if not isinstance(akun.get("riwayat_hutang"), list):
        akun["riwayat_hutang"] = []
    if not isinstance(akun.get("daftar_pelanggan"), list):
        akun["daftar_pelanggan"] = [
            {"ID": "PLG01", "Nama": "Pelanggan Umum", "No. HP": "-", "Alamat KTP": "-"}
        ]
    else:
        for plg in akun["daftar_pelanggan"]:
            if isinstance(plg, dict):
                plg.setdefault("ID", "PLG")
                plg.setdefault("Nama", "Pelanggan")
                plg.setdefault("No. HP", "-")
                plg.setdefault("Alamat KTP", "-")

    return akun


# ==========================================
# LAPISAN DATABASE MYSQL CLOUD (PERMANEN)
# ==========================================
def get_db_conn():
    return st.connection("mysql", type="sql")


def init_db_default():
    conn = get_db_conn()
    with conn.session as s:
        s.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS users (
                    username VARCHAR(100) PRIMARY KEY,
                    password_hash VARCHAR(255) NOT NULL,
                    nama_toko VARCHAR(150) NOT NULL,
                    nama_pemilik VARCHAR(150) NOT NULL
                )
                """
            )
        )
        s.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS account_data (
                    username VARCHAR(100) PRIMARY KEY,
                    payload_json LONGTEXT NOT NULL
                )
                """
            )
        )
        jumlah = s.execute(text("SELECT COUNT(*) FROM users")).scalar()
        if jumlah == 0:
            default_data = data_awal_akun("TOKO KASIR", "Pemilik Toko")
            s.execute(
                text(
                    "INSERT INTO users (username, password_hash, nama_toko, nama_pemilik) "
                    "VALUES (:u, :p, :t, :m)"
                ),
                {
                    "u": "demo",
                    "p": hash_sandi("1234"),
                    "t": "TOKO KASIR",
                    "m": "Pemilik Toko",
                },
            )
            s.execute(
                text("INSERT INTO account_data (username, payload_json) VALUES (:u, :j)"),
                {
                    "u": "demo",
                    "j": json.dumps(default_data, ensure_ascii=False),
                },
            )
        s.commit()


def db_get_user(username: str):
    conn = get_db_conn()
    with conn.session as s:
        row = s.execute(
            text(
                "SELECT username, password_hash, nama_toko, nama_pemilik "
                "FROM users WHERE username = :u"
            ),
            {"u": username},
        ).fetchone()
    if not row:
        return None
    return {
        "username": row[0],
        "password_hash": row[1],
        "nama_toko": row[2],
        "nama_pemilik": row[3],
    }


def db_create_user(username: str, password: str, nama_toko: str, nama_pemilik: str) -> bool:
    if db_get_user(username) is not None:
        return False
    conn = get_db_conn()
    awal = data_awal_akun(nama_toko, nama_pemilik)
    with conn.session as s:
        s.execute(
            text(
                "INSERT INTO users (username, password_hash, nama_toko, nama_pemilik) "
                "VALUES (:u, :p, :t, :m)"
            ),
            {
                "u": username,
                "p": hash_sandi(password),
                "t": nama_toko,
                "m": nama_pemilik,
            },
        )
        s.execute(
            text("INSERT INTO account_data (username, payload_json) VALUES (:u, :j)"),
            {
                "u": username,
                "j": json.dumps(awal, ensure_ascii=False),
            },
        )
        s.commit()
    return True


def db_load_account(username: str) -> dict:
    conn = get_db_conn()
    with conn.session as s:
        row = s.execute(
            text("SELECT payload_json FROM account_data WHERE username = :u"),
            {"u": username},
        ).fetchone()
    if row and row[0]:
        try:
            parsed = json.loads(row[0])
            return normalisasi_akun(parsed, username)
        except Exception:
            pass
    u_info = db_get_user(username) or {}
    awal = data_awal_akun(
        u_info.get("nama_toko", username.upper()),
        u_info.get("nama_pemilik", "Pemilik Toko"),
    )
    db_save_account(username, awal)
    return awal


def db_save_account(username: str, akun: dict) -> None:
    conn = get_db_conn()
    profil = akun.get("profil", {})
    with conn.session as s:
        s.execute(
            text("UPDATE users SET nama_toko = :t, nama_pemilik = :m WHERE username = :u"),
            {
                "t": profil.get("nama_toko", username.upper()),
                "m": profil.get("nama_pemilik", "Pemilik Toko"),
                "u": username,
            },
        )
        s.execute(
            text(
                """
                INSERT INTO account_data (username, payload_json)
                VALUES (:u, :j)
                ON DUPLICATE KEY UPDATE payload_json = VALUES(payload_json)
                """
            ),
            {
                "u": username,
                "j": json.dumps(akun, ensure_ascii=False),
            },
        )
        s.commit()
    
def db_load_account(email: str) -> dict:
    conn = get_db_conn()
    with conn.session as s:
        row = s.execute(
            text("SELECT payload_json FROM account_data WHERE email = :u"),
            {"u": email},
        ).fetchone()
    if row and row[0]:
        try:
            parsed = json.loads(row[0])
            return normalisasi_akun(parsed, email)
        except Exception:
            pass
    u_info = db_get_user(email) or {}
    awal = data_awal_akun(
        u_info.get("nama_toko", akun.upper()),
        u_info.get("nama_pemilik", "Pemilik Toko"),
    )
    db_save_account(akun, awal)
    return awal


def db_save_account(username: str, akun: dict) -> None:
    conn = get_db_conn()
    profil = akun.get("profil", {})
    with conn.session as s:
        s.execute(
            text("UPDATE users SET nama_toko = :t, nama_pemilik = :m WHERE username = :u"),
            {
                "t": profil.get("nama_toko", username.upper()),
                "m": profil.get("nama_pemilik", "Pemilik Toko"),
                "u": username,
            },
        )
        s.execute(
            text(
                """
                INSERT INTO account_data (akun, payload_json)
                VALUES (:u, :j)
                ON DUPLICATE KEY UPDATE payload_json = VALUES(payload_json)
                """
            ),
            {
                "u": username,
                "j": json.dumps(akun, ensure_ascii=False),
            },
        )
        s.commit()

init_db_default()

# --- GAYA TAMPILAN SEIMBANG, HEMAT RUANG & RAPI ---
st.markdown(
    """
    <style>
        .block-container {
            max-width: 850px;
            margin-left: auto;
            margin-right: auto;
            padding-top: 2.75rem;
            padding-bottom: 1.1rem;
            padding-left: 1.0rem;
            padding-right: 1.0rem;
            font-size: 0.78rem;
        }
        section[data-testid="stSidebar"] {
            width: 220px !important;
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
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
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
            max-height: 175px;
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

# --- INISIALISASI STATE SESI ---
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


def buat_teks_nota(nota: dict, profil: dict) -> str:
    lebar = 42
    nama_toko = (profil.get("nama_toko") or "TOKO KASIR").strip().upper()[:lebar]
    alamat = (profil.get("alamat") or "").strip()
    no_telp = (profil.get("no_telp") or "").strip()
    pemilik = (profil.get("nama_pemilik") or "").strip()

    garis = "=" * lebar
    lines = [
        garis,
        nama_toko.center(lebar),
    ]
    if alamat:
        for baris_alamat in textwrap.wrap(alamat, width=lebar):
            lines.append(baris_alamat.center(lebar))
    if no_telp:
        lines.append(f"Telp: {no_telp}".center(lebar))
    if pemilik:
        lines.append(f"Pemilik: {pemilik}".center(lebar))

    lines.extend(
        [
            "BUKTI NOTA PEMBAYARAN".center(lebar),
            garis,
            f"No. INV   : {nota['no_pesanan']}",
            f"Tanggal   : {nota['tanggal']}",
            f"Pelanggan : {nota['pelanggan'][:29]}",
            f"Metode    : {nota.get('metode_bayar', 'Cash')}",
            "-" * lebar,
            f"{'Item':<17} {'Qty':>3} {'Harga':>9} {'Jumlah':>10}",
            "-" * lebar,
        ]
    )
    for it in nota["items"]:
        nama_pendek = it["Nama Barang"][:17]
        harga_pcs = int(it.get("Harga/Pcs", 0))
        jml_harga = int(it.get("Jumlah Harga", harga_pcs * int(it["QTY"])))
        lines.append(
            f"{nama_pendek:<17} {it['QTY']:>3} {harga_pcs:>9,.0f} {jml_harga:>10,.0f}"
        )

    total_barang = int(nota.get("total_barang", nota["total"]))
    ppn_persen = float(nota.get("ppn_persen", 0))
    ppn_nominal = int(nota.get("ppn_nominal", 0))
    ongkir = int(nota.get("ongkir", 0))
    biaya_tambahan = int(nota.get("biaya_tambahan", 0))

    lines.extend(
        [
            "-" * lebar,
            f"{'TOTAL BARANG':<22}: Rp {total_barang:>14,.0f}",
        ]
    )
    if ppn_persen > 0 or ppn_nominal > 0:
        label_ppn = f"PPN ({ppn_persen:g}%)"
        lines.append(f"{label_ppn:<22}: Rp {ppn_nominal:>14,.0f}")
    if ongkir > 0:
        lines.append(f"{'ONGKIR':<22}: Rp {ongkir:>14,.0f}")
    if biaya_tambahan > 0:
        lines.append(f"{'BIAYA TAMBAHAN':<22}: Rp {biaya_tambahan:>14,.0f}")

    lines.extend(
        [
            "-" * lebar,
            f"{'GRAND TOTAL':<22}: Rp {nota['total']:>14,.0f}",
            f"{'DIBAYAR':<22}: Rp {nota['tunai']:>14,.0f}",
        ]
    )
    if nota.get("metode_bayar") == "Hutang":
        lines.append(f"{'SISA HUTANG':<22}: Rp {nota.get('sisa_hutang', 0):>14,.0f}")
    else:
        lines.append(f"{'UANG KEMBALI':<22}: Rp {nota['kembali']:>14,.0f}")
    lines.extend(
        [
            garis,
            "Terima kasih telah berbelanja!".center(lebar),
            garis,
        ]
    )
    return "\n".join(lines)


def buat_pdf_nota(teks_nota: str) -> bytes:
    baris_list = teks_nota.splitlines()
    tinggi_baris = 3.8
    margin_atas_bawah = 6.0
    tinggi_dinamis = max(65.0, (len(baris_list) * tinggi_baris) + (margin_atas_bawah * 2))

    pdf = FPDF(orientation="P", unit="mm", format=(80, tinggi_dinamis))
    pdf.set_margins(left=4, top=margin_atas_bawah, right=4)
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()
    pdf.set_font("Courier", size=7.2)

    for baris in baris_list:
        pdf.cell(0, tinggi_baris, text=baris, new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())


# ==========================================
# HALAMAN LOGIN / DAFTAR AKUN
# ==========================================
if st.session_state.logged_in_user is None:
    st.markdown(
        """
        <div class="header-card" style="margin-bottom: 0.8rem;">
            <span style="font-size: 1.05rem;">🔐</span>
            <div>
                <p class="header-title">LOGIN APLIKASI KASIR POS</p>
                <p class="header-sub">Database SQLite terpusat — Akses di Komputer, Laptop &amp; HP</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_login, tab_daftar = st.tabs(["🔑 Masuk (Username & Sandi)", "➕ Daftar Akun Toko Baru"])

    with tab_login:
        with st.form("form_login_kasir"):
            u_login = st.text_input("Username", placeholder="Contoh: demo").strip().lower()
            p_login = st.text_input("Kata Sandi / PIN", type="password", placeholder="Masukkan sandi")
            btn_login = st.form_submit_button("Masuk Aplikasi", use_container_width=True, type="primary")

            if btn_login:
                u_record = db_get_user(u_login)
                if u_record and u_record["password_hash"] == hash_sandi(p_login):
                    st.session_state.logged_in_user = u_login
                    st.session_state.akun_aktif = db_load_account(u_login)
                    st.session_state.nota_terakhir = None
                    st.rerun()
                else:
                    st.error("Username atau kata sandi salah.")

        st.caption("Akun uji coba: Username **`demo`** | Sandi **`1234`**")

    with tab_daftar:
        with st.form("form_daftar_akun"):
            u_baru = st.text_input("Buat Username Baru", placeholder="Contoh: toko_berkah").strip().lower()
            toko_baru = st.text_input("Nama Toko", placeholder="Contoh: TOKO BERKAH").strip()
            pemilik_baru = st.text_input("Nama Pemilik", placeholder="Contoh: Ahmad").strip()
            p_baru = st.text_input("Buat Kata Sandi / PIN", type="password", placeholder="Minimal 3 karakter")
            btn_daftar = st.form_submit_button("Daftar & Masuk", use_container_width=True, type="primary")

            if btn_daftar:
                if not u_baru or len(p_baru) < 3:
                    st.error("Username wajib diisi dan sandi minimal 3 karakter.")
                else:
                    nama_t = toko_baru or u_baru.upper()
                    nama_p = pemilik_baru or "Pemilik Toko"
                    if not db_create_user(u_baru, p_baru, nama_t, nama_p):
                        st.error("Username sudah digunakan. Silakan pilih username lain.")
                    else:
                        st.session_state.logged_in_user = u_baru
                        st.session_state.akun_aktif = db_load_account(u_baru)
                        st.session_state.nota_terakhir = None
                        st.rerun()

    st.stop()


# ==========================================
# DATA AKTIF DARI DATABASE BERDASARKAN USER
# ==========================================
active_user = st.session_state.logged_in_user
if "akun_aktif" not in st.session_state or st.session_state.get("akun_user") != active_user:
    st.session_state.akun_aktif = db_load_account(active_user)
    st.session_state.akun_user = active_user

akun = normalisasi_akun(st.session_state.akun_aktif, active_user)
st.session_state.akun_aktif = akun
profil_toko = akun["profil"]
nama_toko_aktif = profil_toko["nama_toko"] or "TOKO KASIR"

# --- SIDEBAR: PROFIL SINGKAT & MENU ---
st.sidebar.markdown("### 🏪 MENU APLIKASI")
st.sidebar.caption(f"Akun: **`{active_user}`**")
st.sidebar.caption(f"Toko: **{nama_toko_aktif}**")

menu = st.sidebar.radio(
    "Pilih Halaman",
    [
        "Kasir Utama",
        "Stok Penyimpanan",
        "Daftar Barang Masuk",
        "Riwayat Transaksi",
        "Riwayat Hutang Pelanggan",
        "Daftar Pelanggan",
        "Profil Toko",
        "Database & Backup",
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
    st.session_state.pop("akun_aktif", None)
    st.session_state.pop("akun_user", None)
    st.session_state.nota_terakhir = None
    st.rerun()

# ==========================================
# 1. HALAMAN KASIR UTAMA
# ==========================================
if menu == "Kasir Utama":
    waktu_sekarang = waktu_wib("%d-%m-%Y %H:%M:%S")
    kode_pesanan = f"INV-{int(akun['no_pesanan']):04d}"

    h1, h2, h3, h4 = st.columns([2.6, 1.6, 2.5, 3.3], vertical_alignment="center")
    with h1:
        st.markdown(
            f"""
            <div class="header-card">
                <span style="font-size: 0.95rem;">🛒</span>
                <div style="min-width: 0;">
                    <p class="header-title">{nama_toko_aktif}</p>
                    <p class="header-sub">{profil_toko.get("nama_pemilik") or active_user}</p>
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
                <div class="top-meta-label">Tanggal &amp; Jam (WIB)</div>
                <div class="top-meta-val">{waktu_sekarang}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("🔄 Update Jam", key="btn_update_jam_header", use_container_width=True):
            st.rerun()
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
                f"Grand Total: Rp {nota['total']:,.0f} | DP/Bayar: Rp {nota['tunai']:,.0f} | "
                f"Sisa Hutang: Rp {nota.get('sisa_hutang', 0):,.0f}"
            )
        else:
            st.success(
                f"Pembayaran {nota.get('metode_bayar', 'Cash')} {nota['no_pesanan']} berhasil! "
                f"Grand Total: Rp {nota['total']:,.0f} | Bayar: Rp {nota['tunai']:,.0f} | "
                f"Kembali: Rp {nota['kembali']:,.0f}"
            )

        teks_nota = buat_teks_nota(nota, profil_toko)
        with st.expander("🧾 Bukti Nota Pembayaran (Siap Cetak)", expanded=True):
            st.code(teks_nota, language="text")
            nc1, nc2, nc3 = st.columns([3.0, 2.0, 5.0])
            with nc1:
                pdf_bytes = buat_pdf_nota(teks_nota)
                st.download_button(
                    label="🖨️ Cetak / Unduh Nota (.pdf)",
                    data=pdf_bytes,
                    file_name=f"{nota['no_pesanan']}_nota.pdf",
                    mime="application/pdf",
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
            harga_input = st.number_input("Harga/Pcs (Rp)", min_value=0, value=default_harga, step=500)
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
                        item["Harga/Pcs"] = int(harga_input)
                        item["Jumlah Harga"] = item["QTY"] * item["Harga/Pcs"]
                        ditemukan = True
                        break

                if not ditemukan:
                    akun["order_list"].append(
                        {
                            "Kode PLU": plu_aktif,
                            "Nama Barang": default_nama,
                            "QTY": int(qty_input),
                            "Harga/Pcs": int(harga_input),
                            "Jumlah Harga": int(qty_input) * int(harga_input),
                        }
                    )
                db_save_account(active_user, akun)
                st.session_state.order_editor_version += 1
                st.rerun()
    else:
        st.info("Katalog barang masih kosong. Tambahkan barang terlebih dahulu di menu **Daftar Barang Masuk**.")

    st.divider()

    kol_tabel, kol_bayar = st.columns([6.1, 3.9])

    with kol_tabel:
        st.markdown(
            '<div class="section-caption">2. Daftar Order (Edit QTY, Harga/Pcs, atau Jumlah Harga)</div>',
            unsafe_allow_html=True,
        )
        if akun["order_list"]:
            df_tampil = pd.DataFrame(
                [
                    {
                        "No": idx + 1,
                        "Kode PLU": it["Kode PLU"],
                        "Nama Barang": it["Nama Barang"],
                        "QTY": int(it["QTY"]),
                        "Harga/Pcs": int(it.get("Harga/Pcs", it.get("Harga", 0))),
                        "Jumlah Harga": int(
                            it.get("Jumlah Harga", int(it["QTY"]) * int(it.get("Harga/Pcs", it.get("Harga", 0))))
                        ),
                    }
                    for idx, it in enumerate(akun["order_list"])
                ]
            )

            edited_df = st.data_editor(
                df_tampil,
                use_container_width=True,
                hide_index=True,
                height=210,
                num_rows="dynamic",
                disabled=["No", "Kode PLU", "Nama Barang"],
                column_config={
                    "No": st.column_config.NumberColumn("No", width="small"),
                    "Kode PLU": st.column_config.TextColumn("Kode PLU", width="small"),
                    "Nama Barang": st.column_config.TextColumn("Nama Barang", width="medium"),
                    "QTY": st.column_config.NumberColumn("QTY", min_value=1, step=1, width="small"),
                    "Harga/Pcs": st.column_config.NumberColumn("Harga/Pcs", min_value=0, step=500, width="small"),
                    "Jumlah Harga": st.column_config.NumberColumn("Jumlah Harga", min_value=0, step=500, width="small"),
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
                qty_lama = int(item_lama["QTY"]) if item_lama else 1
                pcs_lama = int(item_lama.get("Harga/Pcs", item_lama.get("Harga", 0))) if item_lama else int(row.get("Harga/Pcs") or 0)
                jml_lama = int(item_lama.get("Jumlah Harga", qty_lama * pcs_lama)) if item_lama else (qty_lama * pcs_lama)

                qty_edit = int(row.get("QTY") or 1)
                qty_edit = max(1, min(qty_edit, max(1, stok_max)))
                pcs_edit = int(row.get("Harga/Pcs") or 0)
                jml_edit = int(row.get("Jumlah Harga") or 0)

                qty_berubah = qty_edit != qty_lama
                pcs_berubah = pcs_edit != pcs_lama
                jml_berubah = jml_edit != jml_lama

                if qty_berubah and not pcs_berubah and not jml_berubah:
                    qty_final = qty_edit
                    pcs_final = pcs_lama
                    jml_final = qty_final * pcs_final
                    ada_perubahan = True
                elif pcs_berubah and not jml_berubah:
                    qty_final = qty_edit
                    pcs_final = pcs_edit
                    jml_final = qty_final * pcs_final
                    ada_perubahan = True
                elif jml_berubah and not pcs_berubah:
                    qty_final = qty_edit
                    jml_final = jml_edit
                    pcs_final = int(round(jml_final / qty_final)) if qty_final > 0 else 0
                    ada_perubahan = True
                elif qty_berubah or pcs_berubah or jml_berubah:
                    qty_final = qty_edit
                    pcs_final = pcs_edit
                    jml_final = qty_final * pcs_final
                    ada_perubahan = True
                else:
                    qty_final = qty_lama
                    pcs_final = pcs_lama
                    jml_final = jml_lama

                order_baru.append(
                    {
                        "Kode PLU": kode_plu,
                        "Nama Barang": nama_brg,
                        "QTY": qty_final,
                        "Harga/Pcs": pcs_final,
                        "Jumlah Harga": jml_final,
                    }
                )

            if len(order_baru) != len(akun["order_list"]):
                ada_perubahan = True

            if ada_perubahan:
                akun["order_list"] = order_baru
                db_save_account(active_user, akun)
                st.session_state.order_editor_version += 1
                st.rerun()
        else:
            st.info("Belum ada item di daftar order. Pilih barang di atas lalu klik **+ Tambah**.")

    total_barang = sum(int(item.get("Jumlah Harga", 0)) for item in akun["order_list"])

    with kol_bayar:
        st.markdown('<div class="section-caption">3. Pembayaran, PPN &amp; Biaya</div>', unsafe_allow_html=True)
        st.metric("TOTAL BARANG", f"Rp {total_barang:,.0f}")

        p_col1, p_col2 = st.columns([1.1, 1.4], vertical_alignment="bottom")
        with p_col1:
            ppn_persen = st.number_input("PPN (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
        ppn_nominal = int(round(total_barang * (ppn_persen / 100.0)))
        with p_col2:
            st.text_input(
                "Nominal PPN (Otomatis)",
                value=f"Rp {ppn_nominal:,.0f}",
                disabled=True,
            )

        b_col1, b_col2 = st.columns(2)
        with b_col1:
            ongkir = st.number_input("Ongkir (Rp)", min_value=0, value=0, step=1000)
        with b_col2:
            biaya_tambahan = st.number_input("Biaya Tambahan (Rp)", min_value=0, value=0, step=1000)

        grand_total = total_barang + ppn_nominal + int(ongkir) + int(biaya_tambahan)
        st.metric("GRAND TOTAL", f"Rp {grand_total:,.0f}")

        metode_bayar = st.selectbox(
            "Jenis Pembayaran",
            ["Cash", "Transfer", "Hutang"],
            key="sb_metode_bayar",
        )

        if metode_bayar == "Cash":
            uang_bayar = st.number_input("Uang Tunai (Rp)", min_value=0, value=0, step=5000)
            uang_kembali = uang_bayar - grand_total
            sisa_hutang_baru = 0
            st.metric("UANG KEMBALI", f"Rp {uang_kembali:,.0f}")
        elif metode_bayar == "Transfer":
            uang_bayar = grand_total
            uang_kembali = 0
            sisa_hutang_baru = 0
            st.info(f"Nominal Transfer: **Rp {grand_total:,.0f}** (Lunas)")
        else:
            uang_bayar = st.number_input("Bayar Awal / DP (Rp)", min_value=0, value=0, step=5000)
            sisa_hutang_baru = max(0, grand_total - uang_bayar)
            uang_kembali = 0
            st.metric("SISA HUTANG", f"Rp {sisa_hutang_baru:,.0f}")

        b1, b2 = st.columns(2)
        with b1:
            if st.button("Reset Order", use_container_width=True):
                akun["order_list"] = []
                db_save_account(active_user, akun)
                st.session_state.order_editor_version += 1
                st.rerun()
        with b2:
            if st.button("Bayar & Simpan", use_container_width=True, type="primary"):
                if not akun["order_list"]:
                    st.warning("Daftar order masih kosong.")
                elif metode_bayar == "Cash" and uang_bayar < grand_total:
                    st.error("Uang tunai kurang dari Grand Total.")
                elif metode_bayar == "Hutang" and sisa_hutang_baru <= 0:
                    st.info("Tidak ada sisa hutang. Pilih metode Cash atau Transfer jika lunas.")
                else:
                    stok_cukup = True
                    for it in akun["order_list"]:
                        brg = akun["katalog"].get(it["Kode PLU"])
                        if not brg or int(brg.get("display", 0)) < int(it["QTY"]):
                            st.error(f"Stok display '{it['Nama Barang']}' tidak mencukupi.")
                            stok_cukup = False
                            break

                    if stok_cukup:
                        for it in akun["order_list"]:
                            akun["katalog"][it["Kode PLU"]]["display"] -= int(it["QTY"])

                        waktu_simpan = waktu_wib("%d-%m-%Y %H:%M:%S")
                        items_copy = [dict(x) for x in akun["order_list"]]
                        status_trx = "Hutang" if metode_bayar == "Hutang" else "Lunas"

                        akun["riwayat_transaksi"].append(
                            {
                                "No. Pesanan": kode_pesanan,
                                "Tanggal & Waktu": waktu_simpan,
                                "Pelanggan": pelanggan_terpilih,
                                "Metode": metode_bayar,
                                "Status": status_trx,
                                "Jumlah Item": sum(i["QTY"] for i in items_copy),
                                "Total Barang": total_barang,
                                "PPN (%)": ppn_persen,
                                "Nominal PPN": ppn_nominal,
                                "Ongkir": int(ongkir),
                                "Biaya Tambahan": int(biaya_tambahan),
                                "Total": grand_total,
                                "Bayar": uang_bayar,
                                "Sisa Hutang": sisa_hutang_baru,
                                "Kembali": max(0, uang_kembali),
                            }
                        )

                        if metode_bayar == "Hutang":
                            akun["riwayat_hutang"].append(
                                {
                                    "No. Pesanan": kode_pesanan,
                                    "Tanggal": waktu_simpan,
                                    "Pelanggan": pelanggan_terpilih,
                                    "Total Tagihan": grand_total,
                                    "Sudah Bayar": uang_bayar,
                                    "Sisa Hutang": sisa_hutang_baru,
                                    "Status": "Belum Lunas",
                                }
                            )

                        st.session_state.nota_terakhir = {
                            "no_pesanan": kode_pesanan,
                            "tanggal": waktu_simpan,
                            "pelanggan": pelanggan_terpilih,
                            "metode_bayar": metode_bayar,
                            "items": items_copy,
                            "total_barang": total_barang,
                            "ppn_persen": ppn_persen,
                            "ppn_nominal": ppn_nominal,
                            "ongkir": int(ongkir),
                            "biaya_tambahan": int(biaya_tambahan),
                            "total": grand_total,
                            "tunai": uang_bayar,
                            "kembali": max(0, uang_kembali),
                            "sisa_hutang": sisa_hutang_baru,
                        }
                        akun["no_pesanan"] = int(akun["no_pesanan"]) + 1
                        akun["order_list"] = []
                        db_save_account(active_user, akun)
                        st.session_state.order_editor_version += 1
                        st.rerun()

# ==========================================
# 2. STOK PENYIMPANAN (WAREHOUSE & DISPLAY)
# ==========================================
elif menu == "Stok Penyimpanan":
    st.markdown(f"#### 📦 Stok Penyimpanan — {nama_toko_aktif}")
    st.caption("Stok **Display** dipakai untuk penjualan di kasir; stok **Warehouse** adalah stok gudang utama.")

    if akun["katalog"]:
        rows_stok = []
        for kode, info in akun["katalog"].items():
            wh = int(info.get("warehouse", 0))
            disp = int(info.get("display", 0))
            rows_stok.append(
                {
                    "Kode PLU": kode,
                    "Nama Barang": info["nama"],
                    "Warehouse": wh,
                    "Display": disp,
                    "Total Stok": wh + disp,
                    "Status Display": status_stok_display(disp),
                }
            )
        st.dataframe(pd.DataFrame(rows_stok), use_container_width=True, hide_index=True, height=180)

        st.divider()
        plu_list = list(akun["katalog"].keys())
        plu_pilih = st.selectbox(
            "Pilih Barang",
            options=plu_list,
            format_func=lambda k: (
                f"{k} - {akun['katalog'][k]['nama']} "
                f"[WH: {akun['katalog'][k]['warehouse']} | "
                f"Display: {akun['katalog'][k]['display']}]"
            ),
        )
        info_pilih = akun["katalog"][plu_pilih]

        tab_isi, tab_pindah, tab_hapus_stok = st.tabs(
            ["➕ Tambah Stok", "🔄 Pindah Warehouse ↔ Display", "🗑️ Hapus Barang"]
        )

        with tab_isi:
            t1, t2, t3 = st.columns([2, 2, 2], vertical_alignment="bottom")
            with t1:
                tambah_wh = st.number_input("Tambah Stok Warehouse", min_value=0, value=0, step=1)
            with t2:
                tambah_disp = st.number_input("Tambah Stok Display", min_value=0, value=0, step=1)
            with t3:
                if st.button("Simpan Stok", use_container_width=True, type="primary"):
                    info_pilih["warehouse"] = int(info_pilih.get("warehouse", 0)) + int(tambah_wh)
                    info_pilih["display"] = int(info_pilih.get("display", 0)) + int(tambah_disp)
                    db_save_account(active_user, akun)
                    st.success(f"Stok '{info_pilih['nama']}' berhasil diperbarui.")
                    st.rerun()

        with tab_pindah:
            p1, p2, p3 = st.columns([2.5, 1.5, 2], vertical_alignment="bottom")
            with p1:
                arah = st.selectbox(
                    "Arah Pemindahan",
                    ["Warehouse -> Display", "Display -> Warehouse"],
                )
            with p2:
                jml_pindah = st.number_input("Jumlah", min_value=1, value=1, step=1)
            with p3:
                if st.button("Pindahkan", use_container_width=True, type="primary"):
                    wh_now = int(info_pilih.get("warehouse", 0))
                    disp_now = int(info_pilih.get("display", 0))
                    if arah == "Warehouse -> Display":
                        if jml_pindah > wh_now:
                            st.error("Stok Warehouse tidak cukup.")
                        else:
                            info_pilih["warehouse"] = wh_now - int(jml_pindah)
                            info_pilih["display"] = disp_now + int(jml_pindah)
                            db_save_account(active_user, akun)
                            st.success(f"Dipindahkan {jml_pindah} unit ke Display.")
                            st.rerun()
                    else:
                        if jml_pindah > disp_now:
                            st.error("Stok Display tidak cukup.")
                        else:
                            info_pilih["display"] = disp_now - int(jml_pindah)
                            info_pilih["warehouse"] = wh_now + int(jml_pindah)
                            db_save_account(active_user, akun)
                            st.success(f"Dipindahkan {jml_pindah} unit ke Warehouse.")
                            st.rerun()

        with tab_hapus_stok:
            st.caption("Menghapus barang akan menghilangkannya dari katalog maupun stok penyimpanan.")
            if st.button("🗑️ Hapus Barang Terpilih", use_container_width=True):
                del akun["katalog"][plu_pilih]
                db_save_account(active_user, akun)
                st.success(f"Barang '{plu_pilih}' dihapus.")
                st.rerun()
    else:
        st.info("Belum ada data stok. Tambahkan barang di menu 'Daftar Barang Masuk'.")

# ==========================================
# 3. DAFTAR BARANG MASUK (TAMBAH, EDIT & HAPUS)
# ==========================================
elif menu == "Daftar Barang Masuk":
    st.markdown(f"#### 📥 Daftar Barang Masuk & Katalog — {nama_toko_aktif}")

    with st.expander("+ Tambah Barang Baru", expanded=True):
        with st.form("form_barang_masuk", clear_on_submit=True):
            c1, c2, c3, c4, c5 = st.columns([1.6, 2.8, 1.8, 1.3, 1.5])
            kode_baru = c1.text_input("Kode PLU", placeholder="PLU001")
            nama_baru = c2.text_input("Nama Barang", placeholder="Nama barang")
            harga_baru = c3.number_input("Harga/Pcs (Rp)", min_value=0, step=500)
            wh_baru = c4.number_input("Stok WH", min_value=0, value=0, step=1)
            disp_baru = c5.number_input("Stok Display", min_value=0, value=0, step=1)

            simpan_barang = st.form_submit_button("Simpan Barang", use_container_width=True)
            if simpan_barang:
                kode_bersih = kode_baru.strip().upper()
                nama_bersih = nama_baru.strip()
                if kode_bersih and nama_bersih:
                    akun["katalog"][kode_bersih] = {
                        "nama": nama_bersih,
                        "harga": int(harga_baru),
                        "warehouse": int(wh_baru),
                        "display": int(disp_baru),
                    }
                    db_save_account(active_user, akun)
                    st.success(f"Barang '{nama_bersih}' ({kode_bersih}) berhasil disimpan.")
                    st.rerun()
                else:
                    st.error("Kode PLU dan Nama Barang wajib diisi.")

    if akun["katalog"]:
        df_katalog = pd.DataFrame(
            [
                {
                    "Kode PLU": k,
                    "Nama Barang": v["nama"],
                    "Harga/Pcs": v["harga"],
                    "Warehouse": v.get("warehouse", 0),
                    "Display": v.get("display", 0),
                    "Status Display": status_stok_display(int(v.get("display", 0))),
                }
                for k, v in akun["katalog"].items()
            ]
        )
        st.dataframe(df_katalog, use_container_width=True, hide_index=True, height=175)

        st.markdown("##### Edit atau Hapus Barang")
        plu_tersedia = list(akun["katalog"].keys())
        pilihan_plu = st.selectbox(
            "Pilih Barang",
            options=plu_tersedia,
            format_func=lambda k: (
                f"{k} - {akun['katalog'][k]['nama']} "
                f"(Rp {akun['katalog'][k]['harga']:,.0f})"
            ),
        )

        data_plu = akun["katalog"][pilihan_plu]
        e1, e2, e3, e4, e5 = st.columns([1.8, 2.6, 2.0, 1.8, 1.8])
        with e1:
            edit_kode = st.text_input("Kode PLU", value=pilihan_plu, key="edit_kode_input")
        with e2:
            edit_nama = st.text_input("Nama Barang", value=data_plu["nama"], key="edit_nama_input")
        with e3:
            edit_harga = st.number_input(
                "Harga/Pcs (Rp)",
                min_value=0,
                value=int(data_plu["harga"]),
                step=500,
                key="edit_harga_input",
            )
        with e4:
            edit_wh = st.number_input(
                "Stok WH",
                min_value=0,
                value=int(data_plu.get("warehouse", 0)),
                step=1,
                key="edit_wh_input",
            )
        with e5:
            edit_disp = st.number_input(
                "Stok Display",
                min_value=0,
                value=int(data_plu.get("display", 0)),
                step=1,
                key="edit_disp_input",
            )

        act_edit, act_hapus = st.columns(2)
        with act_edit:
            if st.button("Update Barang", use_container_width=True, type="primary"):
                kode_update = edit_kode.strip().upper()
                nama_update = edit_nama.strip()
                if not kode_update or not nama_update:
                    st.error("Kode PLU dan Nama Barang tidak boleh kosong.")
                elif kode_update != pilihan_plu and kode_update in akun["katalog"]:
                    st.error(f"Kode PLU '{kode_update}' sudah dipakai barang lain.")
                else:
                    if kode_update != pilihan_plu:
                        del akun["katalog"][pilihan_plu]
                    akun["katalog"][kode_update] = {
                        "nama": nama_update,
                        "harga": int(edit_harga),
                        "warehouse": int(edit_wh),
                        "display": int(edit_disp),
                    }
                    if st.session_state.get("selected_plu") == pilihan_plu:
                        st.session_state.selected_plu = kode_update
                    db_save_account(active_user, akun)
                    st.success(f"Barang '{kode_update}' berhasil diperbarui.")
                    st.rerun()

        with act_hapus:
            if st.button("🗑️ Hapus Barang", use_container_width=True):
                del akun["katalog"][pilihan_plu]
                if st.session_state.get("selected_plu") == pilihan_plu:
                    sisa = list(akun["katalog"].keys())
                    st.session_state.selected_plu = sisa[0] if sisa else None
                db_save_account(active_user, akun)
                st.success(f"Barang '{pilihan_plu}' berhasil dihapus.")
                st.rerun()
    else:
        st.info("Katalog barang masih kosong. Silakan tambah barang baru di atas.")

# ==========================================
# 4. RIWAYAT TRANSAKSI (DENGAN SARANA HAPUS)
# ==========================================
elif menu == "Riwayat Transaksi":
    st.markdown(f"#### 📜 Riwayat Transaksi — {nama_toko_aktif}")
    if akun["riwayat_transaksi"]:
        df_riwayat = pd.DataFrame(akun["riwayat_transaksi"])
        st.dataframe(df_riwayat, use_container_width=True, hide_index=True, height=200)
        st.metric("Total Omzet Tercatat", f"Rp {df_riwayat['Total'].sum():,.0f}")

        st.divider()
        st.markdown("##### Hapus Riwayat Transaksi")
        hr1, hr2, hr3 = st.columns([4.2, 2.9, 2.9])
        with hr1:
            opsi_hapus_trx = [
                f"#{idx + 1} - {r['No. Pesanan']} ({r['Tanggal & Waktu']}) - Rp {r['Total']:,.0f}"
                for idx, r in enumerate(akun["riwayat_transaksi"])
            ]
            trx_terpilih = st.selectbox("Pilih Transaksi", opsi_hapus_trx, label_visibility="collapsed")
        with hr2:
            if st.button("🗑️ Hapus Transaksi Terpilih", use_container_width=True):
                idx_hapus = opsi_hapus_trx.index(trx_terpilih)
                akun["riwayat_transaksi"].pop(idx_hapus)
                db_save_account(active_user, akun)
                st.success("Transaksi terpilih berhasil dihapus.")
                st.rerun()
        with hr3:
            if st.button("🧹 Hapus Semua Riwayat", use_container_width=True):
                akun["riwayat_transaksi"] = []
                st.session_state.nota_terakhir = None
                db_save_account(active_user, akun)
                st.success("Seluruh riwayat transaksi telah dihapus.")
                st.rerun()
    else:
        st.info("Belum ada transaksi yang tersimpan.")

# ==========================================
# 5. RIWAYAT HUTANG PELANGGAN
# ==========================================
elif menu == "Riwayat Hutang Pelanggan":
    st.markdown(f"#### 💳 Riwayat Hutang Pelanggan — {nama_toko_aktif}")

    if akun["riwayat_hutang"]:
        df_hutang = pd.DataFrame(akun["riwayat_hutang"])
        st.dataframe(df_hutang, use_container_width=True, hide_index=True, height=195)

        m1, m2 = st.columns(2)
        with m1:
            st.metric("Total Sisa Hutang", f"Rp {df_hutang['Sisa Hutang'].sum():,.0f}")
        with m2:
            st.metric("Total Tagihan Hutang", f"Rp {df_hutang['Total Tagihan'].sum():,.0f}")

        st.divider()
        st.markdown("##### Bayar / Lunasi atau Hapus Catatan Hutang")
        opsi_hutang = [
            f"#{idx + 1} | {h['No. Pesanan']} - {h['Pelanggan']} "
            f"(Sisa: Rp {int(h['Sisa Hutang']):,.0f} | {h['Status']})"
            for idx, h in enumerate(akun["riwayat_hutang"])
        ]
        hutang_pilih = st.selectbox("Pilih Catatan Hutang", opsi_hutang)
        idx_h = opsi_hutang.index(hutang_pilih)
        rec_h = akun["riwayat_hutang"][idx_h]
        sisa_saat_ini = int(rec_h.get("Sisa Hutang", 0))

        bh1, bh2, bh3 = st.columns([3.0, 2.0, 2.0], vertical_alignment="bottom")
        with bh1:
            nominal_bayar_hutang = st.number_input(
                "Nominal Pembayaran Hutang (Rp)",
                min_value=0,
                max_value=max(0, sisa_saat_ini),
                value=max(0, sisa_saat_ini),
                step=5000,
                disabled=(sisa_saat_ini <= 0),
            )
        with bh2:
            if st.button(
                "💵 Catat Bayar Hutang",
                use_container_width=True,
                type="primary",
                disabled=(sisa_saat_ini <= 0 or nominal_bayar_hutang <= 0),
            ):
                bayar_h = int(nominal_bayar_hutang)
                rec_h["Sudah Bayar"] = int(rec_h.get("Sudah Bayar", 0)) + bayar_h
                sisa_baru = max(0, sisa_saat_ini - bayar_h)
                rec_h["Sisa Hutang"] = sisa_baru
                if sisa_baru == 0:
                    rec_h["Status"] = "Lunas"

                for trx in akun["riwayat_transaksi"]:
                    if trx.get("No. Pesanan") == rec_h.get("No. Pesanan"):
                        trx["Bayar"] = int(trx.get("Bayar", 0)) + bayar_h
                        trx["Sisa Hutang"] = sisa_baru
                        if sisa_baru == 0:
                            trx["Status"] = "Lunas"

                db_save_account(active_user, akun)
                st.success(f"Pembayaran hutang Rp {bayar_h:,.0f} dicatat. Sisa: Rp {sisa_baru:,.0f}")
                st.rerun()
        with bh3:
            if st.button("🗑️ Hapus Hutang", use_container_width=True):
                akun["riwayat_hutang"].pop(idx_h)
                db_save_account(active_user, akun)
                st.success("Catatan hutang berhasil dihapus.")
                st.rerun()
    else:
        st.info("Belum ada riwayat hutang pelanggan.")

# ==========================================
# 6. DAFTAR PELANGGAN (DENGAN SARANA HAPUS)
# ==========================================
elif menu == "Daftar Pelanggan":
    st.markdown(f"#### 👥 Daftar Pelanggan — {nama_toko_aktif}")
    with st.form("form_pelanggan", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns([2, 2.5, 2.5, 3])
        id_plg = c1.text_input("ID Pelanggan", placeholder="PLG02")
        nama_plg = c2.text_input("Nama Pelanggan", placeholder="Siti Aminah")
        hp_plg = c3.text_input("No. HP", placeholder="081298765432")
        ktp_plg = c4.text_input("Alamat KTP", placeholder="Alamat sesuai KTP")
        simpan_plg = st.form_submit_button("Tambah", use_container_width=True)

        if simpan_plg and id_plg.strip() and nama_plg.strip():
            akun["daftar_pelanggan"].append(
                {
                    "ID": id_plg.strip().upper(),
                    "Nama": nama_plg.strip(),
                    "No. HP": hp_plg.strip() or "-",
                    "Alamat KTP": ktp_plg.strip() or "-",
                }
            )
            db_save_account(active_user, akun)
            st.success("Pelanggan berhasil ditambahkan.")
            st.rerun()

    if akun["daftar_pelanggan"]:
        st.dataframe(
            pd.DataFrame(akun["daftar_pelanggan"]),
            use_container_width=True,
            hide_index=True,
            height=185,
        )

        st.markdown("##### Hapus Pelanggan")
        hp_c1, hp_c2 = st.columns([4.2, 2.8])
        with hp_c1:
            opsi_plg = [
                f"{p['ID']} - {p['Nama']} ({p['No. HP']})"
                for p in akun["daftar_pelanggan"]
            ]
            plg_hapus = st.selectbox("Pilih Pelanggan", opsi_plg, label_visibility="collapsed")
        with hp_c2:
            if st.button("🗑️ Hapus Pelanggan", use_container_width=True):
                idx_plg = opsi_plg.index(plg_hapus)
                akun["daftar_pelanggan"].pop(idx_plg)
                db_save_account(active_user, akun)
                st.success("Data pelanggan berhasil dihapus.")
                st.rerun()
    else:
        st.info("Daftar pelanggan masih kosong.")

# ==========================================
# 7. PROFIL TOKO (EDIT NAMA, ALAMAT, TELP & PEMILIK)
# ==========================================
elif menu == "Profil Toko":
    st.markdown(f"#### 🏬 Edit Profil Toko — {nama_toko_aktif}")
    st.caption("Data profil toko digunakan pada tampilan aplikasi dan bukti nota pembayaran.")

    with st.form("form_profil_toko"):
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            input_nama_toko = st.text_input(
                "Nama Toko",
                value=profil_toko.get("nama_toko", ""),
                max_chars=45,
                placeholder="Masukkan nama toko",
            )
            input_no_telp = st.text_input(
                "Nomor Telepon",
                value=profil_toko.get("no_telp", ""),
                max_chars=25,
                placeholder="Contoh: 081234567890",
            )
        with p_col2:
            input_pemilik = st.text_input(
                "Nama Pemilik",
                value=profil_toko.get("nama_pemilik", ""),
                max_chars=45,
                placeholder="Masukkan nama pemilik toko",
            )
            input_alamat = st.text_area(
                "Alamat Toko",
                value=profil_toko.get("alamat", ""),
                height=78,
                placeholder="Masukkan alamat lengkap toko",
            )

        simpan_profil = st.form_submit_button("💾 Simpan Profil Toko", use_container_width=True, type="primary")
        if simpan_profil:
            akun["profil"] = {
                "nama_toko": input_nama_toko.strip() or "TOKO KASIR",
                "alamat": input_alamat.strip(),
                "no_telp": input_no_telp.strip(),
                "nama_pemilik": input_pemilik.strip() or "Pemilik Toko",
            }
            db_save_account(active_user, akun)
            st.success("Profil toko berhasil disimpan.")
            st.rerun()

    st.divider()
    st.markdown("##### Ringkasan Profil Aktif")
    st.write(f"**Nama Toko:** {profil_toko.get('nama_toko') or '-'}")
    st.write(f"**Nama Pemilik:** {profil_toko.get('nama_pemilik') or '-'}")
    st.write(f"**Nomor Telepon:** {profil_toko.get('no_telp') or '-'}")
    st.write(f"**Alamat:** {profil_toko.get('alamat') or '-'}")

# ==========================================
# 8. DATABASE & BACKUP (SQLITE + EKSPOR / IMPOR)
# ==========================================
elif menu == "Database & Backup":
    st.markdown(f"#### 🗄️ Database & Backup Data — {nama_toko_aktif}")
    st.caption(
        f"Data akun **{active_user}** tersimpan otomatis di database lokal SQLite (`{DB_FILE}`). "
        "Gunakan fitur Backup di bawah untuk menyimpan cadangan data atau memindahkannya ke perangkat lain."
    )

    d1, d2, d3 = st.columns(3)
    with d1:
        st.metric("Jumlah Barang", len(akun["katalog"]))
    with d2:
        st.metric("Total Transaksi", len(akun["riwayat_transaksi"]))
    with d3:
        st.metric("Catatan Hutang", len(akun["riwayat_hutang"]))

    st.divider()
    st.markdown("##### 1. Unduh Cadangan Database (Backup .json)")
    backup_payload = json.dumps(akun, indent=2, ensure_ascii=False)
    st.download_button(
        label="⬇️ Download File Backup Database (.json)",
        data=backup_payload,
        file_name=f"backup_{active_user}_{waktu_wib('%Y%m%d_%H%M')}.json",
        mime="application/json",
        use_container_width=True,
        type="primary",
    )

    st.divider()
    st.markdown("##### 2. Pulihkan Database dari File Backup (Restore)")
    file_restore = st.file_uploader("Pilih file backup (.json)", type=["json"])
    if file_restore is not None:
        if st.button("⬆️ Pulihkan & Timpa Data ke Database", use_container_width=True):
            try:
                raw_text = file_restore.read().decode("utf-8")
                restored_data = json.loads(raw_text)
                akun_pulih = normalisasi_akun(restored_data, active_user)
                st.session_state.akun_aktif = akun_pulih
                db_save_account(active_user, akun_pulih)
                st.session_state.order_editor_version += 1
                st.success("Database berhasil dipulihkan dari file backup!")
                st.rerun()
            except Exception as err:
                st.error(f"Gagal membaca file backup: {err}")

    st.divider()
    st.markdown("##### 3. Kosongkan Semua Barang di Katalog")
    if st.button("🧹 Hapus Semua Barang di Katalog", use_container_width=True):
        akun["katalog"] = {}
        akun["order_list"] = []
        db_save_account(active_user, akun)
        st.session_state.order_editor_version += 1
        st.success("Seluruh barang di katalog berhasil dikosongkan.")
        st.rerun()
