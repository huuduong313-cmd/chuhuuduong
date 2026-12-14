import streamlit as st

from services import execution as X
from simulator import station_sim as S
from ui import require_role, show_error

st.set_page_config(page_title="Thực thi, WIP", layout="wide")
require_role("Tổ trưởng ca", "Công nhân vận hành")
st.title("M3 Theo dõi WIP, truy xuất và M4 Thu thập dữ liệu")

# 1. Ô thời điểm bắt đầu + hạt giống; nút 'Chạy mô phỏng' gọi S.simulate_released
with st.expander("Mô phỏng trạm sản xuất (M4)", expanded=True):
    col_t, col_seed, col_btn = st.columns([2, 1, 1])
    with col_t:
        start_time = st.text_input(
            "Thời điểm bắt đầu",
            value="2026-12-07 08:00:00",
            help="Nhập mốc thời gian bắt đầu mô phỏng (ví dụ: YYYY-MM-DD HH:MM:SS)",
        )
    with col_seed:
        seed = st.number_input("Hạt giống (seed)", min_value=0, step=1, value=42)
    with col_btn:
        st.write("")
        st.write("")
        if st.button("Chạy mô phỏng", use_container_width=True):
            # SỬA Ở ĐÂY: đổi start_time thành start_ts cho khớp chữ ký S.simulate_released
            sim_res = show_error(S.simulate_released, start_ts=start_time, seed=int(seed))
            if sim_res is not None:
                if hasattr(X, "apply_simulation_results") and isinstance(sim_res, list) and len(sim_res) > 0 and isinstance(sim_res[0], dict):
                    X.apply_simulation_results(sim_res)
                st.success("Đã chạy mô phỏng thành công.")
                if isinstance(sim_res, (dict, list)) and len(sim_res) > 0:
                    st.dataframe(sim_res, use_container_width=True)
                st.rerun()

st.divider()

# 2. Bảng X.wip_status; chọn lệnh, hiện trạm kế tiếp X.next_station và số lượng vào X.input_quantity
st.subheader("Trạng thái WIP hiện tại")
wip_data = show_error(X.wip_status)

if wip_data is not None:
    if isinstance(wip_data, list) and len(wip_data) == 0:
        st.info("Hiện không còn lệnh nào đang ở trạng thái WIP.")
    else:
        st.dataframe(wip_data, use_container_width=True)

order_ids = []
if isinstance(wip_data, list):
    for row in wip_data:
        if isinstance(row, dict):
            oid = row.get("ma_lsx") or row.get("order_id") or row.get("ma_lenh") or row.get("id")
            if oid is not None:
                order_ids.append(str(oid))
elif wip_data is not None and hasattr(wip_data, "columns"):
    for col in ("ma_lsx", "order_id", "ma_lenh", "id"):
        if col in wip_data.columns:
            order_ids = wip_data[col].dropna().astype(str).tolist()
            break

if order_ids:
    selected_order = st.selectbox("Chọn lệnh sản xuất", options=order_ids)

    next_st = show_error(X.next_station, selected_order)
    in_qty = show_error(X.input_quantity, selected_order)

    c1, c2 = st.columns(2)
    with c1:
        st.metric("Trạm kế tiếp", next_st if next_st is not None else "—")
    with c2:
        st.metric("Số lượng vào", in_qty if in_qty is not None else 0)

    # 3. Nút 'Bắt đầu' (X.start_operation) hoặc form số đạt, số lỗi + nút 'Kết thúc' (X.finish_operation)
    st.subheader("Thao tác công đoạn")
    col_start, col_finish = st.columns([1, 2])

    with col_start:
        st.markdown("**Bắt đầu công đoạn**")
        if st.button("Bắt đầu", type="primary", use_container_width=True):
            res_start = show_error(X.start_operation, selected_order)
            if res_start is not None:
                st.success(f"Đã bắt đầu công đoạn cho lệnh {selected_order}.")
                st.rerun()

    with col_finish:
        st.markdown("**Kết thúc công đoạn**")
        with st.form("finish_operation_form"):
            f_col1, f_col2 = st.columns(2)
            with f_col1:
                good_qty = st.number_input("Số đạt", min_value=0, step=1, value=0)
            with f_col2:
                scrap_qty = st.number_input("Số lỗi", min_value=0, step=1, value=0)
            submitted = st.form_submit_button("Kết thúc", use_container_width=True)
            if submitted:
                res_finish = show_error(
                    X.finish_operation,
                    selected_order,
                    good_qty=int(good_qty),
                    scrap_qty=int(scrap_qty),
                )
                if res_finish is not None:
                    st.success(f"Đã kết thúc công đoạn cho lệnh {selected_order}.")
                    st.rerun()
else:
    st.info("Chưa có lệnh nào trong danh sách WIP để thao tác.")

st.divider()

# 4. Hai tab truy xuất: theo lệnh (X.trace_order) và theo lô vật tư (X.trace_lot)
st.subheader("Truy xuất nguồn gốc")
tab_order, tab_lot = st.tabs(["Truy xuất theo lệnh", "Truy xuất theo lô vật tư"])

with tab_order:
    order_query = st.text_input(
        "Mã lệnh cần truy xuất",
        value=order_ids[0] if order_ids else "",
        key="trace_order_input",
    )
    if st.button("Tra cứu theo lệnh", key="btn_trace_order"):
        traced_order = show_error(X.trace_order, order_query)
        if traced_order is not None:
            st.dataframe(traced_order, use_container_width=True)

with tab_lot:
    lot_query = st.text_input("Mã lô vật tư cần truy xuất", key="trace_lot_input")
    if st.button("Tra cứu theo lô vật tư", key="btn_trace_lot"):
        traced_lot = show_error(X.trace_lot, lot_query)
        if traced_lot is not None:
            st.dataframe(traced_lot, use_container_width=True)
