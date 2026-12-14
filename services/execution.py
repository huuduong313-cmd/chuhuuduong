from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

# Nếu dự án có sẵn hàm kết nối / truy vấn DB, có thể dùng lại:
# from db import query_df, execute, now_str

_ORDERS: dict[str, dict[str, Any]] = {}
_WIP: dict[str, dict[str, Any]] = {}
_EXECUTION_LOGS: list[dict[str, Any]] = []
_LOT_TRACES: list[dict[str, Any]] = []


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _default_routing() -> list[str]:
    return ["ST01", "ST02", "ST03", "ST04"]


def ensure_sample_data() -> None:
    """Khởi tạo dữ liệu mẫu nếu bộ nhớ chưa có lệnh sản xuất nào."""
    if _ORDERS and _WIP:
        return

    sample_orders = [
        {
            "ma_lsx": "WO-101",
            "ma_sp": "SP-A",
            "so_luong_ke_hoach": 100,
            "trang_thai": "RELEASED",
            "routing": ["ST01", "ST02", "ST03", "ST04"],
            "step_idx": 0,
            "ma_lo": "LOT-M01",
        },
        {
            "ma_lsx": "WO-102",
            "ma_sp": "SP-B",
            "so_luong_ke_hoach": 80,
            "trang_thai": "IN_PROGRESS",
            "routing": ["ST01", "ST02", "ST04"],
            "step_idx": 1,
            "ma_lo": "LOT-M02",
        },
    ]

    for item in sample_orders:
        oid = item["ma_lsx"]
        _ORDERS[oid] = dict(item)
        current_station = item["routing"][item["step_idx"]]
        _WIP[oid] = {
            "ma_lsx": oid,
            "ma_sp": item["ma_sp"],
            "ma_tram": current_station,
            "trang_thai": item["trang_thai"],
            "so_luong_wip": item["so_luong_ke_hoach"],
            "ma_lo": item["ma_lo"],
            "cap_nhat_luc": _now_str(),
        }
        if not any(t["ma_lsx"] == oid for t in _LOT_TRACES):
            _LOT_TRACES.append(
                {
                    "ma_lo": item["ma_lo"],
                    "ma_lsx": oid,
                    "ma_sp": item["ma_sp"],
                    "ma_tram": current_station,
                    "so_luong": item["so_luong_ke_hoach"],
                    "thoi_gian": _now_str(),
                }
            )


def apply_simulation_results(rows: list[dict[str, Any]]) -> None:
    """Cập nhật trạng thái WIP và nhật ký từ kết quả mô phỏng trạm."""
    ensure_sample_data()
    for r in rows:
        oid = str(r.get("ma_lsx") or r.get("order_id") or "").strip()
        if not oid:
            continue
        station = str(r.get("ma_tram") or r.get("station") or "ST01")
        qty = int(r.get("so_luong_wip") or r.get("wip_qty") or r.get("qty") or 50)
        status = str(r.get("trang_thai") or r.get("status") or "IN_PROGRESS")
        lot_id = str(r.get("ma_lo") or r.get("lot_id") or f"LOT-{oid}")

        if oid not in _ORDERS:
            _ORDERS[oid] = {
                "ma_lsx": oid,
                "ma_sp": str(r.get("ma_sp") or "SP-SIM"),
                "so_luong_ke_hoach": qty,
                "trang_thai": status,
                "routing": _default_routing(),
                "step_idx": 0,
                "ma_lo": lot_id,
            }
        else:
            _ORDERS[oid]["trang_thai"] = status

        _WIP[oid] = {
            "ma_lsx": oid,
            "ma_sp": _ORDERS[oid]["ma_sp"],
            "ma_tram": station,
            "trang_thai": status,
            "so_luong_wip": qty,
            "ma_lo": lot_id,
            "cap_nhat_luc": _now_str(),
        }
        _EXECUTION_LOGS.append(
            {
                "thoi_gian": _now_str(),
                "ma_lsx": oid,
                "ma_tram": station,
                "hanh_dong": "SIMULATE",
                "so_luong": qty,
                "ma_lo": lot_id,
            }
        )


def wip_status() -> list[dict[str, Any]]:
    """Trả về danh sách trạng thái WIP hiện tại (không báo lỗi TODO)."""
    ensure_sample_data()
    active_rows = [
        dict(row)
        for row in _WIP.values()
        if row.get("trang_thai") != "COMPLETED" and int(row.get("so_luong_wip", 0)) > 0
    ]
    return active_rows


def next_station(ma_lsx: str) -> str:
    """Trả về trạm kế tiếp của lệnh sản xuất."""
    ensure_sample_data()
    oid = str(ma_lsx).strip()
    if oid not in _ORDERS:
        raise ValueError(f"Không tìm thấy lệnh sản xuất: {oid}")

    order = _ORDERS[oid]
    routing: list[str] = order.get("routing") or _default_routing()
    idx = int(order.get("step_idx", 0))
    if idx + 1 < len(routing):
        return routing[idx + 1]
    return "HOAN_TAT"


def input_quantity(ma_lsx: str) -> int:
    """Trả về số lượng đầu vào hiện tại của lệnh tại công đoạn đang xử lý."""
    ensure_sample_data()
    oid = str(ma_lsx).strip()
    if oid not in _WIP:
        raise ValueError(f"Lệnh {oid} hiện không có trong danh sách WIP.")
    return int(_WIP[oid].get("so_luong_wip", 0))


def start_operation(ma_lsx: str) -> dict[str, Any]:
    """Bắt đầu thực thi công đoạn hiện tại cho lệnh sản xuất."""
    ensure_sample_data()
    oid = str(ma_lsx).strip()
    if oid not in _WIP or oid not in _ORDERS:
        raise ValueError(f"Không tìm thấy lệnh {oid} trong WIP.")

    wip_row = _WIP[oid]
    if wip_row["trang_thai"] == "COMPLETED":
        raise ValueError(f"Lệnh {oid} đã hoàn thành toàn bộ công đoạn.")

    wip_row["trang_thai"] = "IN_PROGRESS"
    wip_row["cap_nhat_luc"] = _now_str()
    _ORDERS[oid]["trang_thai"] = "IN_PROGRESS"

    log_entry = {
        "thoi_gian": _now_str(),
        "ma_lsx": oid,
        "ma_tram": wip_row["ma_tram"],
        "hanh_dong": "START",
        "so_luong": int(wip_row["so_luong_wip"]),
        "ma_lo": wip_row["ma_lo"],
    }
    _EXECUTION_LOGS.append(log_entry)
    return log_entry


def finish_operation(
    ma_lsx: str,
    good_qty: int = 0,
    scrap_qty: int = 0,
    ok_qty: int | None = None,
    ng_qty: int | None = None,
) -> dict[str, Any]:
    """Kết thúc công đoạn, cập nhật số đạt/số lỗi và chuyển trạm hoặc hoàn tất lệnh."""
    ensure_sample_data()
    oid = str(ma_lsx).strip()
    if oid not in _WIP or oid not in _ORDERS:
        raise ValueError(f"Không tìm thấy lệnh {oid} trong WIP.")

    good = int(ok_qty if ok_qty is not None else good_qty)
    scrap = int(ng_qty if ng_qty is not None else scrap_qty)

    if good < 0 or scrap < 0:
        raise ValueError("Số đạt và số lỗi không được nhỏ hơn 0.")
    if good == 0 and scrap == 0:
        raise ValueError("Vui lòng nhập số đạt hoặc số lỗi lớn hơn 0 trước khi kết thúc.")

    wip_row = _WIP[oid]
    current_wip = int(wip_row["so_luong_wip"])
    if good + scrap > current_wip:
        raise ValueError(
            f"Tổng số đạt + số lỗi ({good + scrap}) vượt quá số lượng WIP hiện tại ({current_wip})."
        )

    order = _ORDERS[oid]
    routing: list[str] = order.get("routing") or _default_routing()
    step_idx = int(order.get("step_idx", 0))
    current_station = wip_row["ma_tram"]

    log_entry = {
        "thoi_gian": _now_str(),
        "ma_lsx": oid,
        "ma_tram": current_station,
        "hanh_dong": "FINISH",
        "so_dat": good,
        "so_loi": scrap,
        "ma_lo": wip_row["ma_lo"],
    }
    _EXECUTION_LOGS.append(log_entry)

    if good == 0:
        wip_row["so_luong_wip"] = 0
        wip_row["trang_thai"] = "SCRAPPED"
        order["trang_thai"] = "SCRAPPED"
    elif step_idx + 1 < len(routing):
        order["step_idx"] = step_idx + 1
        next_st = routing[order["step_idx"]]
        wip_row["ma_tram"] = next_st
        wip_row["so_luong_wip"] = good
        wip_row["trang_thai"] = "WAITING"
        wip_row["cap_nhat_luc"] = _now_str()
        order["trang_thai"] = "IN_PROGRESS"

        _LOT_TRACES.append(
            {
                "ma_lo": wip_row["ma_lo"],
                "ma_lsx": oid,
                "ma_sp": order["ma_sp"],
                "ma_tram": next_st,
                "so_luong": good,
                "thoi_gian": _now_str(),
            }
        )
    else:
        wip_row["so_luong_wip"] = 0
        wip_row["trang_thai"] = "COMPLETED"
        wip_row["cap_nhat_luc"] = _now_str()
        order["trang_thai"] = "COMPLETED"

    return log_entry


def trace_order(ma_lsx: str) -> list[dict[str, Any]]:
    """Truy xuất lịch sử thực thi theo mã lệnh sản xuất."""
    ensure_sample_data()
    oid = str(ma_lsx).strip()
    if not oid:
        return list(_EXECUTION_LOGS)
    return [row for row in _EXECUTION_LOGS if str(row.get("ma_lsx", "")).lower() == oid.lower()]


def trace_lot(ma_lo: str) -> list[dict[str, Any]]:
    """Truy xuất lịch sử dịch chuyển và lệnh sản xuất theo mã lô vật tư."""
    ensure_sample_data()
    lot = str(ma_lo).strip()
    if not lot:
        return list(_LOT_TRACES)
    return [row for row in _LOT_TRACES if str(row.get("ma_lo", "")).lower() == lot.lower()]


def to_dataframe(rows: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(rows) if rows else pd.DataFrame()
