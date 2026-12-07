# Bộ giám sát lệch camera trên nhiều cảnh

- Chia cảnh: 50 cảnh hiệu chỉnh (1/3 cảnh của `goc`, xếp theo tên), 100 cảnh đánh giá.
- Ngưỡng (margin 1.2 × lớn nhất trên cảnh hiệu chỉnh): H1 = 41.63, H2 = 8.28.
- Mọi con số dưới đây chỉ tính trên cảnh đánh giá.

## Báo nhầm (cảnh không lệch)

- 7/100 (7%) cảnh không lệch có báo động; tổng thời gian lái 33 phút → khoảng 12.6 lần báo nhầm mỗi giờ.

## Phát hiện (cảnh có lệch)

| Kịch bản | Số cảnh | Phát hiện | Báo trước khi lệch | Độ trễ trung vị | Đúng camera (khi chỉ 1 camera lệch) | Đúng dấu góc (H2) |
|---|---|---|---|---|---|---|
| co_san_2 | 100 | 30/100 (30%) | 0 | 24 khung (12.0 s) | – | 30/30 (100%) |
| co_san_5 | 100 | 49/100 (49%) | 0 | 22 khung (11.0 s) | – | 36/36 (100%) |
| mot_cam_5 | 100 | 11/100 (11%) | 2 | 11 khung (5.5 s) | 7/11 (64%) | 8/11 (73%) |

**Tổng:** phát hiện 90/300 (30%) trường hợp lệch; báo nhầm 7/100 (7%) cảnh không lệch.

## Đánh đổi báo nhầm / phát hiện khi đổi ngưỡng

Hệ số f nhân vào cả hai ngưỡng (f = 1 là ngưỡng chính ở trên).

| f | Báo nhầm (cảnh) | Báo nhầm / giờ | Báo trước khi lệch | Phát hiện | Trễ trung vị |
|---|---|---|---|---|---|
| 0.5 | 31/100 | 55.6 | 15 | 145/300 (48%) | 12 khung |
| 0.6 | 26/100 | 46.7 | 12 | 135/300 (45%) | 15 khung |
| 0.7 | 18/100 | 32.3 | 6 | 122/300 (41%) | 16 khung |
| 0.8 | 14/100 | 25.1 | 5 | 114/300 (38%) | 18 khung |
| 0.9 | 9/100 | 16.2 | 3 | 97/300 (32%) | 19 khung |
| 1 | 7/100 | 12.6 | 2 | 90/300 (30%) | 19 khung |
| 1.2 | 3/100 | 5.4 | 2 | 73/300 (24%) | 21 khung |
| 1.5 | 1/100 | 1.8 | 1 | 48/300 (16%) | 22 khung |
| 2 | 1/100 | 1.8 | 1 | 26/300 (9%) | 18 khung |

## Độ chính xác của StreamPETR theo kịch bản (toàn bộ cảnh)

| Lần chạy | mAP | NDS | mATE | mAOE |
|---|---|---|---|---|
| co_san_2 | 36.9 | 48.2 | 0.846 | 0.434 |
| co_san_5 | 22.3 | 38.6 | 1.223 | 0.474 |
| goc | 44.9 | 54.5 | 0.624 | 0.422 |
| mot_cam_5 | 42.0 | 52.4 | 0.668 | 0.436 |