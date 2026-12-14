<<<<<<< HEAD
import pandas as pd
import streamlit as st

from services import kpi as K
from ui import require_role, show_error
=======
import streamlit as st

from ui import require_role, show_error  # noqa: F401
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2

st.set_page_config(page_title="Dashboard", layout="wide")
require_role("Quản đốc")
st.title("M7 Dashboard KPI")

<<<<<<< HEAD

def _extract_kpi_map(summary) -> dict:
    """Chuẩn hóa kết quả K.kpi_summary thành dict."""
    if summary is None:
        return {}
    if isinstance(summary, dict):
        return summary
    if isinstance(summary, pd.Series):
        return summary.to_dict()
    if isinstance(summary, pd.DataFrame) and not summary.empty:
        return summary.iloc[0].to_dict()
    return {}


def _pick_metric(data: dict, keys: list[str], default="—"):
    for k in keys:
        if k in data and data[k] is not None:
            return data[k]
    return default


# --- 1. 4 thẻ st.metric từ K.kpi_summary ---
st.subheader("1. Tổng quan KPI")

summary_raw = show_error(K.kpi_summary)
kpi_data = _extract_kpi_map(summary_raw)

m1, m2, m3, m4 = st.columns(4)
with m1:
    st.metric(
        "Thành phẩm đạt",
        _pick_metric(kpi_data, ["good_qty", "thanh_pham_dat", "finished_good", "good_units"]),
    )
with m2:
    st.metric(
        "Tỷ lệ lỗi",
        _pick_metric(kpi_data, ["defect_rate", "ty_le_loi", "scrap_rate", "error_rate"]),
    )
with m3:
    st.metric(
        "Giao đúng hạn",
        _pick_metric(kpi_data, ["on_time_rate", "giao_dung_han", "otd_rate", "on_time_delivery"]),
    )
with m4:
    st.metric(
        "Lead time trung bình",
        _pick_metric(kpi_data, ["avg_lead_time", "lead_time_avg", "lead_time_trung_binh", "lead_time"]),
    )

st.divider()

# --- 2. Biểu đồ số lệnh theo trạng thái & biểu đồ OEE theo trạm ---
st.subheader("2. Biểu đồ trạng thái lệnh & OEE theo trạm")

order_results = show_error(K.order_results)

c_left, c_right = st.columns(2)

with c_left:
    st.markdown("**Số lệnh theo trạng thái**")
    status_data = None
    for fn_name in ("orders_by_status", "order_status_counts", "status_summary"):
        fn = getattr(K, fn_name, None)
        if callable(fn):
            status_data = show_error(fn)
            break

    if status_data is None and order_results is not None:
        df_orders = pd.DataFrame(order_results)
        for col in ("status", "trang_thai", "state"):
            if col in df_orders.columns:
                status_data = df_orders[col].value_counts()
                break

    if status_data is not None:
        st.bar_chart(status_data)
    else:
        st.caption("Chưa có dữ liệu số lệnh theo trạng thái.")

with c_right:
    st.markdown("**OEE theo trạm**")
    oee_station_data = None
    for fn_name in ("oee_by_station", "station_oee", "oee_all"):
        fn = getattr(K, fn_name, None)
        if callable(fn):
            res = show_error(fn)
            if res is not None:
                df_oee = pd.DataFrame(res)
                for station_col in ("station", "tram", "trạm", "equipment", "thiet_bi"):
                    if station_col in df_oee.columns:
                        df_oee = df_oee.set_index(station_col)
                        break
                if "OEE" in df_oee.columns:
                    oee_station_data = df_oee[["OEE"]]
                else:
                    oee_station_data = df_oee
            break

    if oee_station_data is not None:
        st.bar_chart(oee_station_data)
    else:
        st.caption("Chưa có dữ liệu OEE theo trạm.")

st.divider()

# --- 3. Bảng K.order_results & nút 'Xuất báo cáo về ERP' ---
st.subheader("3. Kết quả lệnh sản xuất & Xuất ERP")

if order_results is not None:
    st.dataframe(order_results, width="stretch")
else:
    st.caption("Chưa có dữ liệu kết quả lệnh.")

if st.button("Xuất báo cáo về ERP", type="primary"):
    res = show_error(K.export_erp_report)
    if res is not None:
        if isinstance(res, str) and res.strip():
            st.success(res)
        else:
            st.success("Đã xuất báo cáo về ERP thành công.")
=======
# TODO Buổi 5: xây dựng trang theo thiết kế giao diện (Bước 5, mục 5):
# 1. 4 thẻ st.metric: thành phẩm đạt, tỷ lệ lỗi, giao đúng hạn, lead time trung bình (K.kpi_summary)
# 2. Biểu đồ số lệnh theo trạng thái; biểu đồ OEE theo trạm
# 3. Bảng K.order_results; nút 'Xuất báo cáo về ERP' gọi K.export_erp_report
# Gọi hàm nghiệp vụ qua show_error(...) để lỗi quy tắc hiện thành thông báo.

st.info("Trang đang xây dựng (Buổi 5).")
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2
