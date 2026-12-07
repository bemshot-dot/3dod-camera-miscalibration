# Bộ giám sát gộp H1 + H2

Ngưỡng H1 = 24.14, ngưỡng H2 = 7.68 (chọn trên train_base).

| Lần chạy | Cảnh | Lệch thật | Từ khung | H1 báo (khung) | H2 báo (khung, camera, góc) | Báo động chung | Kết quả |
|---|---|---|---|---|---|---|---|
| C1_from20 | scene-0103 | 1° (cả xe) | 20 | 24 | – | 24 (H1) | phát hiện, trễ 4 khung (2.0 s) |
| C1_from20 | scene-0916 | 1° (cả xe) | 20 | – | 29, CAM_BACK_RIGHT, +1.7° | 29 (H2) | phát hiện, trễ 9 khung (4.5 s) |
| C2_from20 | scene-0103 | 2° (cả xe) | 20 | 22 | 38, CAM_BACK_RIGHT, +3.8° | 22 (H1) | phát hiện, trễ 2 khung (1.0 s) |
| C2_from20 | scene-0916 | 2° (cả xe) | 20 | 35 | 28, CAM_BACK_RIGHT, +2.6° | 28 (H2) | phát hiện, trễ 8 khung (4.0 s) |
| C_from20 | scene-0103 | 5° (cả xe) | 20 | 23 | 31, CAM_FRONT, +5.6° | 23 (H1) | phát hiện, trễ 3 khung (1.5 s) |
| C_from20 | scene-0916 | 5° (cả xe) | 20 | 30 | 26, CAM_BACK_RIGHT, +5.3° | 26 (H2) | phát hiện, trễ 6 khung (3.0 s) |
| Cfront2_from20 | scene-0103 | 2° (CAM_FRONT) | 20 | – | – | – | bỏ sót |
| Cfront2_from20 | scene-0916 | 2° (CAM_FRONT) | 20 | – | 34, CAM_FRONT, +1.4° | 34 (H2) | phát hiện, trễ 14 khung (7.0 s) |
| Cfront5_from20 | scene-0103 | 5° (CAM_FRONT) | 20 | – | 30, CAM_FRONT, +6.8° | 30 (H2) | phát hiện, trễ 10 khung (5.0 s) |
| Cfront5_from20 | scene-0916 | 5° (CAM_FRONT) | 20 | – | 28, CAM_FRONT, +3.0° | 28 (H2) | phát hiện, trễ 8 khung (4.0 s) |
| D_15to20 | scene-0103 | 5° (cả xe) | 15 | – | – | – | bỏ sót |
| D_15to20 | scene-0916 | 5° (cả xe) | 15 | – | 28, CAM_BACK_RIGHT, +2.2° | 28 (H2) | phát hiện, trễ 13 khung (6.5 s) |
| train_base (hiệu chỉnh) | scene-0061 | – | – | – | – | – | đúng (không báo) |
| train_base (hiệu chỉnh) | scene-0553 | – | – | – | – | – | đúng (không báo) |
| train_base (hiệu chỉnh) | scene-0655 | – | – | – | – | – | đúng (không báo) |
| train_base (hiệu chỉnh) | scene-0757 | – | – | – | – | – | đúng (không báo) |
| train_base (hiệu chỉnh) | scene-0796 | – | – | – | – | – | đúng (không báo) |
| train_base (hiệu chỉnh) | scene-1077 | – | – | – | – | – | đúng (không báo) |
| train_base (hiệu chỉnh) | scene-1094 | – | – | – | – | – | đúng (không báo) |
| train_base (hiệu chỉnh) | scene-1100 | – | – | – | – | – | đúng (không báo) |
| yaw_+0 | scene-0103 | – | – | – | – | – | đúng (không báo) |
| yaw_+0 | scene-0916 | – | – | – | – | – | đúng (không báo) |
| yaw_+1 | scene-0103 | 1° (cả xe) | 0 | – | 39, CAM_BACK, +1.1° | 39 (H2) | phát hiện, trễ 39 khung (19.5 s) |
| yaw_+1 | scene-0916 | 1° (cả xe) | 0 | – | 28, CAM_BACK_RIGHT, +2.0° | 28 (H2) | phát hiện, trễ 28 khung (14.0 s) |
| yaw_+2 | scene-0103 | 2° (cả xe) | 0 | – | 38, CAM_BACK_RIGHT, +4.0° | 38 (H2) | phát hiện, trễ 38 khung (19.0 s) |
| yaw_+2 | scene-0916 | 2° (cả xe) | 0 | – | 27, CAM_BACK_RIGHT, +2.9° | 27 (H2) | phát hiện, trễ 27 khung (13.5 s) |
| yaw_+5 | scene-0103 | 5° (cả xe) | 0 | – | 30, CAM_FRONT, +7.6° | 30 (H2) | phát hiện, trễ 30 khung (15.0 s) |
| yaw_+5 | scene-0916 | 5° (cả xe) | 0 | 8 | 27, CAM_BACK_RIGHT, +6.8° | 8 (H1) | phát hiện, trễ 8 khung (4.0 s) |

Tổng trên các lần chạy đánh giá: phát hiện 16/18 trường hợp có lệch; báo nhầm hoặc báo sớm: 0.