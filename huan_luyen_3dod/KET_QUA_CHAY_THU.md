# Kết quả chạy thử huấn luyện trên Kaggle (19/11/2026)

Notebook: `streampetr-huan-luyen-thu.ipynb` · Kết quả: `huan_luyen_thu_nop/` · GPU: 1 × Tesla T4 · Dữ liệu: nuScenes-mini (huấn luyện 8 cảnh mini_train, đánh giá 2 cảnh mini_val)

## 1. Pipeline: chạy được toàn bộ ✅

| Kiểm tra | Kết quả |
|---|---|
| Môi trường huấn luyện (fp16, attention thay flash, 1 GPU) | ✅ Chạy cả 3 lần, không lỗi |
| Checkpoint lưu đều | ✅ `iter_100`, `iter_200`, `iter_300`, `latest` |
| Chạy tiếp từ checkpoint (resume) | ✅ T1 dừng ở bước 200, chạy tiếp tới 300 |
| Nhiễu extrinsic khi huấn luyện | ✅ Loss của T3 luôn cao hơn T2 một chút, đúng như khi dữ liệu bị làm khó hơn |
| Đánh giá checkpoint tự huấn luyện | ✅ T2, T3 cho mAP ngang checkpoint gốc (44,7–44,8), nên tinh chỉnh không làm hỏng mô hình |
| Môi trường vẫn như cũ | ✅ Checkpoint gốc vẫn ra 44,7 mAP ở 0° và 24,5 ở lệch 5°, khớp các lần chạy trước |

## 2. Loss, tốc độ, VRAM

| Lần chạy | Loss đầu → cuối | Giây / bước (batch 1, T4) | VRAM lớn nhất |
|---|---|---|---|
| T1: từ backbone | 77,5 → 70,3 | 0,42 | 2,1 GB |
| T2: tinh chỉnh, không nhiễu | 17,4 → 13,4 | 0,45 | 2,5 GB |
| T3: tinh chỉnh, nhiễu yaw ±5° | 18,4 → 15,3 | 0,46 | 2,5 GB |

- **Loss giảm nhưng dao động mạnh**, vì batch 1 và dữ liệu đi theo chuỗi. T1 xuống thấp nhất khoảng 47 ở bước 180, rồi tăng lại ở khoảng bước 230–260. Đoạn tăng này **xuất hiện cả ở T2 và T3** (hai lần không có resume) tại cùng các bước, nên đó là **đoạn dữ liệu khó**, không phải lỗi do chạy tiếp.
- **T1 có mAP 0,0** sau 300 bước: bình thường. Huấn luyện thật cần khoảng 105.000 bước (60 epoch × 28.130 mẫu / batch 16).
- **VRAM rất thấp** (khoảng 2,5 GB ở batch 1, nhờ gradient checkpointing). GPU 24 GB thừa sức chạy batch 2 như tác giả.

## 3. Nhiễu extrinsic (T3 so với T2): chưa thấy tác dụng — đúng như dự kiến

| Mô hình | mAP 0° | mAP lệch 5° | Còn lại |
|---|---|---|---|
| Checkpoint gốc | 44,7 | 24,5 | 54,8% |
| T2 (không nhiễu) | 44,8 | 23,3 | 52,1% |
| T3 (có nhiễu) | 44,7 | 23,2 | 51,9% |

300 bước, batch 1, lr 1e-5, 8 cảnh: **quá ít** để mô hình học được điều gì mới. Lần chạy này chỉ chứng minh **code nhiễu chạy đúng**. Muốn biết nhiễu có giúp không, cần tinh chỉnh trên nuScenes đầy đủ (giai đoạn 2).

## 4. Ước lượng cho Vast

Huấn luyện đầy đủ như tác giả: 60 epoch × 28.130 mẫu ≈ **1,69 triệu mẫu**. Đo trên T4: **0,42–0,45 giây/mẫu**, tức khoảng **200 giờ trên 1 T4**.

| Cấu hình | Ước lượng thời gian | Ghi chú |
|---|---|---|
| 4 × RTX 3090 | khoảng 15–25 giờ | Giả sử mỗi 3090 nhanh hơn T4 khoảng 2–3 lần |
| 8 × RTX 3090 | khoảng 8–12 giờ | |
| 4 × A100 | khoảng 10–15 giờ | Giả sử mỗi A100 nhanh hơn T4 khoảng 3,5–5 lần |

**Đây là ước lượng thô.** Tốc độ thật phụ thuộc CPU và ổ đĩa của máy thuê (đọc 6 ảnh mỗi mẫu), và batch 2 thường cho thông lượng cao hơn batch 1. Số chính xác lấy từ **lần chạy thử 200 bước trên chính máy Vast** (bước 4 trong `vast/HUONG_DAN_VAST.md`).

**Chi phí:** giá thuê trên Vast thay đổi theo thời điểm; nhân số giờ ở trên với **giá mỗi giờ của cả máy** trên trang Vast lúc thuê, cộng thêm tiền ổ đĩa. Nên chọn máy có **CPU đủ nhiều nhân** (khoảng 8 nhân mỗi GPU trở lên) và **ổ đĩa nhanh**, để GPU không phải chờ dữ liệu.

**Phương án tiết kiệm:** chạy lịch **24 epoch** thay vì 60 (repo có cấu hình 24 epoch cho các mô hình khác). Thời gian giảm khoảng 2,5 lần, mAP sẽ thấp hơn số của tác giả, nhưng đủ để học pipeline và làm mốc so sánh cho giai đoạn 2.

## 5. Kết luận

**Pipeline huấn luyện đã sẵn sàng để lên Vast.** Không còn lỗi cài đặt hay lỗi code nào cần sửa bằng tiền thuê máy.
