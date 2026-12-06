"""Gom các bảng kết quả .csv trong các thư mục con của results/ thành file Excel dễ đọc:
  - mỗi thư mục con có 1 file tổng hợp riêng: results/<thư mục con>/tong_hop_<tên thư mục>.xlsx
  - 1 file chung cho tất cả: results/ket_qua_de20.xlsx
Tổng cộng 8 file. File này CHỈ đọc CSV và ghi Excel: không tính lại gì, CSV giữ nguyên.

Chạy (sau các file khác): python src\\xuat_excel.py
Cần: pip install openpyxl   (chỉ để ghi file Excel, không dùng cho tính toán)

Vì sao cần: Excel trên máy cài định dạng Việt Nam dùng dấu phẩy cho phần thập phân, nên khi mở thẳng
file .csv (dùng dấu chấm), số bị hiểu là chữ (ô có tam giác xanh, không tính toán được). File .xlsx lưu
số thật nên hiển thị đúng ở mọi máy.

Cách trình bày mỗi trang:
  - Trang đầu "Danh mục": bấm tên trang để nhảy tới; ghi rõ trang lấy từ file CSV nào.
  - Số giữ ĐỦ chữ số như trong CSV (chỉ đổi chữ thành số thật, không làm tròn).
  - Bảng chia theo khối (ví dụ đoạn A/lưới f1): mỗi khối một màu nền xen kẽ, giữa hai đoạn có vạch đậm;
    mỗi trang có ô "← Danh mục" (bên phải bảng) để quay lại trang đầu.
  - Cột "Mức q" tô 3 mức màu (25%, 50%, 75%) để dò nhanh cùng một mức ở các lưới khác nhau.
  - Có bộ lọc ở dòng tên cột: ví dụ lọc Mức q = 25% để xem 3 lưới cạnh nhau.
  - Cột có tiền tố [Mới]/[Cũ], [Ban đầu]/[Nghiệm thu]: gom dưới một dòng tiêu đề chung (tiêu đề 2 tầng).
  - Trang xem nhanh "Chia đôi - so 3 lưới": mỗi (đoạn, mức q) một dòng, T của f1, f2, f4 nằm cạnh nhau.
"""
import csv
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink

from mo_hinh import ROOT, results_dir, thu_muc_kq

# Thứ tự trang tính và tên hiển thị (tên trang tối đa 31 ký tự)
TRANG = [
    ("kiem_tra_du_lieu.csv", "Kiểm tra dữ liệu"),
    ("tich_phan.csv", "Tích phân"),
    ("chia_doi.csv", "Chia đôi"),
    ("lam_thua_luoi.csv", "Làm thưa lưới"),
    ("dung_sai.csv", "Dung sai"),
    ("kiem_chung_dung_sai.csv", "Kiểm chứng - dung sai"),
    ("kiem_chung_lam_thua.csv", "Kiểm chứng - làm thưa"),
    ("newton_kiem_chung.csv", "Newton - kiểm chứng"),
    ("newton_bac_hoi_tu.csv", "Newton - bậc hội tụ"),
    ("newton_so_sanh_du_lieu.csv", "Newton - dữ liệu AB"),
    ("newton_diem_dau.csv", "Newton - điểm đầu"),
    ("doi_chung_thu_vien.csv", "Đối chứng thư viện"),
    ("ra_soat_tong_quan.csv", "Rà soát - tổng quan"),
    ("ra_soat_theo_lop.csv", "Rà soát - theo lớp"),
    ("ra_soat_doi_lop.csv", "Rà soát - đổi lớp"),
    ("ra_soat_phan_bo_lech.csv", "Rà soát - phân bố lệch"),
    ("ra_soat_kiem_cheo_tong.csv", "Rà soát - kiểm chéo"),
    ("ra_soat_kiem_cheo_chi_tiet.csv", "Rà soát - kiểm chéo chi tiết"),
    ("ra_soat_bang_DEC.csv", "Rà soát - bảng DEC"),
    ("ra_soat_anh_lech_nhieu.csv", "Rà soát - ảnh lệch nhiều"),
    ("kiem_dinh_tong_quan.csv", "Kiểm định GV - tổng quan"),
    ("kiem_dinh_loai_loi.csv", "Kiểm định GV - loại lỗi"),
    ("kiem_dinh_nham_lop.csv", "Kiểm định GV - nhầm lớp"),
    ("kiem_dinh_ket_luan.csv", "Kiểm định GV - kết luận"),
    ("kiem_dinh_DEC.csv", "Kiểm định GV - DEC"),
    ("kiem_dinh_tung_anh.csv", "Kiểm định GV - từng ảnh"),
    ("sai_so_du_lieu_dem_xe.csv", "Sai số dữ liệu - đếm"),
    ("sai_so_du_lieu_thoi_diem_T.csv", "Sai số dữ liệu - T"),
    ("so_sanh_3_nguon_sai_so.csv", "So 3 nguồn sai số"),
    ("doi_chieu_lam_thua.csv", "Làm thưa - 2 snapshot"),
    ("sai_so_du_lieu_tung_anh.csv", "Sai số dữ liệu - từng ảnh"),
]
TRANG_DANH_MUC = "Danh mục"
TRANG_SO_3_LUOI = "Chia đôi - so 3 lưới"

# Cột khóa của từng bảng: đổi giá trị ở cột khóa -> sang khối mới (đổi màu nền);
# đổi giá trị ở cột khóa ĐẦU TIÊN -> thêm vạch đậm ngăn cách
KHOA = {
    "kiem_tra_du_lieu.csv": ["Đoạn"],
    "tich_phan.csv": ["Đoạn"],
    "chia_doi.csv": ["Đoạn", "Lưới"],
    "lam_thua_luoi.csv": ["Đoạn"],
    "dung_sai.csv": ["Đoạn", "Mức q"],
    "kiem_chung_dung_sai.csv": ["tol (phút)"],
    "kiem_chung_lam_thua.csv": ["Lưới"],
    "newton_kiem_chung.csv": ["tol (phút)", "Q (xe·phút)"],
    "newton_bac_hoi_tu.csv": ["Phương pháp"],
    "newton_so_sanh_du_lieu.csv": ["Đoạn", "Lưới", "Mức q"],
    "newton_diem_dau.csv": ["Đoạn"],
    "doi_chung_thu_vien.csv": ["Mục"],
    "ra_soat_kiem_cheo_tong.csv": ["Kiểm chéo"],
    "ra_soat_kiem_cheo_chi_tiet.csv": ["Kiểm chéo"],
    "sai_so_du_lieu_dem_xe.csv": ["Đoạn"],
    "sai_so_du_lieu_thoi_diem_T.csv": ["Đoạn"],
    "so_sanh_3_nguon_sai_so.csv": ["Đoạn"],
    "doi_chieu_lam_thua.csv": ["Đoạn"],
    "sai_so_du_lieu_tung_anh.csv": ["Đoạn"],
}
# Bảng rà soát của nhóm ghi số theo kiểu Việt Nam (1.195 = một nghìn một trăm chín lăm; 5,25 = năm phẩy hai lăm)
SO_KIEU_VIET = ("ra_soat_",)
# Tên hiển thị của nhóm cột có tiền tố [..]
TEN_NHOM_COT = {"Mới": "Bản mới: T = b", "Cũ": "Bản cũ: T = điểm giữa",
                "Ban đầu": "Snapshot ban đầu", "Nghiệm thu": "Snapshot nghiệm thu"}

# ---- Màu và nét kẻ ----
def nen(mau):
    return PatternFill("solid", fgColor=mau)


NEN_TIEU_DE = nen("DDE7F5")                              # xanh nhạt: dòng tên cột
NEN_NHOM = {"Mới": nen("E3F1E6"), "Cũ": nen("FBEBDD"),  # xanh lá / cam nhạt: nhóm cột mới / cũ
            "Ban đầu": nen("FBEBDD"), "Nghiệm thu": nen("E3F1E6")}
NEN_KHOI = [None, nen("F4F7FB")]                          # khối xen kẽ: trắng / xanh xám rất nhạt
NEN_TONG = nen("ECECEC")                                  # dòng tổng hợp
NEN_MUC_Q = {"25%": nen("E4F2EF"), "50%": nen("C6E5DD"), "75%": nen("A3D4C8")}   # 3 mức q, cùng tông, đậm dần
NEN_MUC_CON = nen("DDE7F5")                               # dòng tiêu đề mục con (bảng kiểm định GV)
# Bảng đối chứng thư viện: mỗi mục một màu nền nhạt; dòng tổng hợp đậm hơn cùng tông
MAU_MUC = {"1": ("EAF2FB", "C9DEF4"), "2": ("EEF7EE", "CDE8CF"), "3": ("FDF3E7", "F7DDBA"),
           "4": ("F3EEF9", "DCCDEE"), "5": ("E9F6F6", "C4E5E5")}
CHU_DAT, CHU_KHONG = "1E7B3A", "B3261E"
NET_MANH, NET_DAM = Side(style="thin", color="D0D7E2"), Side(style="medium", color="5B7DB1")
FONT_TEN = "Calibri"


# ---- Đọc số trong CSV ----

def doi_so(chu, kieu_viet=False):
    """Đổi chữ trong CSV thành (giá trị, định dạng hiển thị). Giữ đúng số chữ số như CSV, không làm tròn."""
    s = chu.strip()
    if s == "":
        return None, None
    dau = "+" if s.startswith("+") else ""
    if s.endswith("%"):                                    # 25%  hoặc  87,5%
        than = s[:-1].replace(",", ".")
        try:
            v = float(than) / 100.0
        except ValueError:
            return chu, None
        le = len(than.split(".")[1]) if "." in than else 0
        return v, "0" + ("." + "0" * le if le else "") + "%"
    if kieu_viet:                                          # 1.195 -> 1195 ; 5,25 -> 5.25
        if re.fullmatch(r"[+-]?[1-9]\d{0,2}(\.\d{3})+", s):
            v = int(s.replace(".", ""))
            return v, ('+#,##0;-#,##0;0' if dau else "#,##0")
        if re.fullmatch(r"[+-]?\d+,\d+", s):
            le = len(s.split(",")[1])
            return float(s.replace(",", ".")), "0." + "0" * le
    if not re.fullmatch(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?", s):
        return chu, None                                   # không phải số: giữ nguyên chữ
    if "e" in s.lower():                                   # số rất nhỏ: dạng khoa học như CSV (2.551e-07)
        co_so = s.lower().split("e")[0]
        le = len(co_so.split(".")[1]) if "." in co_so else 0
        return float(s), "0" + ("." + "0" * le if le else "") + "E+00"
    if "." in s:
        le = len(s.split(".")[1])
        f = "0" + ("." + "0" * le if le else "")
        return float(s), ("+%s;-%s;%s" % (f, f, f) if dau else f)
    return int(s), ("+0;-0;0" if dau else "0")


def file_kq(file_csv):
    # Đường dẫn bảng trong results/<thư mục con>/ (chỉ tính đường dẫn, không tạo thư mục)
    return results_dir() / thu_muc_kq(file_csv) / file_csv


def doc_csv(file_csv):
    with open(file_kq(file_csv), encoding="utf-8-sig", newline="") as fh:
        return list(csv.reader(fh))


# Thư mục con có file tổng hợp riêng (theo thứ tự trang trong file chung)
NHOM = ["kiem_tra_du_lieu", "tich_phan_chia_doi", "kiem_chung", "newton_bao_ve",
        "sai_so_du_lieu/nhom_ra_soat", "sai_so_du_lieu/danh_gia_giang_vien", "sai_so_du_lieu/doi_chieu_snapshot"]


# ---- Tiêu đề (1 hoặc 2 tầng) ----

def ghi_tieu_de(ws, tieu_de):
    """Cột "[Mới] T = b" -> nhóm "Mới" + tên "T = b". Có nhóm thì tiêu đề 2 tầng. Trả về số dòng tiêu đề."""
    tach = []
    for chu in tieu_de:
        m = re.match(r"\[([^\]]+)\]\s*(.*)", chu)
        tach.append((m.group(1), m.group(2)) if m else (None, chu))
    hai_tang = any(n for n, _ in tach)
    h = 2 if hai_tang else 1
    giua = Alignment(wrap_text=True, vertical="center", horizontal="center")
    vien = Border(left=NET_MANH, right=NET_MANH, top=NET_MANH, bottom=NET_DAM)
    for j, (nhom, ten) in enumerate(tach, 1):
        o = ws.cell(row=h, column=j, value=ten)
        o.font, o.alignment, o.border = Font(name=FONT_TEN, bold=True), giua, vien
        o.fill = NEN_NHOM.get(nhom, NEN_TIEU_DE)
        if hai_tang and nhom is None:                      # cột không thuộc nhóm: gộp 2 tầng
            tren = ws.cell(row=1, column=j)
            tren.fill, tren.border = NEN_TIEU_DE, Border(left=NET_MANH, right=NET_MANH, top=NET_MANH)
            ws.merge_cells(start_row=1, start_column=j, end_row=2, end_column=j)
            ws.cell(row=1, column=j, value=ten).font = Font(name=FONT_TEN, bold=True)
            ws.cell(row=1, column=j).alignment = giua
    if hai_tang:                                           # tầng trên: tên nhóm, gộp các cột liền nhau
        j = 0
        while j < len(tach):
            nhom = tach[j][0]
            k = j
            while k + 1 < len(tach) and tach[k + 1][0] == nhom:
                k += 1
            if nhom is not None:
                for c in range(j + 1, k + 2):
                    ws.cell(row=1, column=c).fill = NEN_NHOM.get(nhom, NEN_TIEU_DE)
                    ws.cell(row=1, column=c).border = Border(top=NET_MANH, left=NET_MANH, right=NET_MANH)
                o = ws.cell(row=1, column=j + 1, value=TEN_NHOM_COT.get(nhom, nhom))
                o.font, o.alignment = Font(name=FONT_TEN, bold=True), giua
                if k > j:
                    ws.merge_cells(start_row=1, start_column=j + 1, end_row=1, end_column=k + 1)
            j = k + 1
        ws.row_dimensions[1].height = 22
    return h, [ten for _, ten in tach]


def la_dong_tong(dong):
    return any("tổng hợp" in x or "bậc hội tụ p ước lượng" in x or x.startswith("p =") for x in dong)


def la_muc_con(file_csv, dong):
    # Dòng tiêu đề mục con trong bảng kiểm định GV (ví dụ "CỔNG CHẤT LƯỢNG E.2", "THEO LỚP ...")
    if file_csv != "kiem_dinh_tong_quan.csv" or not dong:
        return False
    return dong[0].startswith(("CỔNG CHẤT LƯỢNG", "THEO LỚP", "Rubric"))


def do_rong(gia_tri, dinh_dang):
    # Số ký tự hiển thị gần đúng của một ô
    if gia_tri is None:
        return 0
    if isinstance(gia_tri, (int, float)) and dinh_dang:
        if "%" in dinh_dang:
            return len(dinh_dang)
        if "E" in dinh_dang:
            return len(dinh_dang) + 1
        if "." in dinh_dang:
            return len(str(int(abs(gia_tri)))) + len(dinh_dang.split(";")[0].split(".")[1]) + 2
    return max(len(x) for x in str(gia_tri).split("\n"))


# ---- Một trang tính từ một file CSV ----

def them_trang(wb, file_csv, ten_trang):
    bang = doc_csv(file_csv)
    ws = wb.create_sheet(ten_trang)
    ws.sheet_view.zoomScale = 100
    h, ten_cot = ghi_tieu_de(ws, bang[0])
    tieu_de = bang[0]
    khoa = [tieu_de.index(k) for k in KHOA.get(file_csv, []) if k in tieu_de]
    cot_muc = tieu_de.index("Mục") if "Mục" in tieu_de else None          # chỉ bảng đối chứng có cột Mục
    cot_q = tieu_de.index("Mức q") if "Mức q" in tieu_de else None
    cot_kq = tieu_de.index("Kết quả") if "Kết quả" in tieu_de else None
    kieu_viet = file_csv.startswith(SO_KIEU_VIET)
    rong_tieu_de = [do_rong(t, None) for t in ten_cot]
    rong = [0] * len(tieu_de)
    # loại cột: toàn số -> căn phải; có cả số lẫn chữ (bảng "mục - giá trị") hoặc toàn chữ -> căn trái
    la_so = [all(isinstance(doi_so(d[j], kieu_viet)[0], (int, float)) for d in bang[1:] if j < len(d) and d[j].strip())
             for j in range(len(tieu_de))]
    khoi, truoc = -1, None
    for i, dong in enumerate(bang[1:]):
        r = h + 1 + i
        k_dong = tuple(dong[c] for c in khoa)
        doi_khoi = k_dong != truoc
        doi_dau = truoc is None or (khoa and dong[khoa[0]] != truoc[0])
        if doi_khoi:
            khoi += 1
        tong, muc_con = la_dong_tong(dong), la_muc_con(file_csv, dong)
        for j, chu in enumerate(dong):
            o = ws.cell(row=r, column=j + 1)
            o.value, dd = doi_so(chu, kieu_viet)
            if dd:
                o.number_format = dd
            so = isinstance(o.value, (int, float)) and la_so[j]
            rong[j] = max(rong[j], do_rong(o.value, dd))
            # nền: theo mục (đối chứng) > dòng tổng hợp > khối xen kẽ
            fill = None
            if cot_muc is not None and dong[cot_muc] in MAU_MUC:
                nhat, dam = MAU_MUC[dong[cot_muc]]
                fill = nen(dam if tong else nhat)
            elif tong or muc_con:
                fill = NEN_MUC_CON if muc_con else NEN_TONG
            elif khoa:
                fill = NEN_KHOI[khoi % 2]
            if j == cot_q and chu in NEN_MUC_Q:
                fill = NEN_MUC_Q[chu]
            if fill is not None:
                o.fill = fill
            font = Font(name=FONT_TEN, bold=tong or muc_con)
            if j == cot_kq and chu in ("ĐẠT", "KHÔNG ĐẠT"):
                font = Font(name=FONT_TEN, bold=True, color=CHU_DAT if chu == "ĐẠT" else CHU_KHONG)
            o.font = font
            giua = j in khoa or j == cot_q or "→" in chu or (so and isinstance(o.value, int)
                                                             and not dd.startswith("+") and "#" not in dd)
            o.alignment = Alignment(horizontal="center" if giua else ("right" if so else "left"),
                                    indent=0 if (giua or so) else 1, vertical="center",
                                    wrap_text=not so and " " in chu and len(chu) > 45)
            o.border = Border(left=NET_MANH, right=NET_MANH, bottom=NET_MANH,
                              top=NET_DAM if (doi_dau and i > 0) else NET_MANH)
        truoc = k_dong
    # độ rộng cột: vừa số liệu; tên cột dài thì xuống dòng
    for j in range(len(tieu_de)):
        w = max(rong[j], 6) + 2
        w = min(w, 18 if la_so[j] else 46)
        w = max(w, min(rong_tieu_de[j], 14) + 2)
        ws.column_dimensions[get_column_letter(j + 1)].width = w
    dong_ten = max(1, max((-(-len(t) // max(int(ws.column_dimensions[get_column_letter(j + 1)].width) - 2, 1))
                           for j, t in enumerate(ten_cot)), default=1))
    ws.row_dimensions[h].height = 16 * min(dong_ten, 5) + 6
    so_cot_khoa = max(khoa) + 1 if khoa else 0             # cố định tiêu đề và các cột khóa khi cuộn
    if cot_q is not None and cot_q == so_cot_khoa:
        so_cot_khoa += 1
    ws.freeze_panes = ws.cell(row=h + 1, column=so_cot_khoa + 1)
    if len(bang) > 2:                                      # bộ lọc ở dòng tên cột
        ws.auto_filter.ref = "A%d:%s%d" % (h, get_column_letter(len(tieu_de)), h + len(bang) - 1)
    cai_trang_in(ws, h)
    return h + 1, len(bang) - 1


def cai_trang_in(ws, h):
    # Khi in: khổ ngang, vừa 1 trang bề ngang, lặp lại dòng tên cột ở mỗi trang
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    if h:
        ws.print_title_rows = "1:%d" % h


# ---- Trang xem nhanh: chia đôi, so 3 lưới cạnh nhau ----

def them_trang_so_3_luoi(wb):
    bang = doc_csv("chia_doi.csv")
    td = bang[0]
    c_doan, c_luoi, c_q, c_Q = td.index("Đoạn"), td.index("Lưới"), td.index("Mức q"), td.index("Q (xe·phút)")
    c_T = td.index("[Mới] T = b (phút)")
    luoi = []
    T, Q = {}, {}
    for d in bang[1:]:
        if d[c_luoi] not in luoi:
            luoi.append(d[c_luoi])
        T[(d[c_doan], d[c_q], d[c_luoi])] = d[c_T]
        Q.setdefault((d[c_doan], d[c_q]), d[c_Q])
    if luoi[0] != "f1":
        return None
    ws = wb.create_sheet(TRANG_SO_3_LUOI)
    ten = ["Đoạn", "Mức q", "Q (xe·phút)"] + ["[T = b theo lưới] %s (phút)" % f for f in luoi] + \
          ["[Lệch so với lưới gốc f1] %s − f1 (phút)" % f for f in luoi[1:]]
    TEN_NHOM_COT.setdefault("T = b theo lưới", "T = b (phút), lấy từ trang Chia đôi")
    TEN_NHOM_COT.setdefault("Lệch so với lưới gốc f1", "Lệch so với lưới gốc f1 (công thức Excel)")
    NEN_NHOM.setdefault("T = b theo lưới", nen("E3F1E6"))
    NEN_NHOM.setdefault("Lệch so với lưới gốc f1", nen("FBEBDD"))
    h, ten_cot = ghi_tieu_de(ws, ten)
    r, truoc = h, None
    for (doan, q), Qv in Q.items():
        r += 1
        dong = [doan, q, Qv] + [T.get((doan, q, f), "") for f in luoi]
        for j, chu in enumerate(dong):
            o = ws.cell(row=r, column=j + 1)
            o.value, dd = doi_so(chu)
            if dd:
                o.number_format = dd
            o.alignment = Alignment(horizontal="center" if j < 2 else "right", vertical="center")
        for k, f in enumerate(luoi[1:]):                    # lệch = T(f) − T(f1): công thức, không chép số
            o = ws.cell(row=r, column=len(dong) + k + 1)
            o.value = "=%s%d-%s%d" % (get_column_letter(5 + k), r, get_column_letter(4), r)
            o.number_format = "+0.000000000;-0.000000000;0.000000000"
            o.alignment = Alignment(horizontal="right", vertical="center")
        for j in range(len(ten)):
            o = ws.cell(row=r, column=j + 1)
            o.border = Border(left=NET_MANH, right=NET_MANH, bottom=NET_MANH,
                              top=NET_DAM if (truoc is not None and doan != truoc) else NET_MANH)
            o.font = Font(name=FONT_TEN)
            if j == 1 and q in NEN_MUC_Q:
                o.fill = NEN_MUC_Q[q]
        truoc = doan
    for j, w in enumerate([8, 9, 18] + [16] * len(luoi) + [18] * (len(luoi) - 1), 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.row_dimensions[h].height = 22
    ws.freeze_panes = ws.cell(row=h + 1, column=3)
    ghi_chu = r + 2
    o = ws.cell(row=ghi_chu, column=1, value="Trang xem nhanh, lấy từ chia_doi.csv (cột [Mới] T = b). "
                "Hai cột lệch là công thức Excel T(f) − T(f1), đúng các độ lệch dùng để tính MAE, RMSE, E∞ "
                "ở trang Làm thưa lưới.")
    o.font = Font(name=FONT_TEN, italic=True, color="595959")
    o.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=ghi_chu, start_column=1, end_row=ghi_chu, end_column=len(ten))
    ws.row_dimensions[ghi_chu].height = 32
    cai_trang_in(ws, h)
    return ws


# ---- Trang danh mục ----

def them_danh_muc(wb, muc):
    ws = wb.create_sheet(TRANG_DANH_MUC, 0)
    ws["A1"] = "Danh mục trang tính (bấm tên trang để mở)"
    ws["A1"].font = Font(name=FONT_TEN, bold=True, size=13)
    ten = ["STT", "Trang tính", "Lấy từ file CSV (trong results/)", "Số dòng số liệu",
           "Số liệu bắt đầu từ dòng", "Loại"]
    for j, t in enumerate(ten, 1):
        o = ws.cell(row=3, column=j, value=t)
        o.font, o.fill = Font(name=FONT_TEN, bold=True), NEN_TIEU_DE
        o.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        o.border = Border(left=NET_MANH, right=NET_MANH, top=NET_MANH, bottom=NET_DAM)
    for i, (trang, csv_rel, so_dong, dong_dau, loai) in enumerate(muc, 1):
        r = 3 + i
        gia_tri = [i, trang, csv_rel, so_dong, dong_dau, loai]
        for j, v in enumerate(gia_tri, 1):
            o = ws.cell(row=r, column=j, value=v)
            o.border = Border(left=NET_MANH, right=NET_MANH, top=NET_MANH, bottom=NET_MANH)
            o.alignment = Alignment(horizontal="left" if j in (2, 3, 6) else "center", vertical="center")
            o.font = Font(name=FONT_TEN)
        lk = ws.cell(row=r, column=2)
        lk.hyperlink = Hyperlink(ref=lk.coordinate, location="'%s'!A1" % trang)   # liên kết trong file
        lk.font = Font(name=FONT_TEN, color="1F4E99", underline="single")
    for j, w in enumerate([6, 32, 58, 10, 12, 26], 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.row_dimensions[3].height = 32
    ws.freeze_panes = "A4"
    cai_trang_in(ws, 3)


def ghi_excel(ds_trang, duong_dan):
    # Ghi các trang (file_csv, tên trang) có sẵn vào 1 file Excel; trả về danh sách tên trang đã ghi
    wb = Workbook()
    wb.remove(wb.active)
    co, muc = [], []
    for file_csv, ten in ds_trang:
        if not file_kq(file_csv).exists():
            continue
        dong_dau, so_dong = them_trang(wb, file_csv, ten)
        rel = (thu_muc_kq(file_csv) + "/" + file_csv).lstrip("/")
        co.append(ten)
        muc.append((ten, rel, so_dong, dong_dau, "Bảng gốc (khớp CSV)"))
        if file_csv == "chia_doi.csv" and them_trang_so_3_luoi(wb) is not None:
            muc.append((TRANG_SO_3_LUOI, rel, "", "", "Xem nhanh (sắp lại từ CSV)"))
    if not co:
        return co
    them_danh_muc(wb, muc)
    for ws in wb.worksheets[1:]:                         # ô quay lại Danh mục, đặt bên phải bảng
        o = ws.cell(row=1, column=ws.max_column + 2, value="← Danh mục")
        o.hyperlink = Hyperlink(ref=o.coordinate, location="'%s'!A1" % TRANG_DANH_MUC)
        o.font = Font(name=FONT_TEN, color="1F4E99", underline="single", bold=True)
        ws.column_dimensions[get_column_letter(o.column)].width = 13
    wb.active = 0
    try:
        wb.save(duong_dan)
    except PermissionError:
        raise SystemExit("Không ghi được %s: file đang mở trong Excel. Đóng file rồi chạy lại."
                         % duong_dan.relative_to(ROOT).as_posix())
    print("Đã ghi %s (%d trang số liệu)" % (duong_dan.relative_to(ROOT).as_posix(), len(co)))
    return co


def main():
    for nhom in NHOM:                                   # 1 file tổng hợp riêng cho mỗi thư mục con
        trang = [(f, t) for f, t in TRANG if thu_muc_kq(f) == nhom]
        d = results_dir() / nhom
        if d.is_dir():
            ghi_excel(trang, d / ("tong_hop_%s.xlsx" % nhom.split("/")[-1]))
    thu_tu = {n: i for i, n in enumerate(NHOM)}         # file chung: xếp trang theo thứ tự thư mục
    trang = sorted(TRANG, key=lambda x: thu_tu.get(thu_muc_kq(x[0]), len(NHOM)))
    if not ghi_excel(trang, results_dir() / "ket_qua_de20.xlsx"):
        raise SystemExit("Chưa có file kết quả nào trong results/. Hãy chạy các bước trước.")


if __name__ == "__main__":
    main()
