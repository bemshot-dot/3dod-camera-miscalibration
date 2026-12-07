# Kịch bản demo showcase (~3 phút)

**Sản phẩm:** bộ canh lệch calibration cho xe chỉ dùng camera.
- Đầu vào: chỉ cần các hộp 3D mà mô hình (StreamPETR) phát hiện ra. Không cần ảnh, không cần LiDAR.
- H1 báo camera vừa bị lệch. H2 ước lượng góc lệch, sau đó xoay calib về lại.

Đã chạy thử ngày 03/12/2026: hai trang đều mở được, không lỗi, chạy hoàn toàn offline (không cần mạng).

## Trước giờ trình bày

**1. Bật demo** (PowerShell; giữ cửa sổ này mở suốt buổi):
```powershell
python -m http.server 8769 --directory "D:\3DOD\streampert1\thử nghiệm dự án lớn\web_val"
```
Rồi mở trình duyệt vào `http://localhost:8769`. **Không** mở file `index.html` bằng cách bấm đúp: trang cần đọc `data.json` qua server, mở trực tiếp sẽ trắng trang.

**2. Quay sẵn video dự phòng** (ngày 10/12): quay màn hình đúng 3 bước bên dưới (Win + Alt + R). Nếu máy chiếu hay laptop trục trặc thì bật video.

**3. Phóng to trình duyệt** (F11) và kiểm tra chữ đọc được từ cuối phòng.

## Ba bước demo

### Bước 1 — Vấn đề (30 giây): trang `index.html`, cảnh **scene-0629**
- Chọn cảnh `scene-0629 · Cả 6 camera lệch 5° (khung 20)`.
- **Bấm ra chỗ trống trên trang** trước khi dùng phím ←/→. Nếu ô chọn cảnh còn được chọn thì phím mũi tên sẽ đổi sang cảnh khác.
- Bấm **▶ Phát**. Đến khung 20, đường đỏ đứt hiện ra (camera bắt đầu lệch 5°), và hộp dự đoán trôi khỏi xe thật.
- Nói: *"Camera chỉ lệch 5°, nhưng hộp bị dời trung bình 2 mét, vật càng xa càng lệch nhiều. Mô hình bắt đúng 22/34 vật lúc bình thường, khi lệch chỉ còn 13/34."*

### Bước 2 — Phát hiện (45 giây): vẫn scene-0629, xem khung bộ giám sát bên phải
- Dừng ở khung ~25. Khung bộ giám sát hiện **"Phát hiện lệch"**, camera BACK_RIGHT ước lượng **+4,8°**.
- Nói: *"Lệch thật là +5° từ khung 20. Bộ giám sát báo ở khung 21, tức trễ 0,5 giây, và đoán đúng cả dấu lẫn độ lớn. Nó chỉ nhìn đầu ra của mô hình, nên gắn được vào mô hình khác mà không phải train lại."*

### Bước 3 — Sửa (45 giây): chuyển sang cảnh **scene-0911**
- Bấm lần lượt 3 nút: **Bình thường** → **Lệch 5° từ đầu cảnh** → **Lệch 5° → đã sửa calib**, cho chạy vài giây ở mỗi chế độ.
- Nói: *"Cả cảnh này, mô hình bắt đúng 668 lượt vật lúc bình thường. Khi lệch còn 300, mất hơn nửa. Sau khi ước lượng góc lệch (+5,06°, thật là +5°) và xoay calib lại thì được 669, hồi phục hoàn toàn."*
- Ở chế độ "đã sửa", chỉ chỉ vào **hộp và con số**, không nói về khung bộ giám sát (khung đó vẫn ghi "sự thật: lệch +5°", người xem dễ rối).
- Chốt bằng số trên toàn bộ 150 cảnh val: **mAP 22,43 → 30,37**, và cảnh không lệch không bị ảnh hưởng.

### Kết (nếu còn 30 giây): trang `tesla.html` ("Chế độ lái 3D →" ở góc trên)
- Cảnh scene-0916, bấm **1 camera bị va lệch 5°**, rồi **▶ Phát**. Đây là góc nhìn kiểu xe tự lái để người không chuyên dễ hình dung.

## Nếu bị hỏi (trả lời thật)
- **"Có bỏ sót không?"** Có. Bộ giám sát chỉ bắt được 18% ca lệch, đổi lại báo nhầm rất ít (1/100 cảnh). Có cảnh bỏ sót để mở ra nếu cần: `scene-0013` (1 camera lệch 5° nhưng không báo), `scene-0012` (lệch 2°, góc nhỏ). Cảnh báo nhầm: `scene-0630`.
- **"Lệch từ đầu cảnh thì H1 có báo không?"** Không. H1 bắt **thay đổi đột ngột**. Lệch có sẵn từ đầu do H2 xử lý: ước lượng góc trên cả cảnh rồi sửa (bước 3).
- **"Sao không train cho mô hình chịu lệch luôn?"** Đã thử (tuần 2): train có nhiễu ±5° làm mất 1,54 mAP lúc bình thường (so với mô hình gốc) mà không đỡ được khi lệch. Kết quả âm này là lý do chọn hướng phát hiện + sửa.
- **"Lệch này là thật hay mô phỏng?"** Mô phỏng: ảnh giữ nguyên, chỉ xoay ma trận camera. Đó là hạn chế, và nói thẳng ra.
- **"Mô hình khác thì sao?"** Mã cho BEVDepth và BEVFusion đã viết và kiểm trên laptop, chưa chạy. Đó là hướng tiếp theo.

## Các cảnh có sẵn trong demo
| Cảnh | Tình huống | Dùng khi |
|---|---|---|
| scene-0629 | 6 camera lệch 5° từ khung 20, báo sau 0,5 s | **Bước 1–2** |
| scene-0911 | sửa calib hồi phục hoàn toàn (668 → 300 → 669) | **Bước 3** |
| scene-0916 | 1 camera bị va, báo đúng camera | phần kết (3D) |
| scene-0625 | trời mưa, 6 camera lệch | nếu hỏi về thời tiết |
| scene-0013, 0012 | bỏ sót | nếu hỏi về giới hạn |
| scene-0630 | báo nhầm | nếu hỏi về báo nhầm |
| scene-0039, 0012 | không đủ tin để sửa (giữ nguyên calib) | không dùng cho bước 3 |
