"""Xuất dữ liệu thật cho trang web giám sát lệch camera.

Đọc: nuScenes-mini (nhãn, ego pose, calibration CAM_FRONT, ảnh, bản đồ vùng đường đi được) và dự đoán StreamPETR
trong streampetr_results/. Tính lại tín hiệu H2 theo từng camera (giống uoc_luong_lech_h2_camera.py, có lọc rẽ gắt).

Ghi ra web/:
  data.json            mọi thứ trang cần (toạ độ đã trừ gốc của từng cảnh)
  img/<cảnh>/<k>.jpg   ảnh CAM_FRONT thu nhỏ
  map/<cảnh>.png       mặt nạ vùng đường đi được quanh quỹ đạo xe (trắng, nền trong suốt)

Chạy từ thư mục dự án:  python web/xuat_du_lieu_web.py --dataroot D:/3DOD/data/nuscenes
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import uoc_luong_lech_h2_camera as H2  # noqa: E402
from phat_hien_lech import NuscMeta, CAMS, qmat  # noqa: E402

RUNS = [  # tag, nhãn hiển thị, góc, khung bắt đầu, khung kết thúc (None = tới hết), camera bị lệch
    ('yaw_+0', 'Bình thường', 0, None, None, 'ALL'),
    ('Cfront5_from20', 'Chỉ camera trước bị va lệch 5° (khung 20)', 5, 20, None, 'CAM_FRONT'),
    ('C_from20', 'Cả 6 camera lệch 5° (khung 20)', 5, 20, None, 'ALL'),
    ('D_15to20', 'Lệch tạm thời 5° (khung 15–19)', 5, 15, 20, 'ALL'),
    ('yaw_+5', 'Lệch 5° từ đầu cảnh', 5, 0, None, 'ALL'),
    ('Cfront2_from20', 'Chỉ camera trước lệch 2° (khung 20)', 2, 20, None, 'CAM_FRONT'),
]
IMG_W, IMG_H = 768, 432
MAP_RES_OUT = 0.4   # m / px của mặt nạ xuất ra
MAP_MARGIN = 70.0   # m quanh quỹ đạo xe
SCORE = 0.3


def r2(x):
    return round(float(x), 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataroot', default='D:/3DOD/data/nuscenes')
    ap.add_argument('--results', default=str(HERE.parent / 'streampetr_results'))
    a = ap.parse_args()
    root = Path(a.dataroot)
    tab = lambda n: json.load(open(root / 'v1.0-mini' / f'{n}.json', encoding='utf-8'))
    sample = {s['token']: s for s in tab('sample')}
    scene_tab = {s['token']: s for s in tab('scene')}
    sensor = {s['token']: s['channel'] for s in tab('sensor')}
    calib = {c['token']: c for c in tab('calibrated_sensor')}
    ego = {e['token']: e for e in tab('ego_pose')}
    log_map = {lt: m['filename'] for m in tab('map') for lt in m['log_tokens']}
    cat_map = {}
    from collections import defaultdict
    sd_by_sample = defaultdict(dict)
    for sd in tab('sample_data'):
        if sd['is_key_frame']:
            ch = sensor[calib[sd['calibrated_sensor_token']]['sensor_token']]
            sd_by_sample[sd['sample_token']][ch] = sd
    inst = {i['token']: i for i in tab('instance')}
    cats = {c['token']: c['name'] for c in tab('category')}
    anns = defaultdict(list)
    for an in tab('sample_annotation'):
        anns[an['sample_token']].append(an)

    def det_name(cat):  # nhãn nuScenes -> 10 lớp phát hiện
        table = {'vehicle.car': 'car', 'vehicle.truck': 'truck', 'vehicle.bus.bendy': 'bus', 'vehicle.bus.rigid': 'bus',
                 'vehicle.trailer': 'trailer', 'vehicle.construction': 'construction_vehicle',
                 'vehicle.motorcycle': 'motorcycle', 'vehicle.bicycle': 'bicycle',
                 'human.pedestrian.adult': 'pedestrian', 'human.pedestrian.child': 'pedestrian',
                 'human.pedestrian.construction_worker': 'pedestrian', 'human.pedestrian.police_officer': 'pedestrian',
                 'movable_object.trafficcone': 'traffic_cone', 'movable_object.barrier': 'barrier'}
        return table.get(cat)

    yaw_of = lambda q: math.atan2(2 * (q[0] * q[3] + q[1] * q[2]), 1 - 2 * (q[2] ** 2 + q[3] ** 2))

    runs = {}
    for tag, *_ in RUNS:
        f = Path(a.results) / tag / 'results_nusc.json'
        runs[tag] = json.load(open(f, encoding='utf-8'))['results']
    meta = NuscMeta(a.dataroot)
    scenes = meta.scenes(runs['yaw_+0'])

    out = {'scenes': {}, 'runs': {}, 'cams': CAMS}
    (HERE / 'img').mkdir(exist_ok=True); (HERE / 'map').mkdir(exist_ok=True)
    Image.MAX_IMAGE_PIXELS = None
    for sc, toks in scenes.items():
        s0 = sample[toks[0]]
        scn = scene_tab[s0['scene_token']]
        lid0 = ego[sd_by_sample[toks[0]]['LIDAR_TOP']['ego_pose_token']]
        ox, oy = lid0['translation'][0], lid0['translation'][1]
        frames = []
        (HERE / 'img' / sc).mkdir(parents=True, exist_ok=True)
        xs, ys = [], []
        for k, tok in enumerate(toks):
            sds = sd_by_sample[tok]
            le = ego[sds['LIDAR_TOP']['ego_pose_token']]
            cf = sds['CAM_FRONT']; ce = ego[cf['ego_pose_token']]; cc = calib[cf['calibrated_sensor_token']]
            K = np.array(cc['camera_intrinsic'], float); K[0] *= IMG_W / cf['width']; K[1] *= IMG_H / cf['height']
            Image.open(root / cf['filename']).convert('RGB').resize((IMG_W, IMG_H), Image.LANCZOS).save(
                HERE / 'img' / sc / f'{k:02d}.jpg', quality=72, optimize=True)
            gt = []
            for an in anns[tok]:
                dn = det_name(cats[inst[an['instance_token']]['category_token']])
                if dn is None or an['num_lidar_pts'] + an['num_radar_pts'] == 0:
                    continue
                x, y, z = an['translation']
                if math.hypot(x - le['translation'][0], y - le['translation'][1]) > 55:
                    continue
                w, l, h = an['size']
                gt.append([dn, r2(x - ox), r2(y - oy), r2(z), r2(w), r2(l), r2(h), round(yaw_of(an['rotation']), 3)])
            xs.append(le['translation'][0]); ys.append(le['translation'][1])
            frames.append(dict(
                t=round((sample[tok]['timestamp'] - s0['timestamp']) * 1e-6, 2),
                ego=[r2(le['translation'][0] - ox), r2(le['translation'][1] - oy), round(yaw_of(le['rotation']), 4)],
                cam=dict(Re=[round(v, 5) for v in qmat(ce['rotation']).ravel()],
                         te=[r2(ce['translation'][0] - ox), r2(ce['translation'][1] - oy), r2(ce['translation'][2])],
                         Rc=[round(v, 5) for v in qmat(cc['rotation']).ravel()], tc=[round(v, 4) for v in cc['translation']],
                         K=[round(v, 3) for v in K.ravel()]),
                gt=gt))

        # Bản đồ vùng đường đi được: cắt quanh quỹ đạo, thu nhỏ, trắng + alpha
        mfile = log_map[scn['log_token']]
        mask = Image.open(root / mfile)
        res_in = 0.1
        x0, x1 = min(xs) - MAP_MARGIN, max(xs) + MAP_MARGIN
        y0, y1 = min(ys) - MAP_MARGIN, max(ys) + MAP_MARGIN
        Hm = mask.size[1]
        box = (int(x0 / res_in), int(Hm - y1 / res_in), int(x1 / res_in), int(Hm - y0 / res_in))
        crop = mask.crop(box)
        w_out, h_out = int((x1 - x0) / MAP_RES_OUT), int((y1 - y0) / MAP_RES_OUT)
        crop = crop.resize((w_out, h_out), Image.BILINEAR)
        rgba = Image.new('RGBA', crop.size, (255, 255, 255, 0)); rgba.putalpha(crop)
        rgba.save(HERE / 'map' / f'{sc}.png', optimize=True)
        out['scenes'][sc] = dict(desc=scn['description'], frames=frames,
                                 map=dict(file=f'map/{sc}.png', x0=r2(x0 - ox), y1=r2(y1 - oy), res=MAP_RES_OUT, w=w_out, h=h_out))
        out['scenes'][sc]['_origin'] = (ox, oy)
        print(sc, len(frames), 'khung; bản đồ', w_out, 'x', h_out)

    # Dự đoán từng lần chạy + tín hiệu H2 theo camera
    ha = H2.argparse.Namespace(score=0.3, match=4.0, rmin=6.0, rmax=45.0, vmax=1.0, min_move=1.0, min_pairs=5,
                               min_frames=4, window=10, margin=1.2, turn_max=5.0, turn_cooldown=4, se_max=1.0)
    calib_runs = json.load(open(Path(a.results) / 'train_base' / 'results_nusc.json', encoding='utf-8'))['results']
    cal = {sc2: H2.scene_fits(meta, calib_runs, t2, ha) for sc2, t2 in meta.scenes(calib_runs).items()}
    s2_floor = float(np.percentile([f['fits'][c][2] for s in cal.values() for f in s for c in f['fits']], 25))

    def zgate(series, cam):
        thc, zc, thw, zw, n, sew = H2.track(series, cam, s2_floor, ha.window)
        ok = (n >= ha.min_frames) & (sew <= ha.se_max)
        return thw, np.where(ok, zw, np.nan)
    h = ha.margin * max(np.nanmax(np.abs(zgate(s, c)[1])) if np.isfinite(zgate(s, c)[1]).any() else 0
                        for s in cal.values() for c in CAMS)
    out['threshold'] = r2(h)
    print('Ngưỡng |z| =', round(h, 2))

    for tag, label, ang, onset, end, cam in RUNS:
        preds = runs[tag]
        run = dict(label=label, angle=ang, onset=onset, end=end, cam=cam, pred={}, h2={})
        for sc, toks in scenes.items():
            ox, oy = out['scenes'][sc]['_origin']
            run['pred'][sc] = [[[b['detection_name'], r2(b['translation'][0] - ox), r2(b['translation'][1] - oy),
                                 r2(b['translation'][2]), r2(b['size'][0]), r2(b['size'][1]), r2(b['size'][2]),
                                 round(yaw_of(b['rotation']), 3), r2(b['detection_score'])]
                                for b in preds.get(t, []) if b['detection_score'] >= SCORE]
                               for t in toks]
            series = H2.scene_fits(meta, preds, toks, ha)
            cams_out, first = {}, None
            for c in CAMS:
                thw, zw = zgate(series, c)
                cams_out[c] = dict(th=[None if not np.isfinite(v) else r2(v) for v in thw],
                                   z=[None if not np.isfinite(v) else r2(v) for v in zw])
                hit = [i for i, v in enumerate(zw) if np.isfinite(v) and abs(v) > h]
                if hit and (first is None or hit[0] + 1 < first[0]):
                    first = (hit[0] + 1, c)  # +1: series bắt đầu từ khung 1
            run['h2'][sc] = dict(cams=cams_out, alarm=None if first is None else dict(frame=first[0], cam=first[1]))
            print(f'  {tag:15s} {sc}: báo động', first)
        out['runs'][tag] = run
    for sc in out['scenes'].values():
        sc.pop('_origin')
    (HERE / 'data.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('data.json', round((HERE / 'data.json').stat().st_size / 1e6, 2), 'MB')


if __name__ == '__main__':
    main()
