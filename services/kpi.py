"""M7 Báo cáo KPI và xuất báo cáo về ERP."""
<<<<<<< HEAD
from datetime import datetime
from pathlib import Path
import pandas as pd

=======
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2
from db.database import fetch_one, query_df
from services import planning as P
from services.common import minutes_between, to_dt


<<<<<<< HEAD
def _table_columns(table_name: str) -> set[str]:
    try:
        df = query_df(f"PRAGMA table_info({table_name})")
        if "name" in df.columns:
            return set(df["name"].astype(str))
    except Exception:
        pass
    return set()


def _find_table(candidates: list[str]) -> str | None:
    try:
        df = query_df("SELECT name FROM sqlite_master WHERE type='table'")
        existing = set(df["name"].astype(str)) if "name" in df.columns else set()
        for t in candidates:
            if t in existing:
                return t
    except Exception:
        pass
    return None


def _parse_dt(val):
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, datetime):
        return val
    try:
        return to_dt(val)
    except Exception:
        return None


def _status_counts(df_ord: pd.DataFrame) -> dict[str, int]:
    if not isinstance(df_ord, pd.DataFrame) or df_ord.empty:
        return {}
    status_col = next(
        (c for c in ("trang_thai", "status", "state", "tinh_trang") if c in df_ord.columns),
        None,
    )
    if not status_col:
        return {"Tổng lệnh": int(len(df_ord))}
    vc = df_ord[status_col].fillna("Không rõ").astype(str).value_counts()
    return {str(k): int(v) for k, v in vc.items()}


def order_results():
    """Mỗi lệnh đã xong: thời điểm bắt đầu T1, kết thúc T5, lead time, đúng hạn hay không."""
    order_tbl = _find_table(["lenh_san_xuat", "lsx", "orders", "ke_hoach_san_xuat"])
    nk_tbl = _find_table(["nhat_ky_cong_doan", "nhat_ky", "work_log"])

    if not order_tbl and not nk_tbl:
        return pd.DataFrame()

    if order_tbl and nk_tbl:
        o_cols = _table_columns(order_tbl)
        n_cols = _table_columns(nk_tbl)
        key_col = "ma_lsx" if ("ma_lsx" in o_cols and "ma_lsx" in n_cols) else None

        if key_col:
            good_expr = (
                "COALESCE(SUM(n.so_luong_dat), 0) AS tong_dat"
                if "so_luong_dat" in n_cols
                else "0 AS tong_dat"
            )
            bad_expr = (
                "COALESCE(SUM(n.so_luong_loi), 0) AS tong_loi"
                if "so_luong_loi" in n_cols
                else "0 AS tong_loi"
            )
            t1_expr = (
                "MIN(n.thoi_diem_bat_dau) AS bat_dau_T1"
                if "thoi_diem_bat_dau" in n_cols
                else "NULL AS bat_dau_T1"
            )
            t5_expr = (
                "MAX(n.thoi_diem_ket_thuc) AS ket_thuc_T5"
                if "thoi_diem_ket_thuc" in n_cols
                else "NULL AS ket_thuc_T5"
            )

            group_cols = ", ".join([f"o.{c}" for c in o_cols])
            sql = f"""
                SELECT
                    o.*,
                    {t1_expr},
                    {t5_expr},
                    {good_expr},
                    {bad_expr}
                FROM {order_tbl} o
                LEFT JOIN {nk_tbl} n ON o.{key_col} = n.{key_col}
                GROUP BY {group_cols}
            """
            df = query_df(sql)
        else:
            df = query_df(f"SELECT * FROM {order_tbl}")
    elif order_tbl:
        df = query_df(f"SELECT * FROM {order_tbl}")
    else:
        df = query_df(f"SELECT * FROM {nk_tbl}")

    if df.empty:
        return df

    start_col = next(
        (c for c in ("bat_dau_T1", "thoi_diem_bat_dau", "ngay_bat_dau") if c in df.columns),
        None,
    )
    end_col = next(
        (c for c in ("ket_thuc_T5", "thoi_diem_ket_thuc", "ngay_hoan_thanh") if c in df.columns),
        None,
    )
    due_col = next(
        (
            c
            for c in ("han_giao", "ngay_giao_ke_hoach", "ngay_ket_thuc_ke_hoach", "deadline")
            if c in df.columns
        ),
        None,
    )

    lead_minutes = []
    dung_han_list = []

    for _, row in df.iterrows():
        dt_s = _parse_dt(row[start_col]) if start_col else None
        dt_e = _parse_dt(row[end_col]) if end_col else None
        dt_due = _parse_dt(row[due_col]) if due_col else None

        if dt_s and dt_e and dt_e >= dt_s:
            lead_minutes.append(round(minutes_between(dt_s, dt_e), 2))
        else:
            lead_minutes.append(None)

        if dt_e and dt_due:
            dung_han_list.append("Đúng hạn" if dt_e <= dt_due else "Trễ hạn")
        else:
            dung_han_list.append(None)

    if start_col and end_col:
        df["lead_time_phut"] = lead_minutes
    if due_col and end_col:
        df["dung_han"] = dung_han_list

    return df
=======
def order_results():
    """Mỗi lệnh đã xong: thời điểm bắt đầu T1, kết thúc T5, lead time, đúng hạn hay không."""
    # TODO Buổi 5: viết hàm order_results theo danh mục hàm (Bước 5, mục 4).
    raise NotImplementedError("TODO Buổi 5: order_results")
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2


def kpi_summary():
    """Các chỉ số tổng hợp cho dashboard."""
<<<<<<< HEAD
    nk_tbl = _find_table(["nhat_ky_cong_doan", "nhat_ky", "work_log"])
    good_qty = 0.0
    bad_qty = 0.0

    if nk_tbl:
        cols = _table_columns(nk_tbl)
        g_expr = "COALESCE(SUM(so_luong_dat), 0)" if "so_luong_dat" in cols else "0"
        b_expr = "COALESCE(SUM(so_luong_loi), 0)" if "so_luong_loi" in cols else "0"
        row = fetch_one(f"SELECT {g_expr} AS g, {b_expr} AS b FROM {nk_tbl}")
        if row is not None:
            good_qty = float(row["g"] if hasattr(row, "__getitem__") else 0 or 0)
            bad_qty = float(row["b"] if hasattr(row, "__getitem__") else 0 or 0)

    total_qty = good_qty + bad_qty
    ty_le_loi = round(bad_qty / total_qty, 4) if total_qty > 0 else 0.0

    df_ord = order_results()
    giao_dung_han = "—"
    lead_time_trung_binh = "—"

    if isinstance(df_ord, pd.DataFrame) and not df_ord.empty:
        if "dung_han" in df_ord.columns:
            valid_due = df_ord["dung_han"].dropna()
            if len(valid_due) > 0:
                on_time_cnt = (valid_due == "Đúng hạn").sum()
                giao_dung_han = f"{(on_time_cnt / len(valid_due) * 100):.1f}%"

        if "lead_time_phut" in df_ord.columns:
            valid_lt = pd.to_numeric(df_ord["lead_time_phut"], errors="coerce").dropna()
            if len(valid_lt) > 0:
                avg_hours = float(valid_lt.mean()) / 60.0
                lead_time_trung_binh = f"{avg_hours:.1f} giờ"

    lenh_theo_trang_thai = _status_counts(df_ord)
    good_val = int(good_qty) if float(good_qty).is_integer() else round(good_qty, 2)

    return {
        "thanh_pham_dat": good_val,
        "ty_le_loi": ty_le_loi,
        "giao_dung_han": giao_dung_han,
        "lead_time_trung_binh": lead_time_trung_binh,
        "lenh_theo_trang_thai": lenh_theo_trang_thai,
        # Alias tiếng Anh tương thích ngược
        "good_qty": good_val,
        "defect_rate": ty_le_loi,
        "on_time_rate": giao_dung_han,
        "avg_lead_time": lead_time_trung_binh,
    }


def export_erp_report(path="erp_report.csv"):
    """Xuất báo cáo sản lượng, tiêu hao về ERP giả lập (CSV UTF-8)."""
    out_file = Path(path or "erp_report.csv")
    df_orders = order_results()
    if not isinstance(df_orders, pd.DataFrame) or df_orders.empty:
        df_orders = pd.DataFrame([kpi_summary()])
    df_orders.to_csv(out_file, index=False, encoding="utf-8-sig")
    return str(out_file.resolve())
=======
    # TODO Buổi 5: viết hàm kpi_summary theo danh mục hàm (Bước 5, mục 4).
    raise NotImplementedError("TODO Buổi 5: kpi_summary")


def export_erp_report(path):
    """Xuất báo cáo sản lượng, tiêu hao về ERP giả lập (CSV UTF-8)."""
    # TODO Buổi 5: viết hàm export_erp_report theo danh mục hàm (Bước 5, mục 4).
    raise NotImplementedError("TODO Buổi 5: export_erp_report")
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2
