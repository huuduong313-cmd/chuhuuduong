
"""M1 Dữ liệu nền: kiểm tra tính hợp lệ và tồn kho."""

import pandas as pd
from db.database import query_df


def get_stock():
    """Tồn kho hiện tại của từng vật tư."""

    df = query_df("""
        SELECT
            v.ma_vat_tu,
            v.ten_vat_tu,
            v.don_vi,
            v.ton_toi_thieu,
            COALESCE(SUM(l.so_luong_con), 0) AS ton_hien_tai
        FROM vat_tu v
        LEFT JOIN lo_vat_tu l
            ON v.ma_vat_tu = l.ma_vat_tu
        GROUP BY
            v.ma_vat_tu,
            v.ten_vat_tu,
            v.don_vi,
            v.ton_toi_thieu
        ORDER BY v.ma_vat_tu
    """)

    df["duoi_muc_toi_thieu"] = (
        df["ton_hien_tai"] < df["ton_toi_thieu"]
    )

    return df


def validate_master_data():
    """Kiểm tra dữ liệu nền."""

    # TODO: Bổ sung kiểm tra dữ liệu nền.
    raise NotImplementedError(
        "TODO Buổi 2: validate_master_data"
    )
