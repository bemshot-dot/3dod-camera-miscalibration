# Bộ giám sát lệch camera trên nhiều cảnh

- Chia cảnh: 50 cảnh hiệu chỉnh (1/3 cảnh của `goc`, xếp theo tên), 100 cảnh đánh giá.
- Ngưỡng (margin 1.2 × lớn nhất trên cảnh hiệu chỉnh): H1 = 64.59, H2 = 11.96.
- Mọi con số dưới đây chỉ tính trên cảnh đánh giá.

## Báo nhầm (cảnh không lệch)

- 1/100 (1%) cảnh không lệch có báo động; tổng thời gian lái 33 phút → khoảng 1.8 lần báo nhầm mỗi giờ.

## Phát hiện (cảnh có lệch)

| Kịch bản | Số cảnh | Phát hiện | Báo trước khi lệch | Độ trễ trung vị | Đúng camera (khi chỉ 1 camera lệch) | Đúng dấu góc (H2) |
|---|---|---|---|---|---|---|
| co_san_2 | 100 | 12/100 (12%) | 0 | 25 khung (12.5 s) | – | 12/12 (100%) |
| co_san_5 | 100 | 37/100 (37%) | 0 | 23 khung (11.5 s) | – | 36/36 (100%) |
| mot_cam_5 | 100 | 4/100 (4%) | 0 | 12 khung (6.2 s) | 3/4 (75%) | 4/4 (100%) |

**Tổng:** phát hiện 53/300 (18%) trường hợp lệch; báo nhầm 1/100 (1%) cảnh không lệch.

## Đánh đổi báo nhầm / phát hiện khi đổi ngưỡng

Hệ số f nhân vào cả hai ngưỡng (f = 1 là ngưỡng chính ở trên).

| f | Báo nhầm (cảnh) | Báo nhầm / giờ | Báo trước khi lệch | Phát hiện | Trễ trung vị |
|---|---|---|---|---|---|
| 0.5 | 19/100 | 34.1 | 8 | 123/300 (41%) | 17 khung |
| 0.6 | 14/100 | 25.1 | 5 | 105/300 (35%) | 18 khung |
| 0.7 | 7/100 | 12.6 | 2 | 94/300 (31%) | 18 khung |
| 0.8 | 4/100 | 7.2 | 2 | 77/300 (26%) | 18 khung |
| 0.9 | 2/100 | 3.6 | 1 | 66/300 (22%) | 22 khung |
| 1 | 1/100 | 1.8 | 0 | 53/300 (18%) | 23 khung |
| 1.2 | 0/100 | 0.0 | 0 | 41/300 (14%) | 23 khung |
| 1.5 | 0/100 | 0.0 | 0 | 29/300 (10%) | 25 khung |
| 2 | 0/100 | 0.0 | 0 | 13/300 (4%) | 28 khung |

## Độ chính xác của StreamPETR theo kịch bản (toàn bộ cảnh)

| Lần chạy | mAP | NDS | mATE | mAOE |
|---|---|---|---|---|
| co_san_2 | 35.9 | 47.4 | 0.855 | 0.430 |
| co_san_5 | 22.0 | 38.6 | 1.183 | 0.455 |
| goc | 43.4 | 53.3 | 0.646 | 0.430 |
| mot_cam_5 | 41.4 | 51.7 | 0.684 | 0.442 |