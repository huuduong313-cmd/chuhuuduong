"""M1 Dữ liệu nền: kiểm tra tính hợp lệ và tồn kho."""
import pandas as pd

from db.database import query_df


def get_stock():
    """Tồn kho hiện tại của từng vật tư = tổng so_luong_con các lô; đánh dấu dưới mức tối thiểu."""
    # TODO Buổi 2: viết hàm get_stock theo danh mục hàm (Bước 5, mục 4).
   def get_stock():
    """Tồn kho hiện tại của từng vật tư = tổng so_luong_con các lô; đánh dấu dưới mức tối thiểu."""
    df = query_df("""
        SELECT v.ma_vat_tu, v.ten_vat_tu, v.don_vi, v.ton_toi_thieu,
               COALESCE(SUM(l.so_luong_con), 0) AS ton_hien_tai
        FROM vat_tu v LEFT JOIN lo_vat_tu l ON l.ma_vat_tu = v.ma_vat_tu
        GROUP BY v.ma_vat_tu ORDER BY v.ma_vat_tu""")
    df["duoi_muc_toi_thieu"] = df["ton_hien_tai"] < df["ton_toi_thieu"]   # cột True/False
    return df


def validate_master_data():
    """Kiểm tra logic nghiệp vụ mà khóa ngoại không bắt được. Trả về DataFrame các vấn đề."""
    # TODO Buổi 2: viết hàm validate_master_data theo danh mục hàm (Bước 5, mục 4).
    raise NotImplementedError("TODO Buổi 2: validate_master_data")
