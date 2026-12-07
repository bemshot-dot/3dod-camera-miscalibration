# Ngày 1 (buổi sáng, 3 tiếng): đã ai làm chưa?

**Mục tiêu buổi sáng:** trả lời được câu *"Phát hiện camera vừa bị lệch, từ đầu ra theo thời gian của mô hình truy vấn thưa, đã có ai làm chưa?"*, đồng thời để Kaggle chạy nền để có dữ liệu cho ngày 3.

**Sản phẩm cuối buổi:** phiếu này được điền đầy đủ, nhất là mục 6 (kết luận).

| Thời gian | Việc | Phút |
|---|---|---|
| 0:00 – 0:15 | Khởi động Kaggle chạy nền | 15 |
| 0:15 – 1:15 | Đọc kỹ **NCGR** | 60 |
| 1:15 – 1:25 | Nghỉ | 10 |
| 1:25 – 2:05 | Đọc **CAPE** | 40 |
| 2:05 – 2:25 | Tự tìm thêm bài liên quan | 20 |
| 2:25 – 2:45 | Bài toán nhỏ về giả thuyết H2 | 20 |
| 2:45 – 3:00 | Tổng kết, lấy kết quả Kaggle | 15 |

---

## 1. Khởi động Kaggle (0:00 – 0:15)

Việc này chạy nền khoảng 60 phút, nên làm **đầu tiên**.

- [ ] Tải `streampetr-do-ben.ipynb` (trong thư mục này) lên Kaggle.
- [ ] Settings: **Accelerator = GPU T4**, **Internet = On**.
- [ ] Bấm **Save Version → Save & Run All (Commit)**.
- [ ] Mở tab log của version đang chạy, đợi đến khi qua được cell cài đặt (khoảng 5 phút đầu không báo lỗi) rồi mới chuyển sang đọc bài.

Ghi lại giờ bắt đầu: 9 giờ 15 phút sáng 

---

## 2. Đọc NCGR (0:15 – 1:15)

**Bài:** *NCGR: Noise-Conditional Gated Rectification for Camera Extrinsic Perturbations in BEV 3D Object Detection*, arXiv 2608.03895 (8/2026). Link: https://arxiv.org/abs/2608.03895

**Cách đọc (theo thứ tự, đừng đọc từ đầu đến cuối):**
1. Abstract và hình minh hoạ đầu tiên (10 phút).
2. Phần Introduction, chỉ đoạn cuối liệt kê đóng góp (5 phút).
3. Phần Method: mô-đun dời điểm chiếu, cổng theo camera, cách huấn luyện thầy–trò (25 phút).
4. Phần Experiments: **cách tạo nhiễu**, bảng kết quả chính (15 phút).
5. Related Work: tìm bài nào nói về **phát hiện** hoặc **ước lượng** lệch calibration (5 phút).

**Trả lời các câu sau (mỗi câu 1–3 dòng):**

| # | Câu hỏi | Trả lời |
|---|---|---|
| 1 | Mô hình nền NCGR cải tiến là gì: BEV dày, truy vấn thưa hay cả hai? Có dùng thông tin thời gian (nhiều khung) không? | |
| 2 | NCGR lệch trục nào: yaw, pitch, roll? Góc bao nhiêu? | |
| 3 | "Static" và "dynamic" perturbation khác nhau thế nào? Cái nào giống thí nghiệm C/D của bạn? | |
| 4 | Cổng (gate) theo từng camera có phải là một kiểu **phát hiện** camera lệch không? Nó có đưa ra được một con số "camera X đang lệch" dùng được bên ngoài mô hình không? | |
| 5 | NCGR có cần **huấn luyện lại** không? Cần dữ liệu và GPU cỡ nào? | |
| 6 | Kết quả: NDS khi không lệch và khi lệch, so với BEVFusion/BEVFormer/CAPE | |
| 7 | Tác giả tự nêu hạn chế gì? | |
| 8 | Trong Related Work, có bài nào **phát hiện** lệch calibration (không chỉ chịu đựng)? Ghi tên | |

**Câu tổng kết NCGR:** NCGR giải quyết bài toán ________, còn câu hỏi của mình là ________. Hai bài toán này **giống / khác** nhau ở chỗ ________.

---

## 3. Đọc CAPE (1:25 – 2:05)

**Bài:** *CAPE: Camera View Position Embedding for Multi-View 3D Object Detection*, CVPR 2023, arXiv 2303.10209. Link: https://arxiv.org/abs/2303.10209

**Bối cảnh:** CAPE là PETR (mà bạn đã học) với **một thay đổi**: position embedding được tính trong hệ tọa độ **riêng của từng camera**, nên phía ảnh **không cần extrinsic**. Extrinsic được chuyển sang phía truy vấn.

**Cách đọc:** Abstract, hình so sánh PETR với CAPE, phần Method (position embedding cục bộ và phần thời gian), bảng kết quả chính.

| # | Câu hỏi | Trả lời |
|---|---|---|
| 1 | Trong PETR, extrinsic dùng ở đâu? Trong CAPE, extrinsic dùng ở đâu? | |
| 2 | Abstract nói CAPE "không mã hoá extrinsic". Vậy nếu extrinsic **sai**, CAPE có bị ảnh hưởng không? Ở bước nào? (Gợi ý: truy vấn vẫn phải biết camera nằm ở đâu.) | |
| 3 | CAPE có **thử nghiệm** với extrinsic bị nhiễu không? | |
| 4 | Theo NCGR, CAPE kém hơn NCGR bao nhiêu khi lệch (39,7 so với 33,2 NDS)? Vì sao CAPE vẫn tốt hơn BEVFormer (28,0)? | |
| 5 | Ý tưởng của CAPE có dùng được để làm StreamPETR bền hơn không? Có checkpoint công khai không? | |

---

## 4. Tự tìm thêm (2:05 – 2:25)

Dùng Google Scholar hoặc arXiv. Thử các từ khoá:
- `camera miscalibration detection autonomous driving`
- `extrinsic calibration monitoring online drift detection camera`
- `self-diagnosis perception calibration fault detection`
- `temporal consistency calibration error detection 3D detection`

Ghi tối đa 5 bài **gần nhất** với câu hỏi của mình:

| Tên bài (năm) | Họ làm gì | Có phát hiện lệch không? | Dùng gì: LiDAR, chuyển động, mô hình 3DOD? | Khác mình ở đâu |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |

Lưu ý: nhiều bài "online calibration" dùng **LiDAR** hoặc **chuyển động của xe** (hand-eye). Ý tưởng của mình khác ở chỗ dùng **chính đầu ra của mô hình 3DOD**, nên không cần thêm cảm biến.

---

## 5. Bài toán nhỏ: giả thuyết H2 (2:25 – 2:45)

**Bối cảnh:** khi thử code trên dữ liệu giả, camera lệch **cố định** làm vật đứng yên trông như trôi ngang khi xe chạy. Hãy tự kiểm tra bằng tính tay.

**Cho:** xe chạy thẳng **10 m/s**, hai khung cách nhau **0,5 s**, nên xe tiến **d = 5 m** mỗi khung. Camera lệch yaw cố định **θ**. Mô hình "thấy" mọi vật bị xoay θ quanh xe ở **mỗi khung**.

Có thể chứng minh được: giữa hai khung, mọi vật đứng yên bị dời ngang một đoạn

$$
\Delta_{ngang} \approx d \cdot \sin\theta
$$

và góc phương vị nhìn từ xe đổi một lượng $\Delta_{phương\ vị} \approx \Delta_{ngang} / r$ (radian), với r là khoảng cách tới vật.

**Tính** (sin 2° = 0,0349; sin 5° = 0,0872; 1 rad = 57,3°):

| θ | Δ ngang (m) | Δ phương vị, vật ở 20 m **phía trước** (độ) | Δ phương vị, vật ở 20 m **phía sau** (độ) |
|---|---|---|---|
| 2° | | | |
| 5° | | | |

**Câu hỏi:**
1. Vật phía trước và phía sau đổi phương vị **cùng chiều hay ngược chiều**? Vì sao?
2. Nếu lấy **trung vị của mọi camera** (luồng tổng), hiệu ứng này còn thấy được không? Phải so cái gì với cái gì mới thấy?
3. Nếu xe **đứng yên** (d = 0), H2 còn phát hiện được không?
4. So với nhiễu đo được trên dữ liệu giả (trung vị mỗi khung dao động khoảng ±0,3°), hiệu ứng ở 2° có đủ lớn để phát hiện không?

---

## 6. Tổng kết (2:45 – 3:00)

**Kết luận về độ mới** (đánh dấu một ô):
- [ ] **Chưa ai làm**: tiếp tục đúng kế hoạch.
- [ ] **Có người làm một phần** (ghi rõ phần nào): ________. Điều chỉnh: ________.
- [ ] **Đã có người làm gần như y hệt** (ghi tên bài): ________. Đề xuất đổi hướng: ________.

**Một câu định vị dự án** (dùng cho báo cáo sau này):
> Khác với NCGR (chịu đựng lệch bằng cách huấn luyện lại) và CAPE (thiết kế position embedding ít phụ thuộc extrinsic), dự án này ________.

**Kaggle:**
- [ ] Version đã chạy xong chưa? Nếu xong, tải `streampetr_results.zip` ở tab Output và giải nén vào thư mục này.
- [ ] Nếu báo lỗi, ghi tên cell lỗi: ________, rồi gửi file notebook cho Claude.

---

## Đáp án mục 5 (chỉ xem sau khi tự làm)

- θ = 2°: Δ ngang ≈ 5 × 0,0349 ≈ **0,17 m**, Δ phương vị ≈ 0,17 / 20 rad ≈ **0,5°**.
- θ = 5°: Δ ngang ≈ 5 × 0,0872 ≈ **0,44 m**, Δ phương vị ≈ 0,44 / 20 rad ≈ **1,25°**.
- Vật phía trước và phía sau đổi phương vị **ngược chiều**: cùng một cú dời ngang sang một bên, nhưng nhìn từ xe thì vật phía trước quay về một phía, vật phía sau quay về phía kia.
- Trung vị luồng tổng **gần như triệt tiêu** hiệu ứng. Phải so **camera trước với camera sau** (ví dụ hiệu CAM_FRONT − CAM_BACK).
- Xe đứng yên thì d = 0, **không phát hiện được**: H2 cần xe di chuyển.
- Ở 2°: khoảng 0,5° mỗi khung với vật ở 20 m, lớn hơn nhiễu ±0,3° và **cộng dồn** qua nhiều khung, nên có triển vọng. Vật ở xa hơn thì hiệu ứng nhỏ đi (chia cho r).
