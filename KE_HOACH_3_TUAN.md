# Kế hoạch 3 tuần đến buổi trình bày hội đồng

**Thời gian:** 21/11 → khoảng 11/12/2026 (sửa lại ngày nếu buổi trình bày lệch)
**Ký hiệu:** 🧑 bạn · 🤖 Claude · 💸 Vast · 📖 đọc/học

---

## 0. Câu chuyện sẽ kể trước hội đồng

> **Xe chỉ dùng camera rất dễ hỏng khi camera bị lệch → tôi đo được mức độ và tìm ra cơ chế → tôi xây hệ thống phát hiện lệch → tôi huấn luyện mô hình chịu lệch tốt hơn.**

| Phần | Đã có | Cần làm thêm trong 3 tuần |
|---|---|---|
| 1. Phát hiện vấn đề | So sánh 4 mô hình: camera mất 40–50% mAP ở yaw 5°, BEVFusion có LiDAR giữ 90,5% | Không cần, chỉ đưa vào slide |
| 2. Hiểu cơ chế | Vật xa bị hại nhiều nhất; bộ nhớ StreamPETR như quán tính (che 2–4 s, hồi phục chậm 1,5–2 s) | Không cần |
| 3. Giải pháp: giám sát lệch | 16/18 trường hợp, 0 báo nhầm, chỉ đúng camera – **mới trên 2 cảnh** | **Tuần 1:** chạy trên val đầy đủ (150 cảnh) |
| 4. Mô hình bền hơn | Pipeline chạy thử xong, Vast đã được duyệt | **Tuần 2:** tinh chỉnh có nhiễu yaw trên nuScenes đầy đủ |

**Quyết định:** bỏ việc huấn luyện lại StreamPETR 60 epoch từ đầu (chỉ lặp lại số của tác giả, tốn 15–25 giờ GPU). Mọi thứ đi từ **checkpoint gốc**.

---

## Tuần 1 (21/11 – 27/11): làm chắc bộ giám sát lệch

**Mục tiêu:** có con số phát hiện lệch / báo nhầm trên **150 cảnh val**, thay cho 2 cảnh.

| Ngày | Việc | Ai |
|---|---|---|
| 21–22/11 | Thuê máy Vast (1 GPU 24 GB là đủ cho đánh giá), chạy `vast/cai_dat.sh` | 🧑💸 |
| 21–22/11 | Tải nuScenes **trainval: chỉ khung chính + nhãn** lên Vast. **Giữ ổ đĩa** để tuần 2 dùng lại | 🧑💸 |
| ✅ 25/11 | Script chạy trên val đầy đủ: `thử nghiệm dự án lớn\val_day_du\` (xem `HUONG_DAN.md` trong đó) | 🤖 |
| 23–25/11 | Chạy: StreamPETR trên 150 cảnh × (không lệch, yaw 1°/2°/5°, đột ngột/có sẵn, 1 camera/cả hệ) → chạy bộ giám sát | 💸 |
| 26/11 | Đọc kết quả: tỉ lệ phát hiện, báo nhầm, độ trễ, hệ số co góc | 🤖 |
| 27/11 | Cập nhật `BAO_CAO_KHA_THI.md` và web demo bằng số mới | 🤖🧑 |

📖 **Học trong tuần (khoảng 1 giờ/ngày, lúc máy đang chạy):**
- Camera bước 2: backbone + FPN → làm bài, Claude chấm
- Camera bước 3: LSS (đoán độ sâu, Lift-Splat) → đọc paper **Lift-Splat-Shoot**
- ✅ Bước 1 (tiền xử lý ảnh): đã có bài giảng và đề, cần làm đề `BEVFusion_Buoc1_BaiLam.md` để chấm

**Nếu không kịp:** chạy 50 cảnh thay vì 150 vẫn tốt hơn 2 cảnh rất nhiều.

---

## Tuần 2 (28/11 – 04/12): mô hình chịu lệch tốt hơn

**Mục tiêu:** một bảng so sánh "trước / sau tinh chỉnh" ở yaw 0°, 1°, 2°, 5°.

| Ngày | Việc | Ai |
|---|---|---|
| 28/11 | Thuê 4 GPU (3090 hoặc A100), dùng lại ổ dữ liệu tuần 1 | 🧑💸 |
| 28/11 | Chuẩn bị 2 cấu hình tinh chỉnh từ checkpoint gốc: **(a) không nhiễu** (đối chứng), **(b) nhiễu yaw ±5°**, cùng số epoch | 🤖 |
| 28/11 – 01/12 | Chạy (a) và (b), mỗi cái vài epoch (ước lượng nửa ngày đến 1 ngày trên 4 GPU) | 💸 |
| 02/12 | Đánh giá cả hai trên val đầy đủ ở 0°/1°/2°/5° | 💸🤖 |
| 03/12 | Chạy lại bộ giám sát trên mô hình (b): mô hình bền hơn thì có làm giám sát khó phát hiện hơn không? | 💸🤖 |
| 04/12 | Viết kết quả vào báo cáo | 🤖 |

📖 **Học trong tuần:**
- Đọc paper **BEVFusion** (giờ đã đủ nền để hiểu gần hết) → làm đề, Claude chấm
- Đọc paper **StreamPETR** (bộ nhớ thời gian, query thưa)

**Cách trình bày phần này:** chỉ thêm nhiễu khi huấn luyện **không phải ý mới** (paper NCGR đã làm). Trình bày như một mảnh của hệ thống: **mô hình chịu được lệch nhỏ, bộ giám sát bắt lệch lớn**. Đóng góp chính vẫn là bộ giám sát và phân tích cơ chế.

**Nếu tinh chỉnh không cải thiện:** vẫn là kết quả, báo cáo trung thực ("tinh chỉnh ngắn chưa đủ, vì vậy cần bộ giám sát") – câu chuyện không gãy.

---

## Tuần 3 (05/12 – 11/12): đóng gói và tập

| Ngày | Việc | Ai |
|---|---|---|
| 05–06/12 | Slide (dàn ý bên dưới) | 🤖🧑 |
| 07/12 | Gửi slide cho mentor xin góp ý | 🧑 |
| 08/12 | Sửa theo góp ý; kiểm tra web demo chạy offline | 🤖🧑 |
| 09–10/12 | Tập trình bày (canh giờ) + luyện câu hỏi hội đồng | 🧑🤖 |
| 11/12 | Trình bày | 🧑 |

📖 **Học trong tuần:** đọc lướt **CAPE** và **NCGR** để trả lời câu "khác gì người khác"; làm đề tổng hợp.

### Dàn ý slide (khoảng 12–15 slide)
1. Bối cảnh: xe chỉ dùng camera; calibration có thể lệch (va chạm, rung, nhiệt)
2. Câu hỏi nghiên cứu
3. Nền tảng: camera → BEV (LSS), BEVFusion, StreamPETR – 1 slide hình
4. Thiết lập thí nghiệm: nuScenes, 4 mô hình, cách thêm lệch yaw
5. Kết quả 1: độ bền 4 mô hình (biểu đồ % còn lại theo độ lệch)
6. Kết quả 2: vật xa bị hại nhiều nhất (tại sao: lệch ≈ khoảng cách × góc)
7. Kết quả 3: bộ nhớ StreamPETR như quán tính
8. Giải pháp: bộ giám sát lệch – ý tưởng, sơ đồ
9. Kết quả giám sát trên val đầy đủ (tuần 1)
10. Kết quả tinh chỉnh có nhiễu (tuần 2)
11. Demo web
12. Hạn chế và hướng tiếp
13. Kết luận

### Câu hỏi hội đồng hay hỏi (chuẩn bị trước)
- Vì sao lệch yaw lại hại vật ở xa nhiều hơn?
- Vì sao BEVFusion bền hơn? Nếu LiDAR hỏng thì sao?
- LSS đoán độ sâu thế nào? img_aug_matrix để làm gì?
- Bộ giám sát có báo nhầm khi xe rẽ, trời tối, cảnh đông không?
- Khác gì CAPE, NCGR, các phương pháp tự hiệu chỉnh online?
- Đo trên bao nhiêu cảnh? Có đáng tin không?
- Xe thật lấy vị trí xe từ đâu (odometry/IMU), sai số ảnh hưởng thế nào?

---

## Rủi ro và cách xử lý

| Rủi ro | Cách xử lý |
|---|---|
| Tải nuScenes lên Vast chậm | Bắt đầu ngay 21/11; chỉ tải khung chính + nhãn |
| Vast lỗi môi trường | Script cài đã có; nếu mất > 1 ngày, đánh giá trên Kaggle với số cảnh nhỏ hơn |
| Hết tiền / không được duyệt thêm GPU | Ưu tiên tuần 1 (đánh giá, rẻ). Tuần 2 có thể giảm còn 1–2 epoch |
| Kết quả xấu | Báo cáo trung thực; hội đồng đánh giá cao phân tích đúng hơn số đẹp |

---

## Tin nhắn gửi mentor

> Anh ơi, em còn khoảng 3 tuần đến buổi trình bày hội đồng, em xin phép gửi anh kế hoạch để anh góp ý ạ.
>
> **Câu chuyện em định trình bày:** xe chỉ dùng camera rất dễ hỏng khi camera bị lệch → em đã đo trên 4 mô hình (BEVFusion, BEVDepth, StreamPETR, Simple-BEV) và tìm ra cơ chế → em xây bộ giám sát phát hiện camera lệch chỉ từ đầu ra của mô hình → em tinh chỉnh StreamPETR có nhiễu calibration để chịu lệch tốt hơn.
>
> **Kế hoạch:**
> - Tuần 1: chạy bộ giám sát trên nuScenes val đầy đủ (150 cảnh) trên Vast, vì hiện mới thử trên 2 cảnh.
> - Tuần 2: tinh chỉnh StreamPETR từ checkpoint gốc, có và không có nhiễu yaw, rồi so độ bền. Em đề xuất bỏ bước huấn luyện lại 60 epoch từ đầu vì chỉ lặp lại số của tác giả và tốn 15–25 giờ GPU.
> - Tuần 3: làm slide, gửi anh góp ý, tập trình bày.
>
> **Phần đọc paper:** mỗi ngày em dành khoảng 1 giờ, theo thứ tự Lift-Splat-Shoot → BEVFusion → StreamPETR → CAPE/NCGR, vừa đọc vừa làm bài tập để chắc phần nền tảng khi hội đồng hỏi.
>
> Anh xem giúp em có paper nào bắt buộc phải đọc thêm, và kế hoạch dùng Vast như vậy có ổn không ạ. Em cảm ơn anh!
