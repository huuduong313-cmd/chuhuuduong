"""M6 Thiết bị, dừng máy và OEE."""
import pandas as pd

from db.database import execute, query_df
from services.common import minutes_between, to_dt


def record_downtime(ma_tb, bat_dau, ket_thuc, ma_nguyen_nhan, ma_lsx=None, ghi_chu=None):
<<<<<<< HEAD
    """Ghi nhận sự kiện dừng máy sau khi kiểm tra tính hợp lệ thời gian."""
    s_dt = to_dt(bat_dau)
    e_dt = to_dt(ket_thuc)

    if not ma_tb or not str(ma_tb).strip():
        raise ValueError("Mã thiết bị không được để trống.")
    if not ma_nguyen_nhan or not str(ma_nguyen_nhan).strip():
        raise ValueError("Mã nguyên nhân dừng máy không được để trống.")
    if e_dt <= s_dt:
        raise ValueError("Thời điểm kết thúc phải lớn hơn thời điểm bắt đầu.")

    sql = """
        INSERT INTO dung_may (
            ma_tb, ma_lsx, thoi_diem_bat_dau, thoi_diem_ket_thuc,
            ma_nguyen_nhan, ghi_chu
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """
    return execute(
        sql,
        (
            str(ma_tb).strip(),
            ma_lsx,
            s_dt.isoformat(sep=" "),
            e_dt.isoformat(sep=" "),
            str(ma_nguyen_nhan).strip(),
            ghi_chu,
        ),
    )
=======
    # TODO Buổi 4: viết hàm record_downtime theo danh mục hàm (Bước 5, mục 4).
    raise NotImplementedError("TODO Buổi 4: record_downtime")
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2


def downtime_summary():
    """Tổng phút dừng theo trạm và nguyên nhân."""
<<<<<<< HEAD
    sql = """
        SELECT
            COALESCE(t.ma_tram, tb.ma_tram, dm.ma_tb) AS ma_tram,
            dm.ma_nguyen_nhan,
            ROUND(
                SUM(
                    MAX(
                        0.0,
                        (julianday(dm.thoi_diem_ket_thuc) - julianday(dm.thoi_diem_bat_dau)) * 24.0 * 60.0
                    )
                ),
                2
            ) AS tong_phut_dung,
            COUNT(*) AS so_lan_dung
        FROM dung_may dm
        LEFT JOIN thiet_bi tb ON dm.ma_tb = tb.ma_tb
        LEFT JOIN tram t ON tb.ma_tram = t.ma_tram
        GROUP BY
            COALESCE(t.ma_tram, tb.ma_tram, dm.ma_tb),
            dm.ma_nguyen_nhan
        ORDER BY ma_tram, tong_phut_dung DESC
    """
    return query_df(sql)
=======
    # TODO Buổi 5: viết hàm downtime_summary theo danh mục hàm (Bước 5, mục 4).
    raise NotImplementedError("TODO Buổi 5: downtime_summary")
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2


def _overlap(a0, a1, b0, b1):
    s, e = max(to_dt(a0), to_dt(b0)), min(to_dt(a1), to_dt(b1))
    return max(0.0, (e - s).total_seconds() / 60)


def calc_oee(ma_tram, tu, den):
<<<<<<< HEAD
    """OEE = A x P x Q của một trạm trong khoảng [tu, den]."""
    tu_dt = to_dt(tu)
    den_dt = to_dt(den)
    if den_dt <= tu_dt:
        return {"ma_tram": ma_tram, "A": 0.0, "P": 0.0, "Q": 0.0, "OEE": 0.0}

    tong_phut_khung = max(0.0, (den_dt - tu_dt).total_seconds() / 60.0)

    dt_rows = query_df(
        """
        SELECT
            dm.thoi_diem_bat_dau,
            dm.thoi_diem_ket_thuc,
            COALESCE(dm.ma_nguyen_nhan, '') AS ma_nguyen_nhan
        FROM dung_may dm
        JOIN thiet_bi tb ON dm.ma_tb = tb.ma_tb
        WHERE tb.ma_tram = ?
        """,
        (ma_tram,),
    )

    phut_ke_hoach_tru = 0.0
    phut_dung_kha_dung = 0.0
    for _, row in dt_rows.iterrows():
        ov = _overlap(row["thoi_diem_bat_dau"], row["thoi_diem_ket_thuc"], tu_dt, den_dt)
        if ov <= 0:
            continue
        reason_text = str(row["ma_nguyen_nhan"]).strip().lower()
        if any(
            k in reason_text
            for k in ("ke_hoach", "kế hoạch", "ke hoach", "bao_tri", "bảo trì", "planned")
        ):
            phut_ke_hoach_tru += ov
        else:
            phut_dung_kha_dung += ov

    thoi_gian_ke_hoach = max(0.0, tong_phut_khung - phut_ke_hoach_tru)
    if thoi_gian_ke_hoach <= 0:
        return {"ma_tram": ma_tram, "A": 0.0, "P": 0.0, "Q": 0.0, "OEE": 0.0}

    thoi_gian_chay = max(0.0, thoi_gian_ke_hoach - phut_dung_kha_dung)
    a_val = min(1.0, max(0.0, thoi_gian_chay / thoi_gian_ke_hoach))

    nk_rows = query_df(
        """
        SELECT
            thoi_diem_bat_dau,
            thoi_diem_ket_thuc,
            COALESCE(so_luong_dat, 0) AS so_luong_dat,
            COALESCE(so_luong_loi, 0) AS so_luong_loi
        FROM nhat_ky_cong_doan
        WHERE ma_tram = ?
          AND thoi_diem_bat_dau < ?
          AND thoi_diem_ket_thuc > ?
        """,
        (ma_tram, den_dt.isoformat(sep=" "), tu_dt.isoformat(sep=" ")),
    )

    tong_dat = 0.0
    tong_loi = 0.0
    tong_phut_nhat_ky_trong_khung = 0.0

    for _, r in nk_rows.iterrows():
        ov = _overlap(r["thoi_diem_bat_dau"], r["thoi_diem_ket_thuc"], tu_dt, den_dt)
        dur = max(1e-9, minutes_between(r["thoi_diem_bat_dau"], r["thoi_diem_ket_thuc"]))
        ratio = min(1.0, max(0.0, ov / dur)) if ov > 0 else 0.0

        tong_dat += float(r["so_luong_dat"]) * ratio
        tong_loi += float(r["so_luong_loi"]) * ratio
        tong_phut_nhat_ky_trong_khung += ov

    tong_san_xuat = tong_dat + tong_loi
    p_val = (
        min(1.0, max(0.0, tong_phut_nhat_ky_trong_khung / thoi_gian_chay))
        if (thoi_gian_chay > 0 and tong_san_xuat > 0)
        else 0.0
    )
    q_val = (
        min(1.0, max(0.0, tong_dat / tong_san_xuat))
        if tong_san_xuat > 0
        else 0.0
    )
    oee_val = round(a_val * p_val * q_val, 4)

    return {
        "ma_tram": ma_tram,
        "A": round(a_val, 4),
        "P": round(p_val, 4),
        "Q": round(q_val, 4),
        "OEE": oee_val,
    }
=======
    """OEE = A x P x Q của một trạm trong khoảng [tu, den].

    Thời gian kế hoạch = (den - tu) trừ bảo trì định kỳ (nhóm 'kế hoạch').
    A: trừ dừng máy ảnh hưởng 'khả dụng'. P: thời gian chuẩn x sản lượng / thời gian chạy.
    Q: số đạt / tổng số sản xuất.
    """
    # TODO Buổi 5: viết hàm calc_oee theo danh mục hàm (Bước 5, mục 4).
    raise NotImplementedError("TODO Buổi 5: calc_oee")
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2


def oee_all(tu, den):
    stations = query_df("SELECT ma_tram FROM tram ORDER BY thu_tu_tren_day_chuyen")["ma_tram"]
    return pd.DataFrame([calc_oee(s, tu, den) for s in stations])


def production_window():
    """Khoảng thời gian từ lúc trạm đầu bắt đầu đến lúc công đoạn cuối kết thúc (mặc định để tính OEE)."""
    r = query_df("SELECT MIN(thoi_diem_bat_dau) a, MAX(thoi_diem_ket_thuc) b FROM nhat_ky_cong_doan")
<<<<<<< HEAD
    return (r.a[0], r.b[0]) if r.a[0] else (None, None)
=======
    return (r.a[0], r.b[0]) if r.a[0] else (None, None)
>>>>>>> b2a5f600ea8f98a97f62c616200d16cec2c40bd2
