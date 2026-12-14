from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "mes.db"
MA_LOI_CSV = BASE_DIR / "data" / "csv" / "ma_loi.csv"
ALERT_DEFECT_RATE_THRESHOLD_PCT = 5.0


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def query_df(sql: str, params: tuple[Any, ...] | list[Any] = ()) -> pd.DataFrame:
    with _connect() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def execute(sql: str, params: tuple[Any, ...] | list[Any] = ()) -> int:
    with _connect() as conn:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.rowcount


def _ensure_qc_table() -> None:
    execute(
        """
        CREATE TABLE IF NOT EXISTS kiem_tra_chat_luong (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ma_lsx TEXT NOT NULL,
            ma_tram TEXT NOT NULL,
            so_mau INTEGER NOT NULL,
            so_dat INTEGER NOT NULL,
            ma_loi TEXT,
            so_luong_loi INTEGER NOT NULL DEFAULT 0,
            ma_nv_qc TEXT,
            ts TEXT NOT NULL
        )
        """
    )


def get_stations() -> list[str]:
    df = query_df("SELECT ma_tram FROM tram ORDER BY thu_tu_tren_day_chuyen ASC")
    if not df.empty and "ma_tram" in df.columns:
        return [str(x).strip() for x in df["ma_tram"].dropna().tolist() if str(x).strip()]
    return ["T1", "T2", "T3", "T4", "T5"]


def get_defect_codes(ma_tram: str | None = None) -> list[str]:
    if MA_LOI_CSV.exists():
        df = pd.read_csv(MA_LOI_CSV)
        if not df.empty and "ma_loi" in df.columns:
            if ma_tram and "ma_tram_phat_sinh" in df.columns:
                sub = df[df["ma_tram_phat_sinh"].astype(str).str.strip() == str(ma_tram).strip()]
                codes = sub["ma_loi"].dropna().astype(str).str.strip().tolist()
                if codes:
                    return ["NONE"] + codes
            codes = df["ma_loi"].dropna().astype(str).str.strip().tolist()
            if codes:
                return ["NONE"] + codes
    return ["NONE", "L-01", "L-02", "L-03", "L-04", "L-05"]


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
    _ensure_qc_table()
    lsx = str(ma_lsx).strip()
    tram = str(ma_tram).strip()
    mau = int(so_mau)
    dat = int(so_dat)
    loi = int(so_luong_loi)
    code = None if ma_loi in (None, "", "NONE") else str(ma_loi).strip()
    timestamp = ts or now_str()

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

    execute(
        """
        INSERT INTO kiem_tra_chat_luong (
            ma_lsx, ma_tram, so_mau, so_dat, ma_loi, so_luong_loi, ma_nv_qc, ts
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (lsx, tram, mau, dat, code, loi, ma_nv_qc, timestamp),
    )
    return {
        "ma_lsx": lsx,
        "ma_tram": tram,
        "so_mau": mau,
        "so_dat": dat,
        "ma_loi": code,
        "so_luong_loi": loi,
        "ma_nv_qc": ma_nv_qc,
        "ts": timestamp,
    }


def defect_rate_by_station() -> pd.DataFrame:
    _ensure_qc_table()
    stations = get_stations()
    df = query_df(
        """
        SELECT
            ma_tram,
            SUM(so_mau) AS tong_mau,
            SUM(so_dat) AS tong_dat,
            SUM(so_luong_loi) AS tong_loi
        FROM kiem_tra_chat_luong
        GROUP BY ma_tram
        """
    )
    if df.empty:
        return pd.DataFrame(
            [{"ma_tram": s, "tong_mau": 0, "tong_dat": 0, "tong_loi": 0, "ty_le_loi_pct": 0.0} for s in stations]
        )

    df["ty_le_loi_pct"] = df.apply(
        lambda r: round((r["tong_loi"] / r["tong_mau"]) * 100, 2) if r["tong_mau"] and r["tong_mau"] > 0 else 0.0,
        axis=1,
    )
    return df.sort_values(by="ty_le_loi_pct", ascending=False).reset_index(drop=True)


def pareto_defects() -> pd.DataFrame:
    _ensure_qc_table()
    df = query_df(
        """
        SELECT
            ma_loi,
            SUM(so_luong_loi) AS so_luong_loi
        FROM kiem_tra_chat_luong
        WHERE so_luong_loi > 0 AND ma_loi IS NOT NULL AND TRIM(ma_loi) != ''
        GROUP BY ma_loi
        ORDER BY so_luong_loi DESC
        """
    )
    if df.empty:
        return pd.DataFrame(columns=["ma_loi", "so_luong_loi", "cumulative_pct"])

    total = df["so_luong_loi"].sum()
    df["cumulative_pct"] = (df["so_luong_loi"].cumsum() / total * 100 if total > 0 else 0.0).round(2)
    return df


def quality_alerts() -> list[dict[str, Any]]:
    rates_df = defect_rate_by_station()
    if rates_df.empty:
        return []

    alerts: list[dict[str, Any]] = []
    for _, row in rates_df.iterrows():
        rate_pct = float(row["ty_le_loi_pct"] or 0.0)
        if rate_pct > ALERT_DEFECT_RATE_THRESHOLD_PCT:
            alerts.append(
                {
                    "ma_tram": row["ma_tram"],
                    "ty_le_loi_pct": rate_pct,
                    "message": (
                        f"Trạm {row['ma_tram']} có tỷ lệ lỗi {rate_pct:.2f}% "
                        f"(vượt ngưỡng {ALERT_DEFECT_RATE_THRESHOLD_PCT:.2f}%)."
                    ),
                }
            )
    return alerts
