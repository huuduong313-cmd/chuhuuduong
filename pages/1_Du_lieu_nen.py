
import streamlit as st
import pandas as pd

from db import database as db
from services import master_data as M
from ui import require_role, show_error


# ==================================================
# 1. CẤU HÌNH TRANG
# ==================================================

st.set_page_config(
    page_title="Dữ liệu nền",
    layout="wide"
)

require_role("Quản trị hệ thống")

st.title("M1 - Dữ liệu nền")


# ==================================================
# 2. CHỌN BẢNG VÀ HIỂN THỊ DỮ LIỆU
# ==================================================

table = st.selectbox(
    "Bảng dữ liệu",
    db.MASTER_TABLES
)

df = db.list_rows(table)

st.dataframe(
    df,
    width="stretch",
    hide_index=True
)

st.caption(f"Tổng số dòng: {len(df)}")


# ==================================================
# 3. XÁC ĐỊNH CÁC CỘT BẮT BUỘC
# ==================================================

schema_df = db.query_df(
    f"PRAGMA table_info({table})"
)

required_cols = set(
    schema_df[
        (schema_df["notnull"] == 1) |
        (schema_df["pk"] > 0)
    ]["name"]
)


# ==================================================
# 4. THÊM MỘT DÒNG DỮ LIỆU
# ==================================================

with st.expander("Thêm một dòng"):

    with st.form("them"):

        values = {
            c: st.text_input(
                f"{c} :red[*]" if c in required_cols else c
            )
            for c in df.columns
        }

        if st.form_submit_button("Lưu"):

            data = {
                k: (v if v != "" else None)
                for k, v in values.items()
            }

            missing = [
                c for c in required_cols
                if data.get(c) is None
            ]

            if missing:

                st.warning(
                    "Vui lòng nhập các trường bắt buộc: "
                    + ", ".join(missing)
                )

            else:

                result = show_error(
                    db.insert_row,
                    table,
                    data
                )

                if result is not None:
                    st.success("Đã thêm dữ liệu thành công!")
                    st.rerun()


# ==================================================
# 5. SỬA MỘT DÒNG DỮ LIỆU
# ==================================================

with st.expander("Sửa một dòng"):

    if df.empty:

        st.info("Bảng hiện chưa có dữ liệu để sửa.")

    else:

        key_col = df.columns[0]

        key = st.selectbox(
            f"Chọn {key_col} cần sửa",
            df[key_col].astype(str).tolist(),
            key="edit_key_select"
        )

        old_row = df[
            df[key_col].astype(str) == key
        ].iloc[0]

        with st.form(f"sua_{table}_{key}"):

            edit_values = {}

            for c in df.columns:

                raw_val = old_row[c]

                old_str = (
                    "" if pd.isna(raw_val)
                    else str(raw_val)
                )

                label = (
                    f"{c} :red[*]"
                    if c in required_cols
                    else c
                )

                if c == key_col:

                    st.text_input(
                        label,
                        value=old_str,
                        disabled=True
                    )

                else:

                    edit_values[c] = st.text_input(
                        label,
                        value=old_str
                    )

            if st.form_submit_button("Lưu"):

                data = {
                    k: (v if v != "" else None)
                    for k, v in edit_values.items()
                }

                missing = [
                    c for c in required_cols
                    if c != key_col
                    and data.get(c) is None
                ]

                if missing:

                    st.warning(
                        "Vui lòng nhập các trường bắt buộc: "
                        + ", ".join(missing)
                    )

                else:

                    result = show_error(
                        db.update_row,
                        table,
                        key_col,
                        key,
                        data
                    )

                    if result is not None:
                        st.success("Đã cập nhật dữ liệu!")
                        st.rerun()


# ==================================================
# 6. XÓA MỘT DÒNG DỮ LIỆU
# ==================================================

with st.expander("Xóa một dòng"):

    if df.empty:

        st.info("Bảng hiện chưa có dữ liệu để xóa.")

    else:

        key_col = df.columns[0]

        key = st.selectbox(
            f"Chọn {key_col} cần xóa",
            df[key_col].astype(str).tolist(),
            key="delete_key_select"
        )

        if st.button("Xóa dữ liệu"):

            result = show_error(
                db.delete_row,
                table,
                key_col,
                key
            )

            if result is not None:
                st.success("Đã xóa dữ liệu!")
                st.rerun()


# ==================================================
# 7. KIỂM TRA DỮ LIỆU NỀN
# ==================================================

st.subheader("Kiểm tra dữ liệu nền")

try:

    issues = M.validate_master_data()

    if issues.empty:

        st.success("Không phát hiện vấn đề.")

    else:

        st.warning("Phát hiện vấn đề trong dữ liệu nền.")

        st.dataframe(
            issues,
            width="stretch",
            hide_index=True
        )

except NotImplementedError:

    st.info(
        "Chưa viết validate_master_data (Buổi 2)."
    )


# ==================================================
# 8. HIỂN THỊ TỒN KHO VẬT TƯ
# ==================================================

st.subheader("Tồn kho vật tư")

try:

    stock = M.get_stock()

    st.dataframe(
        stock,
        width="stretch",
        hide_index=True
    )

except NotImplementedError:

    st.info(
        "Chưa viết get_stock (Buổi 2)."
    )
def get_stock():
    """Tồn kho hiện tại của từng vật tư = tổng so_luong_con các lô; đánh dấu dưới mức tối thiểu."""
    df = query_df("""
        SELECT v.ma_vat_tu, v.ten_vat_tu, v.don_vi, v.ton_toi_thieu,
               COALESCE(SUM(l.so_luong_con), 0) AS ton_hien_tai
        FROM vat_tu v LEFT JOIN lo_vat_tu l ON l.ma_vat_tu = v.ma_vat_tu
        GROUP BY v.ma_vat_tu ORDER BY v.ma_vat_tu""")
    df["duoi_muc_toi_thieu"] = df["ton_hien_tai"] < df["ton_toi_thieu"]   # cột True/False
    return df
