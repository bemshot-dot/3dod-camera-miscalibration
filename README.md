# 3DOD – Camera Miscalibration Monitoring for Multi-Camera 3D Object Detection

**English summary.** How much does a small camera yaw error hurt a camera-only 3D detector, and can it be caught and fixed at run time without retraining? Using StreamPETR on the full nuScenes val set (150 scenes, 6,019 frames) under 9 miscalibration scenarios, a 5° yaw error halves mAP (44.97 → 22.43). A training-free monitor (geometric drift model + robust per-camera regression + CUSUM), fed only by detector outputs and ego pose, raises 1 false alarm per 100 scenes; recalibrating with its estimated angle recovers 35% of the lost mAP (22.43 → 30.37). Fine-tuning with yaw noise does not help. Public nuScenes data only.

Tác giả: Đặng Hữu Tâm – Chương trình AI Thực Chiến.

## Kết quả chính (StreamPETR, 150 cảnh val nuScenes)

| | mAP |
|---|---|
| Không lệch | 44,97 |
| 6 camera lệch 5° từ đầu | 22,43 (mất 50%) |
| … sau khi phát hiện và sửa calib | **30,37** |
| … nếu thay bằng huấn luyện có nhiễu ±5° | 21,98 (không giúp) |

Bộ giám sát báo nhầm 1/100 cảnh, đúng dấu góc 91–100%, nhưng chỉ phát hiện 18% ca lệch.

## Cấu trúc

| Thư mục / file | Nội dung |
|---|---|
| `BAO_CAO_DU_AN.pdf` | Báo cáo 39 trang A4: cơ sở lý thuyết, phân tích hình học lệch yaw, phương pháp H1/H2, thiết lập, kết quả, thảo luận; 11 hình, 17 bảng, 30 công thức, 27 tài liệu tham khảo |
| `thử nghiệm dự án lớn/` | **Dự án chính.** StreamPETR trên 150 cảnh val: 9 kịch bản lệch, bộ giám sát H1 + H2, sửa calib, demo 3D (`web_val/`). Đọc trước `README.md` và `KET_QUA_VAL.md` trong đó |
| `huan_luyen_3dod/` | Tinh chỉnh StreamPETR có nhiễu yaw ±5° (kết quả trong `KET_QUA_TUAN2.md`) |
| `StreamPETR_mini_ABCD/` | Notebook thí nghiệm A–D trên nuScenes-mini |
| `bao_cao_pdf/` | Mã dựng báo cáo: chữ ở `noi_dung.html`; `python tao_bao_cao.py` chèn hình, bảng, công thức và in PDF bằng Edge |
| `slide/` | Mã nguồn 14 slide và trang xem slide |
| `KICH_BAN_DEMO.md`, `KE_HOACH_3_TUAN.md` | Kịch bản demo và kế hoạch 3 tuần |

## Mở demo 3D

Cần Python 3. Tải repo về (Code → Download ZIP hoặc `git clone`), mở PowerShell trong thư mục repo rồi chạy:

```powershell
python -m http.server 8769 --directory "thử nghiệm dự án lớn/web_val"
```

rồi vào `http://localhost:8769`. Demo phát lại kết quả phát hiện, báo động và sửa calib theo từng cảnh. Trang `tesla.html` là chế độ lái 3D.

Không mở được bằng cách bấm đúp vào `index.html`, vì trình duyệt chặn trang đọc `data.json` khi mở trực tiếp từ ổ đĩa (`file://`); phải chạy qua lệnh trên.

## Xem slide

```powershell
python -m http.server 8771 --directory slide
```

rồi vào `http://localhost:8771/xem_slide.html`.

## Dữ liệu và những gì không có trong repo

- Dữ liệu: [nuScenes](https://www.nuscenes.org/) (Motional), giấy phép CC BY-NC-SA 4.0. Ảnh camera và điểm LiDAR trong `web_val/` được trích từ nuScenes để minh hoạ, chỉ dùng phi thương mại. Repo không chứa bộ dữ liệu gốc; tải nuScenes từ trang chính thức.
- Không đưa lên vì quá lớn: file kết quả thô `results_nusc.json` (~60 MB mỗi kịch bản), các gói `.tgz`, `meta_val.json` và checkpoint. Các bảng số liệu tổng hợp (CSV, JSON, log, `KET_QUA_*.md`) vẫn có đủ.
- Một số script ghi đường dẫn tuyệt đối từ máy chạy thí nghiệm; sửa lại cho đúng máy của bạn.
