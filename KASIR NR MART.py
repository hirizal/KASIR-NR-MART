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
                st.session_state.order_editor_version += 1
                st.rerun()
    else:
        st.warning("Katalog barang kosong. Tambahkan barang di menu 'Daftar Barang Masuk'.")

    st.divider()

    # Bagian 2 & 3: Kiri = Tabel Order Bisa Diedit Langsung | Kanan = Pembayaran
    kol_tabel, kol_bayar = st.columns([6.3, 3.7])

    with kol_tabel:
        st.markdown('<div class="section-caption">2. Daftar Order (Edit QTY / Harga di Tabel)</div>', unsafe_allow_html=True)
        if st.session_state.order_list:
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
                    for idx, it in enumerate(st.session_state.order_list)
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
                key=f"editor_order_{st.session_state.order_editor_version}",
            )

            # Sinkronisasi perubahan QTY dan Harga sesuai aturan:
            # - Jika QTY diedit -> Harga otomatis ikut berubah (harga_satuan * qty_baru)
            # - Jika Harga diedit -> QTY tetap tidak berubah
            order_baru = []
            ada_perubahan = False
            for idx_row, row in edited_df.iterrows():
                kode_plu = str(row.get("Kode PLU") or "").strip()
                if not kode_plu:
                    ada_perubahan = True
                    continue

                item_lama = st.session_state.order_list[idx_row] if idx_row < len(st.session_state.order_list) else None
                nama_brg = str(row.get("Nama Barang") or (item_lama["Nama Barang"] if item_lama else kode_plu))

                stok_max = int(st.session_state.katalog.get(kode_plu, {}).get("display", 999999))
                qty_lama = int(item_lama["QTY"]) if item_lama else 1
                harga_lama = int(item_lama["Harga"]) if item_lama else int(row.get("Harga") or 0)
                harga_satuan_lama = (harga_lama / qty_lama) if qty_lama > 0 else float(row.get("Harga") or 0)

                qty_edit = int(row.get("QTY") or 1)
                qty_edit = max(1, min(qty_edit, max(1, stok_max)))
                harga_edit = int(row.get("Harga") or 0)

                qty_berubah = qty_edit != qty_lama
                harga_berubah = harga_edit != harga_lama

                if qty_berubah and not harga_berubah:
                    # QTY diubah -> otomatis Harga berubah sesuai jumlah QTY baru
                    qty_final = qty_edit
                    harga_final = int(round(harga_satuan_lama * qty_final))
                    ada_perubahan = True
                elif harga_berubah and not qty_berubah:
                    # Harga diubah -> QTY tetap tidak berubah
                    qty_final = qty_lama
                    harga_final = harga_edit
                    ada_perubahan = True
                elif qty_berubah and harga_berubah:
                    qty_final = qty_edit
                    harga_final = harga_edit
                    ada_perubahan = True
                else:
                    qty_final = qty_lama
                    harga_final = harga_lama

                subtotal_final = qty_final * harga_final
                order_baru.append(
                    {
                        "Kode PLU": kode_plu,
                        "Nama Barang": nama_brg,
                        "QTY": qty_final,
                        "Harga": harga_final,
                        "Subtotal": subtotal_final,
                    }
                )

            if len(order_baru) != len(st.session_state.order_list):
                ada_perubahan = True

            if ada_perubahan:
                st.session_state.order_list = order_baru
                st.session_state.order_editor_version += 1
                st.rerun()
        else:
            st.info("Belum ada item di daftar order. Pilih barang di atas lalu klik **+ Tambah**.")

    total_belanja = sum(item["Subtotal"] for item in st.session_state.order_list)

    with kol_bayar:
        st.markdown('<div class="section-caption">3. Pembayaran</div>', unsafe_allow_html=True)
        st.metric("TOTAL BELANJA", f"Rp {total_belanja:,.0f}")
        uang_tunai = st.number_input("Uang Tunai (Rp)", min_value=0, value=0, step=5000)
        uang_kembali = uang_tunai - total_belanja
        st.metric("UANG KEMBALI", f"Rp {uang_kembali:,.0f}")

        b1, b2 = st.columns(2)
        with b1:
            if st.button("Reset Order", use_container_width=True):
                st.session_state.order_list = []
                st.session_state.order_editor_version += 1
                st.rerun()
        with b2:
            if st.button("Bayar & Simpan", use_container_width=True, type="primary"):
                if not st.session_state.order_list:
                    st.warning("Daftar order masih kosong.")
                elif uang_tunai < total_belanja:
                    st.error("Uang tunai kurang dari total belanja.")
                else:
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
                        st.session_state.order_editor_version += 1
                        st.rerun()

# ==========================================
# 2. STOK PENYIMPANAN (WAREHOUSE & DISPLAY)
# ==========================================
elif menu == "Stok Penyimpanan":
    st.markdown(f"#### 📦 Stok Penyimpanan — {nama_toko_aktif}")
    st.caption("Stok **Display** dipakai untuk penjualan di kasir; stok **Warehouse** adalah stok gudang utama.")

    if st.session_state.katalog:
        rows_stok = []
        for kode, info in st.session_state.katalog.items():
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
        plu_list = list(st.session_state.katalog.keys())
        plu_pilih = st.selectbox(
            "Pilih Barang",
            options=plu_list,
            format_func=lambda k: (
                f"{k} - {st.session_state.katalog[k]['nama']} "
                f"[WH: {st.session_state.katalog[k]['warehouse']} | "
                f"Display: {st.session_state.katalog[k]['display']}]"
            ),
        )
        info_pilih = st.session_state.katalog[plu_pilih]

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
                            st.success(f"Dipindahkan {jml_pindah} unit ke Display.")
                            st.rerun()
                    else:
                        if jml_pindah > disp_now:
                            st.error("Stok Display tidak cukup.")
                        else:
                            info_pilih["display"] = disp_now - int(jml_pindah)
                            info_pilih["warehouse"] = wh_now + int(jml_pindah)
                            st.success(f"Dipindahkan {jml_pindah} unit ke Warehouse.")
                            st.rerun()

        with tab_hapus_stok:
            st.caption("Menghapus barang akan menghilangkannya dari katalog maupun stok penyimpanan.")
            if st.button("🗑️ Hapus Barang Terpilih", use_container_width=True):
                del st.session_state.katalog[plu_pilih]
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
            kode_baru = c1.text_input("Kode PLU", placeholder="PLU006")
            nama_baru = c2.text_input("Nama Barang", placeholder="Sabun Mandi")
            harga_baru = c3.number_input("Harga (Rp)", min_value=0, step=500)
            wh_baru = c4.number_input("Stok WH", min_value=0, value=10, step=1)
            disp_baru = c5.number_input("Stok Display", min_value=0, value=5, step=1)

            simpan_barang = st.form_submit_button("Simpan Barang", use_container_width=True)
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
                    st.success(f"Barang '{nama_bersih}' ({kode_bersih}) berhasil disimpan.")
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
                    "Warehouse": v.get("warehouse", 0),
                    "Display": v.get("display", 0),
                    "Status Display": status_stok_display(int(v.get("display", 0))),
                }
                for k, v in st.session_state.katalog.items()
            ]
        )
        st.dataframe(df_katalog, use_container_width=True, hide_index=True, height=175)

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
        e1, e2, e3, e4, e5 = st.columns([1.8, 2.6, 2.0, 1.8, 1.8])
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
                    st.success(f"Barang '{kode_update}' berhasil diperbarui.")
                    st.rerun()

        with act_hapus:
            if st.button("🗑️ Hapus Barang", use_container_width=True):
                del st.session_state.katalog[pilihan_plu]
                if st.session_state.get("selected_plu") == pilihan_plu:
                    sisa = list(st.session_state.katalog.keys())
                    st.session_state.selected_plu = sisa[0] if sisa else None
                st.success(f"Barang '{pilihan_plu}' berhasil dihapus.")
                st.rerun()
    else:
        st.info("Katalog barang masih kosong. Silakan tambah barang baru di atas.")

# ==========================================
# 4. RIWAYAT TRANSAKSI (DENGAN SARANA HAPUS)
# ==========================================
elif menu == "Riwayat Transaksi":
    st.markdown(f"#### 📜 Riwayat Transaksi — {nama_toko_aktif}")
    if st.session_state.riwayat_transaksi:
        df_riwayat = pd.DataFrame(st.session_state.riwayat_transaksi)
        st.dataframe(df_riwayat, use_container_width=True, hide_index=True, height=200)
        st.metric("Total Omzet Tercatat", f"Rp {df_riwayat['Total'].sum():,.0f}")

        st.divider()
        st.markdown("##### Hapus Riwayat Transaksi")
        hr1, hr2, hr3 = st.columns([4.2, 2.9, 2.9])
        with hr1:
            opsi_hapus_trx = [
                f"#{idx + 1} - {r['No. Pesanan']} ({r['Tanggal & Waktu']}) - Rp {r['Total']:,.0f}"
                for idx, r in enumerate(st.session_state.riwayat_transaksi)
            ]
            trx_terpilih = st.selectbox("Pilih Transaksi", opsi_hapus_trx, label_visibility="collapsed")
        with hr2:
            if st.button("🗑️ Hapus Transaksi Terpilih", use_container_width=True):
                idx_hapus = opsi_hapus_trx.index(trx_terpilih)
                st.session_state.riwayat_transaksi.pop(idx_hapus)
                st.success("Transaksi terpilih berhasil dihapus.")
                st.rerun()
        with hr3:
            if st.button("🧹 Hapus Semua Riwayat", use_container_width=True):
                st.session_state.riwayat_transaksi = []
                st.session_state.nota_terakhir = None
                st.success("Seluruh riwayat transaksi telah dihapus.")
                st.rerun()
    else:
        st.info("Belum ada transaksi yang tersimpan.")

# ==========================================
# 5. DAFTAR PELANGGAN (DENGAN SARANA HAPUS)
# ==========================================
elif menu == "Daftar Pelanggan":
    st.markdown(f"#### 👥 Daftar Pelanggan — {nama_toko_aktif}")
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
            height=185,
        )

        st.markdown("##### Hapus Pelanggan")
        hp_c1, hp_c2 = st.columns([4.2, 2.8])
        with hp_c1:
            opsi_plg = [
                f"{p['ID']} - {p['Nama']} ({p['No. HP']})"
                for p in st.session_state.daftar_pelanggan
            ]
            plg_hapus = st.selectbox("Pilih Pelanggan", opsi_plg, label_visibility="collapsed")
        with hp_c2:
            if st.button("🗑️ Hapus Pelanggan", use_container_width=True):
                idx_plg = opsi_plg.index(plg_hapus)
                st.session_state.daftar_pelanggan.pop(idx_plg)
                st.success("Data pelanggan berhasil dihapus.")
                st.rerun()
    else:
        st.info("Daftar pelanggan masih kosong.")
