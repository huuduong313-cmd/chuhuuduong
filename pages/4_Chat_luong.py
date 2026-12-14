import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from services import quality as Q
from ui import require_role, show_error

st.set_page_config(page_title="Chất lượng", layout="wide")
require_role("Nhân viên QC")
st.title("M5 Quản lý chất lượng")

# 1. Form ghi kết quả kiểm tra -> Q.record_inspection
st.subheader("Ghi kết quả kiểm tra chất lượng")

rate_df = show_error(Q.defect_rate_by_station)
stations = []
if isinstance(rate_df, pd.DataFrame) and not rate_df.empty:
    station_col = next(
        (c for c in ("ma_tram", "station", "station_id", "tram") if c in rate_df.columns),
        rate_df.columns[0],
    )
    stations = rate_df[station_col].dropna().astype(str).unique().tolist()
elif isinstance(rate_df, list) and len(rate_df) > 0 and isinstance(rate_df[0], dict):
    key = next((k for k in ("ma_tram", "station", "station_id", "tram") if k in rate_df[0]), None)
    if key:
        stations = sorted({str(row[key]) for row in rate_df if row.get(key)})

if not stations:
    stations = ["ST01", "ST02", "ST03", "ST04"]

selected_station = st.selectbox("Trạm kiểm tra", options=stations, key="qc_station_select")

pareto_raw = show_error(Q.pareto_defects)
defect_codes = ["NONE", "DEF_01", "DEF_02", "DEF_03"]
if isinstance(pareto_raw, pd.DataFrame) and not pareto_raw.empty:
    code_col = next(
        (c for c in ("ma_loi", "defect_code", "code", "label") if c in pareto_raw.columns),
        None,
    )
    if code_col:
        st_col = next(
            (c for c in ("ma_tram", "station", "station_id", "tram") if c in pareto_raw.columns),
            None,
        )
        sub_df = pareto_raw[pareto_raw[st_col].astype(str) == str(selected_station)] if st_col else pareto_raw
        codes_found = sub_df[code_col].dropna().astype(str).unique().tolist()
        if codes_found:
            defect_codes = codes_found

with st.form("record_inspection_form"):
    c1, c2, c3 = st.columns(3)
    with c1:
        ma_lsx = st.text_input("Mã lệnh sản xuất", placeholder="VD: WO-001")
    with c2:
        so_mau = st.number_input("Số mẫu", min_value=0, step=1, value=10)
    with c3:
        so_dat = st.number_input("Số đạt", min_value=0, step=1, value=10)

    c4, c5 = st.columns(2)
    with c4:
        ma_loi_chon = st.selectbox("Mã lỗi (lọc theo trạm)", options=defect_codes)
    with c5:
        so_luong_loi = st.number_input("Số lỗi", min_value=0, step=1, value=0)

    submitted = st.form_submit_button("Lưu kết quả kiểm tra", type="primary", use_container_width=True)
    if submitted:
        ma_loi_val = None if ma_loi_chon in (None, "", "NONE") else ma_loi_chon
        current_user = (
            st.session_state.get("user")
            or st.session_state.get("username")
            or st.session_state.get("current_user")
        )
        if isinstance(current_user, dict):
            current_user = current_user.get("username") or current_user.get("ma_nv") or current_user.get("name")

        res = show_error(
            Q.record_inspection,
            ma_lsx=ma_lsx.strip(),
            ma_tram=selected_station,
            so_mau=int(so_mau),
            so_dat=int(so_dat),
            ma_loi=ma_loi_val,
            so_luong_loi=int(so_luong_loi),
            ma_nv_qc=current_user,
            ts=Q.now_str(),
        )
        if res is not None:
            st.success("Đã ghi nhận kết quả kiểm tra chất lượng.")
            st.rerun()

st.divider()

# 2. Biểu đồ Pareto: cột số lỗi + đường tỷ lệ tích lũy (Q.pareto_defects)
st.subheader("Biểu đồ Pareto lỗi chất lượng")
pareto_data = show_error(Q.pareto_defects)

if pareto_data is not None:
    df_pareto = (
        pd.DataFrame(pareto_data) if not isinstance(pareto_data, pd.DataFrame) else pareto_data.copy()
    )
    if not df_pareto.empty:
        code_col = next(
            (c for c in ("ma_loi", "defect_code", "code", "label") if c in df_pareto.columns),
            df_pareto.columns[0],
        )
        count_col = next(
            (c for c in ("so_luong_loi", "defect_qty", "so_loi", "count", "quantity") if c in df_pareto.columns),
            None,
        )
        cum_col = next(
            (c for c in ("cumulative_pct", "cum_pct", "ty_le_tich_luy", "cumulative") if c in df_pareto.columns),
            None,
        )

        if count_col is None:
            numeric_cols = df_pareto.select_dtypes(include="number").columns.tolist()
            count_col = numeric_cols[0] if numeric_cols else df_pareto.columns[-1]

        if cum_col is None:
            total = df_pareto[count_col].sum()
            df_pareto["_cum_pct"] = (df_pareto[count_col].cumsum() / total * 100) if total > 0 else 0.0
            cum_col = "_cum_pct"

        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=df_pareto[code_col],
                y=df_pareto[count_col],
                name="Số lỗi",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=df_pareto[code_col],
                y=df_pareto[cum_col],
                name="Tỷ lệ tích lũy (%)",
                yaxis="y2",
                mode="lines+markers",
            )
        )
        fig.update_layout(
            xaxis_title="Mã lỗi",
            yaxis=dict(title="Số lỗi"),
            yaxis2=dict(title="Tỷ lệ tích lũy (%)", overlaying="y", side="right", range=[0, 105]),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(t=40, b=40),
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Chưa có dữ liệu lỗi để vẽ biểu đồ Pareto.")

st.divider()

# 3. Bảng Q.defect_rate_by_station và cảnh báo đỏ từ Q.quality_alerts
col_rate, col_alerts = st.columns([3, 2])

with col_rate:
    st.subheader("Tỷ lệ lỗi theo trạm")
    if rate_df is not None:
        st.dataframe(rate_df, use_container_width=True)

with col_alerts:
    st.subheader("Cảnh báo chất lượng")
    alerts_data = show_error(Q.quality_alerts)
    if alerts_data is not None:
        if isinstance(alerts_data, pd.DataFrame):
            alert_items = alerts_data.to_dict(orient="records")
        elif isinstance(alerts_data, list):
            alert_items = alerts_data
        elif isinstance(alerts_data, dict):
            alert_items = [alerts_data]
        else:
            alert_items = [str(alerts_data)]

        if len(alert_items) == 0:
            st.success("Không có cảnh báo chất lượng bất thường.")
        else:
            for item in alert_items:
                if isinstance(item, dict):
                    msg = item.get("message") or item.get("alert") or item.get("detail") or str(item)
                else:
                    msg = str(item)
                st.error(msg)
