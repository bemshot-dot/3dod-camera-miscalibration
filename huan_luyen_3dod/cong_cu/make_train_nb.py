"""Sinh notebook chạy thử huấn luyện StreamPETR trên nuScenes-mini (Kaggle T4).

Dùng lại các cell cài đặt / dữ liệu / đánh giá đã chạy được từ make_streampetr_nb.py, rồi thêm phần huấn luyện.
"""
import json, sys, os, tempfile, runpy

HERE = os.path.dirname(os.path.abspath(__file__))
tmp = os.path.join(tempfile.gettempdir(), '_robust_nb.ipynb')
sys_argv = sys.argv
sys.argv = ['x', tmp]
g = runpy.run_path(os.path.join(HERE, 'make_streampetr_nb.py'))
sys.argv = sys_argv
src_cells = g['cells']

for c in src_cells:  # script gốc đã đổi source thành list dòng; ghép lại thành chuỗi
    if isinstance(c['source'], list):
        c['source'] = ''.join(c['source'])

def find(marker):
    for c in src_cells:
        if marker in c['source']:
            return c
    raise KeyError(marker)

cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md(r"""
# StreamPETR: chạy thử huấn luyện trên nuScenes-mini

**Mục đích:** kiểm tra toàn bộ pipeline huấn luyện bằng GPU miễn phí **trước khi thuê Vast**. nuScenes-mini quá nhỏ để ra mô hình tốt; ở đây chỉ kiểm tra:

1. Môi trường huấn luyện chạy được (fp16, attention thay flash, 1 GPU).
2. **Loss giảm** khi huấn luyện.
3. Checkpoint được lưu và **chạy tiếp được** (resume).
4. **Tốc độ mỗi bước và VRAM**, để ước lượng thời gian và chi phí trên Vast.
5. Code **nhiễu extrinsic khi huấn luyện** (chuẩn bị cho giai đoạn cải tiến) chạy đúng.

| Lần chạy | Khởi tạo | Nhiễu extrinsic | Số bước |
|---|---|---|---|
| **T1** | backbone tiền huấn luyện nuImages | không | 300 (200 + chạy tiếp 100) |
| **T2** | checkpoint StreamPETR chính thức | không | 300 |
| **T3** | checkpoint StreamPETR chính thức | yaw ±5°, 50% camera | 300 |

T2 và T3 cùng số bước, cùng dữ liệu, chỉ khác nhiễu: so mAP ở 0° và khi lệch 5° cho biết nhiễu có tác dụng hay không. **Chỉ là dấu hiệu sơ bộ**: tinh chỉnh trên 8 cảnh mini_train (mà checkpoint đã học) rồi đánh giá trên 2 cảnh val.

Bật **GPU T4** và **Internet**, rồi **Save Version → Save & Run All**. Thời gian ước tính khoảng 1–1,5 giờ.
""")
for marker in ["from pathlib import Path\nimport os, subprocess", "%%bash", "# Cài StreamPETR + mmdet3d", "# Tải nuScenes-mini"]:
    c = find(marker); cells.append(dict(c))
ev = find("def run_eval(")
src = ev['source'].split("base = run_eval('yaw_+0')")[0]
code(src + r"""
def eval_ckpt(tag, ckpt, ann_file=VAL_INFO):
    # run_eval dùng biến CKPT toàn cục; đổi tạm sang checkpoint vừa huấn luyện.
    global CKPT
    old, CKPT = CKPT, Path(ckpt)
    try:
        return run_eval(tag, ann_file)
    finally:
        CKPT = old

base = run_eval('goc_yaw_+0')  # kiểm tra môi trường: checkpoint gốc phải ra khoảng 44,7 mAP như trước
""")
pt = find("PATCHER.write_text")
code(pt['source'].split("results_A = {0: base}")[0] + "\nVAL_YAW5 = make_info(5)\nbase5 = run_eval('goc_yaw_+5', VAL_YAW5)\n")

md(r"""
## Chuẩn bị huấn luyện

- Tải backbone ResNet-50 tiền huấn luyện trên nuImages (T1 cần).
- Vá dataset: thêm **nhiễu yaw ngẫu nhiên** cho calibration camera **chỉ khi huấn luyện**, bật bằng biến môi trường `STREAMPETR_TRAIN_YAW_NOISE` (độ) và `STREAMPETR_TRAIN_NOISE_P` (xác suất mỗi camera bị nhiễu). Khi đánh giá không bao giờ có nhiễu.
- Tạo config chạy thử: 1 GPU, batch 1, lr chia theo tỉ lệ batch (4e-4 × 1/16), khởi động 50 bước, lưu checkpoint mỗi 100 bước, không đánh giá giữa chừng.
""")
code(r"""
NUIM = REPO/'ckpts'/'cascade_mask_rcnn_r50_fpn_coco-20e_20e_nuim_20201009_124951-40963960.pth'
if not NUIM.exists():
    run(f"wget -q -O '{NUIM}' https://download.openmmlab.com/mmdetection3d/v0.1.0_models/nuimages_semseg/cascade_mask_rcnn_r50_fpn_coco-20e_20e_nuim/cascade_mask_rcnn_r50_fpn_coco-20e_20e_nuim_20201009_124951-40963960.pth")
print('backbone nuImages:', NUIM.stat().st_size // 2**20, 'MB')

# --- Vá dataset: nhiễu yaw khi huấn luyện ---
import re
ds = REPO/'projects/mmdet3d_plugin/datasets/nuscenes_dataset.py'
s = ds.read_text()
if 'STREAMPETR_TRAIN_YAW_NOISE' not in s:
    m = re.search(r"\n(\s*)cam2lidar_r = cam_info\['sensor2lidar_rotation'\]\n", s)
    assert m, 'nuscenes_dataset.py đã đổi so với bản mình kiểm tra; cần xem lại.'
    ind = m.group(1)
    add = (f"\n{ind}cam2lidar_r = cam_info['sensor2lidar_rotation']\n"
           f"{ind}_d = float(os.environ.get('STREAMPETR_TRAIN_YAW_NOISE', '0'))\n"
           f"{ind}if _d > 0 and not self.test_mode and random.random() < float(os.environ.get('STREAMPETR_TRAIN_NOISE_P', '0.5')):\n"
           f"{ind}    _a = np.deg2rad(random.uniform(-_d, _d)); _c, _s = np.cos(_a), np.sin(_a)\n"
           f"{ind}    cam2lidar_r = np.array([[_c, -_s, 0.], [_s, _c, 0.], [0., 0., 1.]]) @ np.asarray(cam2lidar_r, dtype=np.float64)\n")
    s = s[:m.start()] + add + s[m.end():]
    if not re.search(r'^import os$', s, flags=re.M):
        s = 'import os\n' + s
    ds.write_text(s); print('Đã thêm nhiễu yaw khi huấn luyện vào nuscenes_dataset.py')

# --- Config chạy thử ---
def make_train_cfg(name, max_iters, lr, load_from=None, warmup=50):
    txt = (REPO/CFG_MINI).read_text()
    txt += f'''
# ===== chạy thử huấn luyện trên nuScenes-mini, 1 GPU =====
data['samples_per_gpu'] = 1
data['workers_per_gpu'] = 2
optimizer['lr'] = {lr}
lr_config['warmup_iters'] = {warmup}
runner = dict(type='IterBasedRunner', max_iters={max_iters})
checkpoint_config = dict(interval=100, max_keep_ckpts=5)
evaluation = dict(interval=10**9, pipeline=test_pipeline)
log_config = dict(interval=10, hooks=[dict(type='TextLoggerHook')])
load_from = {repr(str(load_from)) if load_from else None}
'''
    p = REPO/'projects/configs/StreamPETR'/f'{name}.py'
    p.write_text(txt)
    return str(p.relative_to(REPO))

TRAIN = OUT.parent/'huan_luyen_thu'; TRAIN.mkdir(parents=True, exist_ok=True)

def train(tag, cfg, noise_deg=0.0, noise_p=0.5, resume=None):
    wd = TRAIN/tag
    env = os.environ.copy()
    env['STREAMPETR_TRAIN_YAW_NOISE'] = str(noise_deg); env['STREAMPETR_TRAIN_NOISE_P'] = str(noise_p)
    env['PORT'] = str(29600 + int(time.time()) % 300)
    extra = f" --resume-from {resume}" if resume else ''
    t0 = time.time()
    run(f"bash tools/dist_train.sh {cfg} 1 --work-dir {wd}{extra}", cwd=REPO, env=env, log=wd.parent/f'{tag}_train.log' if wd.parent.exists() else None)
    print(f'{tag}: huấn luyện xong trong {(time.time()-t0)/60:.1f} phút')
    return wd
""")

md(r"""
## T1: huấn luyện từ backbone, rồi chạy tiếp từ checkpoint

Chạy 200 bước, sau đó **chạy tiếp** (resume) từ checkpoint bước 200 lên 300 bước, để chắc chắn khi máy Vast bị ngắt vẫn chạy tiếp được.
""")
code(r"""
cfg_t1a = make_train_cfg('thu_T1_200', max_iters=200, lr=4e-4/16)
wd1 = train('T1', cfg_t1a)
cfg_t1b = make_train_cfg('thu_T1_300', max_iters=300, lr=4e-4/16)
ck = wd1/'iter_200.pth'
assert ck.exists(), f'Không thấy {ck}'
train('T1', cfg_t1b, resume=ck)
print('Checkpoint T1:', sorted(p.name for p in wd1.glob('*.pth')))
""")

md(r"""
## T2 và T3: tinh chỉnh từ checkpoint chính thức, không nhiễu và có nhiễu

lr nhỏ hơn (1e-5), khởi động 20 bước. Sau đó đánh giá trên mini_val ở 0° và khi lệch yaw 5°.
""")
code(r"""
cfg_ft = make_train_cfg('thu_finetune_300', max_iters=300, lr=1e-5, load_from=CKPT, warmup=20)
wd2 = train('T2', cfg_ft, noise_deg=0)
wd3 = train('T3', cfg_ft, noise_deg=5, noise_p=0.5)

res = {}
for tag, wd in [('T2', wd2), ('T3', wd3)]:
    ck = wd/'iter_300.pth'
    res[tag] = {'0': eval_ckpt(f'{tag}_yaw_+0', ck), '5': eval_ckpt(f'{tag}_yaw_+5', ck, VAL_YAW5)}
ck1 = wd1/'iter_300.pth'
res['T1'] = {'0': eval_ckpt('T1_yaw_+0', ck1)}
""")

md(r"""
## Đọc log: loss, tốc độ, VRAM, và ước lượng cho Vast
""")
code(r"""
import json, glob
import matplotlib.pyplot as plt
import pandas as pd

def read_log(wd):
    rows = []
    for f in sorted(glob.glob(str(wd/'*.log.json'))):
        for line in open(f):
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get('mode') == 'train':
                rows.append(d)
    return pd.DataFrame(rows)

fig, ax = plt.subplots(1, 2, figsize=(13, 4))
summary = []
for tag, wd in [('T1', wd1), ('T2', wd2), ('T3', wd3)]:
    df = read_log(wd)
    if df.empty:
        print('Không đọc được log của', tag); continue
    ax[0].plot(df['iter'], df['loss'], label=tag)
    if 'memory' in df:
        ax[1].plot(df['iter'], df['memory'], label=tag)
    t_iter = df['time'].iloc[len(df)//3:].median() if 'time' in df else float('nan')
    summary.append({'Lần chạy': tag, 'loss đầu': round(df['loss'].iloc[:3].mean(), 3), 'loss cuối': round(df['loss'].iloc[-3:].mean(), 3),
                    'giây / bước (batch 1, T4)': round(t_iter, 3), 'VRAM lớn nhất (MB)': int(df['memory'].max()) if 'memory' in df else None})
ax[0].set_xlabel('Bước'); ax[0].set_ylabel('Loss tổng'); ax[0].legend(); ax[0].grid(alpha=.3)
ax[1].set_xlabel('Bước'); ax[1].set_ylabel('VRAM (MB)'); ax[1].legend(); ax[1].grid(alpha=.3)
fig.tight_layout(); fig.savefig(TRAIN/'loss_vram.png', dpi=120); plt.show()
sm = pd.DataFrame(summary); display(sm); sm.to_csv(TRAIN/'tom_tat_huan_luyen.csv', index=False)

ev = [{'Mô hình': 'Checkpoint gốc', 'mAP 0°': round(base['mAP'], 1), 'mAP 5°': round(base5['mAP'], 1), 'Còn lại ở 5°': f"{100*base5['mAP']/base['mAP']:.1f}%"}]
for tag in ['T2', 'T3']:
    a0, a5 = res[tag]['0']['mAP'], res[tag]['5']['mAP']
    ev.append({'Mô hình': f'{tag} ({"có" if tag == "T3" else "không"} nhiễu)', 'mAP 0°': round(a0, 1), 'mAP 5°': round(a5, 1), 'Còn lại ở 5°': f'{100*a5/max(a0,1e-6):.1f}%'})
ev.append({'Mô hình': 'T1 (300 bước từ backbone)', 'mAP 0°': round(res['T1']['0']['mAP'], 1), 'mAP 5°': None, 'Còn lại ở 5°': None})
evd = pd.DataFrame(ev); display(evd); evd.to_csv(TRAIN/'danh_gia_thu.csv', index=False)

# Ước lượng thời gian huấn luyện đầy đủ (60 epoch, 28130 mẫu, batch tổng 16 như tác giả)
if summary and summary[0]['giây / bước (batch 1, T4)'] == summary[0]['giây / bước (batch 1, T4)']:
    s1 = summary[0]['giây / bước (batch 1, T4)']
    samples = 28130 * 60
    t4_hours = samples * s1 / 3600
    print(f'Tổng số mẫu cần xử lý: {samples:,}')
    print(f'Một T4 (batch 1): khoảng {t4_hours:,.0f} giờ  -> không khả thi')
    for name, speedup, n in [('4 x RTX 4090', 3.0, 4), ('8 x RTX 4090', 3.0, 8), ('4 x A100', 4.0, 4)]:
        print(f'{name}: khoảng {t4_hours / (speedup * n):,.0f} giờ (giả sử mỗi GPU nhanh hơn T4 khoảng {speedup:g} lần — rất thô, cần đo thật)')
""")

md(r"""
## Lưu kết quả

Nén log, bảng và đồ thị (không kèm checkpoint vì quá nặng) thành `/kaggle/working/huan_luyen_thu.zip`. Tải về bằng tab **Output** sau khi Save Version chạy xong.
""")
code(r"""
import shutil
keep = OUT.parent/'huan_luyen_thu_nop'  # checkpoint (.pth) không được chép vào đây
if keep.exists(): shutil.rmtree(keep)
keep.mkdir()
for wd in [wd1, wd2, wd3]:
    d = keep/wd.name; d.mkdir()
    for f in list(wd.glob('*.log')) + list(wd.glob('*.log.json')) + list(wd.glob('*.py')):
        shutil.copy2(f, d/f.name)
for f in TRAIN.glob('*.*'):
    shutil.copy2(f, keep/f.name)
for t in ['goc_yaw_+0', 'goc_yaw_+5', 'T1_yaw_+0', 'T2_yaw_+0', 'T2_yaw_+5', 'T3_yaw_+0', 'T3_yaw_+5']:
    if (OUT/t).exists():
        shutil.copytree(OUT/t, keep/'danh_gia'/t, ignore=shutil.ignore_patterns('results_nusc.json'))
z = shutil.make_archive(str(OUT.parent/'huan_luyen_thu'), 'zip', root_dir=str(keep.parent), base_dir=keep.name)
print('Đã tạo', z, f'({os.path.getsize(z)/2**20:.1f} MB)')
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
      "language_info": {"name": "python"}, "kaggle": {"accelerator": "nvidiaTeslaT4", "isInternetEnabled": True}},
      "nbformat": 4, "nbformat_minor": 5}
for c in nb["cells"]:
    s = c["source"] if isinstance(c["source"], str) else ''.join(c["source"])
    lines = s.split("\n")
    c["source"] = [l + "\n" for l in lines[:-1]] + [lines[-1]]
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("written", sys.argv[1], len(cells), "cells")
