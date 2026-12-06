# -*- coding: utf-8 -*-
"""Tổng hợp SAI SỐ DỮ LIỆU từ quá trình rà soát ảnh (dòng 24 bảng tiến độ) -> mục 6.3 báo cáo PPT.

Mọi con số đều ĐỌC TỪ FILE THẬT, không gõ tay:
  - review_log.csv    : lấy DÒNG MỚI NHẤT của mỗi ảnh (số thêm/xóa/sửa là so với prelabel);
                        đọc lại phần ghi chú do tool sinh (Thêm/Xóa/Đổi lớp theo lớp) để chia theo lớp.
  - crosscheck_log.csv: các dòng disagree (kiểm chéo nội bộ random + liên nhóm G19) có MÔ TẢ DO NGƯỜI VIẾT
                        -> gợi ý ca DEC của thầy (máy chỉ gợi ý, nhóm xác nhận).
  - 2 thư mục nhãn (tùy chọn): prelabel và nhãn cuối -> đếm CHÍNH XÁC số xe theo lớp.
  - File kiểm định của GV (tùy chọn): Gxx_nhan_xet_audit_tung_anh.xlsx -> cổng chất lượng, lỗi GV xác nhận
    theo loại, nhầm lớp, kết luận từng ảnh, tag DEC (theo cách gắn mã của GV). Cần openpyxl để đọc.

CÁCH 1 - trong gói PPT (main.py tự gọi, không cần tham số):
  python src/tong_hop_sai_so_du_lieu.py
  Đọc data/review_log.csv, data/crosscheck_log.csv, data/*nhan_xet_audit*.xlsx (nếu có); ghi results/sai_so_du_lieu/nhom_ra_soat/ra_soat_*.csv
  và results/sai_so_du_lieu/danh_gia_giang_vien/kiem_dinh_*.csv (file Excel tổng hợp do xuat_excel.py tạo)
  Chưa có data/review_log.csv thì bỏ qua (không lỗi).

CÁCH 2 - ở Traffic_BTL, ra file Excel để dán link (dòng 24):
  python tong_hop_sai_so_du_lieu.py --log groups\\G20\\review_log.csv --cc groups\\G20\\crosscheck_log.csv ^
      --nhan-dau groups\\G20\\labels --nhan-cuoi labels_v6_sach
  Ghi thư mục sai_so_du_lieu\\ : tong_hop_sai_so_du_lieu.xlsx + các file .csv.
"""
import argparse, csv, io, math, re, sys
from collections import Counter
from pathlib import Path

LOP = ["xe 2 bánh", "xe buýt", "ô tô", "xe tải"]          # 0, 1, 2, 3 theo đúng thứ tự chuẩn
MAU_LOP = r"(\d+) (xe 2 bánh|xe buýt|ô tô|xe tải)"
DEC = [
    ("DEC-01", "Đèn đêm chói lóa / vỡ hạt / không thấy thân xe", "Không vẽ, xóa box đoán mò", "Khung thừa"),
    ("DEC-02", "Hàng xe đậu / đám đông chồng lấn, che khuất nặng", "Chỉ vẽ xe rõ ranh giới", "Sót xe hoặc gộp xe"),
    ("DEC-03", "Xe 2 bánh mờ / chồng chéo, box ôm người lái", "Gán 2-wheel, thu gọn box", "Sai khung (hình học)"),
    ("DEC-04", "Vật thể quá mờ / không chắc là phương tiện", "Không vẽ", "Khung thừa"),
    ("DEC-05", "Xe 3 bánh / xe ba gác (ngoài 4 lớp)", "Loại trừ, xóa box", "Khung thừa"),
    ("DEC-06", "Phân biệt car / bus / truck khi mờ hoặc góc đứng", "So tỷ lệ thân và bối cảnh", "Sai lớp"),
]
# Gợi ý ca DEC từ mô tả do NGƯỜI viết. Chỉ là gợi ý, nhóm xác nhận lại.
TU_KHOA = [
    (r"bao (cả |hết )?người|ôm người", "DEC-03"),
    (r"chưa (được )?bao sát|bao chưa sát|chưa sát", "DEC-03"),
    (r"2 xe .*cùng 1 khung|cùng một khung|gộp", "DEC-02"),
    (r"chói|lóa|vỡ hạt|đèn", "DEC-01"),
    (r"mờ|không rõ|không chắc", "DEC-04"),
    (r"3 bánh|ba gác", "DEC-05"),
    (r"sai lớp|nhầm lớp|đổi lớp|đổi sang|đổi thành", "DEC-06"),
    (r"thiếu|sót|chưa được bao(?! sát)", "Sót xe (DEC-02 hoặc DEC-04, xem ảnh)"),
    (r"trùng", "Khung trùng"),
    (r"người đi đường|dính người", "Khung thừa (không phải xe)"),
]
THEO_LOAI = {"geometry": "Sai khung", "missing": "Sót xe (DEC-02 hoặc DEC-04, xem ảnh)", "class": "DEC-06",
             "duplicate": "Khung trùng", "extra": "Khung thừa"}


def doc_csv(p):
    raw = Path(p).read_bytes()
    for enc in ("utf-8-sig", "cp1258", "cp1252"):
        try:
            t = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    d1 = t.splitlines()[0] if t.strip() else ""
    return list(csv.DictReader(io.StringIO(t), delimiter=";" if d1.count(";") > d1.count(",") else ","))


def so(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def tach_lop(s):
    d = Counter()
    for n, k in re.findall(MAU_LOP, s or ""):
        d[k] += int(n)
    return d


def dem_nhan(thu_muc):
    """id -> Counter số khung theo lớp (0..3) từ thư mục <id>.txt"""
    out = {}
    for f in Path(thu_muc).glob("*.txt"):
        c = Counter()
        for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
            q = ln.split()
            if len(q) >= 5:
                try:
                    c[int(float(q[0]))] += 1
                except ValueError:
                    pass
        out[f.stem] = c
    return out


def vn(x, le=2):
    """số kiểu Việt Nam: 1.234 và 5,25"""
    if isinstance(x, int):
        return f"{x:,}".replace(",", ".")
    s = f"{x:,.{le}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def ghi_csv(p, header, rows):
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def mo_ta_nguoi(r):
    """Phần mô tả do người kiểm viết (bỏ phần trả lời của G20 và phần 'đã sửa')."""
    t = (r.get("resolution") or "")
    if t.startswith("G19:"):
        t = t[4:].split("|")[0]
    return t.split(";")[0].strip()


def goi_y_dec(r):
    t = mo_ta_nguoi(r).lower()
    g = [d for pat, d in TU_KHOA if re.search(pat, t)]
    if not g:
        g = [THEO_LOAI.get((r.get("error_type") or "").strip().lower(), "chưa xếp được (xem ảnh)")]
    return "; ".join(dict.fromkeys(g))


def kiem_dinh_gv(path, sheets):
    """Đọc file kiểm định của GV (xlsx), thêm các bảng kiem_dinh_* vào sheets. Chỉ đọc, không suy diễn."""
    try:
        from openpyxl import load_workbook
    except ImportError:
        print("Không có openpyxl: bỏ qua file kiểm định của GV (%s)." % path)
        return
    wb = load_workbook(path, read_only=True, data_only=True)
    ten = wb.sheetnames

    def bang(tu_khoa):
        # Lấy trang có tên chứa tu_khoa -> (tên cột, các dòng dạng dict)
        ws = next((wb[t] for t in ten if tu_khoa.lower() in t.lower()), None)
        if ws is None:
            return None, []
        r = list(ws.iter_rows(values_only=True))
        if not r:
            return None, []
        h = [str(x).strip() if x is not None else "" for x in r[0]]
        return h, [dict(zip(h, x)) for x in r[1:] if any(v is not None for v in x)]

    def cot(h, *goi_y):
        # Tìm tên cột: trùng đúng tên trước, rồi mới đến tên có chứa chữ gợi ý (không phụ thuộc vị trí cột)
        for g in goi_y:
            for x in h or []:
                if g.lower() == x.lower():
                    return x
        for g in goi_y:
            for x in h or []:
                if g.lower() in x.lower():
                    return x
        return None

    # 6.1 Tổng quan: chép nguyên 2 cột của GV (cổng chất lượng, theo lớp, rubric)
    ws = next((wb[t] for t in ten if "tổng quan" in t.lower()), None)
    if ws is not None:
        tq = [[str(r[0]).strip(), "" if len(r) < 2 or r[1] is None else str(r[1]).strip()]
              for r in ws.iter_rows(values_only=True) if r and r[0] is not None]
        sheets["kiem_dinh_tong_quan"] = (["Mục", "Kết quả (chép từ file kiểm định của GV)"], tq)

    # 6.2 Lỗi theo loại và quyết định của GV
    h, ds = bang("chi tiết từng lỗi")
    c_loai, c_qd = cot(h, "Loại"), cot(h, "Quyết định")
    c_sv, c_chuan = cot(h, "Lớp SV"), cot(h, "Lớp chuẩn")
    if ds and c_loai and c_qd:
        xn, lt = Counter(), Counter()
        for r in ds:
            (xn if "xác nhận" in str(r[c_qd]).lower() else lt)[str(r[c_loai]).strip()] += 1
        tong_xn = sum(xn.values())
        hang = [[k, xn[k], lt[k], xn[k] + lt[k], vn(100 * xn[k] / tong_xn, 1) + "%" if tong_xn else ""]
                for k in sorted(set(xn) | set(lt), key=lambda k: -xn[k])]
        hang.append(["Tổng", tong_xn, sum(lt.values()), tong_xn + sum(lt.values()), "100%" if tong_xn else ""])
        sheets["kiem_dinh_loai_loi"] = (["Loại lỗi", "GV xác nhận", "GV loại trừ (không tính)", "Tổng cờ",
                                         "Tỷ lệ trong lỗi xác nhận"], hang)
        if c_sv and c_chuan:
            nl = Counter((str(r[c_sv]), str(r[c_chuan])) for r in ds
                         if "sai lớp" in str(r[c_loai]).lower() and "xác nhận" in str(r[c_qd]).lower())
            sheets["kiem_dinh_nham_lop"] = (["Nhóm gán", "Lớp đúng (GV)", "Số khung"],
                                            [[x, y, k] for (x, y), k in nl.most_common()])

    # 6.3 Kết luận từng ảnh, tag DEC (mã DEC theo cách gắn của GV)
    h, ds = bang("nhận xét từng ảnh")
    if ds:
        c_kl, c_dec, c_ro = cot(h, "Kết luận"), cot(h, "Tag DEC"), cot(h, "Rổ duyệt")
        if c_kl:
            kl = Counter(str(r[c_kl]).strip() for r in ds)
            sheets["kiem_dinh_ket_luan"] = (["Kết luận của GV", "Số ảnh", "Tỷ lệ"],
                                            [[k, v, vn(100 * v / len(ds), 1) + "%"] for k, v in kl.most_common()])
        if c_dec:
            dec = Counter(t.strip() for r in ds if r[c_dec] for t in str(r[c_dec]).split(",") if t.strip())
            sheets["kiem_dinh_DEC"] = (["Mã DEC (theo file kiểm định GV)", "Số ảnh có gắn", "Ghi chú"],
                                       [[k, v, "trên %d ảnh mẫu" % len(ds)] for k, v in sorted(dec.items())])
        lay = [c for c in (cot(h, "image_id"), cot(h, "Camera"), cot(h, "Ca"), c_ro, cot(h, "Số box SV"),
                           cot(h, "Ôm người lái"), cot(h, "Sai lớp"), cot(h, "Box thừa"), cot(h, "Thiếu xe"),
                           cot(h, "F1 ảnh"), c_kl, c_dec) if c]
        sheets["kiem_dinh_tung_anh"] = (lay, [["" if r[c] is None else r[c] for c in lay] for r in ds])
    print("Đã đọc file kiểm định của GV: %s" % Path(path).name)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--log", default="", help="review_log.csv bản cuối (mặc định data/review_log.csv)")
    ap.add_argument("--cc", default="", help="crosscheck_log.csv (mặc định data/crosscheck_log.csv nếu có)")
    ap.add_argument("--nhan-dau", default="", help="thư mục nhãn prelabel <id>.txt (vd groups\\G20\\labels)")
    ap.add_argument("--nhan-cuoi", default="", help="thư mục nhãn cuối <id>.txt (vd labels_v6_sach)")
    ap.add_argument("--audit", default="", help="file kiểm định của GV (mặc định data/*nhan_xet_audit*.xlsx nếu có)")
    ap.add_argument("--out", default="", help="thư mục ra (mặc định: results/ trong gói, sai_so_du_lieu/ khi chạy riêng)")
    ap.add_argument("--top", type=int, default=30, help="số ảnh lệch nhiều nhất để liệt kê")
    a = ap.parse_args()

    trong_goi = not a.log
    if trong_goi:                                   # chạy từ main.py trong gói PPT
        a.log = "data/review_log.csv"
        if not a.cc and Path("data/crosscheck_log.csv").is_file():
            a.cc = "data/crosscheck_log.csv"
        if not a.audit:
            ds = sorted(Path("data").glob("*nhan_xet_audit*.xlsx"))
            a.audit = str(ds[0]) if ds else ""
        if not Path(a.log).is_file():
            print("Bỏ qua: chưa có data/review_log.csv (chép review_log.csv bản cuối của GĐ1 vào data/ để có mục sai số dữ liệu).")
            return
    out = Path(a.out or "sai_so_du_lieu")         # chạy độc lập: 1 thư mục
    if trong_goi and not a.out:                     # trong gói: nhóm tự rà và đánh giá của GV tách 2 thư mục con
        out = Path("results/sai_so_du_lieu/nhom_ra_soat")
    out_gv = Path("results/sai_so_du_lieu/danh_gia_giang_vien") if trong_goi and not a.out else out
    out.mkdir(parents=True, exist_ok=True)
    tien_to = "ra_soat_" if trong_goi else ""
    sheets = {}

    # ---------- 1. review_log: dòng mới nhất mỗi ảnh ----------
    rv = doc_csv(a.log)
    moi, rev1 = {}, {}
    for r in rv:
        moi[r["image_id"]] = r
        if str(r.get("revision", "1")).strip() in ("", "1"):
            rev1[r["image_id"]] = r
    N = len(moi)
    them = sum(so(r["boxes_added"]) for r in moi.values())
    xoa = sum(so(r["boxes_removed"]) for r in moi.values())
    sua = sum(so(r["boxes_modified"]) for r in moi.values())
    dl = sum(so(r.get("class_changes")) for r in moi.values())
    kh = sum(so(r.get("geometry_changes")) for r in moi.values())
    e = {i: so(r["boxes_added"]) - so(r["boxes_removed"]) for i, r in moi.items()}   # >0: prelabel đếm THIẾU
    ev = list(e.values())
    mae = sum(map(abs, ev)) / N
    rmse = math.sqrt(sum(v * v for v in ev) / N)
    nrev2 = sum(1 for r in moi.values() if str(r.get("revision", "1")).strip() not in ("", "1"))
    tq = [
        ["Số ảnh", vn(N), "ảnh có trong review_log"],
        ["Số dòng review_log", vn(len(rv)), "gồm cả các dòng revision sửa lại"],
        ["Ảnh có sửa lại (revision ≥ 2)", vn(nrev2), ""],
        ["Khung thêm (prelabel sót xe)", vn(them), "so với prelabel, dòng mới nhất mỗi ảnh"],
        ["Khung xóa (prelabel thừa)", vn(xoa), ""],
        ["Khung sửa", vn(sua), "đổi lớp và/hoặc chỉnh khung (1 khung có thể có cả hai)"],
        ["  trong đó đổi lớp", vn(dl), ""],
        ["  trong đó chỉnh vị trí/kích thước", vn(kh), ""],
        ["Tổng lệch đếm (thêm − xóa)", ("+" if them - xoa > 0 else "") + vn(them - xoa), ">0: prelabel đếm thiếu"],
        ["Lệch đếm mỗi ảnh: MAE", vn(mae), "xe/ảnh, MAE = trung bình |thêm − xóa|"],
        ["Lệch đếm mỗi ảnh: RMSE", vn(rmse), "xe/ảnh"],
        ["Lệch lớn nhất (thiếu)", vn(max(ev)), "xe"],
        ["Lệch lớn nhất (thừa)", vn(-min(ev)), "xe"],
        ["Ảnh prelabel đếm thiếu", vn(sum(v > 0 for v in ev)), ""],
        ["Ảnh prelabel đếm thừa", vn(sum(v < 0 for v in ev)), ""],
        ["Ảnh prelabel đếm đúng tổng", vn(sum(v == 0 for v in ev)), "tổng đúng nhưng vẫn có thể sai khung/lớp"],
    ]
    sheets["tong_quan"] = (["Chỉ số", "Giá trị", "Ghi chú"], tq)

    # ---------- 2. theo lớp ----------
    add, rm, cap = Counter(), Counter(), Counter()
    for r in rev1.values():
        n = r.get("notes", "")
        m = re.search(r"Thêm \d+ khung \(([^)]*)\)", n)
        add.update(tach_lop(m.group(1)) if m else {})
        m = re.search(r"Xóa \d+ khung \(([^)]*)\)", n)
        rm.update(tach_lop(m.group(1)) if m else {})
        m = re.search(r"Đổi lớp \d+ khung \(([^)]*)\)", n)
        if m:
            for k, x, y in re.findall(r"(\d+) (xe 2 bánh|xe buýt|ô tô|xe tải) → (xe 2 bánh|xe buýt|ô tô|xe tải)", m.group(1)):
                cap[(x, y)] += int(k)
    hang = []
    chinh_xac = bool(a.nhan_dau and a.nhan_cuoi)
    if chinh_xac:
        d0, d1 = dem_nhan(a.nhan_dau), dem_nhan(a.nhan_cuoi)
        for c, ten in enumerate(LOP):
            t0 = sum(d0.get(i, Counter())[c] for i in moi)
            t1 = sum(d1.get(i, Counter())[c] for i in moi)
            hang.append([f"{c} – {ten}", vn(add[ten]), vn(rm[ten]), vn(t0), vn(t1), ("+" if t1 - t0 > 0 else "") + vn(t1 - t0)])
        sheets["theo_lop"] = (["Lớp", "Thêm (ghi chú lần rà đầu)", "Xóa (ghi chú lần rà đầu)", "Prelabel (đếm file)", "Nhãn cuối (đếm file)", "Chênh lệch"], hang)
    else:
        for c, ten in enumerate(LOP):
            hang.append([f"{c} – {ten}", vn(add[ten]), vn(rm[ten]), ("+" if add[ten] - rm[ten] > 0 else "") + vn(add[ten] - rm[ten])])
        sheets["theo_lop"] = (["Lớp", "Thêm (ghi chú lần rà đầu)", "Xóa (ghi chú lần rà đầu)", "Thêm − Xóa"], hang)

    sheets["doi_lop"] = (["Từ lớp", "Sang lớp", "Số khung", "Ca của thầy"],
                         [[x, y, vn(k), "DEC-06" if {x, y} <= {"ô tô", "xe buýt", "xe tải"} else "khác (xem ảnh)"] for (x, y), k in cap.most_common()])

    # ---------- 3. phân bố lệch đếm ----------
    nhom = [("thừa > 10", lambda v: v < -10), ("thừa 6–10", lambda v: -10 <= v <= -6), ("thừa 1–5", lambda v: -5 <= v <= -1),
            ("đúng (0)", lambda v: v == 0), ("thiếu 1–5", lambda v: 1 <= v <= 5), ("thiếu 6–10", lambda v: 6 <= v <= 10), ("thiếu > 10", lambda v: v > 10)]
    sheets["phan_bo_lech"] = (["Prelabel lệch (xe/ảnh)", "Số ảnh", "Tỷ lệ"],
                              [[t, vn(sum(f(v) for v in ev)), vn(100 * sum(f(v) for v in ev) / N, 1) + "%"] for t, f in nhom])
    top = sorted(moi.values(), key=lambda r: -abs(e[r["image_id"]]))[:a.top]
    sheets["anh_lech_nhieu"] = (["image_id", "Lệch (thêm − xóa)", "Thêm", "Xóa", "Đổi lớp", "Chỉnh khung", "Người rà", "Ca DEC (nhóm điền sau khi xem ảnh)", "Ghi chú"],
                                [[r["image_id"], e[r["image_id"]], so(r["boxes_added"]), so(r["boxes_removed"]), so(r.get("class_changes")),
                                  so(r.get("geometry_changes")), r.get("reviewer_id", ""), "", ""] for r in top])

    # ---------- 4. kiểm chéo: mô tả do người viết ----------
    if a.cc:
        cc = doc_csv(a.cc)
        rows, dem = [], Counter()
        for r in cc:
            if (r.get("result") or "").strip().lower() != "disagree":
                continue
            g = goi_y_dec(r)
            loai = "liên nhóm" if (r.get("check_type") or "").lower() == "intergroup" else "nội bộ"
            rows.append([r["image_id"], loai, r.get("checker_id", ""), r.get("error_type", ""), mo_ta_nguoi(r), g])
            dem[(loai, g)] += 1
        n_kiem = Counter("liên nhóm" if (r.get("check_type") or "").lower() == "intergroup" else "nội bộ" for r in cc)
        n_dis = Counter(x[1] for x in rows)
        sheets["kiem_cheo_chi_tiet"] = (["image_id", "Kiểm chéo", "Người kiểm", "Loại lỗi", "Mô tả của người kiểm", "Gợi ý ca DEC (máy gợi ý, nhóm xác nhận)"], rows)
        sheets["kiem_cheo_tong"] = (["Kiểm chéo", "Ca DEC (gợi ý)", "Số ảnh"],
                                    [[k[0], k[1], v] for k, v in sorted(dem.items(), key=lambda x: (x[0][0], -x[1]))])
        for k in ("nội bộ", "liên nhóm"):
            if n_kiem[k]:
                tq.append([f"Kiểm chéo {k}: ảnh kiểm / disagree", f"{vn(n_kiem[k])} / {vn(n_dis[k])}",
                           vn(100 * n_dis[k] / n_kiem[k], 1) + "% ảnh có lỗi sau lần rà đầu"])

    # ---------- 5. bảng DEC ----------
    so_lieu = {"Khung thừa": vn(xoa) + " khung xóa (chung cho DEC-01/04/05)", "Sót xe hoặc gộp xe": vn(them) + " khung thêm",
               "Sai khung (hình học)": vn(kh) + " khung chỉnh", "Sai lớp": vn(dl) + " khung đổi lớp"}
    do = {"Khung thừa": "Khung xóa", "Sót xe hoặc gộp xe": "Khung thêm", "Sai khung (hình học)": "Chỉnh khung", "Sai lớp": "Đổi lớp"}
    sheets["bang_DEC"] = (["Ca", "Tình huống (theo hướng dẫn của thầy)", "Cách xử lý", "Kiểu sai số khi prelabel gặp ca này",
                           "Đo được từ log", "Số liệu nhóm"],
                          [[d[0], d[1], d[2], d[3], do[d[3]], so_lieu[d[3]]] for d in DEC])

    # ---------- 6. kết quả kiểm định của GV (file audit) ----------
    if a.audit:
        kiem_dinh_gv(a.audit, sheets)

    # ---------- ghi ----------
    for ten, (h, rows) in sheets.items():
        if ten.startswith("kiem_dinh_"):            # từ file kiểm định của GV
            out_gv.mkdir(parents=True, exist_ok=True)
            ghi_csv(out_gv / f"{ten}.csv", h, rows)
        else:
            ghi_csv(out / f"{tien_to}{ten}.csv", h, rows)
    if not trong_goi:                               # chạy độc lập: ghi 1 file Excel để dán link (dòng 24)
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            wb = Workbook()
            wb.remove(wb.active)
            for ten, (h, rows) in sheets.items():
                ws = wb.create_sheet(ten)
                ws.append(h)
                for r in rows:
                    ws.append(r)
                for c in ws[1]:
                    c.font = Font(bold=True, color="FFFFFF")
                    c.fill = PatternFill("solid", fgColor="1F4E79")
                    c.alignment = Alignment(wrap_text=True, vertical="top")
                for col in ws.columns:
                    w = max(len(str(c.value or "")) for c in col)
                    ws.column_dimensions[col[0].column_letter].width = min(70, max(10, w + 2))
                ws.freeze_panes = "A2"
            wb.save(out / "tong_hop_sai_so_du_lieu.xlsx")
            print("Đã ghi %s" % (out / "tong_hop_sai_so_du_lieu.xlsx"))
        except ImportError:
            print("Không có openpyxl: chỉ ghi file .csv.")
    print("Ảnh %s | thêm %s | xóa %s | đổi lớp %s | chỉnh khung %s | lệch tổng %+d | MAE %s | RMSE %s xe/ảnh" % (
        vn(N), vn(them), vn(xoa), vn(dl), vn(kh), them - xoa, vn(mae), vn(rmse)))
    print("Đã ghi %d bảng vào %s/%s" % (len(sheets), out.as_posix(),
                                         " và %s/" % out_gv.as_posix() if out_gv != out and a.audit else ""))
    if not chinh_xac:
        print("Số theo lớp đọc từ ghi chú lần rà đầu (đếm chính xác: thêm --nhan-dau và --nhan-cuoi).")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()