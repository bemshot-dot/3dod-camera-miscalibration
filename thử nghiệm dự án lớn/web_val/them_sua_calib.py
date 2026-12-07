"""Thêm hai lần chạy vào data.json của demo (chạy trên laptop, không cần nuScenes trainval):
  co_san_5      lệch 5° từ đầu cảnh (nếu cảnh chưa có)
  co_san_5_sua  cùng độ lệch, sau khi ước lượng θ̂ bằng H2 và xoay ngược ma trận camera

Toạ độ demo = toạ độ thế giới trừ vị trí ego (LiDAR) ở khung đầu; lấy từ meta_val.json.

    python them_sua_calib.py
"""
import gzip
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'val_day_du'))
sys.path.insert(0, str(ROOT))
import meta_gon  # noqa: E402

SCORE = 0.3
yaw_of = lambda q: math.atan2(2 * (q[0] * q[3] + q[1] * q[2]), 1 - 2 * (q[2] ** 2 + q[3] ** 2))
r2 = lambda x: round(float(x), 2)


def doc(p):
    op = gzip.open if str(p).endswith('.gz') else open
    with op(p, 'rt', encoding='utf-8') as f:
        return json.load(f)['results']


def main():
    D = json.load(open(HERE / 'data.json', encoding='utf-8'))
    meta = meta_gon.nap(ROOT / 'val_day_du/ket_qua_vast/goi/ket_qua_val/meta_val.json')
    src = {
        'co_san_5': (ROOT / 'val_day_du/ket_qua_vast/co_san_5/results_nusc.json.gz', ROOT / 'val_day_du/ket_qua_vast/co_san_5/kich_ban.json',
                     'Lệch 5° từ đầu cảnh'),
        'co_san_5_sua': (ROOT / 'val_day_du/sua_calib/ket_qua/ket_qua_sua/co_san_5_sua/results_nusc.json',
                         ROOT / 'val_day_du/sua_calib/ket_qua/ket_qua_sua/co_san_5_sua/kich_ban.json', 'Lệch 5° → đã sửa calib'),
    }
    preds = {t: doc(p) for t, (p, _, _) in src.items()}
    truth = {t: json.load(open(k, encoding='utf-8')) for t, (_, k, _) in src.items()}
    scenes = meta.scenes({t: 1 for t in meta.ego})
    for sc, S in D['scenes'].items():
        toks = scenes[sc]
        assert len(toks) == len(S['frames']), sc
        ox, oy = meta.ego[toks[0]][1][:2]
        assert abs(meta.ego[toks[-1]][1][0] - ox - S['frames'][-1]['ego'][0]) < .05  # khớp toạ độ demo
        for tg, (_, _, nhan) in src.items():
            if tg in S['runs'] and tg == 'co_san_5':
                continue  # đã có (kèm kết quả giám sát)
            tr = truth[tg]['canh'].get(sc)
            if tr is not None and tg.endswith('_sua'):
                tr = dict(tr, sua=truth[tg].get('sua', {}).get(sc))
            S['runs'][tg] = dict(
                label=nhan, truth=tr, monitor=None, ket_qua={},
                pred=[[[b['detection_name'], r2(b['translation'][0] - ox), r2(b['translation'][1] - oy), r2(b['translation'][2]),
                        r2(b['size'][0]), r2(b['size'][1]), r2(b['size'][2]), round(yaw_of(b['rotation']), 3), r2(b['detection_score'])]
                       for b in preds[tg].get(t, []) if b['detection_score'] >= SCORE] for t in toks])
        print(sc, list(S['runs']), 'sửa', truth['co_san_5_sua'].get('sua', {}).get(sc))
    D.setdefault('nhan', {}).update({t: n for t, (_, _, n) in src.items()})
    (HERE / 'data.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('data.json', round((HERE / 'data.json').stat().st_size / 1e6, 2), 'MB')


if __name__ == '__main__':
    main()
