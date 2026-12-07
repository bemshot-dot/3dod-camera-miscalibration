#!/usr/bin/env bash
# Cài môi trường StreamPETR trên máy Vast — cùng phiên bản với notebook Kaggle đã chạy được.
# Dùng ảnh Docker có CUDA (ví dụ nvidia/cuda:11.3.1-cudnn8-devel-ubuntu20.04) và GPU đời Ampere
# (RTX 3090, A5000/A6000, A100). Xem HUONG_DAN_VAST.md về lý do không chọn RTX 4090.
#
# Chạy:  bash cai_dat.sh            (biến BASE mặc định /workspace)
set -euo pipefail
BASE=${BASE:-/workspace}
ENV=$BASE/env
REPO=$BASE/StreamPETR
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$BASE" && cd "$BASE"

echo "== GPU"; nvidia-smi --query-gpu=name,memory.total --format=csv
echo "== Ổ đĩa"; df -h "$BASE" | tail -1

# 1. micromamba + Python 3.8 + CUDA toolkit 11.3 (để biên dịch mmdet3d)
if [ ! -x "$BASE/bin/micromamba" ]; then
  apt-get update -qq && apt-get install -y -qq wget git bzip2 >/dev/null
  wget -qO- https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj bin/micromamba
fi
export MAMBA_ROOT_PREFIX=$BASE/mamba
if [ ! -x "$ENV/bin/python" ]; then
  "$BASE/bin/micromamba" create -y -q -p "$ENV" -c conda-forge python=3.8 pip
  "$BASE/bin/micromamba" install -y -q -p "$ENV" -c "nvidia/label/cuda-11.3.1" cuda-toolkit
fi
apt-get install -y -qq gcc-9 g++-9 >/dev/null || true
ln -sf /usr/bin/gcc-9 "$ENV/bin/gcc"; ln -sf /usr/bin/g++-9 "$ENV/bin/g++"
export PATH=$ENV/bin:$PATH CUDA_HOME=$ENV FORCE_CUDA=1 TORCH_CUDA_ARCH_LIST="8.0;8.6"
PIP=$ENV/bin/pip

# 2. Mã nguồn
[ -d "$REPO/.git" ] || git clone -q https://github.com/exiawsh/StreamPETR.git "$REPO"
[ -d "$REPO/mmdetection3d/.git" ] || git clone -q --branch v1.0.0rc6 https://github.com/open-mmlab/mmdetection3d.git "$REPO/mmdetection3d"

# 3. Thư viện (giống Kaggle)
$PIP install -q pip==24.0 setuptools==59.5.0 wheel ninja
$PIP install -q torch==1.10.2+cu113 torchvision==0.11.3+cu113 -f https://download.pytorch.org/whl/cu113/torch_stable.html
$PIP install -q mmcv-full==1.6.0 -f https://download.openmmlab.com/mmcv/dist/cu113/torch1.10.0/index.html
$PIP install -q mmdet==2.28.2 mmsegmentation==0.30.0 numpy==1.23.5 pandas==1.5.3 scipy==1.9.3 scikit-image==0.19.3 \
  nuscenes-devkit==1.1.9 opencv-python-headless==4.5.5.64 pyquaternion einops shapely==1.8.5 yapf==0.40.1
$PIP install -q fvcore==0.1.5.post20221221 ipython==8.12.3 pycocotools
$PIP install -q -e "$REPO/mmdetection3d"
$PIP uninstall -y -q opencv-python opencv-python-headless opencv-contrib-python opencv-contrib-python-headless || true
rm -rf "$ENV/lib/python3.8/site-packages/cv2"
$PIP install -q --no-deps opencv-python-headless==4.5.5.64

# 4. Vá mã nguồn (attention, công tắc bộ nhớ, nhiễu khi huấn luyện)
"$ENV/bin/python" "$HERE/va_streampetr.py" "$REPO"

# 5. Checkpoint và backbone
mkdir -p "$REPO/ckpts" && cd "$REPO/ckpts"
[ -f stream_petr_r50_flash_704_bs2_seq_428q_nui_60e.pth ] || wget -q https://github.com/exiawsh/storage/releases/download/v1.0/stream_petr_r50_flash_704_bs2_seq_428q_nui_60e.pth
[ -f cascade_mask_rcnn_r50_fpn_coco-20e_20e_nuim_20201009_124951-40963960.pth ] || wget -q https://download.openmmlab.com/mmdetection3d/v0.1.0_models/nuimages_semseg/cascade_mask_rcnn_r50_fpn_coco-20e_20e_nuim/cascade_mask_rcnn_r50_fpn_coco-20e_20e_nuim_20201009_124951-40963960.pth

# 6. Kiểm tra
cd "$REPO"
PYTHONPATH=$REPO "$ENV/bin/python" -c "import torch, mmcv, mmdet, mmdet3d; import projects.mmdet3d_plugin; \
from projects.mmdet3d_plugin.models.utils import attention as a; \
print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), torch.cuda.get_device_name(0)); \
print('mmcv', mmcv.__version__, 'mmdet3d', mmdet3d.__version__, '| HAS_FLASH_ATTN =', a.HAS_FLASH_ATTN)"
echo "== Xong. Bước tiếp: đặt nuScenes vào $REPO/data/nuscenes rồi tạo file info (xem HUONG_DAN_VAST.md)."
