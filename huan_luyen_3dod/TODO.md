# TODO: 3DOD thật — tự huấn luyện và cải tiến StreamPETR

**Ký hiệu:** 🧑 bạn · 🤖 Claude · ☁️ Kaggle · 💸 Vast (cần anh Nguyên duyệt)

Mục tiêu giai đoạn 1: tự huấn luyện StreamPETR R50 (256×704) trên nuScenes đầy đủ, **tái tạo khoảng 45 mAP / 55 NDS** như tác giả.
Mục tiêu giai đoạn 2: huấn luyện cho mô hình **bền hơn khi calibration camera lệch** (hiện còn khoảng 55% mAP ở yaw 5°), không mất điểm khi calibration đúng.

## Bước 0: xin phép và chạy thử (đang làm)
- [x] 🧑 Soạn tin nhắn xin chuyển sang 3DOD thật + dùng Vast
- [x] 🧑 Gửi tin nhắn: **anh Nguyên đã cho phép dùng Vast** (19/11/2026). Quyết định: chạy thử trên Kaggle trước, Vast sau
- [x] 🤖 Notebook chạy thử huấn luyện `streampetr-huan-luyen-thu.ipynb` (T1 từ backbone + chạy tiếp; T2 tinh chỉnh không nhiễu; T3 tinh chỉnh có nhiễu yaw ±5°). Đã kiểm tra trên máy: đoạn vá nhiễu, cấu hình
- [x] ☁️🧑 Chạy notebook trên Kaggle, tải kết quả về `huan_luyen_thu_nop/`
- [x] 🤖 Đọc kết quả: pipeline chạy hết, resume chạy, 0,42–0,45 s/mẫu trên T4, VRAM khoảng 2,5 GB; nhiễu chưa thấy tác dụng (quá ít bước). Chi tiết: `KET_QUA_CHAY_THU.md`
- [x] 🤖 Ước lượng Vast: khoảng 200 giờ T4 cho 60 epoch, tức khoảng 15–25 giờ trên 4 × RTX 3090 hoặc 10–15 giờ trên 4 × A100 (thô)
- [x] 🧑 Quyết định (20/11/2026): **bỏ huấn luyện lại từ đầu**, chỉ tinh chỉnh từ checkpoint gốc (vì còn khoảng 3 tuần đến buổi trình bày). Xem `D:\3DOD\KE_HOACH_3_TUAN.md`

## Bước 1: huấn luyện thật trên Vast *(cần: bước 0)*
- [x] 🤖 Hướng dẫn `vast/HUONG_DAN_VAST.md` + script cài `vast/cai_dat.sh` + script vá `vast/va_streampetr.py` (chưa chạy thử trên máy Vast)
- [ ] 🧑 Tải nuScenes đầy đủ (chỉ khung chính + nhãn) lên máy Vast
- [ ] 💸 Huấn luyện StreamPETR theo cấu hình tác giả; lưu checkpoint đều đặn
- [ ] 🤖 Đánh giá trên val đầy đủ, so với số của tác giả

## Bước 2: cải tiến
- [ ] Huấn luyện có nhiễu extrinsic; đo mAP ở 0° và khi lệch (dùng bộ công cụ độ bền đã có)
- [ ] So với CAPE / NCGR; thử RayDN hoặc Sparse4D v3 làm mốc

## File
- `streampetr-huan-luyen-thu.ipynb`: notebook chạy thử trên Kaggle
- `cong_cu/`: script sinh notebook (`make_streampetr_nb.py` cho notebook đánh giá độ bền, `make_train_nb.py` cho notebook huấn luyện)
- Dự án giám sát lệch camera (đã xong, có báo cáo): `D:\3DOD\thử nghiệm dự án lớn\`

## Ghi chú
- 
