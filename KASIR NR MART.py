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
def get_mysql_conn():
    return st.connection("mysql", type="sql")


def init_db_default():
    conn = get_mysql_conn()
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
    conn = get_mysql_conn()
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
    conn = get_mysql_conn()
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
    conn = get_mysql_conn()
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
    conn = get_mysql_conn()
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


init_db_default()
