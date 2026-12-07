# Kết quả sơ bộ trên dữ liệu thật (StreamPETR, nuScenes-mini)

Ngày 18/11/2026. Dữ liệu: 15 lần chạy từ `streampetr_results/` (Kaggle). Ngưỡng CUSUM chọn trên 8 cảnh `train_base`; đánh giá trên 2 cảnh `mini_val`. **Chỉ 2 cảnh đánh giá, nên mọi con số là dấu hiệu, chưa phải kết luận.**

## 1. Phát hiện đầu tiên: vận tốc dự đoán "nuốt" mất tín hiệu

Bản đầu của bộ phát hiện đẩy vị trí khung trước tới khung sau bằng **vận tốc mô hình dự đoán**. Trên dữ liệu thật, cách này gần như không phát hiện được gì (lệch 5° có bộ nhớ: 1/2 cảnh, trễ 12 khung).

Nguyên nhân thấy được trên tín hiệu theo khung: khi camera bị lệch, StreamPETR có bộ nhớ làm vật **trôi dần**, và mô hình **giải thích độ trôi đó thành vận tốc của vật**. Dùng vận tốc ấy để đẩy vị trí tới thì độ trôi bị triệt tiêu.

Cách sửa: chỉ dùng **vật gần như đứng yên** (vận tốc dự đoán < 1 m/s) và **không đẩy theo vận tốc** (`--static-only --no-prop`).

Lưu ý trung thực: cách sửa này được chọn **sau khi nhìn tín hiệu của lần chạy C trên tập val**, nhưng dựa trên cơ chế chứ không dò tham số. Ngưỡng vẫn chỉ chọn trên `train_base`.

## 2. H1: phát hiện lệch đột ngột (từ khung 20, có bộ nhớ)

Lệnh: `python phat_hien_lech.py --results streampetr_results --dataroot D:/3DOD/data/nuscenes --static-only --no-prop --out ket_qua_phat_hien_tinh`

| Lần chạy | Phát hiện | Độ trễ TB | Góc ước lượng (luồng tổng / camera lệch nhất) |
|---|---|---|---|
| Lệch 5°, cả 6 camera | **2/2** | 6,5 khung (3,3 s) | 2,4° / 5,4° |
| Lệch 2°, cả 6 camera | **2/2** | 8,5 khung (4,3 s) | 1,6° / 2,4° |
| Lệch 1°, cả 6 camera | 1/2 | 4 khung | 1,6° / 1,7° |
| Lệch 5° / 2°, chỉ CAM_FRONT | 0/2 | – | – |
| Lệch tạm thời 5° (khung 15–19) | 0/2 | – | – |
| Không lệch (`yaw_+0`), lệch hằng 1°, 2° từ đầu | 0 báo nhầm / 6 cảnh | – | – |
| Lệch hằng 5° từ đầu | 1/2 cảnh có báo động | – | – |

Ghi chú:
- Có bộ nhớ thì ngay khi lệch chỉ thấy một cú nhảy nhỏ (khoảng 0,4–1,5°, thay vì 5°), sau đó trôi dần khoảng 0,1–0,2° mỗi khung. Tắt bộ nhớ thì cú nhảy gần đủ 5° (4,0–4,7°).
- Các lần chạy **tắt bộ nhớ** có báo nhầm, vì ngưỡng được chọn trên mô hình **có** bộ nhớ, mà hai chế độ nhiễu khác nhau.
- Chưa bắt được trường hợp **chỉ một camera** lệch: luồng tổng bị pha loãng bởi 5 camera còn lại.

**So với tiêu chí đặt trước** (5° trong ≤ 4 khung, báo nhầm ≤ 1/100 khung): **chưa đạt** về độ trễ (6,5 khung), đạt về báo nhầm trên các lần chạy có bộ nhớ không đổi calibration (0 trên 6 cảnh, khoảng 240 khung).

## 3. H2: phát hiện lệch có sẵn từ đầu (so camera trước với camera sau)

Trung bình (trung vị lệch phương vị nhóm camera trước − nhóm camera sau), chỉ tính các khung xe chạy hơn 1 m:

| Lệch cố định từ đầu | scene-0103 | scene-0916 |
|---|---|---|
| 0° | +0,04° | +0,02° |
| 1° | −0,04° | −0,06° |
| 2° | **−0,17°** | **−0,17°** |
| 5° | **−0,60°** | **−0,40°** |
| 5°, tắt bộ nhớ | −0,99° | −0,71° |

- Tín hiệu **tăng đều theo góc lệch**, **cùng dấu** ở cả hai cảnh, và tách khỏi 0° rõ ràng từ khoảng 2°.
- Lý thuyết dự đoán cùng bậc độ lớn (xe đi khoảng 2–3 m mỗi khung, vật cách khoảng 20 m: khoảng 1–1,5° ở 5°). Bộ nhớ làm tín hiệu nhỏ đi nhưng không mất.
- Đây là kết quả **bất ngờ và quan trọng**: H2 có thể phát hiện, thậm chí **ước lượng**, cả lệch có sẵn từ đầu. Giới hạn lớn nhất của H1 có thể được khắc phục.

## 4. H2 hoàn chỉnh: ước lượng góc lệch bằng hồi quy theo từng khung

Script: `uoc_luong_lech_h2.py`. Lệnh: `python uoc_luong_lech_h2.py --results streampetr_results --dataroot D:/3DOD/data/nuscenes --out ket_qua_h2`

**Công thức.** Nếu mô hình thấy mọi vật bị xoay θ quanh xe, thì với một vật đứng yên ở p = (x, y), r = |p|, độ đổi góc phương vị giữa hai khung là

    δ ≈ c + θ · (p · v) / r²,     v = quãng xe vừa đi (trong hệ xe khung t)

- **θ** (độ dốc) = góc lệch **hiện tại**. Vật phía trước và phía sau có (p · v) trái dấu nên trôi ngược chiều: đây chính là H2.
- **c** (hệ số tự do) = phần xoay **thay đổi** giữa hai khung (cú nhảy H1).
- Công thức đúng cả khi xe rẽ, vì các phép xoay 2D giao hoán. Chỉ dùng được khi xe di chuyển (≥ 1 m mỗi khung).

Mỗi khung khớp hồi quy có loại ngoại lai; θ được cộng dồn theo trọng số qua các khung. Báo động khi |θ̂| / sai số chuẩn vượt ngưỡng chọn trên `train_base` (ngưỡng = 10,0).

**Kiểm tra trên dữ liệu giả** (xoay đúng 5° quanh xe): ước lượng **5,06° và 4,58°**, nên công thức đúng.

**Kết quả trên dữ liệu thật**, lệch cố định từ đầu cảnh (θ̂ cuối cảnh, hai cảnh val):

| Lệch thật | Có bộ nhớ: θ̂ | Báo động (khung) | Tắt bộ nhớ: θ̂ |
|---|---|---|---|
| 0° | +0,01°; −0,07° | không; không | +0,05°; −1,20° |
| 1° | +0,46°; +0,51° | không; 29 | |
| 2° | +1,18°; +1,13° | 31; 19 | |
| 5° | **+3,35°; +2,66°** | **15; 11** | **+4,34°; +4,27°** |

Nhận xét:
- **Ước lượng tăng tuyến tính theo góc thật** và nhất quán giữa hai cảnh. Không báo nhầm trên các lần chạy không lệch (`yaw_+0`, `nomem_yaw_+0`, 8 cảnh `train_base`).
- **Tắt bộ nhớ: ước lượng gần đúng góc thật** (khoảng 85–87%). **Có bộ nhớ: bị co lại còn khoảng 55–65%**, nhưng tỉ lệ ổn định, nên có thể hiệu chỉnh bằng một hệ số nếu kiểm chứng được trên nhiều dữ liệu hơn.
- Trên đồ thị theo khung, θ của từng khung tăng dần trong cảnh (bộ nhớ "ấm lên"), về cuối cảnh tiến gần 3,5–4°. Trung bình cộng dồn từ đầu cảnh vì vậy ước lượng thấp; một trung bình trượt sẽ sát hơn.
- **Lệch đột ngột** (C, từ khung 20): H2 cũng bắt được 5° và 2°, nhưng chậm (khung 29–37), vì θ̂ cộng dồn bị pha loãng bởi các khung trước khi lệch. Phần này để H1 lo.
- **Chỉ CAM_FRONT lệch**: θ̂ toàn xe chỉ còn 0,7–1,1° ở 5°. Cần khớp riêng cho từng camera.
- **Sàn nhiễu:** trên `train_base`, θ̂ của từng cảnh lệch khỏi 0 tới khoảng ±0,2–0,6°, lớn hơn sai số chuẩn tính được. Đó là sai lệch hệ thống của mô hình, hoặc chính calibration gốc có sai số nhỏ. Vì vậy độ phân giải thực tế khoảng **1°**, chứ không nhỏ như sai số chuẩn gợi ý.

## 4b. H2 theo từng camera (19/11)

Script: `uoc_luong_lech_h2_camera.py`, kết quả trong `ket_qua_h2_camera/`. Lệnh: `python uoc_luong_lech_h2_camera.py --results streampetr_results --dataroot D:/3DOD/data/nuscenes --out ket_qua_h2_camera`

**Cách làm.** Mỗi khung khớp chung cho cả xe: `δ_i = c + θ_{camera(i)} · a_i`, gồm **một hệ số tự do chung** và **một độ dốc riêng cho mỗi camera**. Khớp riêng từng camera không được: trong một camera mọi vật nằm cùng một phía nên c và θ gần như không tách được (đã thử, ra sai số hàng chục độ). Mỗi camera có θ̂ **trượt** trên 10 khung gần nhất. Báo động khi |θ̂| / SE vượt ngưỡng chung chọn trên `train_base` (7,34), và chỉ khi SE ≤ 1°.

**Giới hạn vật lý phát hiện được:** khi xe đi thẳng, vật **bên hông** gần như không đổi phương vị vì lệch camera (trong công thức, p · v ≈ 0). Vì vậy camera trước và sau đo tốt nhất; camera bên đo kém hơn.

**Ghi chú về dữ liệu giả:** trên dữ liệu giả, sai số chuẩn từng camera là 2–7°, còn trên dữ liệu thật chỉ 0,2–0,7°, vì dự đoán của mô hình có bộ nhớ ổn định giữa các khung hơn nhiều so với nhiễu ngẫu nhiên tự tạo. Dữ liệu giả không đại diện cho bài toán này.

**Kết quả trên dữ liệu thật (lệch từ khung 20 hoặc từ đầu; hai cảnh val):**

| Trường hợp | Camera báo đầu (khung) | Số camera báo | θ̂ CAM_FRONT | θ̂ TB 5 camera còn lại |
|---|---|---|---|---|
| **Chỉ CAM_FRONT lệch 5°** | **CAM_FRONT (30); CAM_FRONT (28)** | 2; 2 | **+4,34°; +3,91°** | +0,53°; +0,76° |
| Chỉ CAM_FRONT lệch 2° | không; CAM_FRONT (35) | 0; 1 | +1,71°; +1,40° | −0,33°; +0,35° |
| Cả 6 camera lệch 5° (từ khung 20) | CAM_FRONT (31); CAM_BACK_RIGHT (26) | 2; 3 | +3,26°; +3,50° | +2,01°; +2,16° |
| Cả 6 camera lệch 5° (từ đầu) | CAM_FRONT (30); CAM_FRONT_LEFT (10) | 3; 4 | +3,26°; +2,90° | +1,88°; +3,42° |
| Không lệch (`yaw_+0`) | không; **CAM_FRONT_RIGHT (24)** | 0; 1 | −0,39°; −0,18° | −0,41°; −0,19° |

Nhận xét:
- **Xác định đúng camera bị lệch:** khi chỉ CAM_FRONT lệch 5°, CAM_FRONT báo đầu tiên ở cả 2 cảnh (trễ 8–10 khung, khoảng 4–5 giây), và θ̂ của nó (3,9–4,3°) tách hẳn khỏi các camera khác (khoảng 0,5–0,8°). Lệch 2° cũng ước lượng được (1,4–1,7°) dù chỉ báo động ở 1/2 cảnh.
- **Ước lượng theo camera ít bị co hơn** (khoảng 80–87% góc thật cho CAM_FRONT, so với khoảng 60% khi ước lượng cho cả xe).
- **Phân biệt "một camera" với "cả xe":** khi chỉ CAM_FRONT lệch thì các camera khác gần 0; khi cả 6 camera lệch thì nhiều camera cùng báo (2–4 camera) và cùng dấu.
- **Chế độ tắt bộ nhớ:** không camera nào báo, vì dự đoán nhiễu hơn nên sai số chuẩn vượt 1°.

**Giảm báo nhầm (cập nhật 19/11).** Bản đầu có 1 báo nhầm trên 2 cảnh không lệch (CAM_FRONT_RIGHT, scene-0916, khung 24).
- Giả thuyết ban đầu "báo nhầm do xe rẽ gắt" **không đúng**: trong lúc rẽ (khung 14–19, 9–15°/khung) sai số không tăng. Báo nhầm xuất hiện **ngay sau khi rẽ xong** (khung 21–24, xe đã đi thẳng).
- Kiểm tra trên cả hai tập: các khung trong 4 khung sau một đoạn rẽ gắt (> 5°/khung) có tỉ lệ |z| > 4 là **9,5% (train) và 11,1% (val)**, so với **5,4% và 3,7%** ở các khung khác. Hiện tượng có ở **cả tập train**, nên bộ lọc không bị chọn theo tập val. Có thể là bộ nhớ của mô hình "lắng lại" sau khi rẽ.
- **Bộ lọc:** bỏ khung xe quay > 5°/khung và 4 khung ngay sau đó (`--turn-max 5 --turn-cooldown 4`, mặc định); ngưỡng chọn lại trên train_base (7,68).

| Trường hợp | Không lọc | Có lọc |
|---|---|---|
| Không lệch (`yaw_+0`): báo nhầm | 1/2 cảnh | **0/2 cảnh** |
| Chỉ CAM_FRONT lệch 5° | CAM_FRONT báo đúng 2/2 | **CAM_FRONT báo đúng 2/2** (khung 30; 28) |
| Chỉ CAM_FRONT lệch 2° | 1/2 | 1/2 |
| Cả 6 camera lệch 5° (từ khung 20 / từ đầu) | 2/2 / 2/2 | 2/2 / 2/2 |
| Cả 6 camera lệch 2° (từ đầu) | 2/2 | 2/2 |

Bộ lọc **bỏ được báo nhầm mà không mất lần phát hiện nào**. Cái giá: hệ thống "không nhìn" trong lúc xe rẽ gắt và vài giây sau đó. Kết quả không lọc vẫn giữ trong `ket_qua_h2_camera_khong_loc_re/` để so sánh.

Còn một điểm cần theo dõi: với `D_15to20` (lệch 5° ở khung 15–19 rồi trở lại đúng), scene-0916 báo ở CAM_BACK_RIGHT khung 28, tức **sau khi** camera đã đúng lại. Có thể đây là dư âm "quán tính" của bộ nhớ đã thấy ở thí nghiệm C/D.

## 5. Kết luận sơ bộ

**Khả thi, với H2 là hướng chính.**
- H2 **ước lượng được góc lệch yaw có sẵn từ đầu**, chỉ từ đầu ra của mô hình, không cần LiDAR hay bảng ô cờ. Lệch từ 2° trở lên bị phát hiện sau khoảng 10–15 giây xe chạy; 5° sau khoảng 5–8 giây. Không báo nhầm trên dữ liệu không lệch.
- H1 bắt được lệch đột ngột nhưng chậm hơn tiêu chí (6,5 khung ở 5°). Bộ nhớ làm tín hiệu yếu đi, đúng như "quán tính" đo ở thí nghiệm C/D.
- So với NCGR: NCGR cần huấn luyện lại và có một điểm "sức khoẻ camera" chưa được đánh giá. Cách này **không cần huấn luyện**, cho ra **một con số góc có ý nghĩa vật lý**, và **dùng chuyển động của xe** làm thông tin.

**Hạn chế lớn nhất:** chỉ có 2 cảnh đánh giá; chỉ thử lệch yaw; hệ số co của bộ nhớ (khoảng 0,6) chưa kiểm chứng.

## 6. Việc nên làm tiếp

1. **Ước lượng theo từng camera** (để bắt trường hợp chỉ một camera lệch), và trung bình trượt thay cho cộng dồn từ đầu.
2. Gộp H1 (cú nhảy) và H2 (lệch kéo dài) thành một bộ giám sát.
3. **Chạy trên nuScenes val đầy đủ** (150 cảnh thay vì 2) để có con số tin được và kiểm chứng hệ số co của bộ nhớ. Cần ổ đĩa lớn, có thể dùng Vast; GPU không cần mạnh.
4. Thử thêm lệch pitch và roll.
