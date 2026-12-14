import math

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import udara_core as core


st.set_page_config(
    page_title="UDARA-AWAS Jakarta",
    page_icon="◉",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :header {visibility: hidden;}
    .block-container {padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1500px;}
    [data-testid="stSidebar"] {background: #0B1424; border-right: 1px solid #1B2940;}
    [data-testid="stMetric"] {background: #111D30; border: 1px solid #263650; border-radius: 14px; padding: 14px;}
    [data-testid="stMetricLabel"] {color: #9FB0C7;}
    [data-testid="stMetricValue"] {color: #F2F6FC;}
    .hero-card {background: linear-gradient(135deg, #111D31 0%, #0D1728 100%);
      border: 1px solid #263650; border-radius: 18px; padding: 22px 24px;}
    .insight-card {background: #101B2D; border-left: 3px solid #7C83FD;
      border-radius: 10px; padding: 14px 16px; margin-bottom: 10px;}
    .small-muted {color:#96A7BE; font-size: 0.9rem;}
    .status-dot {display:inline-block; width:9px; height:9px; border-radius:50%; margin-right:8px;}
    .stTabs [data-baseweb="tab"] {background:#101B2D; border-radius:8px; margin-right:6px;}
    [data-testid="stMain"] {min-width:0;}
    [data-testid="stMain"] * {overflow-wrap:anywhere;}
    [data-testid="stDataFrame"], [data-testid="stTable"] {max-width:100%; overflow-x:auto;}
    @media (max-width: 700px) {
      .block-container {padding-left: .8rem; padding-right: .8rem;}
      .hero-card {padding: 16px;}
      [data-testid="stMetric"] {padding: 10px;}
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data():
    city = core.prepare_city()
    stations = core.prepare_stations()
    station_summary = core.load_csv("station_summary.csv")
    lag = core.load_csv("lag_corr.csv")
    eval_model = pd.DataFrame(core.load_json("model_eval_summary.json"))
    return city, stations, station_summary, lag, eval_model


city, stations, station_summary, lag, eval_model = load_data()
audit = core.load_json("audit_summary.json")
model = core.load_json("model_logreg.json")

if city.empty:
    st.error("Artefak city_daily_analyzed.csv tidak dapat dimuat. Periksa file pada data/processed.")
    st.stop()

with st.sidebar:
    st.markdown("## UDARA-AWAS")
    st.caption("Jakarta Environmental Intelligence")
    page = st.radio(
        "Navigasi",
        ["Ringkasan", "Tren & Musim", "Analisis Stasiun", "Cuaca & Klaster",
         "Simulator Risiko t+1", "Data & Metode"],
        label_visibility="collapsed",
        key="navigation",
    )
    st.markdown("---")
    st.markdown("#### Filter aktif")
    min_date = city["tanggal"].min().date()
    max_date = city["tanggal"].max().date()
    date_range = st.date_input("Rentang tanggal", (min_date, max_date),
                               min_value=min_date, max_value=max_date)
    station_options = ["Semua"] + sorted([x for x in stations["kode_stasiun"].dropna().unique()])
    selected_station = st.selectbox("Stasiun", station_options,
                                    help="Saat dipilih, ringkasan, tren, cuaca, dan analisis stasiun memakai observasi stasiun tersebut.")
    categories = sorted(city["kategori"].dropna().unique())
    selected_categories = st.multiselect("Kategori ISPU", categories, default=[])
    season_options = sorted(city["musim"].dropna().unique()) if "musim" in city else []
    selected_seasons = st.multiselect("Musim", season_options, default=[])
    if st.button("Reset filter", width="stretch"):
        st.session_state.clear()
        st.rerun()


if isinstance(date_range, tuple) and len(date_range) == 2:
    selected_range = date_range
else:
    selected_range = (min_date, max_date)

season_lookup = city[["tanggal", "musim"]].dropna(subset=["tanggal"]).drop_duplicates("tanggal")
station_records = stations.merge(season_lookup, on="tanggal", how="left")
filtered_stations_all = core.apply_filters(
    station_records,
    date_range=selected_range,
    station="Semua",
    categories=selected_categories or None,
    seasons=selected_seasons or None,
)
filtered_stations = core.apply_filters(
    filtered_stations_all,
    station=selected_station,
)
filtered_city = core.apply_filters(
    city,
    date_range=selected_range,
    categories=selected_categories or None,
    seasons=selected_seasons or None,
)
if selected_station != "Semua":
    station_view = filtered_stations.rename(columns={"kode_stasiun": "stasiun_tertinggi"})
    city_context = city[["tanggal", "cluster"]].drop_duplicates("tanggal") if "cluster" in city else None
    if city_context is not None:
        station_view = station_view.merge(city_context, on="tanggal", how="left")
    station_view["risk"] = (station_view["max_ispu"] > core.RISK_THRESHOLD).astype(float)
    filtered_city = station_view
filtered_station_summary = core.summarize_stations(
    filtered_stations,
    comparison_records=filtered_stations_all,
)
filtered_station_summary_all = core.summarize_stations(
    filtered_stations_all,
    comparison_records=filtered_stations_all,
)


def insight_box(title, detail):
    st.markdown(
        f"<div class='insight-card'><b>{title}</b><br>"
        f"<span class='small-muted'>{detail}</span></div>",
        unsafe_allow_html=True,
    )


def empty_state():
    st.warning("Tidak ada observasi untuk kombinasi filter saat ini.")


def data_source_note(text="Sumber: artefak data/processed"):
    st.caption(text)


selected_series_source = (
    "station_daily.csv · nilai ISPU stasiun yang dipilih"
    if selected_station != "Semua"
    else "city_daily_analyzed.csv · agregat harian kota"
)


st.markdown(
    f"<div style='color:#96A7BE;font-size:.85rem;'>PERIODE HISTORIS "
    f"{pd.Timestamp(selected_range[0]).strftime('%d %b %Y')} — "
    f"{pd.Timestamp(selected_range[1]).strftime('%d %b %Y')}</div>",
    unsafe_allow_html=True,
)


if page == "Ringkasan":
    st.markdown(
        "# UDARA-AWAS Jakarta: Analisis Pola Risiko Kualitas Udara "
        "dan Prototipe Peringatan Dini Berbasis Data ISPU 2021–2023"
    )
    st.markdown("**Rafa Jaya** · Ketua Tim: Rahmad Tegar Yurianto · **SMKN 2 Klaten** · Subtema Lingkungan")
    st.markdown(
        "### Permasalahan & urgensi\n"
        "Lonjakan ISPU di atas 100 masuk kategori Tidak Sehat dan perlu menjadi perhatian kesehatan "
        "serta lingkungan. Analisis ini menelaah data historis, bukan kondisi udara saat ini; "
        "keputusan perlindungan masyarakat harus mengikuti pengukuran dan imbauan resmi."
    )
    with st.expander("Pertanyaan analisis yang dijawab dashboard", expanded=True):
        st.markdown(
            "1. Bagaimana pola temporal dan perbedaan risiko ISPU antara musim hujan dan kemarau?\n"
            "2. Bagaimana distribusi ISPU dan proporsi hari berisiko berbeda di lima stasiun DKI1–DKI5?\n"
            "3. Bagaimana asosiasi statistik variabel meteorologi dengan ISPU pada lag 0–3 hari, "
            "dan bagaimana profil cluster K-Means secara deskriptif?\n"
            "4. Seberapa jauh model pada artefak dapat menyimulasikan risiko hari berikutnya (t+1), "
            "dan apa batasan penggunaannya?"
        )
    st.caption(
        "Panduan cepat: atur rentang tanggal untuk membatasi tahun, lalu pilih musim, stasiun, "
        "atau kategori pada sidebar. Ringkasan, tren, dan plot terkait mengikuti filter tersebut."
    )

    kpi = core.kpis(filtered_city)
    latest = filtered_city.sort_values("tanggal").dropna(subset=["max_ispu"]).tail(1)
    if latest.empty:
        empty_state()
    else:
        row = latest.iloc[0]
        status = core.status_label(row["max_ispu"])
        color = core.category_color(row["kategori"])
        c1, c2, c3, c4 = st.columns([1.35, 1, 1, 1])
        with c1:
            st.markdown(
                f"<div class='hero-card'><span class='small-muted'>Observasi terakhir dalam filter</span>"
                f"<div style='font-size:3.2rem;font-weight:750;line-height:1.1;'>{row['max_ispu']:.0f}</div>"
                f"<div style='margin-top:8px;font-size:1.15rem;'>"
                f"<span class='status-dot' style='background:{color}'></span><b>{status}</b></div>"
                f"<div class='small-muted'>{row['tanggal'].strftime('%d %B %Y')} · "
                f"Parameter kritis: {row['parameter_kritis']}</div></div>",
                unsafe_allow_html=True,
            )
        with c2:
            st.metric("Rata-rata ISPU", f"{kpi['mean']:.1f}" if kpi["mean"] is not None else "Data tidak tersedia")
        with c3:
            st.metric("Hari berisiko", f"{kpi['risk_pct']:.1f}%" if kpi["risk_pct"] is not None else "Data tidak tersedia")
        with c4:
            st.metric("Observasi valid", f"{kpi['observations']:,}".replace(",", "."))

    st.markdown("### Highlight")
    h1, h2 = st.columns([1.6, 1])
    with h1:
        for insight in core.get_insights(filtered_city, filtered_station_summary_all):
            st.markdown(
                f"<div class='insight-card'><b>{insight['title']}</b><br>"
                f"<span class='small-muted'>{insight['text']}</span></div>",
                unsafe_allow_html=True,
            )
    with h2:
        if not filtered_city.empty:
            counts = filtered_city["kategori"].value_counts()
            fig = px.pie(names=counts.index, values=counts.values, hole=.68,
                         color=counts.index,
                         color_discrete_map={k: core.category_color(k) for k in counts.index})
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=250, margin=dict(t=20,b=20,l=20,r=20),
                              legend=dict(orientation="h"))
            fig.update_traces(textposition="inside", textinfo="percent")
            st.plotly_chart(fig, width="stretch")

    if not filtered_city.empty:
        st.markdown("### Tren ISPU harian")
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=filtered_city["tanggal"], y=filtered_city["max_ispu"],
            mode="lines", line=dict(color="#7C83FD", width=2),
            fill="tozeroy", fillcolor="rgba(124,131,253,.12)",
            name="ISPU",
        ))
        fig.add_hline(y=100, line_dash="dot", line_color="#FB7185",
                      annotation_text="Ambang risiko 100", annotation_position="bottom right")
        fig.update_layout(template="plotly_dark", height=330,
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          margin=dict(t=20,b=30,l=20,r=20), hovermode="x unified",
                          xaxis_title="Tanggal", yaxis_title="ISPU")
        st.plotly_chart(fig, width="stretch")
        data_source_note(f"Sumber: {selected_series_source} · Angka mengikuti filter aktif")
    st.caption("Filter stasiun mengubah seri menjadi observasi stasiun terpilih; tanpa pilihan stasiun, ringkasan menggunakan seri harian kota.")
    if not station_summary.empty:
        dki4 = station_summary.loc[station_summary["kode_stasiun"] == "DKI4"]
        if not dki4.empty:
            row = dki4.iloc[0]
            st.markdown("### Rekomendasi berbasis temuan")
            r1, r2 = st.columns(2)
            with r1:
                st.markdown(
                    f"**Prioritaskan validasi cakupan pemantauan DKI4.** DKI4 tercatat sebagai stasiun "
                    f"tertinggi pada {row['porsi_tertinggi_5st_pct']:.2f}% hari-stasiun lima stasiun "
                    f"(n valid DKI4: {int(row['n_valid_5st'])}; periode analisis penuh). "
                    "Tinjau kelengkapan dan konsistensi observasi sebelum menarik kesimpulan spasial."
                )
            with r2:
                st.markdown(
                    f"**Siapkan komunikasi risiko yang mengacu pada informasi resmi.** Di DKI4, "
                    f"{row['pct_hari_berisiko']:.2f}% observasi valid melampaui ISPU 100. "
                    "Saat melewati ambang ini, arahkan masyarakat ke panduan dan pembaruan resmi; "
                    "angka historis ini bukan peringatan untuk kondisi saat ini."
                )
    st.markdown(
        f"**Sumber dataset:** [Satu Data Provinsi DKI Jakarta](https://data.jakarta.go.id/) dan "
        f"[Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api). "
        f"Periode 1 Jan 2021–30 Nov 2023; {len(city):,} hari kalender, "
        f"{int(city['max_ispu'].notna().sum()):,} hari dengan ISPU valid; "
        f"{len(stations):,} baris stasiun dari DKI1–DKI5.".replace(",", ".")
    )


elif page == "Tren & Musim":
    st.markdown("# Tren & pola musiman")
    if filtered_city.empty:
        empty_state()
    else:
        tab1, tab2, tab3 = st.tabs(["Hariana", "Musim", "Parameter"])
        with tab1:
            weekly = filtered_city.set_index("tanggal")["max_ispu"].resample("W").mean().dropna()
            fig = px.area(x=weekly.index, y=weekly.values,
                          labels={"x": "Tanggal", "y": "ISPU mingguan"}, title="Rata-rata ISPU mingguan")
            fig.update_traces(line_color="#22D3EE", fillcolor="rgba(34,211,238,.12)")
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=380)
            st.plotly_chart(fig, width="stretch")
            if not weekly.empty:
                peak_week = weekly.idxmax()
                insight_box(
                    "Insight tren",
                    f"Rata-rata mingguan tertinggi pada {peak_week:%d %b %Y} sebesar {weekly.max():.1f} ISPU "
                    f"dari {len(weekly)} pekan teramati dalam filter.",
                )
        with tab2:
            if "musim" in filtered_city:
                comp = filtered_city.dropna(subset=["max_ispu"]).groupby("musim")["max_ispu"].agg(["mean","median","count"]).reset_index()
                fig = px.bar(comp, x="musim", y="mean", color="musim",
                             labels={"mean": "Rata-rata ISPU", "musim": "Musim"},
                             title="Perbandingan rata-rata ISPU berdasarkan musim")
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                                  plot_bgcolor="rgba(0,0,0,0)", height=380, showlegend=False)
                st.plotly_chart(fig, width="stretch")
                st.dataframe(comp.rename(columns={"mean":"Rata-rata","median":"Median","count":"Observasi"}),
                             width="stretch", hide_index=True)
                if len(comp) >= 2:
                    high = comp.loc[comp["mean"].idxmax()]
                    low = comp.loc[comp["mean"].idxmin()]
                    insight_box(
                        "Perbandingan musim dalam filter",
                        f"Rerata tertinggi {high['musim']} ({high['mean']:.1f}); "
                        f"terendah {low['musim']} ({low['mean']:.1f}). Ini deskripsi data teramati, bukan bukti sebab-akibat.",
                    )
                elif len(comp) == 1:
                    only = comp.iloc[0]
                    insight_box(
                        "Cakupan musim",
                        f"Filter aktif hanya mencakup {only['musim']} "
                        f"(rerata {only['mean']:.1f} ISPU; n={int(only['count'])}); "
                        "perbandingan antarmusim tidak dapat dibuat dari filter ini.",
                    )
        with tab3:
            params = [c for c in ["pm10","pm25","so2","co","o3","no2"] if c in filtered_city]
            plot_df = filtered_city.set_index("tanggal")[params].resample("ME").mean()
            fig = go.Figure()
            for col in params:
                fig.add_trace(go.Scatter(x=plot_df.index, y=plot_df[col], mode="lines", name=col.upper()))
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=380,
                              xaxis_title="Bulan", yaxis_title="Nilai indeks ISPU (parameter polutan)")
            st.plotly_chart(fig, width="stretch")
            if params:
                means = filtered_city[params].mean(numeric_only=True).dropna()
                if not means.empty:
                    dominant = means.idxmax()
                    insight_box(
                        "Rerata parameter",
                        f"Di antara kolom parameter yang tersedia, rerata numerik tertinggi adalah "
                        f"{dominant.upper()} ({means[dominant]:.1f}); satuan mengikuti sumber data.",
                    )
        data_source_note(f"Sumber: {selected_series_source} · Resampling mengikuti cakupan filter")


elif page == "Analisis Stasiun":
    st.markdown("# Intelijen stasiun")
    if not filtered_stations.empty:
        station_focus = (
            f"Stasiun yang dipilih: {selected_station}. Ringkasan persentase hari tertinggi tetap "
            "dibandingkan dengan seluruh stasiun yang lolos filter lainnya."
            if selected_station != "Semua"
            else "Semua stasiun ditampilkan dalam cakupan filter aktif."
        )
        st.caption(station_focus)
        c1, c2 = st.columns([1.35, 1])
        with c1:
            fig = px.box(filtered_stations, x="kode_stasiun", y="max_ispu",
                         color="kode_stasiun", labels={"kode_stasiun":"Stasiun","max_ispu":"ISPU"},
                         title="Distribusi ISPU antarstasiun")
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=390, showlegend=False)
            st.plotly_chart(fig, width="stretch")
        with c2:
            if not filtered_station_summary.empty:
                fig = px.bar(filtered_station_summary.sort_values("pct_hari_berisiko"),
                             x="pct_hari_berisiko", y="kode_stasiun", orientation="h",
                             text="pct_hari_berisiko",
                             labels={"pct_hari_berisiko":"Hari berisiko (%)","kode_stasiun":"Stasiun"},
                             title="Persentase hari berisiko")
                fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside",
                                  marker_color="#FB7185")
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                                  plot_bgcolor="rgba(0,0,0,0)", height=390)
                st.plotly_chart(fig, width="stretch")
        st.markdown("### Ringkasan lima stasiun")
        st.dataframe(filtered_station_summary, width="stretch", hide_index=True)
        data_source_note("Sumber: station_daily.csv · ringkasan mengikuti cakupan filter; ties maksimum dibagi merata antarstasiun.")
        if not filtered_station_summary.empty:
            dki4 = filtered_station_summary[filtered_station_summary["kode_stasiun"] == "DKI4"]
            if not dki4.empty:
                dki4row = dki4.iloc[0]
                share_text = (
                    f" Menjadi tertinggi pada {dki4row['porsi_tertinggi_5st_pct']:.2f}% hari kota dalam filter."
                    if "porsi_tertinggi_5st_pct" in dki4row and pd.notna(dki4row.get("porsi_tertinggi_5st_pct"))
                    else ""
                )
                insight_box(
                    "Konteks DKI4 — Lubang Buaya",
                    f"Median ISPU {dki4row['median_ispu']:.1f}; {dki4row['pct_hari_berisiko']:.2f}% "
                    f"dari {int(dki4row['n_valid_5st'])} observasi valid melampaui ISPU 100.{share_text} "
                    "Angka ini tidak berarti stasiun selalu memiliki kualitas udara terburuk.",
                )
            highest_risk = filtered_station_summary.sort_values("pct_hari_berisiko", ascending=False).iloc[0]
            insight_box(
                "Perbandingan stasiun",
                f"{highest_risk['kode_stasiun']} memiliki proporsi tertinggi observasi berisiko "
                f"({highest_risk['pct_hari_berisiko']:.2f}%) pada filter aktif.",
            )
    else:
        empty_state()


elif page == "Cuaca & Klaster":
    st.markdown("# Hubungan cuaca & segmentasi")
    tab1, tab2, tab3 = st.tabs(["Korelasi lag", "Cuaca vs ISPU", "Klaster"])
    with tab1:
        if lag.empty:
            st.info("Artefak lag_corr.csv tidak tersedia.")
        else:
            fig = px.line(lag, x="lag", y="rho", color="variabel",
                          markers=True, error_y=(lag["ci_high"] - lag["rho"]),
                          error_y_minus=(lag["rho"] - lag["ci_low"]),
                          labels={"lag":"Lag (hari)","rho":"Koefisien korelasi","variabel":"Variabel"},
                          title="Korelasi cuaca terhadap ISPU pada lag 0–3 hari")
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=400)
            fig.add_hline(y=0, line_dash="dot", line_color="#64748B")
            st.plotly_chart(fig, width="stretch")
            peak = lag.loc[lag["rho"].abs().idxmax()]
            insight_box(
                "Insight korelasi",
                f"Asosiasi absolut terbesar pada artefak lag adalah {peak['variabel']} lag {int(peak['lag'])} "
                f"dengan rho={peak['rho']:.3f} (CI 95% {peak['ci_low']:.3f} hingga {peak['ci_high']:.3f}). "
                "Asosiasi bukan bukti sebab-akibat.",
            )
    with tab2:
        if not filtered_city.empty:
            xvar = st.selectbox("Variabel cuaca", ["temp_mean","rh_mean","precip_sum","wind_speed_mean"],
                                format_func=lambda x: x.replace("_"," ").title())
            fig = px.scatter(filtered_city.dropna(subset=[xvar,"max_ispu"]),
                             x=xvar, y="max_ispu", color="musim",
                             hover_data=["tanggal","kategori","parameter_kritis"],
                             labels={xvar:xvar.replace("_"," ").title(),"max_ispu":"ISPU"},
                             title=f"{xvar.replace('_',' ').title()} vs ISPU")
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=400)
            st.plotly_chart(fig, width="stretch")
            valid_scatter = filtered_city.dropna(subset=[xvar, "max_ispu"])
            if len(valid_scatter) > 1:
                rho = valid_scatter[[xvar, "max_ispu"]].corr(method="spearman").iloc[0, 1]
                insight_box(
                    "Asosiasi pada filter",
                    f"Korelasi Spearman {xvar.replace('_',' ')}–ISPU = {rho:.3f} "
                    f"(n={len(valid_scatter)} pasangan). Bukan bukti sebab-akibat.",
                )
    with tab3:
        if not filtered_city.empty and "cluster" in filtered_city:
            st.caption(
                "Cluster berasal dari seri kota dan dipetakan menurut tanggal; "
                "saat stasiun dipilih, label cluster tidak dihitung ulang khusus stasiun."
            )
            fig = px.scatter(filtered_city.dropna(subset=["temp_mean","max_ispu","cluster"]),
                             x="temp_mean", y="max_ispu", color="cluster",
                             hover_data=["tanggal","musim","kategori"],
                             labels={"temp_mean":"Suhu rata-rata (°C)","max_ispu":"ISPU","cluster":"Cluster"},
                             title="Segmentasi deskriptif K-Means")
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=400)
            st.plotly_chart(fig, width="stretch")
            st.caption("Cluster adalah segmentasi deskriptif, bukan kategori kualitas udara resmi.")
            cluster_profile = filtered_city.groupby("cluster")["max_ispu"].agg(["mean", "count"]).sort_values("mean")
            if not cluster_profile.empty:
                lowest, highest = cluster_profile.iloc[0], cluster_profile.iloc[-1]
                low_cluster = cluster_profile.index[0]
                high_cluster = cluster_profile.index[-1]
                low_cluster = int(low_cluster) if float(low_cluster).is_integer() else low_cluster
                high_cluster = int(high_cluster) if float(high_cluster).is_integer() else high_cluster
                insight_box(
                    "Profil cluster",
                    f"Rerata ISPU terendah pada cluster {low_cluster} "
                    f"({lowest['mean']:.1f}; n={int(lowest['count'])}); tertinggi pada cluster "
                    f"{high_cluster} ({highest['mean']:.1f}; n={int(highest['count'])}).",
                )
    data_source_note(f"Sumber: {selected_series_source} dan lag_corr.csv")
    st.caption("Lag correlation merupakan artefak analisis periode penuh dan tidak dihitung ulang mengikuti filter tanggal.")


elif page == "Simulator Risiko t+1":
    st.markdown("# Simulator risiko t+1")
    st.warning("Prototipe edukatif. Bukan pengukuran aktual atau peringatan resmi pemerintah.")
    if not model:
        st.info("Artefak model_logreg.json tidak tersedia.")
    else:
        presets = model.get("presets", {})
        preset_name = st.selectbox("Preset skenario", ["Kustom"] + list(presets.keys()))
        preset = presets.get(preset_name, {})
        latest = city.sort_values("tanggal").tail(1).iloc[0]

        c1, c2 = st.columns(2)
        with c1:
            ispu_t = st.number_input("ISPU hari t", 44.0, 287.0,
                                     float(preset.get("ispu_t", latest["max_ispu"])),
                                     key=f"ispu_t_{preset_name}")
            ispu_lag1 = st.number_input("ISPU hari t-1", 44.0, 287.0,
                                        float(preset.get("ispu_lag1", latest["max_ispu"])),
                                        key=f"ispu_lag1_{preset_name}")
            ispu_lag2 = st.number_input("ISPU hari t-2", 44.0, 287.0,
                                        float(preset.get("ispu_lag2", latest["max_ispu"])),
                                        key=f"ispu_lag2_{preset_name}")
            roll7 = st.number_input("Rata-rata rolling 7 hari", 51.0, 177.0,
                                    float(preset.get("ispu_roll7", latest["max_ispu"])),
                                    key=f"ispu_roll7_{preset_name}")
            bulan = st.slider("Bulan target t+1", 1, 12, int(preset.get("bulan_t1", 7)),
                              key=f"bulan_{preset_name}")
        with c2:
            temp = st.number_input("Suhu rata-rata (°C)", 23.858, 30.0,
                                   float(preset.get("temp_mean", latest["temp_mean"])),
                                   key=f"temp_{preset_name}")
            rh = st.number_input("Kelembapan rata-rata (%)", 51.167, 94.292,
                                 float(preset.get("rh_mean", latest["rh_mean"])),
                                 key=f"rh_{preset_name}")
            rain = st.number_input("Curah hujan (mm)", 0.0, 96.7,
                                   float(preset.get("precip_sum", latest["precip_sum"])),
                                   key=f"rain_{preset_name}")
            wind = st.number_input("Kecepatan angin", 2.904, 14.917,
                                   float(preset.get("wind_speed_mean", latest["wind_speed_mean"])),
                                   key=f"wind_{preset_name}")
            wind_dir = st.number_input("Arah angin (derajat)", 0.0, 360.0,
                                       float(preset.get("wind_dir_deg", latest["wind_dir_deg"])),
                                       key=f"wind_dir_{preset_name}")
            rainy_default = bool(int(latest["is_rainy"]))
            season_prefix = {"Kemarau": "Kemarau", "Hujan": "Hujan"}.get(preset_name)
            if season_prefix and "musim" in city:
                seasonal_flags = pd.to_numeric(
                    city.loc[city["musim"].str.startswith(season_prefix), "is_rainy"],
                    errors="coerce",
                ).dropna()
                if not seasonal_flags.empty:
                    rainy_default = bool(int(seasonal_flags.mode().iloc[0]))
            is_rainy = st.checkbox(
                "Indikator hujan (fitur biner model)",
                value=rainy_default,
                key=f"rainy_{preset_name}",
                help="Untuk preset musim, nilai awal mengikuti modus historis is_rainy pada musim tersebut. Fitur ini tidak disimpulkan dari curah hujan.",
            )
            weekend = st.checkbox("Hari target t+1 adalah akhir pekan", value=False,
                                  key=f"weekend_{preset_name}")

        wind_u = -wind * math.sin(math.radians(wind_dir))
        wind_v = -wind * math.cos(math.radians(wind_dir))
        bulan_sin = math.sin(2 * math.pi * bulan / 12)
        bulan_cos = math.cos(2 * math.pi * bulan / 12)
        values = {
            "ispu_t": ispu_t,
            "ispu_lag1": ispu_lag1,
            "ispu_lag2": ispu_lag2,
            "ispu_roll7": roll7,
            "risk_t": 1 if ispu_t > 100 else 0,
            "bulan_sin": bulan_sin,
            "bulan_cos": bulan_cos,
            "is_weekend_t1": int(weekend),
            "temp_mean": temp,
            "rh_mean": rh,
            "precip_sum": rain,
            "is_rainy": int(is_rainy),
            "wind_speed_mean": wind,
            "wind_u": wind_u,
            "wind_v": wind_v,
        }
        probability = core.predict_risk(values)
        threshold = float(model.get("threshold", 0.35))
        if probability is not None:
            label = "Berisiko" if probability >= threshold else "Belum terindikasi berisiko"
            c1, c2 = st.columns([1, 2])
            with c1:
                st.metric("Probabilitas risiko", f"{probability:.1%}")
                st.metric("Ambang model", f"{threshold:.2f}")
            with c2:
                fig = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=probability,
                    number={"valueformat":".1%"},
                    gauge={"axis":{"range":[0,1]}, "bar":{"color":"#FB7185"},
                           "steps":[{"range":[0,threshold],"color":"#1E9C8A"},
                                    {"range":[threshold,1],"color":"#5C2135"}]},
                    title={"text": label},
                ))
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                                  height=260, margin=dict(t=60,b=20,l=30,r=30))
                st.plotly_chart(fig, width="stretch")
            logreg = eval_model[eval_model["Model"] == "Versi A: LogReg (L2)"] if not eval_model.empty else pd.DataFrame()
            if not logreg.empty:
                result = logreg.iloc[0]
                insight_box(
                    "Evaluasi hold-out Versi A",
                    f"ROC-AUC {result['ROC_AUC']:.3f}; precision {result['Precision']:.3f}; "
                    f"recall {result['Recall']:.3f}; F1 {result['F1']:.3f}. "
                    "Metrik ini merangkum evaluasi model pada artefak, bukan jaminan untuk skenario input.",
                )

        st.markdown("### Evaluasi model")
        if eval_model is not None and not eval_model.empty:
            st.dataframe(eval_model, width="stretch", hide_index=True)
        st.caption(
            "Versi A menggunakan fitur operasional yang tersedia pada waktu prediksi. "
            "Versi B dengan cuaca t+1 adalah batas atas eksperimen dan tidak seharusnya "
            "disajikan sebagai prediksi operasional."
        )


elif page == "Data & Metode":
    st.markdown("# Data & metode")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Cakupan")
        st.markdown(
            "**UDARA-AWAS Jakarta: Analisis Pola Risiko Kualitas Udara dan Prototipe "
            "Peringatan Dini Berbasis Data ISPU 2021–2023**"
        )
        st.write("Nama Tim: Rafa Jaya · Ketua Tim: Rahmad Tegar Yurianto · SMKN 2 Klaten")
        st.write("Periode: 1 Januari 2021–30 November 2023")
        st.markdown(
            "Sumber ISPU: [Satu Data DKI Jakarta / Portal Satu Data Jakarta](https://data.jakarta.go.id/) · "
            "Meteorologi historis: [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api)"
        )
        st.write("Stasiun: DKI1 Bundaran HI, DKI2 Kelapa Gading, DKI3 Jagakarsa, DKI4 Lubang Buaya, DKI5 Kebon Jeruk")
        st.write(f"Observasi harian kota: {len(city):,}".replace(",", "."))
        st.write(f"Hari ISPU valid: {int(city['max_ispu'].notna().sum()):,}".replace(",", "."))
        st.write(f"Observasi harian stasiun: {len(stations):,}".replace(",", "."))
        st.markdown("### Variabel utama")
        st.write("PM10, PM2.5, SO2, CO, O3, NO2, max ISPU, kategori, parameter kritis")
        st.write("Suhu, kelembapan, curah hujan, kecepatan dan arah angin")
    with c2:
        st.markdown("### Ringkasan audit")
        if audit:
            st.json(audit)
        st.markdown("**Definisi risiko:** ISPU > 100.")
        st.markdown(
            f"**Audit missing:** {int(city['max_ispu'].isna().sum())} nilai `max_ispu` kosong dari "
            f"{len(city)} hari kalender; nilai kosong dipertahankan dan dikecualikan dari KPI ISPU."
        )
        st.markdown(
            "**Pembersihan:** dashboard membaca artefak hasil pemrosesan yang tersedia; "
            "tidak membangun ulang pipeline, mengisi missing dengan nol, atau mengubah hasil statistik."
        )
        st.markdown("**Etika data:** artefak analisis yang ditampilkan tidak memuat data identitas pribadi.")
        st.markdown("**Clustering:** K-Means sebagai segmentasi deskriptif.")
        st.markdown("**Prediksi:** prototipe model regresi logistik L2, bukan sistem operasional.")
        st.markdown(
            "**Batas interpretasi:** hubungan cuaca dan ISPU adalah asosiasi statistik, "
            "bukan bukti sebab-akibat. Klaster K-Means bersifat deskriptif dan bukan kategori resmi."
        )

    st.markdown("### Tujuan analisis")
    st.markdown(
        "1. Bagaimana ISPU, kategorinya, dan parameter kritis berubah menurut waktu dan musim?\n"
        "2. Bagaimana distribusi ISPU serta frekuensi hari berisiko berbeda antar lima stasiun?\n"
        "3. Variabel meteorologi apa yang berasosiasi dengan ISPU pada lag 0–3, dan bagaimana profil cluster deskriptif?\n"
        "4. Bagaimana model t+1 berkinerja pada evaluasi yang tersedia, dan apa batasan simulasinya?"
    )
    st.markdown(
        f"[Buka dashboard publik](https://udara-awas-jakarta.streamlit.app/) · "
        "data historis 2021–2023; bukan pemantauan waktu nyata."
    )

    st.markdown("### Temuan kuantitatif dari artefak")
    if audit:
        ci = audit.get("diff_2023_ci95", [])
        if len(ci) == 2 and audit.get("diff_2023_pct") is not None:
            insight_box(
                "Perubahan 2023",
                f"Perbedaan tercatat {audit['diff_2023_pct']:.1f}% "
                f"dengan CI 95% [{ci[0]:.1f}%, {ci[1]:.1f}%]. Rentang interval mencakup nol, "
                "sehingga angka ini tidak cukup untuk menyimpulkan perubahan yang pasti.",
            )
        if "stl_trend_strength" in audit and "stl_weekly_strength" in audit:
            insight_box(
                "Kekuatan pola dekomposisi",
                f"Komponen tren STL {audit['stl_trend_strength']:.3f}; "
                f"komponen mingguan {audit['stl_weekly_strength']:.3f}. "
                "Nilai ini merangkum artefak analisis, bukan ramalan.",
            )

    st.markdown("### Preview data")
    preview = st.radio("Artefak", ["city_daily_analyzed.csv","station_daily.csv","station_summary.csv","lag_corr.csv"],
                       horizontal=True)
    preview_df = core.load_csv(preview)
    st.dataframe(preview_df.head(500), width="stretch")
    st.caption("Preview menampilkan hingga 500 baris pertama; angka tabel ini tidak mengikuti filter global.")

    st.markdown("### AI Assistance Disclosure")
    st.markdown("**Nama Tim:** Rafa Jaya  \n**Asal Sekolah:** SMKN 2 Klaten")
    disclosure = pd.DataFrame([
        {
            "Tools AI": "Google Gemini",
            "Tujuan penggunaan": "Perancangan pipeline pembersihan data ISPU, uji statistik non-parametrik, dan pemodelan prediksi t+1",
            "Bagian karya": "UDARA_AWAS_Jakarta_Pipeline_Final.ipynb",
        },
        {
            "Tools AI": "OpenAI ChatGPT",
            "Tujuan penggunaan": "Perancangan konsep tata letak UI/UX dashboard, penyusunan struktur narasi ilmiah, dan draf ringkasan proyek",
            "Bagian karya": "app.py dan dokumen ringkasan",
        },
        {
            "Tools AI": "AI Coding Agent VS Code",
            "Tujuan penggunaan": "Implementasi antarmuka Streamlit, penyempurnaan responsivitas, dan debugging aplikasi",
            "Bagian karya": "app.py, udara_core.py, dan .streamlit/config.toml",
        },
    ])
    st.table(disclosure)