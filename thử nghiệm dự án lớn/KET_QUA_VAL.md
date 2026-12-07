# Kết quả StreamPETR trên nuScenes val đầy đủ (150 cảnh, 6019 khung)

**Lần chạy 2 – 28/11/2026** · Vast 2× RTX 3090 · checkpoint `stream_petr_r50_flash_704_bs2_seq_428q_nui_60e` · ~2 giờ, ~$1,1
Dữ liệu gốc: `val_day_du/ket_qua_vast/` (mỗi kịch bản một thư mục) · gói tổng: `val_day_du/ket_qua_vast/goi/`

Kịch bản không lệch (`goc`) khớp số tác giả **và** khớp lần chạy 25/11 tới từng chữ số (44,97 / 54,63), nên môi trường, file info và checkpoint đều đúng.

### Đối chiếu với số công bố

| Nguồn | mAP | NDS | mATE | mASE | mAOE | mAVE | mAAE |
|---|---|---|---|---|---|---|---|
| README repo, đúng checkpoint `..._428q_nui_60e` | 44,9 | 54,6 | – | – | – | – | – |
| Paper (arXiv 2303.11926 v2, Bảng 1), R50 256×704, 300+128 query | 45,0 | 55,0 | 0,613 | 0,267 | 0,413 | 0,265 | 0,196 |
| **Mình chạy lại (`goc`)** | **44,97** | **54,63** | 0,619 | 0,274 | 0,420 | 0,265 | 0,207 |

- So với **đúng checkpoint mình dùng** (README): khớp, thậm chí nhỉnh hơn 0,07 mAP và 0,03 NDS.
- So với paper: mAP gần như bằng, NDS thấp hơn 0,4. Chênh lệch chủ yếu ở mAAE (+0,011), mASE (+0,007) và mATE (+0,006). Paper và README dùng hai lần train khác nhau, nên số trong README mới là mốc đúng để tái lập.

---

## 1. Độ chính xác 3D khi lệch calibration

Dấu góc (±) và camera bị lệch được bốc ngẫu nhiên theo từng cảnh, cố định bằng hạt giống. "Khung 20" là khoảng giây thứ 10 của cảnh (2 Hz).

| Kịch bản | Lệch thế nào | mAP | NDS | mATE | mAOE | Giữ được (mAP) |
|---|---|---|---|---|---|---|
| `goc` | không lệch | **44,97** | **54,63** | 0,619 | 0,420 | 100% |
| `mot_cam_2` | 1 camera, 2°, từ khung 20 | 44,23 | 54,04 | 0,639 | 0,421 | 98% |
| `dot_ngot_1` | cả 6 camera, 1°, từ khung 20 | 43,71 | 53,64 | 0,653 | 0,421 | 97% |
| `mot_cam_5` | 1 camera, 5°, từ khung 20 | 41,98 | 52,43 | 0,666 | 0,438 | 93% |
| `dot_ngot_2` | cả 6 camera, 2°, từ khung 20 | 40,83 | 51,27 | 0,728 | 0,433 | 91% |
| `tam_thoi_5` | cả 6 camera, 5°, **chỉ khung 15–19** | 40,45 | 51,25 | 0,697 | 0,432 | 90% |
| `co_san_2` | cả 6 camera, 2°, từ đầu cảnh | 37,14 | 48,33 | 0,850 | 0,425 | 83% |
| `dot_ngot_5` | cả 6 camera, 5°, từ khung 20 | 31,09 | 44,89 | 0,868 | 0,432 | 69% |
| `co_san_5` | cả 6 camera, 5°, từ đầu cảnh | 22,43 | 38,65 | 1,216 | 0,474 | **50%** |

### AP theo lớp (%)

| Kịch bản | car | truck | bus | trailer | constr. | ped. | moto | bicycle | cone | barrier |
|---|---|---|---|---|---|---|---|---|---|---|
| `goc` | 63,2 | 41,9 | 43,3 | 20,1 | 12,9 | 50,7 | 44,8 | 46,1 | 65,0 | 61,8 |
| `mot_cam_2` | 61,6 | 41,1 | 42,7 | 19,8 | 12,9 | 49,9 | 44,0 | 45,3 | 63,9 | 61,1 |
| `dot_ngot_1` | 60,6 | 40,5 | 41,4 | 19,3 | 12,6 | 49,4 | 44,0 | 44,4 | 64,3 | 60,7 |
| `mot_cam_5` | 57,8 | 38,4 | 39,1 | 19,0 | 12,1 | 47,8 | 41,1 | 43,0 | 62,9 | 58,5 |
| `dot_ngot_2` | 54,6 | 36,9 | 38,3 | 19,3 | 12,6 | 46,6 | 41,0 | 40,4 | 61,2 | 57,3 |
| `tam_thoi_5` | 55,0 | 36,9 | 39,1 | 18,0 | 12,2 | 46,4 | 39,7 | 39,8 | 60,5 | 56,9 |
| `co_san_2` | 47,8 | 32,7 | 34,6 | 17,7 | 11,7 | 42,7 | 36,9 | 36,7 | 58,1 | 52,5 |
| `dot_ngot_5` | 39,6 | 26,0 | 27,7 | 14,3 | 9,4 | 37,8 | 30,5 | 29,4 | 50,9 | 45,4 |
| `co_san_5` | 26,0 | 17,1 | 20,3 | 8,6 | 6,9 | 27,5 | 22,3 | 22,4 | 39,1 | 34,1 |

### Nhận xét
- **Lệch nhỏ đã đủ hại:** chỉ 2° có sẵn từ đầu làm mất 17% mAP; 5° mất một nửa.
- **Sai chủ yếu ở vị trí, không ở hướng:** mATE tăng gần gấp đôi (0,62 → 1,22) trong khi mAOE gần như không đổi (0,42 → 0,47). Xoay camera làm vật bị đặt sai chỗ trong BEV, còn hướng của vật vẫn được đoán đúng.
- **Một camera lệch gần như vô hình trong điểm tổng** (98% ở 2°, 93% ở 5°) → nhìn mAP không thể biết có lỗi, phải có cơ chế giám sát.
- **Lệch thoáng qua (5 khung) vẫn mất 10% mAP**, gần bằng lệch 2° kéo dài nửa cảnh. **Đã kiểm chứng (28/11, so với dự đoán `goc` theo từng khung, 100+ cảnh):** bộ nhớ thời gian của StreamPETR tạo "quán tính" theo cả hai chiều.
  - Khi bắt đầu lệch, độ dời tăng dần qua ~4 khung: 0,77 → 1,60 m.
  - Khi calib đã đúng lại ở khung 20, lỗi chưa hết ngay: 0,83 m → 0,45 m (khung 22) → 0,22 m (khung 25) → < 0,1 m sau khung 30. Tức lỗi còn kéo dài khoảng **2–3 giây** sau khi hết lệch.
  - Chi tiết: `val_day_du/sua_calib/so_voi_goc.md`.

---

## 2. Bộ giám sát lệch camera (H1 CUSUM toàn hệ + H2 ước lượng từng camera)

Giao thức định trước: 50 cảnh hiệu chỉnh (1/3 cảnh, xếp theo tên) để chọn ngưỡng = 1,2 × giá trị lớn nhất; mọi số dưới đây chỉ tính trên **100 cảnh đánh giá**.

| Kịch bản | Phát hiện | Độ trễ trung vị | Đúng camera | Đúng dấu góc |
|---|---|---|---|---|
| `co_san_5` | 38/100 (38%) | 20 khung (10,2 s) | – | 35/36 |
| `dot_ngot_5` | 29/100 (29%) | 11 khung (5,5 s) | – | 28/28 |
| `co_san_2` | 29/100 (29%) | 23 khung (11,5 s) | – | 29/29 |
| `dot_ngot_2` | 18/100 (18%) | 9 khung (4,5 s) | – | 17/18 |
| `dot_ngot_1` | 11/100 (11%) | 9 khung (4,5 s) | – | 10/11 |
| `tam_thoi_5` | 10/100 (10%) | 10 khung (4,8 s) | – | 10/10 |
| `mot_cam_5` | 8/100 (8%) | 13 khung (6,5 s) | 6/8 | 7/8 |
| `mot_cam_2` | 5/100 (5%) | 12 khung (6,0 s) | 3/5 | 4/5 |
| **Tổng** | **148/800 (18%)** | 12 khung | | |

- **Báo nhầm:** 1/100 cảnh không lệch (≈ 1,8 lần mỗi giờ lái); không lần nào báo trước khi lệch xảy ra.
- **Khi đã báo thì gần như luôn đúng dấu góc** (91–100%).
- **Nhưng bỏ sót phần lớn ca lệch.** Hạ ngưỡng không cứu được: ở f = 0,5 phát hiện chỉ lên 33% trong khi báo nhầm lên 26/100 cảnh. Tín hiệu hiện tại quá yếu so với dao động tự nhiên giữa các cảnh.
- **So với bản mini (16/18 trên 2 cảnh): bản mini quá lạc quan.** Đây chính là lý do phải chạy 150 cảnh.

Đường đánh đổi đầy đủ: `val_day_du/ket_qua_vast/goi/ket_qua_giam_sat_val/tom_tat.md`, `duong_danh_doi.png`.

---

## 3. Phát hiện rồi sửa calib (ngoại tuyến)
Ước lượng θ̂ bằng H2 trên cả cảnh, xoay ngược ma trận camera, chạy lại mô hình gốc:

| Kịch bản | Trước | Sau sửa |
|---|---|---|
| `goc` | 44,97 | 44,97 |
| `co_san_2` | 37,14 | 38,77 |
| `co_san_5` | 22,43 | **30,37** |

Chi tiết: `val_day_du/sua_calib/KET_QUA_SUA_CALIB.md`.

## 4. Việc tiếp theo
- **Tuần 2 (đang chạy):** tinh chỉnh 2 epoch, (a) không nhiễu và (b) nhiễu yaw ±5°, đánh giá ở `goc`, `co_san_2`, `co_san_5`, `mot_cam_5`.
- **Phân tích bộ giám sát (chỉ cần CPU):** vì sao bỏ sót — cảnh ngắn (~20 s), ít vật thể, xe đứng yên, đêm/mưa — rồi thử cải tiến.
- **Kiểm chứng giả thuyết bộ nhớ** ở `tam_thoi_5` bằng độ chính xác theo từng khung.

---

## Phụ lục: lần chạy 1 (25/11/2026) – mất dữ liệu
Máy Vast bị xoá khi tài khoản hết tiền trong đêm 25→26/11, trước khi tải kết quả về. 4 kịch bản đọc được từ log lúc đó (`goc`, `mot_cam_5`, `dot_ngot_5`, `co_san_5`) trùng khớp hoàn toàn với lần chạy 2.
Bài học đã áp dụng ở lần 2: chuỗi tự tắt máy, kéo từng kết quả về ngay khi có, hạn chót cứng theo số tiền còn lại, máy nhiều lõi CPU.
