<<<<<<< HEAD
from datetime import date, datetime, time, timedelta
import pandas as pd
import streamlit as st

from services import equipment as E
from ui import require_role, show_error
=======
import streamlit as st

from ui import require_role, show_error  # noqa: F401
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2

st.set_page_config(page_title="Thiết bị, OEE", layout="wide")
require_role("Tổ trưởng ca")
st.title("M6 Thiết bị, dừng máy và OEE")

<<<<<<< HEAD

def _to_datetime(val, fallback: datetime, default_time: time = time.min) -> datetime:
    """Chuyển đổi an toàn date/datetime/chuỗi/None sang datetime."""
    if val is None:
        return fallback
    if isinstance(val, datetime):
        return val
    if isinstance(val, date):
        return datetime.combine(val, default_time)
    if isinstance(val, str) and val.strip():
        try:
            return datetime.fromisoformat(val.strip())
        except ValueError:
            return fallback
    return fallback


def _get_equipment_options() -> list[str]:
    """Lấy danh sách thiết bị nếu services.equipment có hàm liệt kê."""
    for fn_name in ("list_equipment", "get_equipment_list", "equipment_list", "stations"):
        fn = getattr(E, fn_name, None)
        if callable(fn):
            items = show_error(fn)
            if items is not None:
                if isinstance(items, pd.DataFrame):
                    for col in ("equipment", "station", "code", "name", "id"):
                        if col in items.columns:
                            return [str(x) for x in items[col].dropna().unique()]
                if isinstance(items, (list, tuple, set)):
                    return [str(x) for x in items]
    return []


# --- 1. Form ghi dừng máy -> E.record_downtime ---
st.subheader("1. Ghi nhận dừng máy")

equipment_options = _get_equipment_options()
now_dt = datetime.now().replace(second=0, microsecond=0)
default_start = now_dt - timedelta(minutes=30)

with st.form("record_downtime_form", clear_on_submit=True):
    c1, c2 = st.columns([1, 2])
    with c1:
        if equipment_options:
            equipment = st.selectbox("Thiết bị", options=equipment_options)
        else:
            equipment = st.text_input("Thiết bị", placeholder="VD: ST-01 hoặc Trạm 1")
    with c2:
        reason = st.text_input("Nguyên nhân", placeholder="VD: Kẹt phôi, lỗi cảm biến, bảo trì...")

    d1, t1, d2, t2 = st.columns(4)
    with d1:
        start_date = st.date_input("Ngày bắt đầu", value=default_start.date())
    with t1:
        start_time = st.time_input("Giờ bắt đầu", value=default_start.time())
    with d2:
        end_date = st.date_input("Ngày kết thúc", value=now_dt.date())
    with t2:
        end_time = st.time_input("Giờ kết thúc", value=now_dt.time())

    submitted = st.form_submit_button("Lưu dừng máy", type="primary")

if submitted:
    start_at = datetime.combine(start_date, start_time or time.min)
    end_at = datetime.combine(end_date, end_time or time.min)
    res = show_error(E.record_downtime, equipment, start_at, end_at, reason)
    if res is not None:
        st.success("Đã ghi nhận dừng máy.")
        st.rerun()

st.divider()

# --- 2. Khoảng thời gian mặc định E.production_window & biểu đồ cột nhóm A, P, Q, OEE theo trạm ---
st.subheader("2. Chỉ số A, P, Q, OEE theo trạm")

fallback_start = now_dt - timedelta(hours=8)
fallback_end = now_dt

prod_win_fn = getattr(E, "production_window", None)
if callable(prod_win_fn):
    win = show_error(prod_win_fn)
elif prod_win_fn is not None:
    win = prod_win_fn
else:
    win = None

if isinstance(win, (tuple, list)) and len(win) == 2:
    win_start = _to_datetime(win[0], fallback_start, time.min)
    win_end = _to_datetime(win[1], fallback_end, time.max)
else:
    win_start = fallback_start
    win_end = fallback_end

f1, f2, f3, f4 = st.columns(4)
with f1:
    s_date = st.date_input("Từ ngày", value=win_start.date(), key="m6_s_date")
with f2:
    s_time = st.time_input("Từ giờ", value=win_start.time(), key="m6_s_time")
with f3:
    e_date = st.date_input("Đến ngày", value=win_end.date(), key="m6_e_date")
with f4:
    e_time = st.time_input("Đến giờ", value=win_end.time(), key="m6_e_time")

range_start = datetime.combine(s_date, s_time or time.min)
range_end = datetime.combine(e_date, e_time or time.min)

oee_data = show_error(E.oee_all, range_start, range_end)
if oee_data is not None:
    df_oee = pd.DataFrame(oee_data)
    for station_col in ("station", "tram", "trạm", "equipment", "thiet_bi"):
        if station_col in df_oee.columns:
            df_oee = df_oee.set_index(station_col)
            break

    metrics = ["A", "P", "Q", "OEE"]
    available = [m for m in metrics if m in df_oee.columns]
    if not df_oee.empty:
        st.bar_chart(df_oee[available] if available else df_oee)
    else:
        st.caption("Chưa có dữ liệu OEE cho khoảng thời gian đã chọn.")
else:
    st.caption("Chưa có dữ liệu OEE cho khoảng thời gian đã chọn.")

st.divider()

# --- 3. Bảng E.downtime_summary ---
st.subheader("3. Tổng hợp dừng máy")

summary_data = show_error(E.downtime_summary)
if summary_data is not None:
    st.dataframe(summary_data, width="stretch")
else:
    st.caption("Chưa có dữ liệu tổng hợp dừng máy.")
=======
# TODO Buổi 5: xây dựng trang theo thiết kế giao diện (Bước 5, mục 5):
# 1. Form ghi dừng máy: thiết bị, bắt đầu, kết thúc, nguyên nhân -> E.record_downtime
# 2. Khoảng thời gian mặc định E.production_window; biểu đồ cột nhóm A, P, Q, OEE theo trạm (E.oee_all)
# 3. Bảng E.downtime_summary
# Gọi hàm nghiệp vụ qua show_error(...) để lỗi quy tắc hiện thành thông báo.

st.info("Trang đang xây dựng (Buổi 5).")
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2
