"""Metadata gọn của nuScenes cho bộ giám sát: chỉ các khung cần dùng (ego pose, calibration camera, thứ tự khung).

Vì sao cần: bảng sample_data.json của v1.0-trainval rất lớn (hàng triệu dòng). Đọc một lần trên máy Vast,
xuất ra file JSON nhỏ (vài MB) để chạy bộ giám sát ở bất cứ đâu, kể cả trên laptop.

    python meta_gon.py --dataroot /workspace/StreamPETR/data/nuscenes --version v1.0-trainval \
        --results ket_qua_val/goc/results_nusc.json --out ket_qua_val/meta_val.json

Tương thích Python 3.8 (môi trường của StreamPETR).
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import phat_hien_lech as P  # noqa: E402


def xuat(dataroot, version, tokens, path):
    """Đọc bảng nuScenes đầy đủ, giữ lại các khung trong `tokens`, ghi ra `path`."""
    meta = P.NuscMeta(dataroot, version)
    tokens = [t for t in tokens if t in meta.ego]
    out = {'version': version, 'khung': {}}
    for t in tokens:
        s = meta.sample[t]
        R, tr = meta.ego[t]
        out['khung'][t] = {
            'canh': meta.scene_name[s['scene_token']],
            'scene_token': s['scene_token'],
            'timestamp': s['timestamp'],
            'ts': meta.ts[t],
            'ego_R': np.round(R, 7).tolist(),
            'ego_t': np.round(tr, 4).tolist(),
            'cams': {ch: {'R': np.round(c['R'], 7).tolist(), 't': np.round(c['t'], 4).tolist(),
                          'K': np.round(c['K'], 3).tolist(), 'w': c['w'], 'h': c['h']}
                     for ch, c in meta.cams[t].items()},
        }
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f)
    return len(tokens)


def nap(path):
    """Tạo đối tượng có cùng giao diện với phat_hien_lech.NuscMeta từ file gọn."""
    d = json.load(open(path, encoding='utf-8'))
    m = object.__new__(P.NuscMeta)
    m.sample, m.scene_name, m.ego, m.ts, m.cams = {}, {}, {}, {}, {}
    for t, k in d['khung'].items():
        m.sample[t] = {'token': t, 'scene_token': k['scene_token'], 'timestamp': k['timestamp']}
        m.scene_name[k['scene_token']] = k['canh']
        m.ego[t] = (np.array(k['ego_R'], float), np.array(k['ego_t'], float))
        m.ts[t] = k['ts']
        m.cams[t] = {ch: dict(R=np.array(c['R'], float), t=np.array(c['t'], float), K=np.array(c['K'], float),
                              w=c['w'], h=c['h']) for ch, c in k['cams'].items()}
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--dataroot', required=True)
    ap.add_argument('--version', default='v1.0-trainval')
    ap.add_argument('--results', required=True, help='một file results_nusc.json: lấy danh sách khung từ đây')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    toks = list(json.load(open(a.results, encoding='utf-8'))['results'])
    n = xuat(a.dataroot, a.version, toks, a.out)
    print(f'Đã ghi {n}/{len(toks)} khung vào {a.out}')


if __name__ == '__main__':
    main()
