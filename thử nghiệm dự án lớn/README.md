# StreamPETR khi camera lệch calibration – đo, giám sát, sửa

Dự án 3DOD (camera-only) trên **nuScenes val đầy đủ (150 cảnh, 6.019 khung)**. Báo cáo hội đồng ngày **11/12/2026**.

**Câu hỏi:**
1. Camera bị xoay lệch (yaw) vài độ thì StreamPETR mất bao nhiêu độ chính xác?
2. Có phát hiện được lệch, và ước lượng được lệch bao nhiêu, **chỉ từ đầu ra của mô hình** (không LiDAR, không bảng ô cờ) không?
3. Nên làm mô hình *chịu được* lệch (huấn luyện có nhiễu), hay *phát hiện rồi sửa* calib?

## Trạng thái (30/11/2026)

| Phần | Trạng thái | Tài liệu |
|---|---|---|
| Khả thi trên nuScenes-mini (Kaggle) | xong | `BAO_CAO_KHA_THI.md`, `KET_QUA_SO_BO.md` |
| Tuần 1: đo độ bền + bộ giám sát trên val đầy đủ (Vast) | xong | **`KET_QUA_VAL.md`** |
| Tuần 2: tinh chỉnh có nhiễu yaw ±5° (Vast) | xong, kết quả âm | `D:\3DOD\huan_luyen_3dod\KET_QUA_TUAN2.md` |
| Phát hiện rồi sửa calib (ngoại tuyến) | xong | `val_day_du/sua_calib/KET_QUA_SUA_CALIB.md` |
| Demo 3D | xong | `web_val/tesla.html` |
| Tuần 3: slide + tập trình bày | chưa làm | `D:\3DOD\KE_HOACH_3_TUAN.md` |
| BEVFusion (camera + LiDAR) cùng kịch bản lệch | mã đã viết, **chưa chạy** | `D:\3DOD\BEVFusion_val_day_du\README.md` |

## Kết quả chính

Checkpoint `stream_petr_r50_flash_704_bs2_seq_428q_nui_60e`. Không lệch: **44,97 mAP / 54,63 NDS**, khớp số trong README của repo (44,9 / 54,6).

| Kịch bản | mAP | Giữ được | Sau khi sửa calib |
|---|---|---|---|
| `goc` (không lệch) | 44,97 | 100% | 44,97 (không sửa nhầm) |
| `mot_cam_5` (1 camera 5°) | 41,98 | 93% | – |
| `co_san_2` (6 camera 2° từ đầu) | 37,14 | 83% | 38,77 |
| `co_san_5` (6 camera 5° từ đầu) | 22,43 | **50%** | **30,37** |

- **Lệch nhỏ đã hại nhiều:** 5° làm mất một nửa mAP. Lỗi chủ yếu là **vị trí** (mATE 0,62 → 1,22), không phải hướng.
- **Lệch một camera gần như vô hình trong mAP tổng** (còn 93%), nên cần cơ chế giám sát riêng.
- **Bộ giám sát (H1 CUSUM + H2 ước lượng góc theo từng camera):** báo nhầm 1/100 cảnh; khi đã báo thì đúng dấu góc 91–100%; nhưng chỉ phát hiện 18% ca lệch (148/800). Tín hiệu còn yếu.
- **Huấn luyện có nhiễu yaw không giúp:** kém hơn ở mọi kịch bản (−1,5 mAP khi không lệch, mức suy giảm khi lệch 5° không đổi).
- **Phát hiện rồi sửa thì giúp:** `co_san_5` lên từ 22,4 → 30,4 mAP, không làm hỏng cảnh không lệch.
- **Bộ nhớ thời gian tạo "quán tính":** calib đúng lại rồi mà lỗi vị trí còn kéo dài ~2–3 giây.

Bảng đầy đủ (9 kịch bản, AP theo lớp, đối chiếu paper): `KET_QUA_VAL.md`.

## Cấu trúc thư mục

```
thử nghiệm dự án lớn/
├── README.md                     ← file này
├── KET_QUA_VAL.md                ★ kết quả val đầy đủ (đọc đầu tiên)
├── BAO_CAO_KHA_THI.md            báo cáo khả thi (giai đoạn mini)
├── KET_QUA_SO_BO.md              số liệu chi tiết giai đoạn mini
├── KE_HOACH_KHA_THI.md, NGAY1_PHIEU_LAM_VIEC.md, TAI_LIEU_LIEN_QUAN.md, TODO.md
│
├── phat_hien_lech.py             H1: phát hiện lệch toàn hệ (CUSUM)
├── uoc_luong_lech_h2.py          H2: ước lượng góc lệch (camera trước vs sau)
├── uoc_luong_lech_h2_camera.py   H2 theo từng camera
├── giam_sat_lech.py              gộp H1 + H2 thành bộ giám sát
├── streampetr-do-ben*.ipynb      notebook Kaggle (giai đoạn mini)
│
├── val_day_du/                   ★ chạy trên val đầy đủ
│   ├── HUONG_DAN.md              cách chạy trên Vast
│   ├── chay_val.py               tạo 9 kịch bản lệch + chạy StreamPETR (+ --sua: chạy lại sau khi sửa calib)
│   ├── giam_sat_val.py           chạy bộ giám sát, 50 cảnh hiệu chỉnh / 100 cảnh đánh giá
│   ├── meta_gon.py
│   ├── ket_qua_vast/             kết quả kéo về từ Vast
│   │   └── goi/
│   │       ├── ket_qua_val/      ★ đủ 9 kịch bản (results_nusc.json, summary.json, kich_ban.json) + meta_val.json + bang_map.md
│   │       ├── ket_qua_giam_sat_val/   kết quả bộ giám sát (tom_tat.md, duong_danh_doi.png)
│   │       └── *.log             log cài đặt / tải / chạy
│   └── sua_calib/                phát hiện rồi sửa calib (chỉ cần CPU)
│       ├── KET_QUA_SUA_CALIB.md
│       ├── uoc_luong_canh.py     ước lượng θ̂ theo cảnh → sua.json
│       ├── so_voi_goc.py         phân tích không cần nhãn (so với dự đoán `goc`)
│       └── tim_tat_dau.py        tìm tình huống xe tạt đầu
│
├── web_val/                      ★ demo 3D trên val đầy đủ
│   ├── tesla.html                góc nhìn lái 3D (xoay bằng chuột, có run "sửa calib")
│   ├── index.html                trang giám sát
│   ├── xuat_demo_val.py, them_sua_calib.py   tạo data.json
├── web/, web_mock/, bao_cao_val/ trang web các giai đoạn trước
│
├── streampetr_results/           kết quả Kaggle (mini)
└── ket_qua_*/                    kết quả giám sát / H2 trên mini
```

Liên quan, nằm ngoài thư mục này:
- `D:\3DOD\huan_luyen_3dod\`: tuần 2, tinh chỉnh StreamPETR trên Vast (`vast/` có script cài đặt dùng chung).
- `D:\3DOD\BEVFusion_val_day_du\`: BEVFusion cùng 9 kịch bản (chưa chạy).
- `D:\3DOD\KE_HOACH_3_TUAN.md`: kế hoạch 3 tuần.

## Chạy lại trên laptop (không cần GPU, không cần nuScenes)

Mọi phân tích sau đều chạy từ kết quả đã kéo về:

```powershell
cd "D:\3DOD\thử nghiệm dự án lớn\val_day_du"
python giam_sat_val.py --results ket_qua_vast\goi\ket_qua_val --meta ket_qua_vast\goi\ket_qua_val\meta_val.json --out ket_qua_vast\goi\ket_qua_giam_sat_val
```

```powershell
cd "D:\3DOD\thử nghiệm dự án lớn\val_day_du\sua_calib"
python uoc_luong_canh.py --results ..\ket_qua_vast\goi\ket_qua_val --meta ..\ket_qua_vast\goi\ket_qua_val\meta_val.json
python so_voi_goc.py
```

Xem demo 3D:

```powershell
python -m http.server 8769 --directory "D:\3DOD\thử nghiệm dự án lớn\web_val"
```

Rồi mở http://localhost:8769/tesla.html.

Chạy lại phần cần GPU (StreamPETR trên 150 cảnh): xem `val_day_du/HUONG_DAN.md`. Mất khoảng 2 giờ trên 2× RTX 3090, tốn khoảng $1,1.

## Giới hạn cần nói rõ khi trình bày
- Chỉ xét lệch **yaw**, và lệch được **mô phỏng** bằng cách xoay ma trận camera; ảnh vẫn là ảnh thật của nuScenes.
- H2 dùng ego pose của nuScenes (định vị chính xác). Trên xe thật cần odometry/IMU.
- Sửa calib là **ngoại tuyến**: ước lượng θ̂ trên cả cảnh rồi mới chạy lại.
- Chỉ dùng dữ liệu công khai (nuScenes). Không có dữ liệu hay mã nội bộ.
