# Tuần 2 – Tinh chỉnh StreamPETR với nhiễu yaw (28/11/2026)

Vast 2× RTX 3090. Từ checkpoint `stream_petr_r50_flash_704_bs2_seq_428q_nui_60e`, mỗi bản tinh chỉnh thêm 2 epoch (28.130 bước), batch 2, lr 2e-5 cosine.
- **(a) không nhiễu** – làm đối chứng: chỉ train thêm, không thay đổi gì khác.
- **(b) nhiễu yaw ±5°** – mỗi camera, mỗi khung, xác suất 0,5, xoay ngẫu nhiên đều trong [−5°, 5°]; nhãn giữ nguyên.

Đánh giá trên toàn bộ val (150 cảnh), cùng các kịch bản lệch với tuần 1.
Dữ liệu: `ket_qua_tuan2/goi/` (ket_qua_ft_a, ket_qua_ft_b, giam_sat_ft_a, giam_sat_ft_b, log).

## 1. Độ chính xác (mAP / NDS)

| Kịch bản | Gốc | (a) không nhiễu | (b) nhiễu ±5° | (b) − gốc (mAP) |
|---|---|---|---|---|
| `goc` (không lệch) | 44,97 / 54,63 | 44,88 / 54,51 | 43,43 / 53,29 | **−1,54** |
| `co_san_2` | 37,14 / 48,33 | 36,90 / 48,20 | 35,86 / 47,42 | −1,28 |
| `co_san_5` | 22,43 / 38,65 | 22,32 / 38,59 | 21,98 / 38,61 | −0,45 |
| `mot_cam_5` | 41,98 / 52,43 | 41,95 / 52,40 | 41,39 / 51,74 | −0,59 |

| Kịch bản | mATE gốc | mATE (a) | mATE (b) |
|---|---|---|---|
| `goc` | 0,619 | 0,624 | 0,646 |
| `co_san_2` | 0,850 | 0,846 | 0,855 |
| `co_san_5` | 1,216 | 1,223 | **1,183** |
| `mot_cam_5` | 0,666 | 0,668 | 0,685 |

**Kết luận: tăng cường nhiễu yaw đơn giản KHÔNG làm StreamPETR bền hơn.**
- (a) ≈ gốc (chênh ≤ 0,24): train thêm 2 epoch không đổi gì → mọi khác biệt của (b) là do nhiễu.
- (b) kém hơn ở mọi kịch bản. Mất 1,5 mAP khi không lệch, mà ở lệch 5° chỉ "đỡ" được mATE một chút (1,216 → 1,183); mAP vẫn không tăng.
- Vì vậy mức suy giảm vẫn giữ nguyên (`co_san_5`: còn 50,6% so với 49,9% của gốc). Mô hình không học được cách bù lệch.

### Vì sao (giả thuyết, chưa kiểm chứng)
1. **Lệch không quan sát được từ dữ liệu:** StreamPETR mã hoá vị trí 3D trực tiếp từ ma trận camera. Khi ma trận sai mà ảnh thì vẫn đúng, mô hình không có tín hiệu nào để biết ma trận sai bao nhiêu. Thứ duy nhất nó học được là "bớt tin ma trận" → mờ vị trí ở mọi nơi, kể cả khi camera đúng.
2. **Nhiễu train khác kiểu lệch thật:** khi train, nhiễu độc lập theo từng khung, từng camera; còn lệch thật thì cố định suốt cảnh. Bộ nhớ thời gian của StreamPETR thấy các khung "nhảy" lung tung, trong khi lúc test lỗi lại nhất quán.
3. **Ngân sách nhỏ:** 2 epoch, lr 2e-5 (so với 60 epoch gốc) là quá ít để thay đổi cách mô hình dùng hình học.

→ Hướng hợp lý hơn: **phát hiện rồi hiệu chỉnh lại** (bộ giám sát + ước lượng góc lệch), thay vì cố bắt mô hình chịu được lệch.

## 2. Bộ giám sát trên mô hình tinh chỉnh

Ngưỡng hiệu chỉnh lại cho từng mô hình trên 50 cảnh `goc`, theo cùng giao thức tuần 1. Số chỉ tính trên 100 cảnh đánh giá, gồm 3 kịch bản lệch.

| Mô hình | Báo nhầm | `co_san_2` | `co_san_5` | `mot_cam_5` | Tổng phát hiện |
|---|---|---|---|---|---|
| Gốc (tuần 1) | 1/100 | 29% | 38% | 8% | 75/300 (25%) |
| (a) không nhiễu | **7/100** | 30% | 49% | 11% | 90/300 (30%) |
| (b) nhiễu ±5° | 1/100 | 12% | 37% | 4% | 53/300 (18%) |

- (a) phát hiện nhiều hơn chỉ vì ngưỡng thấp hơn (H1 41,6 so với 58,8), và phải trả giá bằng báo nhầm gấp 7 lần. Ở cùng mức báo nhầm thì (a) tương đương gốc. Mức dao động này cho thấy ngưỡng khá nhạy với 50 cảnh hiệu chỉnh.
- (b) với cùng mức báo nhầm 1/100 thì **phát hiện kém hơn rõ** (18% so với 25%). Mô hình "bớt tin ma trận camera" nên phản ứng yếu hơn khi ma trận sai, làm tín hiệu giám sát yếu đi.
- **Bài học:** tăng cường nhiễu còn làm hỏng khả năng tự phát hiện lỗi. Đây là một đánh đổi đáng nêu khi thuyết trình.

## 3. Chi phí
Khoảng 6,9 giờ máy (08:51 → ~15:46), tổng khoảng $3,9 cho cả tuần 1 + 2.
Checkpoint tinh chỉnh (~450 MB/bản) không tải về.
