# Phát hiện rồi sửa calib (28/11/2026)

**Ý tưởng:** dùng chính đầu ra 3D của StreamPETR để ước lượng góc lệch yaw của camera. Sau đó xoay ngược ma trận camera theo góc ước lượng và chạy lại StreamPETR gốc (không huấn luyện lại).

## Cách làm
1. **Ước lượng (chỉ CPU, ~40 s cho 1050 cặp cảnh):** dùng H2 của bộ giám sát (`uoc_luong_canh.py`).
   - Mỗi khung khớp hồi quy theo phương vị của vật đứng yên giữa hai khung, gộp cả 6 camera theo nghịch đảo phương sai.
   - θ̂ của cảnh = trung vị θ̂ các khung.
   - Chỉ sửa khi |θ̂| > 3 × sai số chuẩn (ước lượng bằng MAD). Ngưỡng 3 đặt trước, không dò trên tập đánh giá.
   - Lần thử đầu dùng trung bình có trọng số trên mọi cặp, nhưng quá nhạy với ngoại lai: sửa nhầm 31/105 cảnh không lệch. Vì vậy chuyển sang trung vị theo khung.
2. **Sửa:** quay `sensor2lidar_rotation` của cả 6 camera một góc −θ̂ cho mọi khung của cảnh (`chay_val.py --sua sua.json`, kịch bản `*_sua`).
3. **Đánh giá lại:** toàn bộ val (150 cảnh) với checkpoint gốc, trên Vast 2× RTX 3090, ~27 phút.

Đây là chế độ **ngoại tuyến**: ước lượng trên cả cảnh rồi chạy lại. Tương ứng với việc hiệu chỉnh lại từ dữ liệu đã chạy, không phải sửa tức thời.

## Ước lượng
| Kịch bản | Cảnh được sửa | θ̂ trung vị (dấu +) | Lệch thật | Lệch còn lại TB (150 cảnh) |
|---|---|---|---|---|
| `goc` | 6/150 | ~0° | 0° | 0,02° |
| `co_san_2` | 52/150 | 1,48° | 2° | 1,62° |
| `co_san_5` | 75/150 | 3,50° | 5° | 3,42° |

Khoảng 1/3 cảnh không ước lượng được (xe đứng yên, ít vật đứng yên, rẽ liên tục). Khi có ước lượng, θ̂ thường thấp hơn góc thật ~30%.

## Kết quả 3DOD
| Kịch bản | Trước khi sửa mAP / NDS | Sau khi sửa mAP / NDS | Thay đổi mAP | mATE trước → sau |
|---|---|---|---|---|
| `goc` (không lệch) | 44,97 / 54,63 | **44,97 / 54,63** | 0,00 | 0,619 → 0,620 |
| `co_san_2` | 37,14 / 48,33 | **38,77 / 50,16** | **+1,63** | 0,850 → 0,754 |
| `co_san_5` | 22,43 / 38,65 | **30,37 / 44,33** | **+7,94** | 1,216 → 0,910 |

- **Lệch 5°:** từ còn 50% mAP lên **68%**; khôi phục được 35% phần mAP bị mất, NDS +5,7.
- **Không hại cảnh chuẩn:** 6 cảnh bị sửa nhầm chỉ xoay rất nhỏ nên mAP không đổi tới hai chữ số thập phân.
- **Lệch 2°:** cải thiện ít hơn vì góc nhỏ khó phân biệt với nhiễu (chỉ 52/150 cảnh vượt ngưỡng).
- So với tuần 2 (tăng cường nhiễu yaw: `co_san_5` 21,98, `goc` 43,43): **sửa calib hiệu quả hơn hẳn** và không đánh đổi độ chính xác khi camera chuẩn.

## Theo từng cảnh (không cần nhãn: so với dự đoán `goc`, `so_voi_goc.py`)
| Nhóm cảnh | Số cảnh | Độ dời hộp trước sửa | Sau sửa |
|---|---|---|---|
| Được sửa | 75 | 1,73 m | **0,64 m** |
| Không sửa (θ̂ chưa đủ tin cậy) | 75 | 1,82 m | 1,82 m |

Quan hệ liều–đáp ứng rõ ràng: cảnh còn lệch < 1° sau khi sửa chỉ dời 0,17 m (gần như calib đúng); còn lệch 1–2° dời 0,59 m; còn lệch > 3° dời 1,71 m.
→ **Toàn bộ mức tăng mAP đến từ một nửa số cảnh được sửa.** Muốn tăng tiếp, cần ước lượng được nhiều cảnh hơn, không cần ước lượng chính xác hơn ở cảnh đã sửa.

Trên 12 cảnh demo (có nhãn trong `web_val/data.json`), độ lệch trung vị tới vật thật:
- `scene-0625`: lệch 1,80 m → sửa xong 0,39 m (calib đúng: 0,28 m).
- `scene-0911`: 2,13 → 0,22 m (calib đúng: 0,22 m).

## Giới hạn / việc tiếp
- Ngoại tuyến (cần cả cảnh). Bản trực tuyến cần ước lượng tăng dần và sửa từ khung báo động.
- Ước lượng hụt ~30%. Có thể lặp 2 lượt (sửa → ước lượng lại → sửa tiếp), vì sau lượt 1 phần lệch còn lại nhỏ hơn.
- Giả định cả 6 camera lệch cùng góc (đúng với `co_san_*`). Lệch một camera (`mot_cam_5`) cần ước lượng riêng từng camera: θ̂ gộp gần như bằng 0 ở kịch bản này.

Dữ liệu: `sua_calib/ket_qua/ket_qua_sua/` · ước lượng: `sua_calib/uoc_luong_canh.json`, `sua_calib/sua.json`.
