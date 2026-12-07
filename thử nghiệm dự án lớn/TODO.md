# TODO: nghiên cứu khả thi "phát hiện camera vừa bị lệch"

Cách dùng: làm xong thì đổi `[ ]` thành `[x]`. Mỗi việc ghi **ai làm** và **cần gì trước**. Chi tiết từng ngày xem `KE_HOACH_KHA_THI.md`.

**Ký hiệu:** 🧑 bạn · 🤖 Claude · ☁️ Kaggle

---

## A. Chuẩn bị
- [x] 🤖 Notebook Kaggle có đủ các lần chạy và nén kết quả thành zip
- [x] 🤖 Code phát hiện lệch `phat_hien_lech.py`, đã thử trên dữ liệu giả
- [x] 🤖 Kế hoạch `KE_HOACH_KHA_THI.md`, phiếu ngày 1

## B. Ngày 1: đã ai làm chưa?
- [ ] ☁️🧑 Chạy notebook trên Kaggle (Save & Run All), chạy nền
- [ ] 🧑 Đọc NCGR, trả lời 8 câu trong `NGAY1_PHIEU_LAM_VIEC.md`
- [ ] 🧑 Đọc CAPE, trả lời 5 câu
- [ ] 🧑 Tự tìm thêm tối đa 5 bài liên quan
- [ ] 🧑 Làm bài toán H2
- [ ] 🧑 Kết luận độ mới, viết câu định vị dự án
- [ ] 🤖 Chấm phiếu ngày 1 *(cần: phiếu đã điền)*
- [ ] 🧑🤖 **Cửa quyết định 1:** đã có người làm y hệt thì dừng hoặc đổi hướng; chưa thì làm tiếp

## C. Ngày 3: lấy dữ liệu thật
- [x] 🧑 Tải `streampetr_results.zip`, giải nén vào thư mục này *(cần: Kaggle chạy xong)*
- [x] 🤖 Kiểm tra zip đủ 15 lần chạy; nếu thiếu thì đọc log, sửa notebook

## D. Ngày 4–5: đo trên dữ liệu thật (kết quả: `KET_QUA_SO_BO.md`)
- [x] 🤖 Chạy `phat_hien_lech.py` trên dữ liệu thật *(cần: C)*
- [x] 🤖 **H1:** độ trễ phát hiện, báo nhầm, góc nhỏ nhất (5°, 2°, 1°): 5° và 2° bắt được 2/2 nhưng trễ 6,5–8,5 khung
- [ ] 🤖 Xác định đúng camera bị lệch (chạy chỉ lệch CAM_FRONT): **chưa bắt được**, cần theo dõi từng camera
- [x] 🤖 So có bộ nhớ và tắt bộ nhớ: có bộ nhớ thì cú nhảy lúc lệch chỉ còn khoảng 0,4–1,5° thay vì 5°
- [x] 🤖 **H2:** so camera trước với camera sau: **có tín hiệu rõ, tỉ lệ với góc lệch**
- [x] 🤖 **H2 hoàn chỉnh** (`uoc_luong_lech_h2.py`): ước lượng góc lệch có sẵn từ đầu; 5° báo động sau 11–15 khung, không báo nhầm (kết quả trong `KET_QUA_SO_BO.md` mục 4)
- [x] 🤖 H2 theo từng camera + trung bình trượt (`uoc_luong_lech_h2_camera.py`): chỉ CAM_FRONT lệch 5° thì CAM_FRONT báo đúng ở 2/2 cảnh; 1 báo nhầm ở cảnh xe rẽ nhiều (`KET_QUA_SO_BO.md` mục 4b)
- [x] 🤖 Giảm báo nhầm: bỏ khung rẽ gắt + 4 khung sau → 0/2 báo nhầm, không mất lần phát hiện nào (`KET_QUA_SO_BO.md` mục 4b)
- [x] 🤖 Gộp H1 + H2 thành một bộ giám sát (`giam_sat_lech.py`): phát hiện 16/18, 0 báo nhầm (`ket_qua_giam_sat/`)
- [x] 🤖 Notebook có thêm lệch **pitch, roll** (5 lần chạy); bản đã chạy trước được lưu `streampetr-do-ben_ket_qua_kha_thi.ipynb`
- [ ] ☁️🧑 Chạy lại notebook trên Kaggle (Save & Run All), tải `streampetr_results.zip` mới *(để có số pitch/roll)*
- [ ] 🤖 Phân tích pitch/roll bằng `giam_sat_lech.py` *(cần: zip mới)*
- [ ] 🧑 Xem đồ thị, ghi 3 nhận xét của riêng bạn
- [ ] 🧑🤖 **Cửa quyết định 2:** so với tiêu chí (5° trong ≤ 4 khung, báo nhầm ≤ 1/100 khung)

## E. Ngày 6: dự phòng
- [ ] 🤖 Chỉnh tham số (chỉ vật đứng yên, ngưỡng điểm tin cậy, k, margin); ghi lại mọi lần thử, không chọn kết quả đẹp nhất một cách lén lút
- [ ] 🤖 Nếu kết quả hứa hẹn: ghi rõ bước tiếp cần nuScenes đầy đủ (Vast, ổ đĩa lớn)

## F. Ngày 7–8: báo cáo
- [x] 🤖 Viết nháp báo cáo khả thi: `BAO_CAO_KHA_THI.md`
- [ ] 🧑 Đọc, sửa giọng văn, tự kiểm tra lại số liệu
- [ ] 🧑 Gửi anh Nguyên, kèm kết luận làm tiếp hay dừng

---

## G. Trang web (để sau, khi đã có dữ liệu Kaggle)
- [x] 🤖 Bản nháp trang mô phỏng: `web_mock/template.html` + dữ liệu 2 cảnh `web_mock/scene-0103.json`, `scene-0916.json` (chưa ghép, chưa kiểm tra, chưa đăng)
- [x] 🤖 Trang dùng **dữ liệu thật** (`web/`): bản đồ đường kiểu dẫn đường + ảnh camera trước có hộp vật thật/dự đoán + 6 ô trạng thái camera + đồ thị H2.
  - Tạo lại dữ liệu: `python web/xuat_du_lieu_web.py --dataroot D:/3DOD/data/nuscenes`; xem trên máy: chạy `python -m http.server 8765 --directory web` rồi mở http://localhost:8765

## H. Val đầy đủ, 150 cảnh (tuần 1 của `D:\3DOD\KE_HOACH_3_TUAN.md`)
- [x] 🤖 Script `val_day_du/chay_val.py` (9 kịch bản, chạy StreamPETR trên Vast) và `val_day_du/giam_sat_val.py` (giám sát, 50 cảnh hiệu chỉnh / 100 cảnh đánh giá, đường đánh đổi). Đã kiểm tra trên máy: tái tạo đúng 16/18 trên mini; chạy giả toàn bộ đường ống. Hướng dẫn: `val_day_du/HUONG_DAN.md`
- [ ] 🧑💸 Thuê Vast, cài đặt, tải nuScenes trainval khung chính, tạo file info
- [ ] 💸 Chạy `chay_val.py`; kiểm tra mAP của `goc` gần 44,9
- [ ] 🧑 Tải `ket_qua_val.tgz` về, giải nén vào `ket_qua_val\`
- [ ] 🤖 Chạy `giam_sat_val.py`, đọc kết quả, cập nhật báo cáo khả thi và web demo

## Ghi chú, vướng mắc
- 18/11: Đã đọc NCGR (arXiv 2608.03895) và FlowCalib (arXiv 2601.23107). Chưa thấy ai ước lượng góc lệch **camera** từ đầu ra mô hình 3DOD. FlowCalib cùng vật lý với H2 nhưng cho **LiDAR**, là bộ phân loại học có/không (không ra góc), và dùng nhãn thật để loại vật chuyển động. Cửa quyết định 1: **làm tiếp**.
- H2 đang dùng ego pose của nuScenes (định vị chính xác). Trên xe thật cần odometry/IMU; cần ghi rõ trong báo cáo.
- 
