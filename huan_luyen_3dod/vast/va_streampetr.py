"""Vá mã nguồn StreamPETR giống hệt notebook Kaggle (đã chạy được), để dùng trên máy Vast.

1. Thay flash-attention bằng attention PyTorch thường, giữ nguyên tên trọng số (checkpoint vẫn nạp đúng).
2. Công tắc STREAMPETR_NO_MEMORY=1 ép mô hình quên ở mỗi khung (dùng khi đánh giá).
3. Nhiễu yaw cho calibration camera khi huấn luyện: STREAMPETR_TRAIN_YAW_NOISE (độ), STREAMPETR_TRAIN_NOISE_P (xác suất).

Chạy:  python va_streampetr.py /đường/dẫn/StreamPETR      (chạy lại nhiều lần không sao)
"""
import re
import sys
from pathlib import Path

REPO = Path(sys.argv[1] if len(sys.argv) > 1 else 'StreamPETR')

FALLBACK = '''

def _torch_attention_forward(self, q, kv, causal=False, key_padding_mask=None):
    # Cùng phép tính với flash_attn_unpadded_kvpacked_func: softmax(q k^T * scale) v.
    # q: (B, T, H, D); kv: (B, S, 2, H, D); key_padding_mask: True = token hợp lệ.
    with torch.cuda.amp.autocast(enabled=False):
        q = q.float(); k, v = kv.float().unbind(dim=2)
        scale = self.softmax_scale if self.softmax_scale is not None else q.shape[-1] ** -0.5
        attn = torch.einsum('bthd,bshd->bhts', q, k) * scale
        if causal:
            T, S = attn.shape[-2], attn.shape[-1]
            attn = attn.masked_fill(torch.ones(T, S, dtype=torch.bool, device=q.device).triu(1), float('-inf'))
        if key_padding_mask is not None:
            attn = attn.masked_fill(~key_padding_mask.bool()[:, None, None, :], float('-inf'))
        attn = attn.softmax(dim=-1)
        if self.training and self.dropout_p > 0:
            attn = torch.nn.functional.dropout(attn, p=self.dropout_p)
        out = torch.einsum('bhts,bshd->bthd', attn, v)
    return out, None

if not HAS_FLASH_ATTN:
    FlashAttention.forward = _torch_attention_forward
'''


def patch_attention():
    att = REPO / 'projects/mmdet3d_plugin/models/utils/attention.py'
    s = att.read_text(encoding='utf-8')
    if 'HAS_FLASH_ATTN' in s:
        return 'attention.py: đã vá từ trước'
    old = ("from flash_attn.flash_attn_interface import flash_attn_unpadded_kvpacked_func\n"
           "from flash_attn.bert_padding import unpad_input, pad_input, index_first_axis\n")
    assert old in s, 'attention.py khác bản đã kiểm tra'
    s = s.replace(old, "try:\n"
                       "    from flash_attn.flash_attn_interface import flash_attn_unpadded_kvpacked_func\n"
                       "    from flash_attn.bert_padding import unpad_input, pad_input, index_first_axis\n"
                       "    HAS_FLASH_ATTN = True\n"
                       "except ImportError:\n"
                       "    HAS_FLASH_ATTN = False\n")
    att.write_text(s + FALLBACK, encoding='utf-8')
    return 'attention.py: đã vá'


def patch_memory_switch():
    det = REPO / 'projects/mmdet3d_plugin/models/detectors/petr3d.py'
    s = det.read_text(encoding='utf-8')
    if 'STREAMPETR_NO_MEMORY' in s:
        return 'petr3d.py: đã vá từ trước'
    needle = "if img_metas[0]['scene_token'] != self.prev_scene_token:"
    assert needle in s, 'petr3d.py khác bản đã kiểm tra'
    s = 'import os\n' + s.replace(needle, "if os.environ.get('STREAMPETR_NO_MEMORY', '0') == '1' or img_metas[0]['scene_token'] != self.prev_scene_token:")
    det.write_text(s, encoding='utf-8')
    return 'petr3d.py: đã vá'


def patch_train_noise():
    ds = REPO / 'projects/mmdet3d_plugin/datasets/nuscenes_dataset.py'
    s = ds.read_text(encoding='utf-8')
    if 'STREAMPETR_TRAIN_YAW_NOISE' in s:
        return 'nuscenes_dataset.py: đã vá từ trước'
    m = re.search(r"\n(\s*)cam2lidar_r = cam_info\['sensor2lidar_rotation'\]\n", s)
    assert m, 'nuscenes_dataset.py khác bản đã kiểm tra'
    ind = m.group(1)
    add = (f"\n{ind}cam2lidar_r = cam_info['sensor2lidar_rotation']\n"
           f"{ind}_d = float(os.environ.get('STREAMPETR_TRAIN_YAW_NOISE', '0'))\n"
           f"{ind}if _d > 0 and not self.test_mode and random.random() < float(os.environ.get('STREAMPETR_TRAIN_NOISE_P', '0.5')):\n"
           f"{ind}    _a = np.deg2rad(random.uniform(-_d, _d)); _c, _s = np.cos(_a), np.sin(_a)\n"
           f"{ind}    cam2lidar_r = np.array([[_c, -_s, 0.], [_s, _c, 0.], [0., 0., 1.]]) @ np.asarray(cam2lidar_r, dtype=np.float64)\n")
    s = s[:m.start()] + add + s[m.end():]
    if not re.search(r'^import os$', s, flags=re.M):
        s = 'import os\n' + s
    ds.write_text(s, encoding='utf-8')
    return 'nuscenes_dataset.py: đã vá'


if __name__ == '__main__':
    for f in (patch_attention, patch_memory_switch, patch_train_noise):
        print(f())
