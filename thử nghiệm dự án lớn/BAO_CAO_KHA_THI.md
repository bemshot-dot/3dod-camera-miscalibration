# Báo cáo khả thi: giám sát lệch calibration camera từ đầu ra mô hình 3DOD

**Người thực hiện:** Đặng Hữu Tâm · **Thời gian:** 17–19/11/2026 · **Trạng thái:** bản nháp

---

## 1. Tóm tắt

**Câu hỏi:** có phát hiện được camera vừa bị lệch, và ước lượng được lệch bao nhiêu, **chỉ từ đầu ra của mô hình 3DOD** (không cần LiDAR, bảng ô cờ hay huấn luyện thêm) không?

**Kết luận: khả thi.** Trên đầu ra của StreamPETR (nuScenes-mini), bộ giám sát gộp hai nhánh:

- **phát hiện 16/18 trường hợp camera lệch** (yaw 1–5°, đột ngột hoặc có sẵn từ đầu, một camera hoặc cả hệ);
- **không báo nhầm** trên 2 cảnh đánh giá và 8 cảnh dùng để chọn ngưỡng;
- **chỉ ra đúng camera bị lệch** khi chỉ camera trước bị va lệch 5° (2/2 cảnh), với góc ước lượng 3,9–4,3°.

**Giới hạn chính:** mới đánh giá trên **2 cảnh** và chỉ với **lệch yaw**. Bước tiếp cần chạy trên nuScenes val đầy đủ (150 cảnh).

## 2. Vì sao cần

- Bài so sánh độ bền trước đó cho thấy: camera lệch yaw 5° làm các mô hình **chỉ dùng camera mất 40–50% mAP** (BEVDepth, BEVFusion camera, StreamPETR, Simple-BEV). Bản ghép thêm LiDAR (BEVFusion) giữ được hơn 90%, vì LiDAR không lệch.
- Xe **chỉ dùng camera** không có lớp bảo vệ đó. Theo thông tin công khai, một số hãng xe đang chuyển sang kiến trúc 7 camera, không LiDAR, không radar.
- Bộ nhớ thời gian của StreamPETR chỉ "mua thêm" khoảng 2–4 giây khi camera lệch, và làm hồi phục chậm hơn sau đó (thí nghiệm C/D).
- Trong công nghiệp, hiệu chỉnh camera khi xe chạy đã có nhưng chậm và phụ thuộc điều kiện: ví dụ Tesla yêu cầu lái 32–160 km trên đường có vạch kẻ rõ sau khi sửa chữa.

## 3. Phương pháp

Đầu vào: các hộp vật thể mô hình dự đoán ở mỗi khung (vị trí, vận tốc, điểm tin cậy), và chuyển động của xe giữa hai khung.

**Ý tưởng.** Nếu mô hình "thấy" mọi vật bị xoay một góc θ quanh xe (camera lệch yaw θ), thì với một vật đứng yên ở vị trí p, r = |p|, độ đổi góc phương vị giữa hai khung là

> δ ≈ c + θ · (p · v) / r²,  với v là quãng xe vừa đi (trong hệ xe).

- **θ** là góc lệch **hiện tại**. Vật phía trước và phía sau trôi **ngược chiều nhau** khi xe chạy, nên θ đo được kể cả khi camera đã lệch **từ đầu**.
- **c** là phần xoay **thay đổi** giữa hai khung, tức cú nhảy khi camera **vừa bị va**.

**Hai nhánh của bộ giám sát:**

| Nhánh | Bắt được | Cách làm |
|---|---|---|
| **H1** | Lệch **đột ngột** | Trung vị độ lệch phương vị của các vật đứng yên, cộng dồn bằng CUSUM |
| **H2** | Lệch **kéo dài**, có sẵn từ đầu; **camera nào** lệch | Hồi quy mỗi khung với một hệ số tự do chung và một θ riêng cho từng camera; θ̂ trượt trên 10 khung |

Báo động chung là lần báo sớm nhất của hai nhánh. Ngưỡng của cả hai chọn trên 8 cảnh không lệch (mini_train), nhân hệ số an toàn 1,2.

**Ba điều học được khi làm (đã đưa vào phương pháp):**
1. **Không dùng vận tốc mô hình dự đoán để đẩy vị trí.** Mô hình có bộ nhớ "giải thích" độ trôi do camera lệch thành vận tốc của vật, làm tín hiệu biến mất. Chỉ dùng vật gần như đứng yên.
2. **Khớp chung cho cả xe, không khớp riêng từng camera.** Trong một camera mọi vật nằm cùng một phía nên c và θ không tách được.
3. **Tạm ngừng khi xe rẽ gắt và 4 khung sau đó.** Các khung ngay sau khi rẽ gắt nhiễu gấp 2–3 lần (thấy ở cả tập chọn ngưỡng lẫn tập đánh giá).

**Không cần huấn luyện.** Phần tính toán chỉ là hồi quy tuyến tính trên vài chục vật mỗi khung.

## 4. Thí nghiệm

- **Mô hình:** StreamPETR (ResNet-50, 256×704, có bộ nhớ thời gian), checkpoint chính thức, chạy suy luận trên Kaggle T4.
- **Dữ liệu:** nuScenes-mini; **đánh giá trên 2 cảnh val (81 khung)**, chọn ngưỡng trên 8 cảnh mini_train (khoảng 320 khung).
- **Mô phỏng lệch:** xoay calibration camera đưa vào mô hình, ảnh giữ nguyên. Các trường hợp: lệch yaw 1°, 2°, 5° từ đầu cảnh; lệch đột ngột từ khung 20 (cả 6 camera hoặc chỉ camera trước); lệch tạm thời ở khung 15–19.

## 5. Kết quả

### 5.1. Bộ giám sát gộp H1 + H2

| Trường hợp | Phát hiện | Độ trễ | Ghi chú |
|---|---|---|---|
| Không lệch (2 cảnh val, 8 cảnh hiệu chỉnh) | **0 báo nhầm** | – | |
| Cả 6 camera lệch đột ngột 5° | 2/2 | 1,5 s; 3,0 s | H1 bắt nhanh ở 1 cảnh |
| Cả 6 camera lệch đột ngột 2° | 2/2 | 1,0 s; 4,0 s | |
| Cả 6 camera lệch đột ngột 1° | 2/2 | 2,0 s; 4,5 s | |
| Chỉ camera trước lệch đột ngột 5° | 2/2, **đúng camera** | 5,0 s; 4,0 s | |
| Chỉ camera trước lệch đột ngột 2° | 1/2 | 7,0 s | |
| Lệch tạm thời 5° (2,5 s) | 1/2 | 6,5 s | Báo sau khi camera đã đúng lại |
| Lệch 1°, 2°, 5° có sẵn từ đầu | 6/6 | 4–20 s xe chạy | Nhờ H2 |
| **Tổng** | **16/18** | | |

### 5.2. Ước lượng góc lệch có sẵn (H2, cả xe)

| Lệch thật | θ̂ (có bộ nhớ) | θ̂ (tắt bộ nhớ) |
|---|---|---|
| 0° | +0,01°; −0,07° | +0,05°; −1,20° |
| 1° | +0,46°; +0,51° | |
| 2° | +1,18°; +1,13° | |
| 5° | +3,35°; +2,66° | +4,34°; +4,27° |

Ước lượng **tăng tuyến tính** theo góc thật. Khi bật bộ nhớ, góc bị **co lại còn khoảng 60%** (ước lượng theo từng camera ít co hơn, khoảng 80–87%), vì bộ nhớ "níu" vị trí cũ. Đây cũng chính là hiện tượng "quán tính" đo được ở thí nghiệm C/D.

### 5.3. Minh hoạ

Trang web (riêng tư): bản đồ quanh xe, ảnh camera trước với hộp dự đoán thật trượt khỏi vật khi camera lệch, trạng thái 6 camera và đồ thị theo thời gian.

## 6. Đối chiếu với các nghiên cứu đã có

| Nghiên cứu | Làm gì | Khác ở đâu |
|---|---|---|
| **NCGR** (arXiv 2608.03895, 2026) | Huấn luyện BEVFormer để chịu được extrinsic lệch; có điểm "sức khoẻ camera" bên trong | Cần huấn luyện; điểm sức khoẻ không được đánh giá như bộ phát hiện; nhiễu ngẫu nhiên từng mẫu, không xét lệch theo thời gian |
| **FlowCalib** (arXiv 2601.23107, 2026) | Phát hiện **LiDAR** lệch so với xe từ chuyển động của điểm đứng yên | Cùng nguyên lý vật lý, nhưng cho LiDAR; mạng phân loại có/không, không ra góc; cần nhãn thật để loại vật động |
| Bằng sáng chế US 11,431,958 (Veoneer, 2016) | Ước lượng lệch yaw **giữa hai camera stereo** từ vật đứng yên | Stereo, dựa trên disparity; không phải camera so với xe |
| Hand-eye với visual odometry (OpenGV 2.0, 2025…) | Hiệu chỉnh camera so với xe từ chuyển động ảnh | Cần chạy visual odometry riêng; thường chính xác hơn |
| Hiệu chỉnh theo vạch kẻ đường (Tesla, các bằng sáng chế) | Camera trước, dựa vào điểm tụ vạch kẻ | Cần vạch kẻ rõ; chủ yếu cho camera trước |

**Điểm mới (định vị trung thực):** nguyên lý "vật đứng yên + chuyển động của xe" **không mới**. Phần đóng góp:
1. Áp dụng **trực tiếp trên đầu ra của mô hình 3DOD học sâu nhiều camera** có bộ nhớ thời gian, cho từng camera quanh xe, không cần visual odometry hay vạch kẻ;
2. **Ra góc ước lượng** kèm sai số chuẩn, không cần huấn luyện;
3. Mô tả **tương tác với bộ nhớ thời gian**: vận tốc dự đoán "nuốt" độ trôi; góc ước lượng bị co lại; nhiễu tăng sau khi rẽ gắt.

Phù hợp làm **lớp giám sát chạy liên tục** giữa các lần hiệu chỉnh đầy đủ, **không thay** quy trình hiệu chỉnh chính.

## 7. Hạn chế

1. **Ít dữ liệu:** chỉ 2 cảnh đánh giá. Các con số độ trễ và tỉ lệ phát hiện là **dấu hiệu**, chưa phải kết luận.
2. **Ngưỡng chọn trên mini_train**, là các cảnh checkpoint đã học, nên báo nhầm đo được có thể lạc quan. Một số lựa chọn thiết kế (chỉ dùng vật đứng yên, lọc rẽ gắt) được quyết định sau khi xem tín hiệu, dù đều dựa trên cơ chế và kiểm tra cả trên tập train.
3. **Chỉ thử yaw.** Notebook đã chuẩn bị sẵn để thử pitch và roll.
4. **Dùng vị trí xe chính xác của nuScenes.** Trên xe thật phải lấy từ odometry hoặc IMU, có sai số; chưa thử ảnh hưởng của sai số này.
5. **Camera bên hông đo kém** khi xe đi thẳng (vật bên hông gần như không đổi phương vị). Hệ thống cần xe di chuyển, và tạm ngừng khi rẽ gắt.
6. **Góc ước lượng bị co lại** khi mô hình có bộ nhớ (khoảng 60–87%); hệ số này chưa kiểm chứng trên nhiều dữ liệu.
7. **Chỉ một mô hình** (StreamPETR). Chưa thử trên mô hình BEV dày như BEVDepth.

## 8. Đề xuất bước tiếp

| Ưu tiên | Việc | Tài nguyên | Thời gian |
|---|---|---|---|
| 1 | **Chạy trên nuScenes val đầy đủ** (150 cảnh): tỉ lệ phát hiện, báo nhầm, hệ số co có tin được không | Ổ đĩa lớn; GPU vừa phải (Vast, cần được duyệt) | 2–4 ngày |
| 2 | **Lệch pitch và roll** (notebook đã sẵn) | Kaggle | 1 ngày |
| 3 | Thêm **nhiễu odometry** vào vị trí xe để mô phỏng xe thật | Máy cá nhân | 1–2 ngày |
| 4 | Thử trên **mô hình khác** (BEVDepth) | Kaggle | 2–3 ngày |
| 5 | Nếu kết quả giữ được: viết thành báo cáo kỹ thuật hoặc bài báo | | |

## 9. Các file

Thư mục `D:\3DOD\thử nghiệm dự án lớn\`:

- `giam_sat_lech.py`: bộ giám sát gộp (kết quả trong `ket_qua_giam_sat/`)
- `uoc_luong_lech_h2.py`, `uoc_luong_lech_h2_camera.py`: H2 cho cả xe và theo từng camera
- `phat_hien_lech.py`: H1
- `streampetr-do-ben.ipynb`: notebook Kaggle (chạy mô hình, mô phỏng lệch yaw, pitch, roll)
- `KET_QUA_SO_BO.md`: chi tiết từng bước và các lần thử; `TAI_LIEU_LIEN_QUAN.md`: tài liệu và nguồn
- `web/`: trang minh hoạ
