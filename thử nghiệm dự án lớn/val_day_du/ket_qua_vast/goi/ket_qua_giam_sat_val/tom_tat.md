# Bộ giám sát lệch camera trên nhiều cảnh

- Chia cảnh: 50 cảnh hiệu chỉnh (1/3 cảnh của `goc`, xếp theo tên), 100 cảnh đánh giá.
- Ngưỡng (margin 1.2 × lớn nhất trên cảnh hiệu chỉnh): H1 = 58.80, H2 = 8.96.
- Mọi con số dưới đây chỉ tính trên cảnh đánh giá.

## Báo nhầm (cảnh không lệch)

- 1/100 (1%) cảnh không lệch có báo động; tổng thời gian lái 33 phút → khoảng 1.8 lần báo nhầm mỗi giờ.

## Phát hiện (cảnh có lệch)

| Kịch bản | Số cảnh | Phát hiện | Báo trước khi lệch | Độ trễ trung vị | Đúng camera (khi chỉ 1 camera lệch) | Đúng dấu góc (H2) |
|---|---|---|---|---|---|---|
| co_san_2 | 100 | 29/100 (29%) | 0 | 23 khung (11.5 s) | – | 29/29 (100%) |
| co_san_5 | 100 | 38/100 (38%) | 0 | 20 khung (10.2 s) | – | 35/36 (97%) |
| dot_ngot_1 | 100 | 11/100 (11%) | 0 | 9 khung (4.5 s) | – | 10/11 (91%) |
| dot_ngot_2 | 100 | 18/100 (18%) | 0 | 9 khung (4.5 s) | – | 17/18 (94%) |
| dot_ngot_5 | 100 | 29/100 (29%) | 0 | 11 khung (5.5 s) | – | 28/28 (100%) |
| mot_cam_2 | 100 | 5/100 (5%) | 0 | 12 khung (6.0 s) | 3/5 (60%) | 4/5 (80%) |
| mot_cam_5 | 100 | 8/100 (8%) | 0 | 13 khung (6.5 s) | 6/8 (75%) | 7/8 (88%) |
| tam_thoi_5 | 100 | 10/100 (10%) | 0 | 10 khung (4.8 s) | – | 10/10 (100%) |

**Tổng:** phát hiện 148/800 (18%) trường hợp lệch; báo nhầm 1/100 (1%) cảnh không lệch.

## Đánh đổi báo nhầm / phát hiện khi đổi ngưỡng

Hệ số f nhân vào cả hai ngưỡng (f = 1 là ngưỡng chính ở trên).

| f | Báo nhầm (cảnh) | Báo nhầm / giờ | Báo trước khi lệch | Phát hiện | Trễ trung vị |
|---|---|---|---|---|---|
| 0.5 | 26/100 | 46.7 | 60 | 263/800 (33%) | 11 khung |
| 0.6 | 22/100 | 39.5 | 53 | 231/800 (29%) | 11 khung |
| 0.7 | 13/100 | 23.3 | 28 | 216/800 (27%) | 10 khung |
| 0.8 | 7/100 | 12.6 | 15 | 181/800 (23%) | 10 khung |
| 0.9 | 5/100 | 9.0 | 5 | 170/800 (21%) | 11 khung |
| 1 | 1/100 | 1.8 | 0 | 148/800 (18%) | 12 khung |
| 1.2 | 1/100 | 1.8 | 0 | 113/800 (14%) | 14 khung |
| 1.5 | 1/100 | 1.8 | 0 | 69/800 (9%) | 14 khung |
| 2 | 1/100 | 1.8 | 0 | 35/800 (4%) | 18 khung |

## Độ chính xác của StreamPETR theo kịch bản (toàn bộ cảnh)

| Lần chạy | mAP | NDS | mATE | mAOE |
|---|---|---|---|---|
| co_san_2 | 37.1 | 48.3 | 0.850 | 0.425 |
| co_san_5 | 22.4 | 38.6 | 1.216 | 0.474 |
| dot_ngot_1 | 43.7 | 53.6 | 0.653 | 0.421 |
| dot_ngot_2 | 40.8 | 51.3 | 0.728 | 0.433 |
| dot_ngot_5 | 31.1 | 44.9 | 0.868 | 0.432 |
| goc | 45.0 | 54.6 | 0.619 | 0.420 |
| mot_cam_2 | 44.2 | 54.0 | 0.639 | 0.421 |
| mot_cam_5 | 42.0 | 52.4 | 0.666 | 0.438 |
| tam_thoi_5 | 40.5 | 51.2 | 0.697 | 0.432 |