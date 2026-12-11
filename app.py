import streamlit as st
import pandas as pd
from promix_parser import parse_promix_pdf, format_idr

st.set_page_config(
    page_title="PROMIX PDF Reader",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .main .block-container {max-width: 1180px; padding-top: 2rem; padding-bottom: 3rem;}
    .hero {padding: 1.5rem 1.6rem; border-radius: 18px; background: linear-gradient(120deg,#fff1e9,#fff8f4); border: 1px solid #f3d7c9;}
    .hero h1 {font-size: clamp(2rem,5vw,3.25rem); line-height:1.08; margin:0; color:#282321;}
    .hero p {color:#75645e; margin:.8rem 0 0 0;}
    div[data-testid="stMetric"] {background:#fff; border:1px solid #eee; border-radius:14px; padding:14px;}
    .small-note {color:#777; font-size:.9rem;}
    @media(max-width: 640px) {
      .main .block-container {padding-left:1rem; padding-right:1rem;}
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>PROMIX PDF Reader</h1>
  <p>Upload laporan PROMIX untuk mengekstrak Report Closing dan rekap penjualan per kategori.</p>
</div>
""", unsafe_allow_html=True)

st.write("")
uploaded = st.file_uploader("Upload file PDF PROMIX", type=["pdf"], help="Unggah satu file laporan PDF PROMIX.")
st.caption("Format: PDF • Maksimum mengikuti batas upload aplikasi/hosting.")

if uploaded is None:
    st.info("Silakan upload 1 file PDF terlebih dahulu.")
    st.markdown("<div class='small-note'>PROMIX Reader • Versi pengembangan awal</div>", unsafe_allow_html=True)
    st.stop()

try:
    pdf_bytes = uploaded.getvalue()
    with st.spinner("Membaca dan memproses laporan PROMIX..."):
        result = parse_promix_pdf(pdf_bytes)
except Exception as exc:
    st.error(f"PDF belum dapat diproses: {exc}")
    st.stop()

st.success(f"Laporan **{uploaded.name}** berhasil diproses.")
if result["warnings"]:
    with st.expander("Catatan pemeriksaan hasil ekstraksi", expanded=True):
        for warning in result["warnings"]:
            st.warning(warning)

st.subheader("REPORT CLOSING")
closing = result["closing"]
c1, c2, c3 = st.columns(3)
c1.metric("Sales Gross", format_idr(closing.get("sales_gross")))
c2.metric("Sales Net", format_idr(closing.get("sales_net")))
c3.metric("Porsi Mie", closing.get("porsi_mie") if closing.get("porsi_mie") is not None else "Belum terbaca")
c4, c5, c6 = st.columns(3)
c4.metric("TC", closing.get("tc") if closing.get("tc") is not None else "Belum terbaca")
c5.metric("AC", format_idr(closing.get("ac")))
c6.metric("Outlet", closing.get("outlet") or "Belum terbaca")

st.markdown("#### Review Operasional")
review1 = st.text_input("Review Operasional 1", key="review1", placeholder="Isi review operasional pertama...")
review2 = st.text_input("Review Operasional 2", key="review2", placeholder="Isi review operasional kedua...")
review3 = st.text_input("Review Operasional 3", key="review3", placeholder="Isi review operasional ketiga...")

date_label = closing.get("date_label") or "Tanggal tidak terbaca"
report_text = (
    f"*REPORT CLOSING {closing.get('outlet') or ''}*\n\n"
    f"{date_label}\n"
    f"Sales gross : {format_idr(closing.get('sales_gross'))}\n"
    f"Sales net : {format_idr(closing.get('sales_net'))}\n"
    f"Porsi mie : {closing.get('porsi_mie') if closing.get('porsi_mie') is not None else '-'}\n"
    f"TC : {closing.get('tc') if closing.get('tc') is not None else '-'}\n"
    f"AC : {format_idr(closing.get('ac'))}\n\n"
    "Review Operasional =\n"
    f"1. {review1}\n"
    f"2. {review2}\n"
    f"3. {review3}"
)
st.code(report_text, language=None)

st.divider()
st.subheader("Preview Hasil per Kategori")
st.caption("Angka yang ditampilkan adalah Qty/jumlah item. Total dihitung dari Dine In + Take Away.")

categories = result["categories"]
if not categories:
    st.warning("Belum ada tabel kategori yang berhasil dikenali. Coba periksa apakah PDF memiliki bagian 'Sales By Menu'.")
else:
    for category, rows in categories.items():
        with st.expander(category, expanded=(category == "Mie")):
            df = pd.DataFrame(rows, columns=["Menu", "Dine In", "Take Away"])
            df["Total"] = df["Dine In"] + df["Take Away"]
            st.dataframe(df, use_container_width=True, hide_index=True)
            dine_text = "\n".join(str(int(v)) for v in df["Dine In"])
            take_text = "\n".join(str(int(v)) for v in df["Take Away"])
            total_text = "\n".join(str(int(v)) for v in df["Total"])
            b1, b2, b3 = st.columns(3)
            with b1:
                st.markdown("**Copy Dine In**")
                st.code(dine_text or "-", language=None)
            with b2:
                st.markdown("**Copy Take Away**")
                st.code(take_text or "-", language=None)
            with b3:
                st.markdown("**Copy Total**")
                st.code(total_text or "-", language=None)

st.divider()
st.caption("Periksa kembali hasil ekstraksi sebelum digunakan sebagai laporan resmi. Format PDF PROMIX dapat berubah, sehingga pola pembacaan mungkin perlu disesuaikan.")
