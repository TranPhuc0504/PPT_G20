# Nhóm 20 — Đề tài 20 — Thời điểm đạt chỉ số tải tích lũy

Lớp L02, môn Phương pháp tính, GVHD ThS. Trần Trung Tín.

Cho số xe y(t) theo thời gian của một đoạn camera, tìm thời điểm T (phút) mà tải tích lũy
I(T) = ∫ ỹ(t) dt từ đầu đoạn đến T đạt Q = 25%, 50%, 75% tổng tải của đoạn. ỹ là nội suy tuyến tính
từng đoạn của y; tích phân tính bằng hình thang, T tìm bằng chia đôi.

## 1. Trạng thái

- Gói có đủ phần tính toán: chuẩn bị dữ liệu, tích phân hình thang, chia đôi, khảo sát làm thưa lưới và
  dung sai, kiểm chứng (Level 1), đối chứng thư viện (Level 2), Newton có bảo vệ (mở rộng), phân tích sai số
  dữ liệu, đồ thị, file Excel tổng hợp và công cụ kiểm chéo mã.
- Kết quả chính chạy trên **`data/analysis_snapshot_updated.csv`** do giảng viên công bố ngày 03/12/2026:
  200 dòng (đoạn A 100, đoạn B 100), dùng **đủ 200 dòng, không lọc theo `label_status`** để không làm gãy
  chuỗi thời gian.
- Snapshot này còn **158/200 ảnh chưa `human_verified`** nên mọi con số vẫn là **SƠ BỘ**:

  | Đoạn | human_verified | reviewed_pending_acceptance | unreviewed_prelabel |
  |---|---|---|---|
  | A | 24 | 35 | 41 |
  | B | 18 | 38 | 44 |

  Số ảnh theo từng loại nhãn được ghi trong `results/kiem_tra_du_lieu/kiem_tra_du_lieu.csv`. Nhóm không
  tự đổi trạng thái nhãn.

## 2. Cách chạy

Python 3.10 trở lên. Cài thư viện (một lần, **bắt buộc cả 4**):

    python -m pip install numpy matplotlib scipy openpyxl

- `numpy`: chứa mảng số kiểu `float64` (phần lõi vẫn tự viết bằng vòng lặp).
- `matplotlib`: vẽ đồ thị và xuất biên bản kiểm chéo dạng PDF.
- `openpyxl`: đọc file kiểm định của giảng viên, ghi và kiểm tra file Excel tổng hợp.
- `scipy`: chỉ dùng trong file đối chứng thư viện (Level 2).

`main.py` và `kiem_cross_code.py` kiểm tra đủ 4 thư viện trước khi chạy; thiếu thư viện nào thì dừng ngay và in
lệnh cài, không chạy nửa chừng. Có thể dùng môi trường ảo (`python -m venv .venv`, `.venv\Scripts\activate`) rồi cài
như trên.

Chạy toàn bộ (mở cmd tại thư mục chứa `main.py` và `config.json`):

    python main.py

Kết quả nằm trong `results/` (mục 5). Chương trình dùng đường dẫn tương đối, chuyển sang máy khác không cần
sửa code. **Đóng các file Excel trong `results/` trước khi chạy** (Windows khóa file đang mở).

Chạy riêng từng phần (có menu nhập số để thử tay):

    python src\mo_hinh.py               menu: chạy hết / tính riêng / kiểm chứng
    python src\doi_chung_thu_vien.py    menu: chạy hết / so tích phân / so I(T) / so nghiệm T
    python src\doi_chieu_snapshot.py --tu-kiem    tự kiểm script đối chiếu snapshot (phải lệch 0)

Muốn chạy trên snapshot khác: chỉ đổi `snapshot_path` trong `config.json`; dung sai, số vòng tối đa và seed
cũng khai báo ở đây.

## 3. Kiểm chéo mã (M6)

Người kiểm là thành viên khác, chạy trên máy của mình, trên gói có sẵn `results/` của nhóm
(**không chạy `main.py` trước** để giữ nguyên bản gốc cần so):

    python kiem_cross_code.py --nguoi-kiem "G20_SVxx Ho Ten"

Tùy chọn thêm (có giá trị mặc định, thường không cần ghi):

    --nhom-truong "G20_SV01 Trần Quang Phúc"     người xác nhận biên bản
    --ten-file G20_BienBan_CrossCode_M6           tên biên bản (ghi ra .pdf và .md)

Lệnh này:
1. kiểm tra đủ 4 thư viện (thiếu thì dừng, không lập biên bản);
2. chép gói sang thư mục tạm (bỏ `results/`) và chạy lại `main.py` từ đầu;
3. so từng bảng CSV, kể cả trong các thư mục con của `results/`, với bản gốc; đếm hình;
4. mở từng file Excel tổng hợp (8 file), so mọi trang số liệu với bảng CSV nguồn ghi ở trang "Danh mục";
5. quét `src/`: không gọi hàm giải sẵn cho phần lõi (`np.trapz`, `np.interp`, `scipy.optimize`,
   `scipy.integrate`…; chỉ file đối chứng Level 2 được phép), không có đường dẫn tuyệt đối;
6. ghi biên bản `G20_BienBan_CrossCode_M6.pdf` và `.md` (có ô xác nhận của nhóm trưởng) cùng log chạy lại
   `nhat_ky_kiem_ma_cheo.txt`.

Kết quả lần kiểm cuối: G20_SV03 kiểm ngày 05/12/2026 trên máy riêng (Windows, Python 3.11.9): **ĐẠT**,
31/31 bảng CSV khớp 100%, 8/8 file Excel khớp CSV (62/62 trang số liệu), 3 hình, không gọi hàm giải sẵn trong
phần lõi, không có đường dẫn tuyệt đối. Biên bản nộp riêng: `G20_BienBan_CrossCode_M6.pdf`.

## 4. Thành phần gói

| Đường dẫn | Nội dung |
|---|---|
| `README.md` | Tệp này |
| `config.json` | Tham số: seed 2026, `float64`, đường dẫn snapshot, đoạn A/B, hệ số làm thưa 1/2/4, mức q, dung sai 10⁻⁶ phút, tối đa 100 vòng |
| `main.py` | Script duy nhất chạy lại toàn bộ bảng, đồ thị và file Excel (9 bước, mục 4.1) |
| `kiem_cross_code.py` | Kiểm chéo mã: chạy lại từ đầu, so CSV và Excel, lập biên bản (mục 3) |
| `data/` | Dữ liệu vào (mục 6) và lưới do bước 1 tạo |
| `src/` | Mã nguồn (mục 4.2) |
| `results/` | Bảng CSV, hình PNG, file Excel (tạo lại mỗi lần chạy, mục 5) |
| `report.pdf` | Báo cáo |
| `slides.pdf` | Slide trình bày |
| `contributions.csv` | Đóng góp của từng thành viên |

### 4.1. Pipeline `main.py`

| Bước | File | Việc | Ra thư mục (trong `results/`) |
|---|---|---|---|
| 1 | `chuan_bi_du_lieu.py` | đọc snapshot, kiểm tra, đếm loại nhãn, tạo lưới f1, f2, f4 | `kiem_tra_du_lieu/`, `data/grid_*.csv` |
| 2 | `mo_hinh.py --het` | tải tích lũy tại các mốc, tải tại T bất kỳ, tìm T bằng chia đôi; khảo sát làm thưa và dung sai | `tich_phan_chia_doi/` |
| 3 | `kiem_chung.py` | hàm y = 1 + t (Level 1) | `kiem_chung/` |
| 4 | `newton.py` | Newton có bảo vệ (mở rộng) | `newton_bao_ve/` |
| 5 | `doi_chung_thu_vien.py --het` | Level 2 | `kiem_chung/` |
| 6 | `tong_hop_sai_so_du_lieu.py` | rà soát của nhóm; kết quả kiểm định của giảng viên (nếu có file) | `sai_so_du_lieu/nhom_ra_soat/`, `sai_so_du_lieu/danh_gia_giang_vien/` |
| 7 | `doi_chieu_snapshot.py` | đối chiếu snapshot ban đầu và updated: nhãn, T, làm thưa trên hai snapshot | `sai_so_du_lieu/doi_chieu_snapshot/` |
| 8 | `ve_do_thi.py` | 3 hình | `hinh/` |
| 9 | `xuat_excel.py` | 8 file Excel tổng hợp | `tong_hop_*.xlsx` trong mỗi thư mục con, `ket_qua_de20.xlsx` |

Bước nào lỗi thì dừng và báo tên bước, trừ bước 9. Bước 6 bỏ qua nếu thiếu `data/review_log.csv`; phần
kiểm định bỏ qua nếu thiếu file kiểm định. Bước 7 bỏ qua nếu thiếu snapshot đối chiếu.

### 4.2. Mã nguồn trong `src/`

| File | Nội dung |
|---|---|
| `mo_hinh.py` | Lõi tự viết: `cumulative`, `locate`, `I_of_T`, `bisect`; khảo sát làm thưa và dung sai; bảng `THU_MUC_KQ` quy định thư mục con của từng bảng kết quả |
| `chuan_bi_du_lieu.py` | Đọc snapshot, kiểm tra hợp lệ, đếm ảnh theo loại nhãn, tạo lưới |
| `kiem_chung.py` | Kiểm chứng trên y = 1 + t (có nghiệm giải tích), gọi lại đúng các hàm lõi ở trên |
| `newton.py` | Newton có bảo vệ, so với chia đôi (mở rộng) |
| `doi_chung_thu_vien.py` | Level 2: so code tự viết với numpy, scipy (file duy nhất được gọi thư viện giải sẵn) |
| `tong_hop_sai_so_du_lieu.py` | Sai số dữ liệu: tổng hợp rà soát của nhóm (review_log, kiểm chéo) và đọc file kiểm định của giảng viên |
| `doi_chieu_snapshot.py` | Sai số dữ liệu: snapshot ban đầu so với snapshot updated, ảnh hưởng lên T; so sai số làm thưa trên hai snapshot |
| `ve_do_thi.py` | Vẽ 3 hình |
| `xuat_excel.py` | Gom bảng CSV thành file Excel tổng hợp riêng cho mỗi thư mục con và một file chung |

## 5. Thư mục kết quả

Tên thư mục và tên file viết tiếng Việt không dấu để giải nén ở máy khác không lỗi tên.

    results/
    ├── ket_qua_de20.xlsx                 gom đủ 31 bảng
    ├── hinh/                             hinh1_tai_tich_luy.png, hinh2_kiem_chung.png, hinh3_so_sanh.png
    ├── kiem_tra_du_lieu/                 kiem_tra_du_lieu.csv                                    (1 bảng)
    ├── tich_phan_chia_doi/               tich_phan.csv, chia_doi.csv, lam_thua_luoi.csv, dung_sai.csv (4 bảng)
    ├── kiem_chung/                       kiem_chung_dung_sai.csv, kiem_chung_lam_thua.csv,
    │                                     doi_chung_thu_vien.csv                                  (3 bảng)
    ├── newton_bao_ve/                    newton_kiem_chung.csv, newton_bac_hoi_tu.csv,
    │                                     newton_so_sanh_du_lieu.csv, newton_diem_dau.csv         (4 bảng)
    └── sai_so_du_lieu/
        ├── nhom_ra_soat/                 ra_soat_*.csv                                           (8 bảng)
        ├── danh_gia_giang_vien/          kiem_dinh_*.csv                                         (6 bảng)
        └── doi_chieu_snapshot/           sai_so_du_lieu_tung_anh.csv, sai_so_du_lieu_dem_xe.csv,
                                          sai_so_du_lieu_thoi_diem_T.csv, so_sanh_3_nguon_sai_so.csv,
                                          doi_chieu_lam_thua.csv                                  (5 bảng)

Tổng cộng **31 bảng CSV, 3 hình và 8 file Excel**: `ket_qua_de20.xlsx` và 7 file
`tong_hop_<tên thư mục>.xlsx`, mỗi thư mục con chứa bảng có một file.

File Excel chỉ để xem; số liệu giữ đủ chữ số như trong CSV. Mỗi file có:
- trang đầu **"Danh mục"**: bấm tên trang để nhảy tới, ghi rõ trang lấy từ file CSV nào; mỗi trang có ô
  "← Danh mục" để quay lại;
- tiêu đề hai tầng (ví dụ nhóm cột "Ban đầu" / "Nghiệm thu"), tô màu theo khối, lọc và cố định dòng tiêu đề;
- trang xem nhanh **"Chia đôi - so 3 lưới"** (trong file có bảng chia đôi): T của f1, f2, f4 đặt cạnh nhau
  cho mỗi đoạn và mức q.

## 6. Dữ liệu

| File trong `data/` | Nội dung |
|---|---|
| `analysis_snapshot_updated.csv` | Snapshot giảng viên công bố 03/12/2026; **dùng tính kết quả chính** (`snapshot_path`) |
| `analysis_snapshot.csv` | Snapshot ban đầu (toàn bộ `unreviewed_prelabel`); chỉ dùng để đối chiếu ở bước 7 |
| `review_log.csv`, `crosscheck_log.csv` | Nhật ký rà soát và kiểm chéo bản cuối của GĐ1 |
| `G20_nhan_xet_audit_tung_anh.xlsx` | Kết quả kiểm định GĐ1 của giảng viên (40 ảnh mẫu) |
| `segment_A.csv`, `segment_B.csv` | Hai đoạn nguồn, thời gian đổi ra phút từ ảnh đầu (bước 1 tạo) |
| `grid_*_timestamps_f1/f2/f4.csv` | Lưới gốc (timestamp thật) và hai lưới làm thưa (bước 1 tạo) |

| Đoạn | Lần ghi | Khoảng giờ (+07:00) | Số ảnh | Độ dài (phút) | Bước trung vị (giây) | Số xe TB mỗi ảnh |
|---|---|---|---|---|---|---|
| A | camnutgiaocaygo3_2026-07-13_R01 | 06:08:41 → 07:17:09 | 100 | 68,4667 | 37 | 19,8400 |
| B | camnutgiaocaygo3_2026-07-16_R01 | 00:00:22 → 00:48:55 | 100 | 48,5500 | 25 | 5,2300 |

- Hai đoạn cùng camera, khác ngày, xử lý riêng; mỗi đoạn một lần ghi, không có khoảng trống lớn hơn 3 lần
  bước trung vị, không trùng thời điểm, không có số xe âm hoặc trống.
- y = `total_count` của toàn ảnh, đúng như đề. Snapshot ghi `roi_valid = False` nên không dùng số đếm ROI.
- Lưới gốc f1 là chính các timestamp thật. f2, f4 giữ một mốc trong mỗi 2, 4 mốc và **luôn giữ mốc cuối**
  (f2: 51 mốc, f4: 26 mốc), nên mọi lưới cùng hai đầu. Q chốt từ f1 và giữ nguyên khi làm thưa.
- Snapshot updated có thêm cột `label_source_group`, `label_source_detail` (nhóm nào gán nhãn ảnh, đã
  nghiệm thu hay chưa); các cột này được dùng trong phần phân tích sai số dữ liệu.

## 7. Phương pháp (tóm tắt)

    A_k   = h_k · (y_k + y_{k+1}) / 2              tích phân trên khoảng k (đúng tuyệt đối với ỹ)
    I_0   = 0,  I_{k+1} = I_k + A_k,  I_tot = I_N
    I(T)  = I_k + y_k·s + m_k·s²/2                 t_k ≤ T ≤ t_{k+1}, s = T − t_k, m_k = (y_{k+1} − y_k)/h_k
    F(T)  = I(T) − Q,  Q = q · I_tot

- **Chia đôi:** giữ F(a) < 0 ≤ F(b); F(m) ≥ 0 thì b = m (lấy thời điểm đạt sớm nhất). Dừng khi
  b − a ≤ tol/2 hoặc 100 vòng, lấy **T = b**. Khi đó F(T) ≥ 0 (tải đã đạt Q) và |T − T*| ≤ tol/2. So với cách
  dừng ở b − a ≤ tol rồi lấy trung điểm, cách này chạy thêm đúng 1 vòng (A: 28 vòng, B: 27 vòng).
  Bảng kết quả vẫn giữ cột trung điểm để so.
- **Phần lõi tự viết** (vòng lặp, `float64`); thư viện chỉ dùng trong file đối chứng Level 2 và để vẽ hình.
- **Newton có bảo vệ** (mở rộng tự chọn): dùng F′ = ỹ, luôn giữ đoạn [a, b] chứa nghiệm; bước Newton nhảy ra
  ngoài [a, b] hoặc ỹ quá nhỏ thì thay bằng một bước chia đôi. Điểm đầu T₀ chọn theo tỉ lệ q.

## 8. Kết quả chính (sơ bộ, lưới gốc f1, tol = 10⁻⁶ phút)

| Đoạn | I_tot (xe·phút) | q | Q (xe·phút) | T (phút) | Giờ | Số vòng | Residual F(T) (xe·phút) |
|---|---|---|---|---|---|---|---|
| A | 1.371,5167 | 25% | 342,8792 | 17,551397 | 06:26:14 | 28 | 5,092×10⁻⁶ |
| A | 1.371,5167 | 50% | 685,7583 | 36,322403 | 06:45:00 | 28 | 4,028×10⁻⁶ |
| A | 1.371,5167 | 75% | 1.028,6375 | 53,905927 | 07:02:35 | 28 | 1,054×10⁻⁶ |
| B | 252,5500 | 25% | 63,1375 | 11,582292 | 00:11:56 | 27 | 1,109×10⁻⁶ |
| B | 252,5500 | 50% | 126,2750 | 24,465232 | 00:24:49 | 27 | 7,980×10⁻⁸ |
| B | 252,5500 | 75% | 189,4125 | 35,948564 | 00:36:18 | 27 | 7,984×10⁻⁷ |

T ghi 6 chữ số thập phân để thấy được độ chính xác cỡ tol.

**Ba nguồn sai số của T** (E∞, phút; `sai_so_du_lieu/doi_chieu_snapshot/so_sanh_3_nguon_sai_so.csv`):

| Nguồn | Loại | Đoạn A | Đoạn B |
|---|---|---|---|
| Dung sai chia đôi (tol 10⁻⁶) | lỗi số học | ≤ 5×10⁻⁷ | ≤ 5×10⁻⁷ |
| Làm thưa f2 | lỗi mô hình (lấy mẫu) | 2,0787 | 4,0241 |
| Làm thưa f4 | lỗi mô hình (lấy mẫu) | 7,7573 | 3,6733 |
| Nhãn (snapshot ban đầu → updated) | lỗi dữ liệu | 1,1207 | 0,5608 |

- Đổi nhãn từ snapshot ban đầu sang snapshot updated: 94/200 ảnh đổi số xe (A 52, B 42); lệch trung bình
  A 3,2000, B 0,8400 xe/ảnh; I_tot đoạn A giảm 4,6846%, đoạn B tăng 2,4994%.
- Làm thưa trên hai snapshot (`doi_chieu_lam_thua.csv`): E∞ đổi từ 0,7687 → 2,0787 (A, f2),
  4,2017 → 7,7573 (A, f4), 3,1332 → 4,0241 (B, f2), 1,4522 → 3,6733 (B, f4) phút: độ lớn sai số lấy mẫu phụ
  thuộc cả bộ nhãn.
- Sai số do lấy mẫu và do nhãn lớn hơn sai số thuật toán hàng triệu lần: muốn T đáng tin hơn thì cần ảnh dày
  hơn và nhãn được nghiệm thu; giảm tol không giúp được.

## 9. Kiểm chứng và tái lập

- **Level 1, hàm y = 1 + t trên [0, 1]** (T* = 2Q / (1 + √(1 + 2Q)), Q = 0,375; 0,75; 1,125): E∞ luôn dưới
  tol/2 ở tol 10⁻³, 10⁻⁶, 10⁻⁹ (11, 21, 31 vòng). Làm thưa f1, f2, f4 cho cùng sai số vì y tuyến tính nên hình
  thang đúng tuyệt đối.
- **Level 2, đối chứng thư viện:** 77/77 phép so ĐẠT trên 7 bộ dữ liệu (A, B × f1, f2, f4 và hàm kiểm chứng).
  Tích phân lệch numpy/scipy < 10⁻¹²; T lệch nghiệm đúng tối đa 3,210×10⁻⁷ phút (< tol/2); T lệch
  `scipy.optimize.bisect` tối đa 9,537×10⁻⁷ phút (< tol).
- **Level 3:** MAE, RMSE, E∞ trong `lam_thua_luoi.csv`, `dung_sai.csv`, các bảng kiểm chứng và các bảng
  sai số dữ liệu.
- **Tái lập:** seed 2026, `float64`, một lệnh `python main.py`. Máy chạy ra kết quả trong báo cáo (máy nhóm
  trưởng): Python 3.15.1, numpy 2.5.4, scipy 1.18.1, matplotlib 3.11.2, openpyxl 3.1.5.
- **Kiểm chéo mã (M6):** xem mục 3.

## 10. Phân tích sai số dữ liệu (`results/sai_so_du_lieu/`)

- **`nhom_ra_soat/`**: từ `review_log.csv` và `crosscheck_log.csv` của GĐ1: số khung thêm, xóa, đổi lớp,
  chỉnh khung so với nhãn ban đầu; lệch đếm mỗi ảnh; lỗi ghi nhận khi kiểm chéo, gợi ý ca DEC (máy gợi ý,
  nhóm xác nhận).
- **`danh_gia_giang_vien/`**: chép và đếm lại từ file kiểm định của giảng viên: cổng chất lượng, lỗi theo
  loại, nhầm lớp, kết luận từng ảnh, tag DEC. Mã DEC giữ đúng cách giảng viên gắn trong file kiểm định.
- **`doi_chieu_snapshot/`**: ghép hai snapshot theo `image_id`, sai lệch số xe mỗi ảnh (MAE, RMSE, E∞) và ΔT
  khi giữ nguyên mốc thời gian, chỉ thay số xe; so sai số làm thưa trên hai snapshot; đặt cạnh sai số thuật
  toán và sai số lấy mẫu.

## 11. Quy ước và giới hạn

- Đơn vị: thời gian **phút**, y **xe**, tích phân và Q **xe·phút**. y là số xe có mặt trong ảnh, không phải
  lưu lượng.
- Số thập phân dùng dấu phẩy, làm tròn 4 chữ số; riêng T (6 chữ số), tham số và số rất nhỏ (dạng a×10ⁿ)
  ghi nhiều chữ số hơn để không mất ý nghĩa. File CSV giữ đủ chữ số.
- Không ngoại suy (q ≤ 1), không nối qua khoảng trống lớn, hai đoạn không ghép.
- Trên dữ liệu thật, bậc hội tụ p ước lượng từ làm thưa (p = log₂(E_f4 / E_f2)) chỉ để tham khảo vì y nhiễu
  và không trơn: A: p ≈ 1,8999; B: p ≈ −0,1316 (trên đoạn B lưới f4 lại lệch ít hơn f2).
- Kết quả là sơ bộ vì snapshot còn ảnh chưa nghiệm thu.
- Không đưa vào gói nộp: `.venv`, `__pycache__`, file khóa tạm `~$*.xlsx`, biên bản và log kiểm chéo
  (`G20_BienBan_CrossCode_M6.pdf/.md`, `nhat_ky_kiem_ma_cheo.txt`; biên bản M6 nộp riêng dạng PDF).
