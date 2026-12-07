# Chạy bộ giám sát lệch camera trên nuScenes val đầy đủ (150 cảnh)

Tuần 1 của `D:\3DOD\KE_HOACH_3_TUAN.md`. Mục tiêu: thay con số "16/18 trên 2 cảnh" bằng con số trên **100 cảnh đánh giá**.

**Ký hiệu:** 🧑 bạn · 🤖 Claude · 💸 Vast

## Các file trong thư mục này

| File | Chạy ở đâu | Làm gì |
|---|---|---|
| `chay_val.py` | Vast (GPU) | Tạo 9 kịch bản lệch, chạy StreamPETR trên 150 cảnh val, chấm mAP, thu gọn kết quả, xuất `meta_val.json` |
| `giam_sat_val.py` | Laptop hoặc Vast (chỉ CPU) | Chạy bộ giám sát H1 + H2, tách cảnh hiệu chỉnh / đánh giá, ra bảng và đường đánh đổi |
| `meta_gon.py` | (được gọi tự động) | Xuất / nạp metadata gọn của nuScenes |

Hai script dùng lại `phat_hien_lech.py`, `uoc_luong_lech_h2.py`, `uoc_luong_lech_h2_camera.py` ở thư mục cha, nên **chép cả thư mục `thử nghiệm dự án lớn`** (chỉ cần các file `.py`) lên Vast.

## 9 kịch bản

Dấu góc (±) và camera bị lệch được **bốc ngẫu nhiên theo từng cảnh**, cố định bằng hạt giống (`--hat`), nên chạy lại luôn ra cùng kịch bản. Sự thật của từng cảnh nằm trong `<kịch bản>/kich_ban.json`.

| Kịch bản | Lệch | Kiểm tra gì |
|---|---|---|
| `goc` | không | Chọn ngưỡng (50 cảnh) + đo báo nhầm (100 cảnh) |
| `dot_ngot_5` | cả 6 camera ±5° từ khung 20 | Camera vừa bị va |
| `mot_cam_5` | **1 camera ngẫu nhiên** ±5° từ khung 20 | Chỉ ra đúng camera nào |
| `co_san_5` | cả 6 camera ±5° từ đầu | Lệch có sẵn |
| `dot_ngot_2`, `mot_cam_2`, `co_san_2`, `dot_ngot_1` | góc nhỏ hơn | Góc nhỏ nhất bắt được |
| `tam_thoi_5` | ±5° chỉ ở khung 15–19 | Lệch thoáng qua |

Kịch bản xếp theo **thứ tự ưu tiên**: hết giờ giữa chừng thì vẫn có 4 kịch bản quan trọng nhất.

**Giao thức đã định trước (không đổi sau khi xem kết quả):** cứ 3 cảnh (xếp theo tên) lấy 1 cảnh làm hiệu chỉnh. Ngưỡng = 1,2 × giá trị lớn nhất trên cảnh hiệu chỉnh, y như bản mini. Mọi con số báo cáo chỉ tính trên 100 cảnh còn lại.

---

## Bước 1 🧑💸 Thuê máy và cài đặt (khoảng 1 giờ)

- **Máy:** 1–2 GPU đời Ampere (RTX 3090 / A5000 / A100), RAM ≥ 32 GB, ổ đĩa đủ cho nuScenes trainval khung chính + dư 30%. Xem `D:\3DOD\huan_luyen_3dod\vast\HUONG_DAN_VAST.md` mục 1.
- **Giữ ổ đĩa này cho tuần 2** (huấn luyện dùng lại cùng dữ liệu). Nếu tuần 2 cần 4 GPU, có thể chọn máy 4 GPU ngay từ đầu.
- Chép lên máy:
  - `D:\3DOD\huan_luyen_3dod\vast\` → `/workspace/vast/`
  - các file `.py` của `D:\3DOD\thử nghiệm dự án lớn\` và cả thư mục `val_day_du\` → `/workspace/giam_sat/` (giữ `val_day_du/` nằm bên trong)
- Cài môi trường:

```bash
bash /workspace/vast/cai_dat.sh
```

## Bước 2 🧑💸 Dữ liệu nuScenes (lâu nhất: bắt đầu sớm)

1. Tải **trainval metadata** và **các gói keyframe** (chỉ khung chính) từ trang nuScenes bằng tài khoản của bạn. Không chia sẻ link tải.
2. Giải nén vào `/workspace/StreamPETR/data/nuscenes/` (có `samples/`, `v1.0-trainval/`, `maps/`).
3. Tạo file info (hoặc tải file info tác giả cung cấp, xem `docs/data_preparation.md` của repo):

```bash
cd /workspace/StreamPETR
/workspace/env/bin/python tools/create_data_nusc.py --root-path ./data/nuscenes --out-dir ./data/nuscenes --extra-tag nuscenes2d --version v1.0
```

Phải có `data/nuscenes/nuscenes2d_temporal_infos_val.pkl`.

## Bước 3 💸 Chạy thử nhanh (10 phút) rồi chạy thật

Chạy **khô** trước để kiểm tra đường dẫn và file info (không dùng GPU):

```bash
cd /workspace/giam_sat/val_day_du
/workspace/env/bin/python chay_val.py --repo /workspace/StreamPETR --out /workspace/ket_qua_val --kho
```

Phải thấy `File info: ~6019 khung, 150 cảnh` và 8 dòng "đã tạo file info". Rồi chạy thật trong `tmux` (tắt SSH không làm dừng):

```bash
tmux new -s val
/workspace/env/bin/python chay_val.py --repo /workspace/StreamPETR --out /workspace/ket_qua_val --gpus 0,1 2>&1 | tee /workspace/chay_val.log
```

- `--gpus 0,1`: mỗi GPU chạy một kịch bản; máy 1 GPU thì để `--gpus 0`.
- Xem tiến độ: `tmux attach -t val`. Mỗi kịch bản xong in mAP, NDS và số phút.
- **Sau kịch bản `goc`, kiểm tra ngay:** mAP phải gần **44,9 / NDS 54,6** (số tác giả trên val). Lệch nhiều thì dừng lại và gửi `ket_qua_val/goc/test.log` cho Claude.
- Máy bị ngắt: chạy lại đúng lệnh trên, kịch bản đã xong được bỏ qua.
- **Thời gian:** chưa đo được trên val đầy đủ. Lấy số phút của `goc` nhân 9 (chia số GPU) để ước tính, trước khi để máy chạy qua đêm.

## Bước 4 🧑 Tải kết quả về (bỏ file info nặng)

```bash
cd /workspace && tar czf ket_qua_val.tgz --exclude='_info' ket_qua_val
```

Tải `ket_qua_val.tgz` về, giải nén vào `D:\3DOD\thử nghiệm dự án lớn\ket_qua_val\`. File này gồm dự đoán thu gọn (chỉ hộp điểm ≥ 0,2), mAP từng kịch bản (`bang_map.md`) và `meta_val.json`, nên **không cần nuScenes đầy đủ trên laptop**.

Tải xong và kiểm tra giải nén được thì có thể tắt máy. **Giữ ổ đĩa** nếu tuần 2 dùng lại.

## Bước 5 🤖 Chạy bộ giám sát (trên laptop, vài phút)

```powershell
cd "D:\3DOD\thử nghiệm dự án lớn\val_day_du"
python giam_sat_val.py --results ..\ket_qua_val --meta ..\ket_qua_val\meta_val.json --out ..\ket_qua_giam_sat_val
```

Ra `tom_tat.md` (báo nhầm, phát hiện theo kịch bản, đúng camera, đúng dấu góc, đường đánh đổi, mAP), `ket_qua_theo_canh.csv`, `duong_danh_doi.png`.

---

## Đã kiểm tra trên máy (25/11/2026)

- `giam_sat_val.py` chạy lại kết quả mini cũ (`--calib-tag train_base`): **khớp từng cảnh** với `ket_qua_giam_sat/` (16/18, 0 báo nhầm).
- `chay_val.py` chạy với lệnh đánh giá giả trên dữ liệu mini: tạo kịch bản, chạy song song 2 "GPU", thu gọn kết quả (39 MB → 6 MB), chạy lại thì bỏ qua kịch bản đã xong, một kịch bản lỗi không chặn kịch bản khác, xuất `meta_val.json`.
- Phép xoay trong file info: đúng góc, đúng khung, đúng camera ở mọi khung (0 chỗ sai). `meta_val.json` khớp bảng nuScenes đầy đủ.
- **Chưa kiểm tra:** chạy StreamPETR thật trên val đầy đủ (cần máy Vast) và thời gian chạy.
