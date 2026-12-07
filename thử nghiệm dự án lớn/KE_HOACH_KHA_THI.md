# Nghiên cứu khả thi: phát hiện camera vừa bị lệch calibration

**Câu hỏi:** Có phát hiện được camera vừa bị lệch, chỉ từ đầu ra của mô hình 3DOD, mà không cần LiDAR hay bảng ô cờ không?

**Thời gian:** khoảng 8 ngày làm việc. **Kết quả cuối:** báo cáo khả thi 2–3 trang, kết luận **làm tiếp** hay **dừng**.

---

## 1. Vì sao hỏi câu này

- Báo cáo so sánh (`D:\Track 4\So_sanh_BE\Bao_cao_so_sanh_BEV.md`) cho thấy mọi mô hình chỉ dùng camera mất 40–50% hiệu năng khi lệch yaw 5°.
- Bộ nhớ thời gian của StreamPETR chỉ "mua thêm" khoảng 2–4 giây (thí nghiệm C/D).
- Một hướng công khai trong ngành (2026) là **7 camera, không LiDAR, không radar**: không có cảm biến nào khác để bù khi camera lệch.
- Các nghiên cứu gần đây (NCGR 8/2026, CAPE 2023) tập trung **chịu đựng** sai lệch; chưa thấy bài nào **phát hiện** lệch từ hành vi theo thời gian của mô hình truy vấn thưa. Cần đọc kỹ để xác nhận (ngày 1).

## 2. Ý tưởng

Một vật dự đoán ở khung t−1, đẩy tới khung t bằng vận tốc dự đoán, phải trùng với chính nó khi dự đoán lại ở khung t. Khi camera **đột ngột** bị xoay một góc θ, các vật camera đó thấy bị xoay theo, nên **góc phương vị** (nhìn từ xe) của các cặp khớp nhau lệch có hệ thống về một phía. Bộ nhớ làm cú nhảy trải ra vài khung, nên tín hiệu được **cộng dồn bằng CUSUM**.

- **Giả thuyết H1 (chính):** phát hiện được lệch **đột ngột** trong vài khung, với tỉ lệ báo nhầm thấp.
- **Giả thuyết H2 (phụ, phát hiện khi thử code):** khi xe đang chạy, một camera lệch **cố định** làm vật đứng yên trông như **trôi ngang** (xoay quanh một tâm đang di chuyển). Vật phía trước và phía sau trôi **ngược chiều nhau**, nên có thể phát hiện cả lệch **có sẵn từ đầu** bằng cách so camera trước với camera sau. Trên dữ liệu giả, hiệu ứng này thấy rõ (CAM_FRONT lệch âm kéo dài sau khi lệch xong). Cần kiểm tra trên dữ liệu thật.

**Giới hạn đã biết:** H1 chỉ phát hiện **sự thay đổi**. Nếu camera lệch sẵn từ đầu cảnh thì chỉ còn trông vào H2.

## 3. Tiêu chí quyết định (đặt trước khi có kết quả)

| Kết quả trên dữ liệu thật | Kết luận |
|---|---|
| Phát hiện lệch đột ngột **5° trong ≤ 4 khung (2 giây)**, báo nhầm **≤ 1 lần / 100 khung** | ✅ Khả thi, báo cáo anh Nguyên |
| Phát hiện được 5° nhưng không phát hiện được 2° | ⚠️ Khả thi một phần, cần tín hiệu tốt hơn |
| Tín hiệu chìm trong nhiễu ngay cả ở 5° | ❌ Dừng hướng này |

## 4. Lịch

| Ngày | Việc | Ai / ở đâu | Trạng thái |
|---|---|---|---|
| 1 | Đọc ý chính NCGR, CAPE: có ai đã phát hiện lệch theo cách này chưa? | Bạn, máy | ⬜ |
| 2 | Viết code tín hiệu và CUSUM (`phat_hien_lech.py`), thử trên dữ liệu giả | Claude | ✅ Xong |
| 3 | Chạy notebook trên Kaggle (Save & Run All), tải `streampetr_results.zip` | Bạn, Kaggle | ⬜ |
| 4–5 | Chạy `phat_hien_lech.py` trên dữ liệu thật; đo độ trễ, báo nhầm, góc nhỏ nhất, camera; kiểm tra H2 | Claude + bạn | ⬜ |
| 6 | Dự phòng: chỉnh tham số, sửa lỗi | | ⬜ |
| 7–8 | Viết báo cáo khả thi 2–3 trang | | ⬜ |

## 5. Pipeline

```
[Kaggle] streampetr-do-ben.ipynb  (Save Version → Save & Run All)
   ├─ cài môi trường, tải nuScenes-mini, chạy StreamPETR
   ├─ tạo dữ liệu lệch: cả 6 camera hoặc một camera, từ khung bất kỳ
   ├─ chạy: gốc, hằng 5°, C (5°/2°/1° từ khung 20), D (5°, khung 15–19),
   │        chỉ CAM_FRONT (5°/2°), tắt bộ nhớ, train_base (8 cảnh mini_train)
   └─ nén → /kaggle/working/streampetr_results.zip
          │  tải về, giải nén vào thư mục này
          ▼
[Máy bạn] python phat_hien_lech.py --results streampetr_results --dataroot D:/3DOD/data/nuscenes --out ket_qua_phat_hien
   ├─ tín hiệu: trung vị lệch phương vị mỗi khung (tổng và từng camera)
   ├─ chuẩn hoá theo số cặp, chọn ngưỡng CUSUM trên train_base
   ├─ báo động bằng luồng tổng; xác định camera lệch nhất sau báo động
   └─ ra: tom_tat.md, ket_qua_theo_canh.csv, đồ thị từng cảnh
```

Script chỉ cần `numpy`, `pandas`, `matplotlib`. Nếu máy chưa có: `pip install numpy pandas matplotlib`.

## 6. Các file trong thư mục

| File | Là gì |
|---|---|
| `KE_HOACH_KHA_THI.md` | File này |
| `streampetr-do-ben.ipynb` | Notebook chạy trên Kaggle (A, B, C, D và các lần chạy cho nghiên cứu khả thi) |
| `phat_hien_lech.py` | Phân tích tín hiệu và phát hiện lệch, chạy trên máy |
| `Có phát hiện được camera vừa bị lệch.docx` | Câu hỏi nghiên cứu (bạn tạo) |

Kết quả cũ (A–D) vẫn ở `D:\3DOD\StreamPETR\streampetr-do-ben_ket_qua_ABCD.ipynb`.

## 7. Đã thử trên dữ liệu giả (chưa phải kết quả thật)

Dự đoán giả = nhãn thật nuScenes-mini + nhiễu 0,3 m, bỏ ngẫu nhiên 10% vật, xoay tăng dần trong 6 khung để giống "quán tính" của bộ nhớ. Ngưỡng chọn trên 8 cảnh mini_train.

| Trường hợp | Phát hiện | Độ trễ TB | Góc ước lượng |
|---|---|---|---|
| Không lệch (val) | 0/2 báo nhầm | – | – |
| Lệch đột ngột 5° | 2/2 | 1,5 khung | 4,3° |
| Lệch đột ngột 2° | 2/2 | 4,5 khung | 2,3° |
| Lệch đột ngột 1° | 0/2 | – | – |
| Lệch 5° chỉ CAM_FRONT | 1/2 (đúng camera) | 10 khung | – |
| Lệch hằng 5° từ đầu | 1/2 báo động (do hiệu ứng H2) | – | – |

Việc này chỉ xác nhận **code chạy đúng**. Dữ liệu giả sạch hơn nhiều so với dự đoán thật của mô hình, nên kết quả thật có thể kém hơn.

## 8. Rủi ro

- **Ít dữ liệu:** chỉ 2 cảnh val; ngưỡng chọn trên mini_train mà checkpoint đã học, nên báo nhầm đo được sẽ hơi lạc quan.
- **Cảnh vắng:** ít vật thì tín hiệu yếu; CUSUM tự giảm trọng số các khung này.
- **Vật chuyển động:** sai số vận tốc dự đoán gây nhiễu; có tuỳ chọn `--static-only` để chỉ dùng vật đứng yên.
- **Trùng với nghiên cứu đã có:** kiểm tra ở ngày 1.
