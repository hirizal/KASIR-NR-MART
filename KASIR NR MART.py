import datetime
import numpy as np
import cv2
import streamlit as st
import streamlit.components.v1 as components

try:
    from pyzbar.pyzbar import decode as decode_barcode
    PYZBAR_TERSEDIA = True
except ImportError:
    PYZBAR_TERSEDIA = False

st.set_page_config(page_title="Kasir NR Mart", layout="wide")

# --- TEMA BIRU KUSTOM ---
st.markdown(
    """
    <style>
    .stApp {
        background-color: #e3f2fd;
        color: #0d2b45;
    }
    section[data-testid="stSidebar"] {
        background-color: #bbdefb;
    }
    h1, h2, h3, h4, label, p, span {
        color: #0d2b45 !important;
    }
    div.stButton > button[kind="primary"] {
        background-color: #1565c0 !important;
        border-color: #1565c0 !important;
    }
    div.stButton > button[kind="primary"] p {
        color: #ffffff !important;
    }
    div.stButton > button[kind="secondary"] {
        background-color: #ffffff !important;
        border: 1px solid #1565c0 !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

def format_rp(angka):
    return "{:,}".format(int(angka))

# --- 1. DATA KATALOG AWAL (PLU, BARCODE, NAMA, VARIAN, HARGA, STOK) ---
if "katalog" not in st.session_state:
    st.session_state.katalog = [
        {
            "plu": "PLU001",
            "barcode": "8991001001",
            "nama": "Teh Botol",
            "varian": "Original 350ml",
            "harga": 4_000,
            "stok": 50,
        },
        {
            "plu": "PLU002",
            "barcode": "8991001002",
            "nama": "Teh Botol",
            "varian": "Kotak 250ml",
            "harga": 3_500,
            "stok": 40,
        },
        {
            "plu": "PLU003",
            "barcode": "8992002001",
            "nama": "Air Mineral",
            "varian": "Botol 600ml",
            "harga": 3_500,
            "stok": 100,
        },
        {
            "plu": "PLU004",
            "barcode": "8993003001",
            "nama": "Mi Instan",
            "varian": "Goreng Original",
            "harga": 3_200,
            "stok": 80,
        },
        {
            "plu": "PLU005",
            "barcode": "8994004001",
            "nama": "Sabun Mandi Cair",
            "varian": "Refill 450ml",
            "harga": 22_000,
            "stok": 25,
        },
    ]

if "keranjang" not in st.session_state:
    st.session_state.keranjang = []

if "hasil_scan" not in st.session_state:
    st.session_state.hasil_scan = ""

st.title("Kasir NR Mart")

# --- SIDEBAR: KELOLA ITEM, PLU, BARCODE & STOK ---
with st.sidebar:
    st.header("Kelola Barang & Stok")
    tab_tambah, tab_edit, tab_hapus = st.tabs(["Tambah", "Edit PLU/Stok", "Hapus"])

    # TAB 1: TAMBAH ITEM BARU
    with tab_tambah:
        with st.form("form_tambah_item", clear_on_submit=True):
            plu_baru = st.text_input("PLU Barang (Contoh: PLU006)").strip().upper()
            barcode_baru = st.text_input("Nomor Barcode (Contoh: 8995005001)").strip()
            nama_baru = st.text_input("Nama Barang").strip()
            varian_baru = st.text_input("Varian / Ukuran").strip()
            harga_baru = st.number_input("Harga Satuan (Rp)", min_value=100, step=500, value=5_000)
            stok_baru = st.number_input("Stok Awal", min_value=0, step=1, value=10)

            if st.form_submit_button("Simpan Item Baru", type="primary", use_container_width=True):
                if not plu_baru or not nama_baru or not varian_baru:
                    st.error("PLU, Nama Barang, dan Varian wajib diisi!")
                elif any(x["plu"] == plu_baru for x in st.session_state.katalog):
                    st.error("PLU '" + plu_baru + "' sudah terdaftar! Gunakan menu Edit.")
                else:
                    st.session_state.katalog.append({
                        "plu": plu_baru,
                        "barcode": barcode_baru if barcode_baru else "-",
                        "nama": nama_baru,
                        "varian": varian_baru,
                        "harga": harga_baru,
                        "stok": stok_baru,
                    })
                    st.success("Item '" + nama_baru + "' (" + plu_baru + ") ditambahkan!")
                    st.rerun()

    # TAB 2: EDIT ITEM, PLU, BARCODE, HARGA & STOK
    with tab_edit:
        if st.session_state.katalog:
            daftar_edit = {
                item["plu"] + " | " + item["nama"] + " (" + item["varian"] + ")": idx
                for idx, item in enumerate(st.session_state.katalog)
            }
            pilih_edit_label = st.selectbox("Pilih Item untuk Diedit", options=list(daftar_edit.keys()))
            idx_edit = daftar_edit[pilih_edit_label]
            data_lama = st.session_state.katalog[idx_edit]

            with st.form("form_edit_item"):
                edit_plu = st.text_input("Edit PLU", value=data_lama["plu"]).strip().upper()
                edit_barcode = st.text_input("Edit Barcode", value=data_lama["barcode"]).strip()
                edit_nama = st.text_input("Edit Nama Barang", value=data_lama["nama"]).strip()
                edit_varian = st.text_input("Edit Varian", value=data_lama["varian"]).strip()
                edit_harga = st.number_input("Edit Harga (Rp)", min_value=100, step=500, value=int(data_lama["harga"]))
                edit_stok = st.number_input("Update Jumlah Stok", min_value=0, step=1, value=int(data_lama["stok"]))

                if st.form_submit_button("Simpan Perubahan", type="primary", use_container_width=True):
                    st.session_state.katalog[idx_edit] = {
                        "plu": edit_plu,
                        "barcode": edit_barcode if edit_barcode else "-",
                        "nama": edit_nama,
                        "varian": edit_varian,
                        "harga": edit_harga,
                        "stok": edit_stok,
                    }
                    st.success("Data " + edit_plu + " berhasil diperbarui!")
                    st.rerun()
        else:
            st.info("Katalog kosong.")

    # TAB 3: HAPUS ITEM DARI KATALOG
    with tab_hapus:
        if st.session_state.katalog:
            daftar_hapus = {
                item["plu"] + " - " + item["nama"] + " (" + item["varian"] + ")": idx
                for idx, item in enumerate(st.session_state.katalog)
            }
            pilih_hapus_label = st.selectbox("Pilih Item yang Dihapus", options=list(daftar_hapus.keys()))
            idx_hapus = daftar_hapus[pilih_hapus_label]

            if st.button("Hapus Permanen Item Ini", type="primary", use_container_width=True):
                item_terhapus = st.session_state.katalog.pop(idx_hapus)
                st.warning("Item " + item_terhapus["plu"] + " telah dihapus.")
                st.rerun()
        else:
            st.info("Tidak ada item untuk dihapus.")

# --- LAYAR UTAMA KASIR ---
col_kiri, col_kanan = st.columns([1.1, 1.3])

# --- BAGIAN KIRI: SCANNER BARCODE & PENCARIAN DUA ARAH ---
with col_kiri:
    st.subheader("Scan Barcode / Cari PLU & Barang")

    with st.expander("Buka Kamera Scan Barcode", expanded=False):
        gambar_kamera = st.camera_input("Arahkan barcode kemasan ke kamera")
        if gambar_kamera is not None:
            if PYZBAR_TERSEDIA:
                file_bytes = np.asarray(bytearray(gambar_kamera.read()), dtype=np.uint8)
                img_cv = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
                hasil_kode = decode_barcode(img_cv)
                if hasil_kode:
                    kode_terbaca = hasil_kode[0].data.decode("utf-8")
                    st.session_state.hasil_scan = kode_terbaca
                    st.success("Barcode Terbaca: " + kode_terbaca)
                else:
                    st.warning("Barcode tidak terbaca. Pastikan cahaya terang dan fokus.")
            else:
                st.info("Modul kamera belum aktif di server. Gunakan kolom input scan di bawah.")

    kata_kunci = st.text_input(
        "Scan Barcode / Ketik PLU / Nama Barang",
        value=st.session_state.hasil_scan,
        placeholder="Scan barcode atau ketik PLU / nama barang...",
    ).strip().lower()

    if kata_kunci:
        katalog_tersaring = [
            item for item in st.session_state.katalog
            if kata_kunci in item["barcode"].lower()
            or kata_kunci in item["plu"].lower()
            or kata_kunci in item["nama"].lower()
            or kata_kunci in item["varian"].lower()
        ]
    else:
        katalog_tersaring = st.session_state.katalog

    if katalog_tersaring:
        opsi_produk = {
            item["plu"] + " | " + item["nama"] + " - " + item["varian"] + " (Stok: " + str(item["stok"]) + ")": item
            for item in katalog_tersaring
        }
        pilihan_label = st.selectbox("Hasil Pencarian Barang", options=list(opsi_produk.keys()))
        produk_terpilih = opsi_produk[pilihan_label]

        st.info(
            "**Detail Item Terdeteksi:**\n\n"
            "- **PLU:** " + produk_terpilih["plu"] + "\n"
            "- **Barcode:** " + produk_terpilih["barcode"] + "\n"
            "- **Nama & Varian:** " + produk_terpilih["nama"] + " (" + produk_terpilih["varian"] + ")\n"
            "- **Harga Satuan:** Rp " + format_rp(produk_terpilih["harga"]) + "\n"
            "- **Sisa Stok:** " + str(produk_terpilih["stok"]) + " pcs"
        )

        st.markdown(
            "<div style='background:#fff; padding:8px; border-radius:6px; text-align:center; border:1px solid #90caf9; margin-bottom:10px;'>"
            "<div style='font-family:monospace; letter-spacing:3px; font-size:18px; font-weight:bold;'>|||| || ||| |||| |||</div>"
            "Barcode: <b>" + produk_terpilih["barcode"] + "</b> | PLU: <b>" + produk_terpilih["plu"] + "</b>"
            "</div>",
            unsafe_allow_html=True,
        )

        maks_qty = max(int(produk_terpilih["stok"]), 1)
        qty = st.number_input("Jumlah Beli (Qty)", min_value=1, max_value=maks_qty, step=1, value=1)

