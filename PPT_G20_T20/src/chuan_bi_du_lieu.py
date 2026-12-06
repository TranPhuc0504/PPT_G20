"""Chuẩn bị dữ liệu (Đề 20): từ analysis_snapshot_updated.csv tạo lưới f1, f2, f4 cho đoạn A, B.

Chạy: python src\\chuan_bi_du_lieu.py
Ghi: data/segment_A.csv, data/segment_B.csv, data/grid_*_timestamps_f*.csv, results/kiem_tra_du_lieu/kiem_tra_du_lieu.csv
"""
import csv
import statistics
from datetime import datetime

from mo_hinh import ROOT, data_dir, load_config, write_csv

LOI, CANH_BAO, THONG_TIN = "LỖI", "CẢNH BÁO", "THÔNG TIN"
LOAI_NHAN = {"human_verified": "Đã nghiệm thu",
             "reviewed_pending_acceptance": "Đã rà soát, chờ nghiệm thu",
             "unreviewed_prelabel": "Nhãn máy, chưa rà soát"}


# 1. Đọc một đoạn từ snapshot

def doc_doan(path, seg):
    # Lấy các ảnh có analysis_segment = seg, sắp theo thời gian; trả về danh sách dòng, t (phút), y (số xe)
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["analysis_segment"] == seg]
    for r in rows:
        r["ts"] = datetime.fromisoformat(r["timestamp"])       # chuỗi ISO 8601 -> thời điểm (có múi giờ)
    rows.sort(key=lambda r: r["ts"])                           # sắp theo thời gian tăng dần
    t0 = rows[0]["ts"]
    t = [(r["ts"] - t0).total_seconds() / 60.0 for r in rows]  # phút tính từ ảnh đầu
    y = [float(r["total_count"]) for r in rows]                # tổng số xe trong ảnh
    return rows, t, y


# 2. Kiểm tra dữ liệu theo quy định

def kiem_tra(rows, t, y, cfg):
    # Trả về danh sách (tên kiểm tra, giá trị, mức); mức LỖI là vi phạm, phải dừng
    kq = []
    n = len(t)
    dt = [(t[i + 1] - t[i]) * 60.0 for i in range(n - 1)]      # bước thời gian giữa 2 ảnh (giây)
    med = statistics.median([d for d in dt if d > 0])           # bước trung vị
    kq.append(("Số ảnh", n, "OK" if cfg["min_obs"] <= n <= cfg["max_obs"] else LOI))
    trung = sum(1 for d in dt if d <= 0)                        # hai ảnh cùng thời điểm
    kq.append(("Số cặp ảnh trùng thời điểm", trung, "OK" if trung == 0 else LOI))
    kq.append(("Bước nhỏ nhất (giây)", round(min(dt), 3), THONG_TIN))
    kq.append(("Bước trung vị h0 (giây)", round(med, 3), THONG_TIN))
    kq.append(("Bước lớn nhất (giây)", round(max(dt), 3), THONG_TIN))
    gap = sum(1 for d in dt if d > cfg["gap_factor"] * med)    # khoảng trống > 3 lần trung vị
    kq.append(("Khoảng trống > %g lần trung vị" % cfg["gap_factor"], gap, "OK" if gap == 0 else LOI))
    rec = len(set(r["recording_id"] for r in rows))             # số lần ghi hình khác nhau
    kq.append(("Số lần ghi hình (recording)", rec, "OK" if rec == 1 else LOI))
    xau = sum(1 for v in y if not (v == v) or v < 0)            # y là NaN hoặc âm
    kq.append(("Số ảnh có số xe âm hoặc trống", xau, "OK" if xau == 0 else LOI))
    kq.append(("Độ dài đoạn (phút)", round(t[-1], 4), THONG_TIN))
    kq.append(("Số xe trung bình các ảnh (xe)", round(statistics.mean(y), 2), THONG_TIN))
        # Đếm số ảnh theo từng loại nhãn: chỉ để báo cáo, KHÔNG lọc dòng (dùng đủ mọi ảnh của đoạn)
    dem = {}
    for r in rows:
        dem[r["label_status"]] = dem.get(r["label_status"], 0) + 1
    for k in sorted(dem):
        kq.append(("Số ảnh nhãn %s" % k, dem[k], LOAI_NHAN.get(k, k)))
    return kq


# 3. Làm thưa lưới: giữ mốc 0, f, 2f, ... và luôn giữ mốc cuối

def lam_thua(t, y, f):
    idx = list(range(0, len(t), f))
    if idx[-1] != len(t) - 1:
        idx.append(len(t) - 1)                                  # cùng hai đầu với lưới gốc
    return [t[i] for i in idx], [y[i] for i in idx]


def main():
    cfg = load_config()
    snap = ROOT / cfg["snapshot_path"]                          # data/analysis_snapshot_updated.csv
    if not snap.exists():
        raise SystemExit("Không thấy %s. Chép shared/analysis_snapshot_updated.csv vào thư mục data/." % snap)
    bao_cao, co_loi = [], False
    for seg in cfg["segments"]:
        rows, t, y = doc_doan(snap, seg)
        for ten, gt, muc in kiem_tra(rows, t, y, cfg):
            bao_cao.append((seg, ten, gt, muc))
            co_loi = co_loi or muc == LOI
        # Bảng đoạn (giữ tên cột gốc của snapshot để tra lại ảnh)
        with open(data_dir() / ("segment_%s.csv" % seg), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["image_id", "timestamp", "t_min", "y_total_count", "label_status", "recording_id"])
            for r, ti, yi in zip(rows, t, y):
                w.writerow([r["image_id"], r["timestamp"], ti, yi, r["label_status"], r["recording_id"]])
        # Lưới f1 (gốc), f2, f4: 2 cột t_min, y để mo_hinh.py đọc
        for f in cfg["thin_factors"]:
            g, yg = lam_thua(t, y, f)
            with open(data_dir() / ("grid_%s_timestamps_f%d.csv" % (seg, f)), "w", newline="",
                      encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["t_min", "y"])
                w.writerows(zip(g, yg))
            bao_cao.append((seg, "Lưới f%d: số mốc" % f, len(g), "OK" if len(g) >= 2 else LOI))
            bao_cao.append((seg, "Lưới f%d: đầu..cuối (phút)" % f, "%.4f..%.4f" % (g[0], g[-1]), THONG_TIN))
    write_csv("kiem_tra_du_lieu.csv", ["Đoạn", "Kiểm tra", "Giá trị", "Mức"], bao_cao)
    print("%-4s %-34s %-22s %s" % ("Đoạn", "Kiểm tra", "Giá trị", "Mức"))
    for r in bao_cao:
        print("%-4s %-34s %-22s %s" % r)
    if co_loi:
        raise SystemExit("\nCÓ LỖI: xem results/kiem_tra_du_lieu/kiem_tra_du_lieu.csv. Không chạy bước sau.")
    print("\nDữ liệu hợp lệ. Đã ghi data/segment_*.csv và data/grid_*_timestamps_f*.csv")
    print("LƯU Ý: dùng đủ mọi ảnh, không lọc theo label_status; còn ảnh chưa nghiệm thu -> kết quả là SƠ BỘ.")


if __name__ == "__main__":
    main()