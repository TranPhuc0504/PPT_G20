"""Kiểm mã chéo (Cross-code GĐ2): người KHÔNG viết code chạy lại gói từ đầu và lập biên bản PDF.

Chạy (mở cmd tại thư mục gói PPT_G20_T20, nơi có main.py):
    python kiem_cross_code.py --nguoi-kiem "G20_SV02 Hoàng Minh Phú"

Tool làm gì:
  1. Chép gói sang một thư mục tạm Ở CHỖ KHÁC (bỏ results/ cũ) -> kiểm được đường dẫn tương đối.
  2. Chạy python main.py trong bản chép, từ đầu.
  3. So từng bảng results/*.csv của bản chạy lại với results/ của nhóm: khớp 100% từng ký tự hay không
     (không khớp thì báo sai lệch số lớn nhất). Đếm hình PNG trong results/ và thư mục con (cần >= 2).
  4. Kiểm các file Excel tổng hợp (results/**/*.xlsx): bản chạy lại có đủ file như của nhóm, và MỖI trang
     số liệu trong Excel khớp với bảng CSV mà trang đó ghi là nguồn (xem trang "Danh mục" của từng file).
  5. Quét src/: không gọi hàm giải sẵn cho phần lõi (scipy.optimize, scipy.integrate, np.trapz, ...),
     không có đường dẫn tuyệt đối, có dùng float64; config.json có seed 2026.
  6. Ghi biên bản 2 dạng cùng nội dung: G20_BienBan_CrossCode_M6.pdf và G20_BienBan_CrossCode_M6.md, kèm
     log chạy nhat_ky_kiem_ma_cheo.txt, vào thư mục gói. Cuối biên bản có khung xác nhận của nhóm trưởng
     (đổi tên bằng --nhom-truong). PDF vẽ bằng matplotlib (đã có sẵn), không cần cài thêm thư viện.
Tool chỉ ghi lại những gì máy chạy ra; người kiểm đọc lại biên bản và ký xác nhận.
"""
import argparse
import csv
import datetime
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CAM = [r"scipy\.optimize", r"scipy\.integrate", r"\bbrentq\b", r"\bfsolve\b", r"\bnewton\(", r"np\.trapz",
       r"np\.trapezoid", r"cumulative_trapezoid", r"np\.interp\b", r"np\.linalg\.solve", r"np\.roots"]
CHO_PHEP = {"doi_chung_thu_vien.py"}   # file Level 2: được gọi thư viện, chỉ để so sánh, không phải phần lõi
TUYET_DOI = re.compile(r"[A-Za-z]:\\\\|[A-Za-z]:/|/home/|/Users/|/mnt/|/content/")
DE_TAI = "Đề 20 – Tìm thời điểm đạt chỉ số tải tích lũy"


# ==== Phần 1: so bảng CSV ====

def doc_bang(p):
    return list(csv.reader(io.StringIO(p.read_text(encoding="utf-8-sig"))))


def lech_so(a, b):
    """Sai lệch số lớn nhất giữa hai bảng cùng kích thước; None nếu khác kích thước / khác chữ."""
    A, B = doc_bang(a), doc_bang(b)
    if len(A) != len(B) or any(len(x) != len(y) for x, y in zip(A, B)):
        return None, "khác số dòng/cột"
    m, chu = 0.0, 0
    for x, y in zip(A, B):
        for u, v in zip(x, y):
            if u == v:
                continue
            try:
                m = max(m, abs(float(u) - float(v)))
            except ValueError:
                chu += 1
    return m, ("%d ô chữ khác" % chu if chu else "")


# ==== Phần 2: kiểm file Excel tổng hợp ====

def gia_tri_csv(s, kieu_viet):
    """Đọc một ô CSV thành số (nếu là số) để so với ô Excel. Viết riêng, không dùng code của xuat_excel.py."""
    goc, s = s, s.strip()
    if s == "":
        return None
    if s.endswith("%"):
        try:
            return float(s[:-1].replace(",", ".")) / 100.0
        except ValueError:
            return goc
    if kieu_viet and re.fullmatch(r"[+-]?[1-9]\d{0,2}(\.\d{3})+", s):    # 1.195 = một nghìn một trăm chín lăm
        return float(s.replace(".", ""))
    if kieu_viet and re.fullmatch(r"[+-]?\d+,\d+", s):                   # 5,25 = năm phẩy hai lăm
        return float(s.replace(",", "."))
    if re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?", s):
        return float(s)
    return goc                                       # chữ: so nguyên văn, kể cả dấu cách đầu dòng


def khop_o(o, c):
    if c is None:
        return o is None or o == ""
    if isinstance(c, float):
        return isinstance(o, (int, float)) and abs(o - c) <= 1e-12 * max(1.0, abs(c))
    return str(o) == c


def kiem_mot_excel(p_xlsx, thu_muc_kq):
    """Đọc trang "Danh mục" rồi so từng trang "Bảng gốc" với CSV nguồn. Trả về (số trang, số khớp, ghi chú)."""
    from openpyxl import load_workbook
    wb = load_workbook(p_xlsx, read_only=True, data_only=True)
    if "Danh mục" not in wb.sheetnames:
        return 0, 0, ["không có trang Danh mục"]
    tong, khop, loi = 0, 0, []
    for d in wb["Danh mục"].iter_rows(min_row=4, values_only=True):
        if not d or d[1] is None or not str(d[5] or "").startswith("Bảng gốc"):
            continue
        trang, csv_rel, dong_dau = d[1], d[2], int(d[4])
        tong += 1
        p_csv = thu_muc_kq / csv_rel
        if trang not in wb.sheetnames or not p_csv.exists():
            loi.append("%s: thiếu trang hoặc thiếu CSV" % trang)
            continue
        bang = doc_bang(p_csv)[1:]
        kieu_viet = p_csv.name.startswith("ra_soat_")
        o_excel = [list(r) for r in wb[trang].iter_rows(min_row=dong_dau, max_row=dong_dau + len(bang) - 1,
                                                      max_col=len(bang[0]) if bang else 1, values_only=True)]
        sai = 0
        for r_csv, r_xl in zip(bang, o_excel):
            r_xl = r_xl + [None] * (len(r_csv) - len(r_xl))
            sai += sum(not khop_o(o, gia_tri_csv(c, kieu_viet)) for c, o in zip(r_csv, r_xl))
        if len(o_excel) != len(bang):
            sai += 1
        if sai:
            loi.append("%s: %d ô khác CSV" % (trang, sai))
        else:
            khop += 1
    wb.close()
    return tong, khop, loi


def kiem_excel(goc_kq, moi_kq):
    goc = sorted(p.relative_to(goc_kq).as_posix() for p in goc_kq.rglob("*.xlsx") if not p.name.startswith("~$"))
    dong = []
    for ten in goc:
        q = moi_kq / ten
        if not q.exists():
            dong.append((ten, "", "", False, "bản chạy lại không tạo file này"))
            continue
        try:
            tong, khop, loi = kiem_mot_excel(q, moi_kq)
        except Exception as e:                           # file hỏng hoặc không mở được
            dong.append((ten, "", "", False, "không mở được: %s" % e))
            continue
        ok = tong > 0 and khop == tong
        dong.append((ten, tong, khop, ok, "khớp CSV" if ok else "; ".join(loi)[:300]))
    return goc, dong


# ==== Phần 3: biên bản PDF (vẽ bằng matplotlib) ====

class BienBan:
    """Xếp chữ và bảng lên các trang A4 dọc, tự sang trang, lặp lại dòng tên cột của bảng."""
    W, H, LE = 8.27, 11.69, 0.75            # khổ A4 (inch), lề trái/phải
    XANH, XAM, DAT, KHONG = "#1F4E99", "#5F6B7A", "#1E7B3A", "#B3261E"

    def __init__(self, duong_dan, chan_trang):
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib.backends.backend_pdf import PdfPages
        from matplotlib.font_manager import FontProperties
        from matplotlib.textpath import TextToPath
        import matplotlib.pyplot as plt
        self.plt, self.FP, self.ttp = plt, FontProperties, TextToPath()
        self.pdf = PdfPages(duong_dan)
        self.chan, self.trang, self.fig = chan_trang, 0, None
        self.moi_trang()

    # -- tiện ích --
    def rong_chu(self, s, co, dam=False):
        w, _, _ = self.ttp.get_text_width_height_descent(s, self.FP(family="DejaVu Sans", size=co,
                                                                    weight="bold" if dam else "normal"), ismath=False)
        return w / 72.0

    def ngat_dong(self, s, rong, co, dam=False):
        dong = []
        for doan in str(s).split("\n"):
            tu, hien = doan.split(" "), ""
            for t in tu:
                thu = (hien + " " + t).strip()
                if self.rong_chu(thu, co, dam) <= rong or not hien:
                    hien = thu
                    while self.rong_chu(hien, co, dam) > rong and len(hien) > 1:   # chuỗi dài không có dấu cách
                        n = max(1, int(len(hien) * rong / self.rong_chu(hien, co, dam)) - 1)
                        dong.append(hien[:n])
                        hien = hien[n:]
                else:
                    dong.append(hien)
                    hien = t
            dong.append(hien)
        return dong

    def chu(self, x, y, s, co=9, mau="black", dam=False, ha="left", va="top"):
        self.fig.text(x / self.W, 1 - y / self.H, s, fontsize=co, color=mau, ha=ha, va=va,
                      fontweight="bold" if dam else "normal", family="DejaVu Sans")

    def o(self, x, y, w, h, nen=None, vien="#C9D3E1", lw=0.6):
        from matplotlib.patches import Rectangle
        self.fig.patches.append(Rectangle((x / self.W, 1 - (y + h) / self.H), w / self.W, h / self.H,
                                          transform=self.fig.transFigure, facecolor=nen or "none",
                                          edgecolor=vien, linewidth=lw))

    def moi_trang(self):
        if self.fig is not None:
            self.ket_trang()
        self.fig = self.plt.figure(figsize=(self.W, self.H))
        self.trang += 1
        self.y = 0.7

    def ket_trang(self):
        self.chu(self.LE, self.H - 0.45, self.chan, co=7, mau=self.XAM)
        self.chu(self.W - self.LE, self.H - 0.45, "Trang %d" % self.trang, co=7, mau=self.XAM, ha="right")
        self.pdf.savefig(self.fig)
        self.plt.close(self.fig)

    def con_cho(self, h):
        if self.y + h > self.H - 0.75:
            self.moi_trang()

    # -- khối nội dung --
    def tieu_de(self, s, co=11):
        self.con_cho(0.6)
        self.y += 0.12
        self.chu(self.LE, self.y, s, co=co, mau=self.XANH, dam=True)
        self.y += co / 72.0 + 0.1

    def doan_van(self, s, co=8.5, mau="black"):
        for d in self.ngat_dong(s, self.W - 2 * self.LE, co):
            self.con_cho(co / 72.0 * 1.45)
            self.chu(self.LE, self.y, d, co=co, mau=mau)
            self.y += co / 72.0 * 1.45
        self.y += 0.05

    def bang(self, cot, dong, ty_le, co=7.5, mau_ket_qua=None, can=None):
        """cot: tên cột; dong: các dòng (chuỗi); ty_le: tỉ lệ độ rộng; mau_ket_qua: chỉ số cột ĐẠT/KHÔNG ĐẠT."""
        rong_tong = self.W - 2 * self.LE
        w = [rong_tong * t / sum(ty_le) for t in ty_le]
        can = can or ["left"] * len(cot)
        dh, pad = co / 72.0 * 1.35, 0.05

        def ve_dong(gia_tri, dam, nen, mau_chu):
            ngat = [self.ngat_dong(v, w[j] - 2 * pad, co, dam) for j, v in enumerate(gia_tri)]
            h = max(len(n) for n in ngat) * dh + 2 * pad
            if self.y + h > self.H - 0.75:
                self.moi_trang()
                ve_dong(cot, True, "#DDE7F5", ["black"] * len(cot))   # lặp lại tên cột ở trang mới
            x = self.LE
            for j, n in enumerate(ngat):
                self.o(x, self.y, w[j], h, nen=nen)
                for k, d in enumerate(n):
                    xx = x + pad if can[j] == "left" else (x + w[j] / 2 if can[j] == "center" else x + w[j] - pad)
                    self.chu(xx, self.y + pad + k * dh, d, co=co, dam=dam, mau=mau_chu[j], ha=can[j])
                x += w[j]
            self.y += h

        self.con_cho(dh * 3)
        ve_dong(cot, True, "#DDE7F5", ["black"] * len(cot))
        for i, d in enumerate(dong):
            mau = ["black"] * len(cot)
            if mau_ket_qua is not None:
                mau[mau_ket_qua] = self.DAT if d[mau_ket_qua] == "ĐẠT" else self.KHONG
            ve_dong([str(v) for v in d], False, "#F4F7FB" if i % 2 else None, mau)
        self.y += 0.15

    def ket_luan(self, dat, dong_phu):
        self.con_cho(0.8)
        mau = self.DAT if dat else self.KHONG
        self.o(self.LE, self.y, self.W - 2 * self.LE, 0.62, nen="#E8F4EC" if dat else "#FBEAEA", vien=mau, lw=1.2)
        self.chu(self.LE + 0.18, self.y + 0.12, "KẾT LUẬN: " + ("ĐẠT – tái lập 100%" if dat else "CHƯA ĐẠT"),
                 co=12, mau=mau, dam=True)
        self.chu(self.LE + 0.18, self.y + 0.38, dong_phu, co=8, mau=self.XAM)
        self.y += 0.8

    def xac_nhan(self, tieu_de, cac_dong):
        # Khung xác nhận (không có chỗ ký): tiêu đề + các dòng nội dung
        rong = self.W - 2 * self.LE - 0.36
        dong = [d for x in cac_dong for d in self.ngat_dong(x, rong, 8.5)]
        h = 0.42 + len(dong) * 0.17 + 0.12
        self.con_cho(h + 0.2)
        self.y += 0.1
        self.o(self.LE, self.y, self.W - 2 * self.LE, h, nen="#EEF3FA", vien=self.XANH, lw=1.0)
        self.chu(self.LE + 0.18, self.y + 0.13, tieu_de, co=10, mau=self.XANH, dam=True)
        for k, d in enumerate(dong):
            self.chu(self.LE + 0.18, self.y + 0.42 + k * 0.17, d, co=8.5)
        self.y += h + 0.15

    def luu(self):
        self.ket_trang()
        self.pdf.close()


# ==== Phần 4: chạy ====

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nguoi-kiem", required=True, dest="nguoi", help='ví dụ "G20_SV02 Hoàng Minh Phú"')
    ap.add_argument("--nhom-truong", default="G20_SV01 Trần Quang Phúc", help="nhóm trưởng xác nhận biên bản")
    ap.add_argument("--ten-file", default="G20_BienBan_CrossCode_M6", help="tên biên bản (ghi ra .pdf và .md)")
    a = ap.parse_args()
    import importlib.util
    thieu = [m for m in ("numpy", "matplotlib", "scipy", "openpyxl") if importlib.util.find_spec(m) is None]
    if thieu:                                        # thiếu thư viện thì dừng, không lập biên bản sai
        sys.exit("Thiếu thư viện: %s.\nCài (một lần): python -m pip install numpy matplotlib openpyxl scipy\n"
                 "rồi chạy lại lệnh kiểm mã chéo." % ", ".join(thieu))
    goc_kq = ROOT / "results"
    if not (ROOT / "main.py").exists() or not goc_kq.is_dir():
        sys.exit("Chạy tool trong thư mục gói (có main.py và results/ của nhóm).")
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    bang_goc = sorted(goc_kq.rglob("*.csv"))                  # cả thư mục con (results/sai_so_du_lieu/)

    tam = Path(tempfile.mkdtemp(prefix="cross_code_"))
    ban = tam / ROOT.name
    shutil.copytree(ROOT, ban, ignore=shutil.ignore_patterns("results", "figures", "__pycache__", "*.pyc",
                                                             "bien_ban_kiem_ma_cheo*", "*BienBan*", "*.zip",
                                                             "nhat_ky_kiem_ma_cheo.txt"))
    print("Chép gói sang %s và chạy main.py từ đầu..." % ban)
    t0 = datetime.datetime.now()
    r = subprocess.run([sys.executable, "main.py"], cwd=ban, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    giay = (datetime.datetime.now() - t0).total_seconds()
    (ROOT / "nhat_ky_kiem_ma_cheo.txt").write_text(r.stdout + "\n--- stderr ---\n" + r.stderr, encoding="utf-8")
    moi_kq = ban / "results"

    # (a) bảng CSV
    dong, khop = [], 0
    for p in bang_goc:
        ten = p.relative_to(goc_kq).as_posix()
        q = moi_kq / p.relative_to(goc_kq)
        if not q.exists():
            dong.append((ten, "KHÔNG ĐẠT", "bản chạy lại không tạo file này"))
            continue
        if p.read_bytes() == q.read_bytes() or p.read_text(encoding="utf-8-sig") == q.read_text(encoding="utf-8-sig"):
            dong.append((ten, "ĐẠT", "khớp 100%"))
            khop += 1
        else:
            m, ghi = lech_so(p, q)
            dong.append((ten, "KHÔNG ĐẠT", ghi if m is None else "lệch số lớn nhất %.3e %s" % (m, ghi)))
    them = sorted(x.relative_to(moi_kq).as_posix() for x in moi_kq.rglob("*.csv")
                  if not (goc_kq / x.relative_to(moi_kq)).exists()) if moi_kq.is_dir() else []
    hinh = sorted(x.relative_to(moi_kq).as_posix() for x in moi_kq.rglob("*.png")) if moi_kq.is_dir() else []

    # (b) file Excel tổng hợp
    xlsx_goc, dong_xl = kiem_excel(goc_kq, moi_kq) if moi_kq.is_dir() else ([], [])
    xl_dat = sum(1 for x in dong_xl if x[3])
    trang_tong = sum(x[1] for x in dong_xl if isinstance(x[1], int))
    trang_khop = sum(x[2] for x in dong_xl if isinstance(x[2], int))

    # (c) quét mã nguồn
    cam, tuyet_doi, f64 = [], [], False
    for f in sorted((ban / "src").glob("*.py")) + [ban / "main.py"]:
        for k, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            code = line.split("#")[0]
            for pat in ([] if f.name in CHO_PHEP else CAM):
                if re.search(pat, code):
                    cam.append("%s:%d  %s" % (f.name, k, line.strip()))
            if TUYET_DOI.search(code):
                tuyet_doi.append("%s:%d  %s" % (f.name, k, line.strip()))
            f64 = f64 or "float64" in code
    seed_ok = int(cfg.get("seed", -1)) == 2026

    muc = [
        ("main.py chạy từ đầu không lỗi", r.returncode == 0, "mã thoát %d, %.0f giây" % (r.returncode, giay)),
        ("Tái lập 100% bảng CSV trong results/", khop == len(bang_goc) and len(bang_goc) > 0,
         "%d/%d bảng khớp" % (khop, len(bang_goc))),
        ("File Excel tổng hợp đủ và khớp CSV", len(xlsx_goc) > 0 and xl_dat == len(xlsx_goc),
         "%d/%d file; %d/%d trang số liệu khớp CSV" % (xl_dat, len(xlsx_goc), trang_khop, trang_tong)),
        ("Có >= 2 đồ thị (results/)", len(hinh) >= 2, "%d hình PNG" % len(hinh)),
        ("Không gọi hàm giải sẵn cho phần lõi", not cam, "%d chỗ nghi vấn (bỏ qua file đối chứng: %s)"
         % (len(cam), ", ".join(sorted(CHO_PHEP)))),
        ("Đường dẫn tương đối (chạy được ở thư mục khác)", not tuyet_doi and r.returncode == 0,
         "chạy ở thư mục tạm khác thư mục gói; %d đường dẫn tuyệt đối" % len(tuyet_doi)),
        ("float64", f64 and cfg.get("dtype") == "float64", "config dtype = %s" % cfg.get("dtype")),
        ("Seed 2026 trong config.json", seed_ok, "seed = %s" % cfg.get("seed")),
    ]
    dat = all(x[1] for x in muc)

    # (d) biên bản PDF
    import matplotlib, numpy, scipy, openpyxl
    thu_vien = "numpy %s · scipy %s · matplotlib %s · openpyxl %s" % (
        numpy.__version__, scipy.__version__, matplotlib.__version__, openpyxl.__version__)
    thoi_diem = t0.astimezone().strftime("%d/%m/%Y %H:%M:%S (UTC%z)")
    ten = re.sub(r"\.(pdf|md)$", "", a.ten_file)
    p_pdf, p_md = ROOT / (ten + ".pdf"), ROOT / (ten + ".md")
    xac_nhan = ["Nhóm trưởng: %s." % a.nhom_truong,
                "Đã xem biên bản và log chạy (nhat_ky_kiem_ma_cheo.txt); xác nhận kết quả kiểm mã chéo do %s "
                "thực hiện như trên." % a.nguoi]
    try:
        bb = BienBan(p_pdf, "Biên bản kiểm mã chéo – %s – lập tự động lúc %s" % (ROOT.name, thoi_diem))
    except PermissionError:
        sys.exit("Không ghi được %s: file đang mở. Đóng file rồi chạy lại." % p_pdf.name)
    bb.chu(bb.W / 2, bb.y, "BIÊN BẢN KIỂM MÃ CHÉO (CROSS-CODE GĐ2)", co=15, mau=bb.XANH, dam=True, ha="center")
    bb.y += 0.32
    bb.chu(bb.W / 2, bb.y, DE_TAI, co=10, mau=bb.XAM, ha="center")
    bb.y += 0.4
    bb.bang(["Thông tin", "Nội dung"],
            [("Người kiểm", a.nguoi), ("Thời điểm chạy", thoi_diem),
             ("Máy", platform.platform()), ("Python", "%s (%s)" % (platform.python_version(), thu_vien)),
             ("Gói kiểm", ROOT.name), ("Thư mục chạy lại (bản chép tạm)", str(ban)),
             ("Thời gian chạy main.py", "%.1f giây" % giay)], [1.6, 4.4], co=8)
    bb.ket_luan(dat, "%d/%d hạng mục đạt · %d/%d bảng CSV khớp 100%% · %d/%d file Excel khớp CSV · %d hình"
                % (sum(x[1] for x in muc), len(muc), khop, len(bang_goc), xl_dat, len(xlsx_goc), len(hinh)))
    bb.tieu_de("1. Các hạng mục kiểm tra")
    bb.bang(["STT", "Hạng mục", "Kết quả", "Chi tiết"],
            [(i, t, "ĐẠT" if ok else "KHÔNG ĐẠT", ct) for i, (t, ok, ct) in enumerate(muc, 1)],
            [0.4, 2.4, 0.9, 2.9], mau_ket_qua=2, can=["center", "left", "center", "left"])
    bb.tieu_de("2. So sánh từng bảng CSV (bản chạy lại so với results/ của nhóm)")
    bb.bang(["STT", "Bảng (trong results/)", "Kết quả", "Ghi chú"],
            [(i,) + x for i, x in enumerate(dong, 1)], [0.4, 3.6, 0.9, 1.7], mau_ket_qua=2,
            can=["center", "left", "center", "left"])
    if them:
        bb.doan_van("Bảng chỉ có ở bản chạy lại (nhóm chưa nộp): " + ", ".join(them), mau=bb.KHONG)
    bb.tieu_de("3. File Excel tổng hợp (mỗi trang số liệu so với bảng CSV nguồn)")
    bb.bang(["STT", "File (trong results/)", "Trang số liệu", "Trang khớp CSV", "Kết quả", "Ghi chú"],
            [(i, x[0], x[1], x[2], "ĐẠT" if x[3] else "KHÔNG ĐẠT", x[4]) for i, x in enumerate(dong_xl, 1)],
            [0.4, 3.4, 0.7, 0.7, 0.8, 1.0], mau_ket_qua=4,
            can=["center", "left", "center", "center", "center", "left"])
    bb.doan_van("Trang \"Xem nhanh\" (sắp lại từ CSV, có công thức Excel) không tính vào số trang số liệu. "
                "So ô số với sai lệch tương đối ≤ 1e-12, so ô chữ đúng từng ký tự.", co=7.5, mau=bb.XAM)
    bb.tieu_de("4. Đồ thị tạo ra (bản chạy lại)")
    bb.bang(["STT", "Hình (trong results/)"], [(i, h) for i, h in enumerate(hinh, 1)], [0.4, 6.2],
            can=["center", "left"])
    if cam:
        bb.tieu_de("Chỗ gọi hàm thư viện cần xem lại")
        for x in cam:
            bb.doan_van("• " + x, co=7.5)
    if tuyet_doi:
        bb.tieu_de("Đường dẫn tuyệt đối")
        for x in tuyet_doi:
            bb.doan_van("• " + x, co=7.5)
    bb.doan_van("Log chạy đầy đủ: nhat_ky_kiem_ma_cheo.txt (cùng thư mục gói). Biên bản do tool lập tự động "
                "từ kết quả máy chạy; người kiểm đã tự chạy và đọc lại biên bản.", co=7.5, mau=bb.XAM)
    bb.xac_nhan("XÁC NHẬN CỦA NHÓM TRƯỞNG", xac_nhan)
    try:
        bb.luu()
    except PermissionError:
        sys.exit("Không ghi được %s: file đang mở. Đóng file rồi chạy lại." % p_pdf.name)
    # (e) biên bản Markdown (cùng nội dung, để xem nhanh trên VS Code / GitHub)
    L = ["# Biên bản kiểm mã chéo (Cross-code GĐ2)", "", DE_TAI, "",
         "| Thông tin | Nội dung |", "|---|---|",
         "| Người kiểm | **%s** |" % a.nguoi, "| Thời điểm chạy | %s |" % thoi_diem,
         "| Máy | %s |" % platform.platform(), "| Python | %s (%s) |" % (platform.python_version(), thu_vien),
         "| Gói kiểm | `%s` |" % ROOT.name, "| Thư mục chạy lại (bản chép tạm) | `%s` |" % ban,
         "| Thời gian chạy main.py | %.1f giây |" % giay, "",
         "## Kết luận: %s" % ("ĐẠT - tái lập 100%" if dat else "CHƯA ĐẠT"), "",
         "## 1. Các hạng mục kiểm tra", "", "| STT | Hạng mục | Kết quả | Chi tiết |", "|---|---|---|---|"]
    L += ["| %d | %s | %s | %s |" % (i, t, "ĐẠT" if ok else "KHÔNG ĐẠT", ct) for i, (t, ok, ct) in enumerate(muc, 1)]
    L += ["", "## 2. So sánh từng bảng CSV", "", "| STT | Bảng | Kết quả | Ghi chú |", "|---|---|---|---|"]
    L += ["| %d | %s | %s | %s |" % ((i,) + x) for i, x in enumerate(dong, 1)]
    if them:
        L += ["", "Bảng chỉ có ở bản chạy lại (nhóm chưa nộp): " + ", ".join(them)]
    L += ["", "## 3. File Excel tổng hợp", "",
          "| STT | File | Trang số liệu | Trang khớp CSV | Kết quả | Ghi chú |", "|---|---|---|---|---|---|"]
    L += ["| %d | %s | %s | %s | %s | %s |" % (i, x[0], x[1], x[2], "ĐẠT" if x[3] else "KHÔNG ĐẠT", x[4])
          for i, x in enumerate(dong_xl, 1)]
    L += ["", "## 4. Đồ thị tạo ra", ""] + ["- `%s`" % h for h in hinh]
    if cam:
        L += ["", "## Chỗ gọi hàm thư viện cần xem lại", ""] + ["- `%s`" % x for x in cam]
    if tuyet_doi:
        L += ["", "## Đường dẫn tuyệt đối", ""] + ["- `%s`" % x for x in tuyet_doi]
    L += ["", "Log chạy đầy đủ: `nhat_ky_kiem_ma_cheo.txt`.", "",
          "## Xác nhận của nhóm trưởng", "", "> " + "\n>\n> ".join(xac_nhan)]
    p_md.write_text("\n".join(L) + "\n", encoding="utf-8")
    shutil.rmtree(tam, ignore_errors=True)
    for t, ok, ct in muc:
        print("  [%s] %s: %s" % ("ĐẠT" if ok else "KHÔNG ĐẠT", t, ct))
    print("\nKẾT LUẬN: %s. Biên bản: %s và %s, log: nhat_ky_kiem_ma_cheo.txt"
          % ("ĐẠT - tái lập 100%" if dat else "CHƯA ĐẠT", p_pdf.name, p_md.name))
    if r.returncode != 0:
        print("main.py lỗi, xem cuối nhat_ky_kiem_ma_cheo.txt:\n" + r.stderr[-1500:])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
