from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

_INSPECTIONS: list[dict[str, Any]] = [
    {
        "ma_lsx": "WO-101",
        "ma_tram": "ST01",
        "so_mau": 50,
        "so_dat": 47,
        "ma_loi": "DEF_01",
        "so_luong_loi": 3,
        "ma_nv_qc": "QC01",
        "ts": "2026-12-07 08:15:00",
    },
    {
        "ma_lsx": "WO-101",
        "ma_tram": "ST02",
        "so_mau": 47,
        "so_dat": 45,
        "ma_loi": "DEF_02",
        "so_luong_loi": 2,
        "ma_nv_qc": "QC01",
        "ts": "2026-12-07 09:00:00",
    },
    {
        "ma_lsx": "WO-102",
        "ma_tram": "ST01",
        "so_mau": 40,
        "so_dat": 32,
        "ma_loi": "DEF_01",
        "so_luong_loi": 8,
        "ma_nv_qc": "QC02",
        "ts": "2026-12-07 09:30:00",
    },
]

# Ngưỡng cảnh báo tỷ lệ lỗi theo trạm (ví dụ 5%)
ALERT_DEFECT_RATE_THRESHOLD = 0.05


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def execute(sql: str, params: tuple[Any, ...] | dict[str, Any] | None = None) -> int:
    """Giữ hàm tương thích nếu module khác gọi Q.execute."""
    return 0


def query_df(sql: str, params: tuple[Any, ...] | dict[str, Any] | None = None) -> pd.DataFrame:
    """Trả về bảng dữ liệu kiểm tra chất lượng dưới dạng DataFrame."""
    return pd.DataFrame(_INSPECTIONS)


def record_inspection(
    ma_lsx: str,
    ma_tram: str,
    so_mau: int,
    so_dat: int,
    ma_loi: str | None = None,
    so_luong_loi: int = 0,
    ma_nv_qc: str | None = None,
    ts: str | None = None,
) -> dict[str, Any]:
    """Ghi nhận kết quả kiểm tra chất lượng và kiểm tra quy tắc dữ liệu."""
    lsx = str(ma_lsx).strip()
    tram = str(ma_tram).strip()
    mau = int(so_mau)
    dat = int(so_dat)
    loi = int(so_luong_loi)
    code = None if ma_loi in (None, "", "NONE") else str(ma_loi).strip()

    if not lsx:
        raise ValueError("Vui lòng nhập mã lệnh sản xuất (ma_lsx).")
    if not tram:
        raise ValueError("Vui lòng chọn trạm kiểm tra (ma_tram).")
    if mau <= 0:
        raise ValueError("Số mẫu phải lớn hơn 0.")
    if dat < 0 or loi < 0:
        raise ValueError("Số đạt và số lỗi không được nhỏ hơn 0.")
    if dat + loi > mau:
        raise ValueError(f"Tổng số đạt + số lỗi ({dat + loi}) không được vượt quá số mẫu ({mau}).")
    if loi > 0 and not code:
        raise ValueError("Vui lòng chọn mã lỗi khi số lỗi lớn hơn 0.")

    record = {
        "ma_lsx": lsx,
        "ma_tram": tram,
        "so_mau": mau,
        "so_dat": dat,
        "ma_loi": code,
        "so_luong_loi": loi,
        "ma_nv_qc": ma_nv_qc,
        "ts": ts or now_str(),
    }
    _INSPECTIONS.append(record)
    return record


def defect_rate_by_station() -> pd.DataFrame:
    """Tổng hợp số mẫu, số lỗi và tỷ lệ lỗi (%) theo từng trạm."""
    if not _INSPECTIONS:
        return pd.DataFrame(columns=["ma_tram", "tong_mau", "tong_loi", "ty_le_loi_pct"])

    df = pd.DataFrame(_INSPECTIONS)
    grouped = (
        df.groupby("ma_tram", as_index=False)
        .agg(
            tong_mau=("so_mau", "sum"),
            tong_loi=("so_luong_loi", "sum"),
        )
    )
    grouped["ty_le_loi_pct"] = grouped.apply(
        lambda r: round((r["tong_loi"] / r["tong_mau"]) * 100, 2) if r["tong_mau"] > 0 else 0.0,
        axis=1,
    )
    return grouped.sort_values(by="ty_le_loi_pct", ascending=False).reset_index(drop=True)


def pareto_defects() -> pd.DataFrame:
    """Tính số lượng lỗi và tỷ lệ tích lũy (%) theo mã lỗi để vẽ biểu đồ Pareto."""
    if not _INSPECTIONS:
        return pd.DataFrame(columns=["ma_loi", "so_luong_loi", "cumulative_pct"])

    df = pd.DataFrame(_INSPECTIONS)
    df_err = df[(df["so_luong_loi"] > 0) & (df["ma_loi"].notna()) & (df["ma_loi"] != "")].copy()
    if df_err.empty:
        return pd.DataFrame(columns=["ma_loi", "so_luong_loi", "cumulative_pct"])

    pareto = (
        df_err.groupby("ma_loi", as_index=False)["so_luong_loi"]
        .sum()
        .sort_values(by="so_luong_loi", ascending=False)
        .reset_index(drop=True)
    )
    total_defects = pareto["so_luong_loi"].sum()
    pareto["cumulative_pct"] = (
        pareto["so_luong_loi"].cumsum() / total_defects * 100 if total_defects > 0 else 0.0
    ).round(2)
    return pareto


def quality_alerts() -> list[dict[str, Any]]:
    """Trả về danh sách cảnh báo khi tỷ lệ lỗi của trạm vượt ngưỡng quy định."""
    rates_df = defect_rate_by_station()
    if rates_df.empty:
        return []

    alerts: list[dict[str, Any]] = []
    threshold_pct = ALERT_DEFECT_RATE_THRESHOLD * 100
    for _, row in rates_df.iterrows():
        rate_pct = float(row["ty_le_loi_pct"])
        if rate_pct > threshold_pct:
            alerts.append(
                {
                    "ma_tram": row["ma_tram"],
                    "ty_le_loi_pct": rate_pct,
                    "message": (
                        f"Trạm {row['ma_tram']} có tỷ lệ lỗi {rate_pct:.2f}% "
                        f"(vượt ngưỡng {threshold_pct:.2f}%)."
                    ),
                }
            )
    return alerts