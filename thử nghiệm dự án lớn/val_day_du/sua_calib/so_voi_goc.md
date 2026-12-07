# Phân tích không cần nhãn (so với dự đoán `goc`)

## 1. Lệch tạm thời (khung 15–19) – lỗi có kéo dài sang khi calib đã đúng?

So với dự đoán `goc` cùng khung, trung bình trên các cảnh. `dot_ngot_5` (lệch từ khung 20 và giữ nguyên) để đối chiếu.

| Khung | tam_thoi_5: độ dời (m) | tam_thoi_5: % hộp mất | dot_ngot_5: độ dời (m) | Trạng thái calib của tam_thoi_5 |
|---|---|---|---|---|
| 10 | 0.00 | 0% | 0.00 | đúng |
| 11 | 0.00 | 0% | 0.00 | đúng |
| 12 | 0.00 | 0% | 0.00 | đúng |
| 13 | 0.00 | 0% | 0.00 | đúng |
| 14 | 0.00 | 0% | 0.00 | đúng |
| 15 | 0.77 | 8% | 0.00 | lệch 5° |
| 16 | 1.21 | 9% | 0.00 | lệch 5° |
| 17 | 1.38 | 8% | 0.00 | lệch 5° |
| 18 | 1.56 | 9% | 0.00 | lệch 5° |
| 19 | 1.60 | 7% | 0.00 | lệch 5° |
| 20 | 0.83 | 11% | 0.77 | đúng (sau lệch) |
| 21 | 0.56 | 8% | 1.22 | đúng (sau lệch) |
| 22 | 0.45 | 6% | 1.41 | đúng (sau lệch) |
| 23 | 0.36 | 5% | 1.50 | đúng (sau lệch) |
| 24 | 0.30 | 5% | 1.57 | đúng (sau lệch) |
| 25 | 0.22 | 3% | 1.59 | đúng (sau lệch) |
| 26 | 0.20 | 3% | 1.64 | đúng (sau lệch) |
| 27 | 0.15 | 4% | 1.65 | đúng (sau lệch) |
| 28 | 0.13 | 3% | 1.69 | đúng (sau lệch) |
| 29 | 0.12 | 3% | 1.72 | đúng (sau lệch) |
| 30 | 0.10 | 3% | 1.74 | đúng (sau lệch) |
| 31 | 0.08 | 2% | 1.77 | đúng (sau lệch) |
| 32 | 0.07 | 2% | 1.74 | đúng (sau lệch) |
| 33 | 0.07 | 2% | 1.78 | đúng (sau lệch) |
| 34 | 0.06 | 1% | 1.80 | đúng (sau lệch) |
| 35 | 0.06 | 1% | 1.76 | đúng (sau lệch) |

## 2. Sửa calib theo từng cảnh (`co_san_5` → `co_san_5_sua`), so với dự đoán `goc`

| Nhóm cảnh | Số cảnh | Độ dời trước (m) | Độ dời sau (m) | % hộp mất trước | % hộp mất sau |
|---|---|---|---|---|---|
| Được sửa | 75 | 1.73 | 0.64 | 5% | 3% |
| Không sửa (chưa đủ tin cậy) | 75 | 1.82 | 1.82 | 5% | 5% |
| Tất cả | 150 | 1.77 | 1.23 | 5% | 4% |

| Lệch còn lại sau sửa (cảnh được sửa) | Số cảnh | Độ dời sau (m) | % hộp mất sau |
|---|---|---|---|
| 0–1° | 18 | 0.17 | 1% |
| 1–2° | 34 | 0.59 | 1% |
| 2–3° | 16 | 0.81 | 2% |
| 3–…° | 7 | 1.71 | 17% |