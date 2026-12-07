# Kết quả phát hiện lệch calibration

Tham số: score≥0.3, khớp ≤4.0 m, 8.0–45.0 m, k=0.5 sigma, margin=1.2, mọi vật (bù vận tốc)
Ngưỡng chọn trên: train_base

| Lần chạy | Số cảnh | Báo nhầm | Phát hiện | Độ trễ TB (khung) | Camera lệch nhất | Góc thật | Góc ước lượng (tổng / camera đó) |
|---|---|---|---|---|---|---|---|
| C1_from20 | 2 | 0 | 0/2 | – | – | 1.0 | – / – |
| C2_from20 | 2 | 0 | 0/2 | – | – | 2.0 | – / – |
| C_from20 | 2 | 0 | 1/2 | 12.0 | CAM_BACK | 5.0 | 2.60 / 4.45 |
| Cfront2_from20 | 2 | 0 | 0/2 | – | – | 2.0 | – / – |
| Cfront5_from20 | 2 | 0 | 0/2 | – | – | 5.0 | – / – |
| D_15to20 | 2 | 0 | 0/2 | – | – | 5.0 | – / – |
| nomem_C_from20 | 2 | 0 | 2/2 | 14.0 | CAM_BACK, CAM_BACK | 5.0 | -0.58 / 8.77 |
| nomem_D_15to20 | 2 | 0 | 1/2 | 15.0 | CAM_BACK | 5.0 | 3.10 / 9.57 |
| nomem_yaw_+0 | 2 | 1 | – | – | CAM_BACK_RIGHT | – | 3.84 / 0.36 |
| nomem_yaw_+5 | 2 | 2 | – | – | CAM_BACK, CAM_BACK | – | -0.58 / 8.77 |
| train_base (hiệu chỉnh) | 8 | 0 | – | – | – | – | – / – |
| yaw_+0 | 2 | 0 | – | – | – | – | – / – |
| yaw_+1 | 2 | 0 | – | – | – | – | – / – |
| yaw_+2 | 2 | 0 | – | – | – | – | – / – |
| yaw_+5 | 2 | 1 | – | – | CAM_BACK | – | 2.13 / 4.07 |

Báo nhầm trên các lần chạy không đổi calibration (ngoài tập hiệu chỉnh): 4 cảnh có báo động, trên tổng 486 khung.

Lưu ý: "hằng 5°" lệch từ đầu cảnh nên không có thay đổi để phát hiện; báo động ở đó được tính là báo nhầm.