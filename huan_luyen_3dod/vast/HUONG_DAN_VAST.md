# Hướng dẫn huấn luyện StreamPETR trên Vast

**Làm sau khi** notebook chạy thử trên Kaggle (`streampetr-huan-luyen-thu.ipynb`) đã chạy xong và không lỗi, để biết tốc độ mỗi bước và VRAM thật.

**Quy tắc:** chỉ dùng **dữ liệu công khai** (nuScenes). Không đưa dữ liệu hay mã nội bộ của doanh nghiệp lên Vast. Việc thuê máy và trả tiền do bạn tự làm trên trang Vast.

---

## 1. Chọn máy

| Hạng mục | Chọn | Lý do |
|---|---|---|
| GPU | **RTX 3090, A5000/A6000 hoặc A100** (đời Ampere) | Bộ phần mềm của StreamPETR khá cũ (PyTorch 1.10 + CUDA 11.3). Bộ này hỗ trợ tốt GPU Ampere, còn **RTX 4090 (đời Ada) thì không chắc chạy được** nếu không nâng phiên bản |
| Số GPU | Bắt đầu với **1 GPU để chạy thử**, rồi **4 hoặc 8 GPU** cho lần huấn luyện thật | Tác giả dùng 8 GPU, batch 2 mỗi GPU |
| VRAM | ≥ 24 GB mỗi GPU | Batch 2 ở 256×704 |
| Ổ đĩa | Đủ chứa nuScenes khung chính + checkpoint, **dư ra ít nhất 30%** | Dung lượng chính xác xem trên trang tải nuScenes |
| Ảnh Docker | Ảnh có CUDA 11.x devel trên Ubuntu 20.04, ví dụ `nvidia/cuda:11.3.1-cudnn8-devel-ubuntu20.04` | Có sẵn trình biên dịch CUDA |
| Loại thuê | On-demand cho lần chạy thử; có thể interruptible (rẻ hơn) khi đã chắc chạy tiếp được từ checkpoint | Notebook Kaggle đã kiểm tra chạy tiếp (resume) |

## 2. Cài môi trường

Chép thư mục `vast/` lên máy, rồi chạy:
```bash
bash vast/cai_dat.sh
```
Script cài **đúng các phiên bản đã chạy được trên Kaggle**, vá mã nguồn (`va_streampetr.py`), tải checkpoint và backbone, rồi in kiểm tra cuối. Phải thấy `cuda True` và tên GPU.

## 3. Dữ liệu nuScenes

1. Đăng nhập trang nuScenes bằng tài khoản của bạn, chấp nhận điều khoản (giấy phép **phi thương mại**).
2. Tải bản **trainval**: phần **metadata** và các gói **keyframe** (chỉ khung chính, không cần sweeps của LiDAR). Link tải là link tạm thời của tài khoản bạn; **không chia sẻ** link đó.
3. Giải nén vào `/workspace/StreamPETR/data/nuscenes/` (có `samples/`, `v1.0-trainval/`, `maps/`).
4. Tạo file info:
```bash
cd /workspace/StreamPETR
/workspace/env/bin/python tools/create_data_nusc.py --root-path ./data/nuscenes --out-dir ./data/nuscenes --extra-tag nuscenes2d --version v1.0
```
Hoặc tải file info đã tạo sẵn của tác giả (link trong `docs/data_preparation.md` của repo).

## 4. Chạy thử trên máy Vast (bắt buộc, khoảng 30 phút)

Trước khi chạy 60 epoch, chạy **200 bước** với đúng cấu hình sẽ dùng, để kiểm tra dữ liệu đầy đủ đọc đúng và đo tốc độ thật:
```bash
export PATH=/workspace/env/bin:$PATH
bash tools/dist_train.sh projects/configs/StreamPETR/stream_petr_r50_flash_704_bs2_seq_428q_nui_60e.py 4 \
  --work-dir work_dirs/thu_200 --cfg-options runner.max_iters=200 checkpoint_config.interval=100
```
Ghi lại **giây mỗi bước** trong log, rồi nhân ra tổng thời gian và chi phí trước khi chạy thật.

**Lưu ý về số GPU:** cấu hình gốc tính số bước mỗi epoch theo 8 GPU × batch 2. Nếu dùng 4 GPU, cần chỉnh `num_gpus` và learning rate theo tỉ lệ batch (ví dụ batch tổng 8 thì lr 2e-4, theo ghi chú trong cấu hình gốc). Mình sẽ chuẩn bị file cấu hình cho đúng số GPU bạn thuê.

## 5. Huấn luyện thật

```bash
nohup bash tools/dist_train.sh <file cấu hình> <số GPU> --work-dir work_dirs/streampetr_r50 > train.log 2>&1 &
tail -f train.log
```
- Chạy bằng `nohup` hoặc `tmux` để tắt cửa sổ SSH không làm dừng huấn luyện.
- Máy bị ngắt thì chạy lại với `--resume-from work_dirs/streampetr_r50/latest.pth`.
- **Thường xuyên tải checkpoint và log về máy** (hoặc lên Google Drive). Thuê xong mà xoá máy là mất hết.

## 6. Đánh giá

```bash
bash tools/dist_test.sh <file cấu hình> work_dirs/streampetr_r50/latest.pth <số GPU> --eval bbox
```
So với số của tác giả (R50, 428 truy vấn, tiền huấn luyện nuImages: **44,9 mAP / 54,6 NDS** trên val). Sau đó dùng bộ công cụ độ bền đã có để đo khi lệch yaw 1°, 2°, 5°.

## 7. Tiết kiệm tiền

- Chỉ bật máy khi đang chạy; **tắt (destroy) máy** ngay khi xong và đã tải kết quả về.
- Chạy thử 200 bước trước khi chạy thật.
- Ổ đĩa vẫn tính tiền khi máy dừng; xoá khi không cần.
