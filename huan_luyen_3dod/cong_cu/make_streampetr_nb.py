import json, sys

cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md(r"""
# StreamPETR trên nuScenes-mini: độ bền khi lệch yaw camera

Notebook này chạy **StreamPETR (R50, 256×704, 428 truy vấn)** bằng checkpoint chính thức, rồi thử lệch yaw extrinsic 0°, 1°, 2°, 5°, cùng cách làm với BEVDepth để so sánh được.

**Trước khi chạy:** bật *Accelerator = GPU T4* và *Internet = On*. Chạy lần lượt từ trên xuống.

| Bước | Cell | Thời gian ước tính |
|---|---|---|
| 1 | Cấu hình, đường dẫn | vài giây |
| 2 | Môi trường Python 3.8 + CUDA 11.3 | 5–10 phút |
| 3 | Cài StreamPETR, mmdet3d 1.0.0rc6, vá flash-attention | 15–25 phút |
| 4 | Tải nuScenes-mini, tạo file info | 5 phút |
| 5 | Chạy 0° | 3–5 phút |
| 6 | Thí nghiệm A: lệch yaw 1°, 2°, 5° | 10–15 phút |
| 7 | Thí nghiệm B: tắt bộ nhớ thời gian | 10 phút |

**Khác với cấu hình gốc của tác giả:**
- Dùng PyTorch 1.10.2 + CUDA 11.3 (giống notebook BEVDepth, đã chạy được trên Kaggle) thay vì 1.9.0 + CUDA 11.1. Tác giả ghi là PyTorch ≥ 1.9 đều được.
- **Không cài flash-attention.** Phép attention được thay bằng bản PyTorch thường, giữ nguyên tên trọng số (`in_proj_weight`, `in_proj_bias`, `out_proj`), nên checkpoint vẫn nạp đúng. Kết quả có thể lệch rất nhỏ so với bản flash do khác độ chính xác số (fp32 thay vì fp16).
""")

code(r"""
from pathlib import Path
import os, subprocess, json, time, shutil, glob
BASE = Path('/kaggle/temp/streampetr') if Path('/kaggle').exists() else Path('/tmp/streampetr')
BASE.mkdir(parents=True, exist_ok=True)
ENV = BASE/'env'; REPO = BASE/'StreamPETR'; MMDET3D_DIR = REPO/'mmdetection3d'
DATA_ROOT = REPO/'data'/'nuscenes'
CKPT_NAME = 'stream_petr_r50_flash_704_bs2_seq_428q_nui_60e'
CKPT = REPO/'ckpts'/f'{CKPT_NAME}.pth'
CFG_SRC = f'projects/configs/StreamPETR/{CKPT_NAME}.py'
CFG_MINI = 'projects/configs/StreamPETR/stream_petr_r50_704_mini_noflash.py'
OUT = Path('/kaggle/working/streampetr_results') if Path('/kaggle').exists() else BASE/'results'
OUT.mkdir(parents=True, exist_ok=True)

for k, v in {'BASE': BASE, 'ENV': ENV, 'MAMBA_ROOT_PREFIX': BASE/'mamba', 'CUDA_HOME': ENV}.items():
    os.environ[k] = str(v)
os.environ['TORCH_CUDA_ARCH_LIST'] = '7.5'; os.environ['FORCE_CUDA'] = '1'
os.environ['CC'] = str(ENV/'bin/gcc'); os.environ['CXX'] = str(ENV/'bin/g++')
os.environ['PATH'] = str(ENV/'bin') + os.pathsep + os.environ['PATH']
os.environ['LD_LIBRARY_PATH'] = str(ENV/'lib') + os.pathsep + os.environ.get('LD_LIBRARY_PATH', '')
os.environ['CUDA_VISIBLE_DEVICES'] = '0'   # 1 GPU: giữ đúng thứ tự khung trong từng cảnh

def run(cmd, cwd=None, env=None, log=None):
    print('$', cmd)
    if log is None:
        r = subprocess.run(cmd, cwd=cwd, shell=True, text=True, capture_output=True, env=env)
        if r.stdout: print(r.stdout[-5000:])
        if r.returncode:
            print('STDERR:\n', r.stderr[-10000:]); raise RuntimeError(f'Command failed ({r.returncode}): {cmd}')
        if r.stderr: print(r.stderr[-3000:])
        return r
    with open(log, 'w') as f:
        r = subprocess.run(cmd, cwd=cwd, shell=True, text=True, stdout=f, stderr=subprocess.STDOUT, env=env)
    if r.returncode:
        print(Path(log).read_text()[-10000:]); raise RuntimeError(f'Command failed ({r.returncode}): {cmd}')
    return r

print(subprocess.run('nvidia-smi --query-gpu=name,memory.total --format=csv', shell=True, text=True, capture_output=True).stdout)
""")

code(r"""
%%bash
set -e
cd "$BASE"
if [ ! -x "$BASE/bin/micromamba" ]; then wget -qO- https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj bin/micromamba; fi
if [ ! -x "$ENV/bin/python" ]; then
 "$BASE/bin/micromamba" create -y -q -p "$ENV" -c conda-forge python=3.8 pip
 "$BASE/bin/micromamba" install -y -q -p "$ENV" -c "nvidia/label/cuda-11.3.1" cuda-toolkit
fi
apt-get -qq update
if apt-get -qq install -y gcc-9 g++-9 >/dev/null; then V=9; else apt-get -qq install -y gcc-10 g++-10 >/dev/null; V=10; fi
ln -sf /usr/bin/gcc-$V "$ENV/bin/gcc"; ln -sf /usr/bin/g++-$V "$ENV/bin/g++"
ln -sf /usr/bin/gcc-$V "$ENV/bin/cc"; ln -sf /usr/bin/g++-$V "$ENV/bin/c++"
"$ENV/bin/python" --version; "$ENV/bin/nvcc" --version | tail -n 2
""")

code(r"""
# Cài StreamPETR + mmdet3d 1.0.0rc6, rồi vá flash-attention và thêm công tắc tắt bộ nhớ.
if not (REPO/'.git').exists(): run(f"git clone -q https://github.com/exiawsh/StreamPETR.git '{REPO}'")
if not (MMDET3D_DIR/'.git').exists(): run(f"git clone -q --branch v1.0.0rc6 https://github.com/open-mmlab/mmdetection3d.git '{MMDET3D_DIR}'")
PIP = str(ENV/'bin/pip'); PYTHON = str(ENV/'bin/python')
run(f"{PIP} install -q pip==24.0 setuptools==59.5.0 wheel ninja")
run(f"{PIP} install -q torch==1.10.2+cu113 torchvision==0.11.3+cu113 -f https://download.pytorch.org/whl/cu113/torch_stable.html")
run(f"{PIP} install -q mmcv-full==1.6.0 -f https://download.openmmlab.com/mmcv/dist/cu113/torch1.10.0/index.html")
run(f"{PIP} install -q mmdet==2.28.2 mmsegmentation==0.30.0 numpy==1.23.5 pandas==1.5.3 scipy==1.9.3 scikit-image==0.19.3 "
    f"nuscenes-devkit==1.1.9 opencv-python-headless==4.5.5.64 pyquaternion einops shapely==1.8.5 yapf==0.40.1")
# Plugin của StreamPETR import mọi backbone (kể cả EVA-ViT cần fvcore), sampler import IPython, hàm test import pycocotools.
run(f"{PIP} install -q fvcore==0.1.5.post20221221 ipython==8.12.3 pycocotools")
run(f"{PIP} install -q -v -e '{MMDET3D_DIR}'", log=BASE/'mmdet3d_build.log')
# mmdet3d có thể kéo thêm nhiều bản OpenCV; chỉ giữ một bản headless.
run(f"{PIP} uninstall -y opencv-python opencv-python-headless opencv-contrib-python opencv-contrib-python-headless")
run(f"rm -rf {ENV}/lib/python3.8/site-packages/cv2")
run(f"{PIP} install -q --no-deps opencv-python-headless==4.5.5.64")

# --- Vá 1: thay flash-attention bằng attention PyTorch thường (giữ nguyên tên trọng số) ---
att = REPO/'projects/mmdet3d_plugin/models/utils/attention.py'
src = att.read_text()
old_imports = ("from flash_attn.flash_attn_interface import flash_attn_unpadded_kvpacked_func\n"
               "from flash_attn.bert_padding import unpad_input, pad_input, index_first_axis\n")
if 'HAS_FLASH_ATTN' not in src:
    assert old_imports in src, 'attention.py đã đổi so với bản mình kiểm tra; cần xem lại.'
    src = src.replace(old_imports,
        "try:\n"
        "    from flash_attn.flash_attn_interface import flash_attn_unpadded_kvpacked_func\n"
        "    from flash_attn.bert_padding import unpad_input, pad_input, index_first_axis\n"
        "    HAS_FLASH_ATTN = True\n"
        "except ImportError:\n"
        "    HAS_FLASH_ATTN = False\n")
    src += '''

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
    att.write_text(src)
    print('Đã vá attention.py')
left = run(f"grep -rnE '(import|from) flash_attn' {REPO}/projects --include=*.py | grep -v 'models/utils/attention.py' || true").stdout
if left.strip(): print('CHÚ Ý: còn chỗ khác import flash_attn:\n', left)

# --- Vá 2: công tắc STREAMPETR_NO_MEMORY=1 để ép mô hình "quên" ở mỗi khung (thí nghiệm B) ---
det = REPO/'projects/mmdet3d_plugin/models/detectors/petr3d.py'
s = det.read_text()
needle = "if img_metas[0]['scene_token'] != self.prev_scene_token:"
if 'STREAMPETR_NO_MEMORY' not in s:
    assert needle in s, 'petr3d.py đã đổi so với bản mình kiểm tra; cần xem lại.'
    s = s.replace(needle, "if os.environ.get('STREAMPETR_NO_MEMORY', '0') == '1' or img_metas[0]['scene_token'] != self.prev_scene_token:")
    s = 'import os\n' + s
    det.write_text(s); print('Đã thêm công tắc tắt bộ nhớ vào petr3d.py')

# --- Checkpoint ---
CKPT.parent.mkdir(parents=True, exist_ok=True)
if not CKPT.exists():
    run(f"wget -q -O '{CKPT}' https://github.com/exiawsh/storage/releases/download/v1.0/{CKPT_NAME}.pth")
run(f"{PYTHON} -c \"import torch,mmcv,mmdet,mmdet3d,einops; print(torch.__version__, torch.cuda.is_available(), mmcv.__version__, mmdet.__version__, mmdet3d.__version__)\"")
# Nạp thử toàn bộ plugin như tools/test.py sẽ làm: thiếu gói nào sẽ báo ngay ở đây thay vì lúc đánh giá.
run(f"PYTHONPATH='{REPO}' {PYTHON} -c \"import projects.mmdet3d_plugin as p; from projects.mmdet3d_plugin.models.utils import attention as a; print('Plugin OK, HAS_FLASH_ATTN =', a.HAS_FLASH_ATTN)\"", cwd=REPO)
""")

code(r"""
# Tải nuScenes-mini và tạo nuscenes2d_temporal_infos_{train,val}.pkl bằng script của StreamPETR.
archive = BASE/'v1.0-mini.tgz'
if not (DATA_ROOT/'v1.0-mini').is_dir():
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    run(f"wget -q -O '{archive}' https://www.nuscenes.org/data/v1.0-mini.tgz")
    run(f"tar -xzf '{archive}' -C '{DATA_ROOT}'")
    archive.unlink(missing_ok=True)
assert (DATA_ROOT/'v1.0-mini').is_dir(), f'Không thấy v1.0-mini trong {DATA_ROOT}'
run(f"{ENV}/bin/python tools/create_data_nusc.py --root-path ./data/nuscenes --out-dir ./data/nuscenes "
    f"--extra-tag nuscenes2d --version v1.0-mini", cwd=REPO, log=BASE/'create_data.log')
VAL_INFO = DATA_ROOT/'nuscenes2d_temporal_infos_val.pkl'
assert VAL_INFO.exists(), 'Chưa tạo được file info val, xem create_data.log'
run(f"{ENV}/bin/python -c \"import pickle; d=pickle.load(open('{VAL_INFO}','rb')); "
    f"print(d['metadata'], len(d['infos']), 'khung,', len(set(i['scene_token'] for i in d['infos'])), 'cảnh')\"")
""")

code(r"""
# Config cho mini: giống config gốc, chỉ giảm số worker cho Kaggle (4 CPU).
cfg_text = (REPO/CFG_SRC).read_text()
cfg_text += "\n# --- thêm cho Kaggle / nuScenes-mini ---\ndata['workers_per_gpu'] = 2\n"
(REPO/CFG_MINI).write_text(cfg_text)

CLASSES_PRESENT = ['car', 'truck', 'bus', 'pedestrian', 'motorcycle', 'bicycle', 'traffic_cone']

def run_eval(tag, ann_file=VAL_INFO, no_memory=False):
    # Chạy tools/dist_test.sh trên 1 GPU, trả về metrics_summary của nuScenes.
    out = OUT/tag; out.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env['STREAMPETR_NO_MEMORY'] = '1' if no_memory else '0'
    env['PORT'] = str(29500 + int(time.time()) % 1000)
    start = time.time()
    log = out/'test.log'
    run(f"bash tools/dist_test.sh {CFG_MINI} {CKPT} 1 --eval bbox --cfg-options data.test.ann_file={ann_file}",
        cwd=REPO, env=env, log=log)
    log_text = log.read_text()
    if 'missing keys' in log_text or 'unexpected key' in log_text:
        print('CHÚ Ý: checkpoint nạp chưa khớp hoàn toàn. Trích log:')
        for line in log_text.splitlines():
            if 'missing keys' in line or 'unexpected key' in line: print('  ', line[:300])
    found = [p for p in glob.glob(str(REPO/'test'/'**'/'metrics_summary.json'), recursive=True) if os.path.getmtime(p) > start]
    assert found, f'Không thấy metrics_summary.json mới, xem {log}'
    summary = Path(max(found, key=os.path.getmtime))
    shutil.copy2(summary, out/'metrics_summary.json')
    if (summary.parent/'results_nusc.json').exists(): shutil.copy2(summary.parent/'results_nusc.json', out/'results_nusc.json')
    elif (summary.parent.parent/'results_nusc.json').exists(): shutil.copy2(summary.parent.parent/'results_nusc.json', out/'results_nusc.json')
    m = json.load(open(summary))
    res = {'tag': tag, 'mAP': 100*m['mean_ap'], 'NDS': 100*m['nd_score'],
           'mAP_7': 100*sum(m['mean_dist_aps'][c] for c in CLASSES_PRESENT)/len(CLASSES_PRESENT),
           'AP': {c: round(100*v, 1) for c, v in m['mean_dist_aps'].items()},
           'mATE': m['tp_errors']['trans_err'], 'mAOE': m['tp_errors']['orient_err'], 'mAVE': m['tp_errors']['vel_err']}
    json.dump(res, open(out/'summary.json', 'w'), indent=1)
    print(f"{tag}: mAP {res['mAP']:.1f} | NDS {res['NDS']:.1f} | mAP 7 loại {res['mAP_7']:.1f} | mATE {res['mATE']:.3f} | thời gian {time.time()-start:.0f}s")
    return res

base = run_eval('yaw_+0')
print('AP theo loại:', base['AP'])
if base['mAP'] < 10:
    print('CẢNH BÁO: mAP quá thấp. Kiểm tra cảnh báo checkpoint ở trên và test.log trước khi chạy tiếp.')
""")

md(r"""
## Thí nghiệm A: lệch yaw cố định

StreamPETR tính `lidar2img` từ `cams[*]['sensor2lidar_rotation']` trong file info. Ma trận này theo quy ước cột: `p_lidar = R · p_cam + t`. Để camera "quay trái/phải" một góc θ quanh trục đứng, ta thay `R` bằng `Rz(θ) · R` và **giữ nguyên** translation và ego pose. Cách này tương đương cách làm với BEVDepth (nhân yaw vào rotation `sensor → ego`), vì trục z của LiDAR trùng trục đứng của xe.

Script vá chạy bằng Python của môi trường riêng, để file pkl đọc được bằng đúng phiên bản NumPy đó. Tham số `start`/`end` (chỉ số khung trong từng cảnh) để dành cho thí nghiệm C và D về sau.
""")

code(r"""
PATCHER = BASE/'patch_yaw.py'
PATCHER.write_text(r'''import pickle, sys
from collections import defaultdict
import numpy as np
src, dst, deg = sys.argv[1], sys.argv[2], float(sys.argv[3])
start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
end = int(sys.argv[5]) if len(sys.argv) > 5 else 10**9
only = set(sys.argv[6].split(',')) if len(sys.argv) > 6 and sys.argv[6] != 'all' else None  # chỉ lệch các camera này
axis = sys.argv[7] if len(sys.argv) > 7 else 'yaw'  # yaw (trục đứng), pitch (trục ngang của xe), roll (trục dọc của xe)
with open(src, 'rb') as f: data = pickle.load(f)
infos = data['infos']
by_scene = defaultdict(list)
for i, inf in enumerate(infos): by_scene[inf['scene_token']].append(i)
pos = {}
for ids in by_scene.values():
    ids.sort(key=lambda i: infos[i]['timestamp'])
    for k, i in enumerate(ids): pos[i] = k
th = np.deg2rad(deg); c, s = np.cos(th), np.sin(th)
# Phép xoay trong HỆ TOẠ ĐỘ XE (x trước, y trái, z lên); hệ LiDAR của nuScenes xoay khoảng 90° so với xe nên phải đổi hệ.
R_ego = {'yaw':   np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]]),
         'pitch': np.array([[c, 0., s], [0., 1., 0.], [-s, 0., c]]),
         'roll':  np.array([[1., 0., 0.], [0., c, -s], [0., s, c]])}[axis]
def qmat(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
n = 0
for i, inf in enumerate(infos):
    if not (start <= pos[i] < end): continue
    L = qmat(inf['lidar2ego_rotation'])          # LiDAR -> xe
    R_lidar = L.T @ R_ego @ L                     # cùng phép xoay, viết trong hệ LiDAR
    for cam, ci in inf['cams'].items():
        if only is not None and cam not in only: continue
        ci['sensor2lidar_rotation'] = R_lidar @ np.asarray(ci['sensor2lidar_rotation'], dtype=np.float64)  # gán mảng mới, không sửa tại chỗ
    n += 1
with open(dst, 'wb') as f: pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
print(f'{axis} {deg:+.1f} deg, camera: {sorted(only) if only else "tat ca"}: da sua {n}/{len(infos)} khung')
''')

def make_info(deg, start=0, end=10**9, name=None, cams='all', src=None, axis='yaw'):
    dst = DATA_ROOT/(name or f'val_{axis}_{deg:+g}.pkl')
    run(f"{ENV}/bin/python {PATCHER} {src or VAL_INFO} {dst} {deg} {start} {end} {cams} {axis}")
    return dst

results_A = {0: base}
for deg in [1, 2, 5]:
    results_A[deg] = run_eval(f'yaw_{deg:+d}', make_info(deg))
""")

code(r"""
# So sánh với các mô hình đã chạy trước (số lấy từ Bao_cao_so_sanh_BEV.md).
import pandas as pd
others = {
    'BEVDepth (mAP)':           {0: 30.7, 1: 29.9, 2: 27.0, 5: 19.0},
    'BEVFusion camera (mAP)':   {0: 33.4, 1: 31.2, 2: 28.2, 5: 19.5},
    'BEVFusion C+L (mAP)':      {0: 58.2, 1: 57.3, 2: 55.3, 5: 52.7},
    'Simple-BEV (IoU)':         {0: 39.2, 1: 35.9, 2: 31.3, 5: 19.5},
}
rows = []
for deg in [0, 1, 2, 5]:
    r = results_A[deg]
    row = {'yaw': f'{deg:+d}°', 'StreamPETR mAP': round(r['mAP'], 1), 'StreamPETR NDS': round(r['NDS'], 1),
           'StreamPETR còn lại': f"{100*r['mAP']/results_A[0]['mAP']:.1f}%"}
    for name, v in others.items():
        row[name.split(' (')[0] + ' còn lại'] = f"{100*v[deg]/v[0]:.1f}%"
    rows.append(row)
table_A = pd.DataFrame(rows)
display(table_A)
table_A.to_csv(OUT/'thi_nghiem_A_yaw.csv', index=False)
""")

md(r"""
## Thí nghiệm B: tắt bộ nhớ thời gian

Đặt `STREAMPETR_NO_MEMORY=1` để mô hình reset hàng đợi truy vấn ở **mọi khung**, như thể khung nào cũng là khung đầu cảnh. So với thí nghiệm A sẽ thấy bộ nhớ giúp hay hại khi camera lệch.

Lưu ý: checkpoint được huấn luyện **có** bộ nhớ, nên tắt đi thì điểm ở 0° cũng sẽ giảm. Hãy so **tỉ lệ còn lại** giữa 0° và 5° của từng chế độ, không so điểm tuyệt đối.
""")

code(r"""
results_B = {}
for deg in [0, 5]:
    ann = VAL_INFO if deg == 0 else DATA_ROOT/f'val_yaw_{deg:+g}.pkl'
    results_B[deg] = run_eval(f'nomem_yaw_{deg:+d}', ann, no_memory=True)
rows = []
for mode, R in [('Có bộ nhớ', results_A), ('Tắt bộ nhớ', results_B)]:
    rows.append({'Chế độ': mode, 'mAP 0°': round(R[0]['mAP'], 1), 'mAP 5°': round(R[5]['mAP'], 1),
                 'NDS 0°': round(R[0]['NDS'], 1), 'NDS 5°': round(R[5]['NDS'], 1),
                 'mAP còn lại ở 5°': f"{100*R[5]['mAP']/R[0]['mAP']:.1f}%"})
table_B = pd.DataFrame(rows); display(table_B)
table_B.to_csv(OUT/'thi_nghiem_B_bo_nho.csv', index=False)
json.dump({'A': {str(k): v for k, v in results_A.items()}, 'B': {str(k): v for k, v in results_B.items()}},
          open(OUT/'streampetr_all_results.json', 'w'), indent=1)
print('Đã lưu kết quả vào', OUT)
""")

md(r"""
## Thí nghiệm C và D: lệch giữa chuỗi

Câu hỏi: bộ nhớ có **kéo kết quả về đúng** khi nó đang giữ thông tin đúng không?

| Thí nghiệm | Khung bị lệch 5° (trong mỗi cảnh) | Ý nghĩa |
|---|---|---|
| Gốc | không khung nào | Mốc so sánh |
| Hằng 5° | mọi khung | Bộ nhớ sai từ đầu (đã chạy ở A, B) |
| **C, lệch đột ngột** | từ khung 20 trở đi | Lúc mới lệch, bộ nhớ vẫn chứa vị trí đúng; sau đó bị thay dần bằng vị trí sai |
| **D, lệch tạm thời** | chỉ khung 15–19 | Bộ nhớ đúng "giằng co" với quan sát sai trong 5 khung, rồi camera trở lại đúng |

Mỗi thí nghiệm chạy cả **có bộ nhớ** và **tắt bộ nhớ**. mAP trên cả tập không cho thấy diễn biến theo thời gian, nên phần phân tích tính **theo từng khung**:

- **Recall @1 m:** trong các vật thật, bao nhiêu phần trăm có một dự đoán cùng loại (điểm tin cậy ≥ 0,3) với tâm cách dưới 1 m. Ngưỡng 1 m nhạy với lệch yaw (mẩu toán 1: vật ở 40 m lệch 1,4 m khi yaw lệch 2°).
- **Sai số tâm:** khoảng cách trung bình giữa tâm dự đoán và tâm thật, với các cặp khớp trong 4 m.
- Chia **gần / xa** theo khoảng cách vật thật tới xe, mốc 30 m.

Nhãn được lọc theo đúng quy tắc của nuScenes (`filter_eval_boxes`: giới hạn khoảng cách theo loại vật, bỏ vật không có điểm LiDAR).

**Kiểm tra nhanh tính đúng đắn:** khi **tắt bộ nhớ**, mỗi khung được xử lý độc lập. Vì vậy ở khung 15–19, D tắt bộ nhớ phải **trùng khớp** với "hằng 5°" tắt bộ nhớ. Notebook in ra phép so này.
""")

code(r"""
# Chạy các lần đánh giá cần cho C/D. Lần nào đã có kết quả (từ A, B) thì bỏ qua.
make_info(5, start=20, name='val_yaw_5_from20.pkl')
make_info(5, start=15, end=20, name='val_yaw_5_15to20.pkl')
RUNS = {  # tag: (file info, tắt bộ nhớ?)
    'yaw_+0':            (VAL_INFO, False),
    'yaw_+5':            (DATA_ROOT/'val_yaw_+5.pkl', False),
    'C_from20':          (DATA_ROOT/'val_yaw_5_from20.pkl', False),
    'D_15to20':          (DATA_ROOT/'val_yaw_5_15to20.pkl', False),
    'nomem_yaw_+0':      (VAL_INFO, True),
    'nomem_yaw_+5':      (DATA_ROOT/'val_yaw_+5.pkl', True),
    'nomem_C_from20':    (DATA_ROOT/'val_yaw_5_from20.pkl', True),
    'nomem_D_15to20':    (DATA_ROOT/'val_yaw_5_15to20.pkl', True),
}
if not (DATA_ROOT/'val_yaw_+5.pkl').exists(): make_info(5)
for tag, (ann, nomem) in RUNS.items():
    if (OUT/tag/'results_nusc.json').exists():
        print('đã có', tag); continue
    run_eval(tag, ann, no_memory=nomem)
missing = [t for t in RUNS if not (OUT/t/'results_nusc.json').exists()]
assert not missing, f'Thiếu results_nusc.json cho {missing}; xem test.log trong {OUT}'
""")

code(r"""
# Phân tích theo từng khung bằng nuscenes-devkit (chạy trong môi trường Python 3.8).
ANALYZER = BASE/'per_frame_analysis.py'
ANALYZER.write_text(r'''import json, sys
from collections import defaultdict
import numpy as np
from nuscenes import NuScenes
from nuscenes.eval.common.config import config_factory
from nuscenes.eval.common.loaders import load_prediction, load_gt, add_center_dist, filter_eval_boxes
from nuscenes.eval.detection.data_classes import DetectionBox

dataroot, out_path = sys.argv[1], sys.argv[2]
runs = [a.split('=', 1) for a in sys.argv[3:]]
SCORE_THR, NEAR = 0.3, 30.0
cfg = config_factory('detection_cvpr_2019')
nusc = NuScenes('v1.0-mini', dataroot=dataroot, verbose=False)
gt = load_gt(nusc, 'mini_val', DetectionBox, verbose=False)
gt = add_center_dist(nusc, gt)
gt = filter_eval_boxes(nusc, gt, cfg.class_range, verbose=False)

# Thứ tự khung trong từng cảnh, theo thời gian.
by_scene = defaultdict(list)
for tok in gt.sample_tokens:
    s = nusc.get('sample', tok)
    by_scene[s['scene_token']].append((s['timestamp'], tok))
order = {}
for sc, lst in by_scene.items():
    name = nusc.get('scene', sc)['name']
    for k, (_, tok) in enumerate(sorted(lst)):
        order[tok] = (name, k)

def match(gts, preds, thr):
    # Ghép tham lam theo điểm tin cậy giảm dần: mỗi vật thật ghép tối đa một dự đoán cùng loại,
    # khoảng cách tâm trên mặt đất nhỏ hơn thr (giống cách nuScenes ghép khi tính AP).
    used, pairs = set(), []
    for p in sorted(preds, key=lambda b: -b.detection_score):
        best, bd = None, thr
        for j, g in enumerate(gts):
            if j in used or g.detection_name != p.detection_name:
                continue
            d = float(np.hypot(g.translation[0] - p.translation[0], g.translation[1] - p.translation[1]))
            if d < bd:
                best, bd = j, d
        if best is not None:
            used.add(best); pairs.append((best, bd))
    return pairs

result = {}
for tag, path in runs:
    pred, _ = load_prediction(path, cfg.max_boxes_per_sample, DetectionBox, verbose=False)
    pred = add_center_dist(nusc, pred)
    pred = filter_eval_boxes(nusc, pred, cfg.class_range, verbose=False)
    rows = []
    for tok in gt.sample_tokens:
        gts = gt[tok]
        ps = [p for p in pred[tok] if p.detection_score >= SCORE_THR]
        near = [bool(g.ego_dist < NEAR) for g in gts]  # bool thường (không phải numpy.bool_) để ghi được JSON
        m1, m4 = match(gts, ps, 1.0), match(gts, ps, 4.0)
        scene, idx = order[tok]
        rows.append(dict(scene=scene, idx=idx, n_gt=len(gts), n_near=sum(near), n_far=len(gts) - sum(near),
                         hit1=len(m1), hit1_near=sum(1 for j, _ in m1 if near[j]),
                         hit1_far=sum(1 for j, _ in m1 if not near[j]),
                         hit4=len(m4), err_sum=sum(d for _, d in m4)))
    result[tag] = rows
    print(tag, 'xong:', len(rows), 'khung')
with open(out_path, 'w') as f:
    json.dump(result, f)
''')
ANALYSIS_JSON = OUT/'per_frame.json'
args = ' '.join(f"{t}={OUT/t/'results_nusc.json'}" for t in RUNS)
run(f"{ENV}/bin/python {ANALYZER} {DATA_ROOT} {ANALYSIS_JSON} {args}", cwd=REPO)
""")

code(r"""
# Đồ thị theo thời gian và bảng tóm tắt.
import json
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
R = {t: pd.DataFrame(v) for t, v in json.load(open(ANALYSIS_JSON)).items()}
print('Số khung mỗi cảnh:', R['yaw_+0'].groupby('scene').idx.max().add(1).to_dict())

def curve(tag, num, den):
    g = R[tag].groupby('idx')[[num, den]].sum()
    return g.index.values, (g[num] / g[den].where(g[den] > 0)).values
def window(tag, lo, hi, num='hit1', den='n_gt'):
    w = R[tag][(R[tag].idx >= lo) & (R[tag].idx < hi)]
    return w[num].sum() / max(w[den].sum(), 1)

styles = {'': ('Gốc', '#444', '-'), 'yaw_+5': ('Hằng 5°', '#c2416b', '-'),
          'C_from20': ('C: lệch từ khung 20', '#2a7de1', '--'), 'D_15to20': ('D: lệch khung 15–19', '#3aa66b', '-.')}
fig, axes = plt.subplots(2, 2, figsize=(15, 8), sharex=True)
for row, prefix in enumerate(['', 'nomem_']):
    for key, (label, color, ls) in styles.items():
        tag = prefix + (key or 'yaw_+0')
        x, y = curve(tag, 'hit1', 'n_gt'); axes[row, 0].plot(x, 100 * y, ls, color=color, label=label, marker='o', ms=3)
        x, y = curve(tag, 'err_sum', 'hit4'); axes[row, 1].plot(x, y, ls, color=color, label=label, marker='o', ms=3)
    mode = 'CÓ bộ nhớ' if not prefix else 'TẮT bộ nhớ'
    axes[row, 0].set_ylabel(f'{mode}\nRecall @1 m (%)'); axes[row, 1].set_ylabel(f'{mode}\nSai số tâm (m)')
    for ax in axes[row]:
        ax.axvspan(15, 19.5, color='#3aa66b', alpha=0.08); ax.axvline(19.5, color='#2a7de1', lw=0.8, alpha=0.5)
        ax.grid(alpha=0.3)
for ax in axes[1]: ax.set_xlabel('Khung thứ (trong cảnh, trung bình 2 cảnh)')
axes[0, 0].legend(loc='lower left', fontsize=9)
fig.suptitle('StreamPETR: lệch yaw 5° giữa chuỗi (vùng xanh: khung 15–19 của D; vạch xanh dương: C bắt đầu lệch)')
fig.tight_layout(); fig.savefig(OUT/'thi_nghiem_CD_theo_khung.png', dpi=130); plt.show()

rows = []
for prefix, mode in [('', 'Có bộ nhớ'), ('nomem_', 'Tắt bộ nhớ')]:
    b = lambda lo, hi: window(prefix + 'yaw_+0', lo, hi)
    rows.append({'Chế độ': mode,
        'Gốc, khung 15–19': round(100 * b(15, 20), 1),
        'Hằng 5°, khung 15–19': round(100 * window(prefix + 'yaw_+5', 15, 20), 1),
        'D, khung 15–19 (đang lệch)': round(100 * window(prefix + 'D_15to20', 15, 20), 1),
        'D, khung 20–24 (vừa hết lệch)': round(100 * window(prefix + 'D_15to20', 20, 25), 1),
        'Gốc, khung 20–24': round(100 * b(20, 25), 1),
        'C, khung 20–24 (mới lệch)': round(100 * window(prefix + 'C_from20', 20, 25), 1),
        'C, khung 30 trở đi': round(100 * window(prefix + 'C_from20', 30, 999), 1),
        'Hằng 5°, khung 30 trở đi': round(100 * window(prefix + 'yaw_+5', 30, 999), 1)})
table_CD = pd.DataFrame(rows).set_index('Chế độ').T
print('Recall @1 m (%) theo từng đoạn khung:'); display(table_CD)
table_CD.to_csv(OUT/'thi_nghiem_CD_recall.csv')

# Kiểm tra: tắt bộ nhớ thì D ở khung 15–19 phải trùng "hằng 5°" ở cùng khung.
a = R['nomem_D_15to20'].query('15 <= idx < 20')[['hit1', 'hit4']].sum().values
c = R['nomem_yaw_+5'].query('15 <= idx < 20')[['hit1', 'hit4']].sum().values
print('Kiểm tra (tắt bộ nhớ, khung 15–19) D =', a, '| hằng 5° =', c, '->', 'KHỚP' if (a == c).all() else 'KHÁC, cần xem lại')

# Gần / xa: lệch hằng 5° hại vật xa nhiều hơn (mẩu toán 1: lệch ≈ r·sinθ).
nf = []
for tag, name in [('yaw_+0', 'Gốc'), ('yaw_+5', 'Hằng 5°')]:
    d = R[tag]
    nf.append({'Trường hợp': name, 'Recall gần (<30 m)': round(100 * d.hit1_near.sum() / d.n_near.sum(), 1),
               'Recall xa (≥30 m)': round(100 * d.hit1_far.sum() / max(d.n_far.sum(), 1), 1),
               'Số vật gần / xa': f"{d.n_near.sum()} / {d.n_far.sum()}"})
table_nf = pd.DataFrame(nf); display(table_nf); table_nf.to_csv(OUT/'gan_xa_recall.csv', index=False)
print('Đã lưu đồ thị và bảng vào', OUT)
""")

md(r"""
### Cách đọc kết quả

- **Bộ nhớ giúp ở D nếu:** ở khung 15–19, *D có bộ nhớ* cao hơn rõ *hằng 5° có bộ nhớ*. Khi đó bộ nhớ đúng từ trước đã kéo kết quả lên. Ở chế độ tắt bộ nhớ, hai cột này phải bằng nhau (dòng kiểm tra ở trên).
- **Lỗi có bị bộ nhớ mang đi tiếp không:** ở khung 20–24 (camera đã đúng lại), so *D* với *gốc*. Nếu D có bộ nhớ thấp hơn gốc trong vài khung rồi mới hồi lại, nghĩa là bộ nhớ mang theo vị trí sai thêm vài khung.
- **C:** ngay sau khung 20, *C có bộ nhớ* có tụt chậm hơn *C tắt bộ nhớ* không; và từ khung 30 trở đi, C có tiến về mức *hằng 5°* không (bộ nhớ đã bị thay hết bằng vị trí sai).
- **Lưu ý:** mỗi đoạn khung chỉ có khoảng 5 khung × 2 cảnh, nên chênh lệch vài điểm phần trăm có thể là nhiễu. Hãy nhìn xu hướng trên đồ thị cùng với bảng.
""")

md(r"""
## Nghiên cứu khả thi: các lần chạy thêm

Mục tiêu: kiểm tra xem có **phát hiện được camera vừa bị lệch** chỉ từ đầu ra của mô hình không. Phần phân tích tín hiệu làm sau, ngoài notebook, từ các file `results_nusc.json`. Ở đây chỉ chạy mô hình để có dự đoán:

| Tag | Lệch | Camera bị lệch | Mục đích |
|---|---|---|---|
| `C1_from20`, `C2_from20` | 1°, 2° từ khung 20 | cả 6 | Góc nhỏ nhất phát hiện được |
| `Cfront5_from20`, `Cfront2_from20` | 5°, 2° từ khung 20 | chỉ CAM_FRONT | Có xác định được **camera nào** lệch không |
| `train_base` | không lệch | – | 8 cảnh mini_train, để đo **tỉ lệ báo nhầm** |

`train_base` chạy ở chế độ `--format-only` (chỉ xuất dự đoán, không chấm điểm), vì bộ chấm của nuScenes chỉ nhận đúng tập `mini_val`. Lưu ý: checkpoint đã được huấn luyện trên các cảnh này, nên dự đoán ở đây tốt hơn thực tế và tỉ lệ báo nhầm đo được sẽ hơi lạc quan.

Mỗi lần chạy khoảng 1 phút; `train_base` (khoảng 320 khung) khoảng 3–4 phút.
""")

code(r"""
def run_predict(tag, ann_file, no_memory=False):
    # Chỉ xuất dự đoán (--format-only), dùng cho tập không phải mini_val.
    out = OUT/tag; out.mkdir(parents=True, exist_ok=True)
    if (out/'results_nusc.json').exists():
        print('đã có', tag); return
    env = os.environ.copy()
    env['STREAMPETR_NO_MEMORY'] = '1' if no_memory else '0'
    env['PORT'] = str(29500 + int(time.time()) % 1000)
    start = time.time()
    run(f"bash tools/dist_test.sh {CFG_MINI} {CKPT} 1 --format-only --cfg-options data.test.ann_file={ann_file}",
        cwd=REPO, env=env, log=out/'test.log')
    found = [p for p in glob.glob(str(REPO/'test'/'**'/'results_nusc.json'), recursive=True) if os.path.getmtime(p) > start]
    assert found, f'Không thấy results_nusc.json mới, xem {out}/test.log'
    shutil.copy2(max(found, key=os.path.getmtime), out/'results_nusc.json')
    print(f'{tag}: xong trong {time.time()-start:.0f}s')

FEAS = {  # tag: tham số make_info
    'C1_from20':      dict(deg=1, start=20, name='val_yaw_1_from20.pkl'),
    'C2_from20':      dict(deg=2, start=20, name='val_yaw_2_from20.pkl'),
    'Cfront5_from20': dict(deg=5, start=20, name='val_yaw_5_from20_front.pkl', cams='CAM_FRONT'),
    'Cfront2_from20': dict(deg=2, start=20, name='val_yaw_2_from20_front.pkl', cams='CAM_FRONT'),
}
for tag, kw in FEAS.items():
    if (OUT/tag/'results_nusc.json').exists():
        print('đã có', tag); continue
    run_eval(tag, make_info(**kw))

TRAIN_INFO = DATA_ROOT/'nuscenes2d_temporal_infos_train.pkl'
assert TRAIN_INFO.exists(), 'Thiếu file info mini_train (tạo ở cell dữ liệu).'
run_predict('train_base', TRAIN_INFO)
""")

md(r"""
## Mở rộng: lệch pitch và roll

Trước đây mới thử **yaw** (camera quay trái/phải). Ở đây thử thêm:
- **pitch**: camera chúi lên/xuống (xoay quanh trục ngang của xe);
- **roll**: camera nghiêng (xoay quanh trục dọc của xe).

Phép xoay được viết trong hệ toạ độ của xe rồi đổi sang hệ LiDAR, vì hệ LiDAR của nuScenes lệch khoảng 90° so với xe. Mỗi lần chạy khoảng 1 phút, có chấm mAP như thí nghiệm A.
""")

code(r"""
EXTRA = {  # tag: tham số make_info
    'pitch_+2':      dict(deg=2, axis='pitch', name='val_pitch_+2.pkl'),
    'pitch_+5':      dict(deg=5, axis='pitch', name='val_pitch_+5.pkl'),
    'roll_+2':       dict(deg=2, axis='roll',  name='val_roll_+2.pkl'),
    'roll_+5':       dict(deg=5, axis='roll',  name='val_roll_+5.pkl'),
    'pitch5_from20': dict(deg=5, axis='pitch', start=20, name='val_pitch_5_from20.pkl'),
}
res_extra = {}
for tag, kw in EXTRA.items():
    if (OUT/tag/'results_nusc.json').exists():
        print('đã có', tag); continue
    res_extra[tag] = run_eval(tag, make_info(**kw))
import pandas as pd
rows = [{'Lần chạy': t, 'mAP': round(r['mAP'], 1), 'NDS': round(r['NDS'], 1), 'mATE': round(r['mATE'], 3),
         'mAP còn lại': f"{100 * r['mAP'] / base['mAP']:.1f}%"} for t, r in res_extra.items()]
if rows:
    display(pd.DataFrame(rows))
""")

md(r"""
## Lưu kết quả về máy

Cell dưới nén toàn bộ thư mục kết quả thành **`/kaggle/working/streampetr_results.zip`** (dự đoán từng khung, metric, log, đồ thị, bảng CSV).

**Cách lấy file về (quan trọng):** thư mục `/kaggle/working` **mất khi phiên Kaggle tắt**. Chọn một trong hai cách:
1. **Khuyên dùng:** bấm **Save Version → Save & Run All (Commit)**. Chạy xong, vào trang notebook, tab **Output**, tải `streampetr_results.zip`. File được giữ lâu dài.
2. Nếu đang chạy trực tiếp: trước khi tắt phiên, mở bảng **Output** (`/kaggle/working`) ở cột bên phải, bấm vào `streampetr_results.zip` rồi chọn **Download**.

Tải về rồi giải nén vào `D:\3DOD\StreamPETR\streampetr_results\`.
""")

code(r"""
import shutil
zip_path = shutil.make_archive(str(OUT.parent/'streampetr_results'), 'zip', root_dir=str(OUT.parent), base_dir=OUT.name)
size_mb = os.path.getsize(zip_path) / 2**20
tags = sorted(p.parent.name for p in OUT.glob('*/results_nusc.json'))
print(f'Đã tạo {zip_path} ({size_mb:.1f} MB)')
print(f'Gồm dự đoán của {len(tags)} lần chạy:', ', '.join(tags))
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
      "language_info": {"name": "python"}, "kaggle": {"accelerator": "nvidiaTeslaT4", "isInternetEnabled": True}},
      "nbformat": 4, "nbformat_minor": 5}
for c in nb["cells"]:
    src = c["source"]; lines = src.split("\n")
    c["source"] = [l + "\n" for l in lines[:-1]] + [lines[-1]]
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("written", sys.argv[1], len(cells), "cells")
