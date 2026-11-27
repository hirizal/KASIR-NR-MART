import datetime
import streamlit as st
import streamlit.components.v1 as components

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

st.title("Kasir NR Mart")

# 1. Katalog awal disimpan di session_state agar bisa ditambah lewat aplikasi
if "katalog" not in st.session_state:
    st.session_state.katalog = [
        {
            "kode": "MNM01",
            "nama": "Teh Botol",
            "varian": {"Original 350ml": 4_000, "Less Sugar 350ml": 4_000, "Kotak 250ml": 3_500},
        },
        {
            "kode": "MNM02",
            "nama": "Air Mineral",
            "varian": {"Botol 600ml": 3_500, "Botol 1500ml": 6_000, "Gelas 220ml": 1_000},
        },
        {
            "kode": "MKN01",
            "nama": "Mi Instan",
            "varian": {"Goreng Original": 3_200, "Goreng Rendang": 3_500, "Kuah Soto": 3_000},
        },
        {
            "kode": "MKN02",
            "nama": "Keripik Kentang",
            "varian": {"Rumput Laut 68g": 11_500, "Sapi Panggang 68g": 11_500, "Original 120g": 18_000},
        },
        {
            "kode": "SBN01",
            "nama": "Sabun Mandi Cair",
            "varian": {"Refill 450ml": 22_000, "Botol 250ml": 18_500, "Paket Hemat": 35_000},
        },
    ]

if "keranjang" not in st.session_state:
    st.session_state.keranjang = []

# --- SIDEBAR: INPUT BARANG BARU & KODE ---
with st.sidebar:
    st.header("Input Barang Baru")
    st.caption("Jika kode sudah ada, varian baru akan ditambahkan ke barang tersebut.")

    with st.form("form_barang_baru", clear_on_submit=True):
        kode_baru = st.text_input("Kode Barang (Contoh: MNM03)").strip().upper()
        nama_baru = st.text_input("Nama Barang (Contoh: Kopi Susu)").strip()
        varian_baru = st.text_input("Nama Varian (Contoh: Botol 250ml)").strip()
        harga_baru = st.number_input("Harga Satuan (Rp)", min_value=500, step=500, value=5_000)

        simpan_barang = st.form_submit_button("Simpan ke Katalog", type="primary", use_container_width=True)

        if simpan_barang:
            if not kode_baru or not nama_baru or not varian_baru:
                st.error("Kode, Nama Barang, dan Varian wajib diisi!")
            else:
                barang_ditemukan = False
                for item in st.session_state.katalog:
                    if item["kode"] == kode_baru:
                        item["varian"][varian_baru] = harga_baru
                        barang_ditemukan = True
                        st.success("Varian baru berhasil ditambahkan ke " + item["nama"] + "!")
                        break

                if not barang_ditemukan:
                    st.session_state.katalog.append({
                        "kode": kode_baru,
                        "nama": nama_baru,
                        "varian": {varian_baru: harga_baru},
                    })
                    st.success("Barang baru '" + nama_baru + "' berhasil disimpan!")

# --- LAYAR UTAMA KASIR ---
col_kiri, col_kanan = st.columns([1, 1.3])

# --- BAGIAN KIRI: PENCARIAN & PILIH VARIAN ---
with col_kiri:
    st.subheader("Cari & Tambah Barang")

    opsi_produk = {item["kode"] + " - " + item["nama"]: item for item in st.session_state.katalog}

    pilihan_label = st.selectbox(
        "Ketik Kode atau Nama Barang",
        options=list(opsi_produk.keys()),
        placeholder="Cari barang...",
    )

    produk_terpilih = opsi_produk[pilihan_label]
    daftar_varian = produk_terpilih["varian"]

    opsi_varian = {
        nama_var + " (Rp " + "{:,}".format(hrg) + ")": nama_var
        for nama_var, hrg in daftar_varian.items()
    }
    label_varian = st.selectbox("Pilih Varian", options=list(opsi_varian.keys()))
    varian_terpilih = opsi_varian[label_varian]
    harga_satuan = daftar_varian[varian_terpilih]

    st.info("Harga Satuan: **Rp " + "{:,}".format(harga_satuan) + "**")

    qty = st.number_input("Jumlah (Qty)", min_value=1, step=1, value=1)

    if st.button("Tambah ke Keranjang", type="primary", use_container_width=True):
        sudah_ada = False
        for item in st.session_state.keranjang:
            if item["kode"] == produk_terpilih["kode"] and item["varian"] == varian_terpilih:
                item["qty"] += qty
                item["subtotal"] = item["qty"] * item["harga"]
                sudah_ada = True
                break

        if not sudah_ada:
            st.session_state.keranjang.append({
                "kode": produk_terpilih["kode"],
                "barang": produk_terpilih["nama"],
                "varian": varian_terpilih,
                "harga": harga_satuan,
                "qty": qty,
                "subtotal": harga_satuan * qty,
            })
        st.rerun()

# --- BAGIAN KANAN: KERANJANG, ONGKIR & STRUK NOTA ---
with col_kanan:
    st.subheader("Keranjang & Pembayaran")

    if st.session_state.keranjang:
        st.dataframe(st.session_state.keranjang, use_container_width=True, hide_index=True)

        subtotal_barang = sum(row["subtotal"] for row in st.session_state.keranjang)
        ongkir = st.number_input("Ongkos Kirim / Ongkir (Rp)", min_value=0, step=1_000, value=0)
        total_akhir = subtotal_barang + ongkir

        st.write("Subtotal Barang: **Rp " + "{:,}".format(subtotal_barang) + "**")
        st.write("Ongkir: **Rp " + "{:,}".format(ongkir) + "**")
        st.markdown("### Total Tagihan: Rp " + "{:,}".format(total_akhir))

        bayar = st.number_input("Uang Tunai / Transfer (Rp)", min_value=0, step=1_000, value=total_akhir)
        kembali = bayar - total_akhir

        if kembali >= 0:
            st.success("Kembalian: Rp " + "{:,}".format(kembali))
        else:
            st.warning("Uang kurang: Rp " + "{:,}".format(abs(kembali)))

        col_b1, col_b2 = st.columns(2)
        with col_b1:
            if st.button("Kosongkan Keranjang", use_container_width=True):
                st.session_state.keranjang = []
                st.rerun()
        with col_b2:
            tampilkan_nota = st.button("Buat & Cetak Nota", type="primary", use_container_width=True)

        if tampilkan_nota:
            waktu_transaksi = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")

            baris_item_html = ""
            for row in st.session_state.keranjang:
                baris_item_html += (
                    "<tr>"
                    "<td style='padding: 4px 0;'>" + row["barang"] + " (" + row["varian"] + ")<br>"
                    "<small>" + str(row["qty"]) + " x Rp " + "{:,}".format(row["harga"]) + "</small></td>"
                    "<td style='text-align: right; vertical-align: bottom;'>Rp " + "{:,}".format(row["subtotal"]) + "</td>"
                    "</tr>"
                )

            nota_html = (
                "<div id='area-nota' style='background:#ffffff; color:#000000; padding:18px; "
                "border:1px dashed #1565c0; border-radius:8px; font-family:monospace; max-width:340px; margin:auto;'>"
                "<div style='text-align:center; border-bottom:1px dashed #000; padding-bottom:8px; margin-bottom:10px;'>"
                "<h3 style='margin:0; font-size:18px;'>NR MART</h3>"
                "<small>Tanggal: " + waktu_transaksi + "</small>"
                "</div>"
                "<table style='width:100%; font-size:13px; border-collapse:collapse;'>"
                + baris_item_html +
                "</table>"
                "<div style='border-top:1px dashed #000; margin-top:10px; padding-top:8px; font-size:13px;'>"
                "<div style='display:flex; justify-content:space-between;'><span>Subtotal:</span><span>Rp " + "{:,}".format(subtotal_barang) + "</span></div>"
                "<div style='display:flex; justify-content:space-between;'><span>Ongkir:</span><span>Rp " + "{:,}".format(ongkir) + "</span></div>"
                "<div style='display:flex; justify-content:space-between; font-weight:bold; font-size:15px; margin-top:4px;'><span>TOTAL:</span><span>Rp " + "{:,}".format(total_akhir) + "</span></div>"
                "<div style='display:flex; justify-content:space-between; margin-top:4px;'><span>Bayar:</span><span>Rp " + "{:,}".format(bayar) + "</span></div>"
                "<div style='display:flex; justify-content:space-between;'><span>Kembali:</span><span>Rp " + "{:,}".format(max(kembali, 0)) + "</span></div>"
                "</div>"
                "<div style='text-align:center; border-top:1px dashed #000; margin-top:12px; padding-top:8px; font-size:12px;'>"
                "Terima kasih telah berbelanja!<br>"
                "<strong>Info & Pemesanan WA: 085704616998</strong>"
                "</div>"
                "<button onclick='window.print()' style='margin-top:14px; width:100%; padding:10px; "
                "background:#1565c0; color:#fff; border:none; border-radius:5px; font-weight:bold; cursor:pointer;'>"
                "Print Nota Sekarang"
                "</button>"
                "</div>"
            )

            components.html(nota_html, height=480, scrolling=True)
    else:
        st.info("Belum ada barang yang dipilih.")
