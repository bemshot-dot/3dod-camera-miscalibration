"""Xuất dữ liệu cho trang demo web_val/ từ kết quả val đầy đủ (chạy trên máy có nuScenes trainval).

Đọc:
  --dataroot   nuScenes trainval (ảnh 6 camera, nhãn, ego pose, calibration, bản đồ)
  --val        ket_qua_val/<tag>/results_nusc.json + kich_ban.json  (chay_val.py)
  --gs         ket_qua_giam_sat_val/ (giam_sat_val.py): chuoi.json, ket_qua_theo_canh.csv, nguong.json
Ghi ra --out (mặc định thư mục chứa script):
  data.json, img/<cảnh>/<khung>_<cam>.jpg (6 camera, thu nhỏ), map/<cảnh>.png

Cảnh được chọn tự động theo kết quả giám sát (xem chon_canh), hoặc chỉ định: --canh scene-0003:mot_cam_5,...
"""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

CAMS = ['CAM_FRONT', 'CAM_FRONT_RIGHT', 'CAM_BACK_RIGHT', 'CAM_BACK', 'CAM_BACK_LEFT', 'CAM_FRONT_LEFT']
IMG_W, IMG_H = 640, 360
MAP_RES_OUT, MAP_MARGIN, SCORE, N_PTS = 0.4, 70.0, 0.3, 12000
NHAN = {'goc': 'Bình thường', 'dot_ngot_5': 'Cả 6 camera lệch 5° (khung 20)', 'mot_cam_5': '1 camera bị va lệch 5° (khung 20)',
        'co_san_5': 'Lệch 5° từ đầu cảnh', 'dot_ngot_2': 'Cả 6 camera lệch 2° (khung 20)', 'mot_cam_2': '1 camera lệch 2° (khung 20)',
        'tam_thoi_5': 'Lệch tạm thời 5° (khung 15–19)', 'co_san_2': 'Lệch 2° từ đầu cảnh', 'dot_ngot_1': 'Cả 6 camera lệch 1° (khung 20)',
        # tên kịch bản của bản mini cũ (streampetr_results/)
        'Cfront5_from20': '1 camera (trước) bị va lệch 5° (khung 20)', 'C_from20': 'Cả 6 camera lệch 5° (khung 20)',
        'D_15to20': 'Lệch tạm thời 5° (khung 15–19)', 'yaw_+5': 'Lệch 5° từ đầu cảnh', 'Cfront2_from20': '1 camera (trước) lệch 2° (khung 20)'}
DET = {'vehicle.car': 'car', 'vehicle.truck': 'truck', 'vehicle.bus.bendy': 'bus', 'vehicle.bus.rigid': 'bus',
       'vehicle.trailer': 'trailer', 'vehicle.construction': 'construction_vehicle', 'vehicle.motorcycle': 'motorcycle',
       'vehicle.bicycle': 'bicycle', 'human.pedestrian.adult': 'pedestrian', 'human.pedestrian.child': 'pedestrian',
       'human.pedestrian.construction_worker': 'pedestrian', 'human.pedestrian.police_officer': 'pedestrian',
       'movable_object.trafficcone': 'traffic_cone', 'movable_object.barrier': 'barrier'}


def r2(x):
    return round(float(x), 2)


def qmat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


yaw_of = lambda q: math.atan2(2 * (q[0] * q[3] + q[1] * q[2]), 1 - 2 * (q[2] ** 2 + q[3] ** 2))


def doc_csv(p):
    with open(p, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def chon_canh(rows, desc, n_max=14):
    """Chọn vài cảnh minh hoạ, ưu tiên đa dạng. rows: ket_qua_theo_canh.csv; desc: tên cảnh -> mô tả."""
    by = defaultdict(list)
    for r in rows:
        by[(r['tag'], r['loai'])].append(r)
    tre = lambda r: float(r['tre_khung']) if r.get('tre_khung') else 99
    dem = lambda r: 'night' in desc.get(r['scene'], '').lower()
    mua = lambda r: 'rain' in desc.get(r['scene'], '').lower()
    out, dung = [], set()

    def lay(tag, loai, key=None, loc=None, ly_do=''):
        c = [r for r in by[(tag, loai)] if r['scene'] not in dung and (loc is None or loc(r))]
        if key:
            c.sort(key=key)
        if c:
            dung.add(c[0]['scene']); out.append((c[0]['scene'], tag, ly_do))
    lay('mot_cam_5', 'phat_hien', key=tre, loc=lambda r: r.get('dung_camera') == 'True', ly_do='1 camera bị va, báo đúng camera, nhanh')
    lay('mot_cam_5', 'phat_hien', loc=dem, ly_do='ban đêm')
    lay('dot_ngot_5', 'phat_hien', loc=mua, ly_do='trời mưa')
    lay('dot_ngot_5', 'phat_hien', key=tre, ly_do='cả hệ lệch, phát hiện nhanh')
    lay('co_san_5', 'phat_hien', key=tre, ly_do='lệch có sẵn từ đầu')
    lay('tam_thoi_5', 'phat_hien', ly_do='lệch thoáng qua')
    lay('dot_ngot_2', 'bo_sot', ly_do='góc nhỏ, bộ giám sát bỏ sót')
    lay('goc', 'bao_nham', ly_do='báo nhầm (không lệch)')
    lay('mot_cam_5', 'phat_hien', loc=mua, ly_do='1 camera lệch, trời mưa')
    lay('dot_ngot_5', 'phat_hien', loc=dem, ly_do='cả hệ lệch, ban đêm')
    lay('mot_cam_2', 'phat_hien', key=tre, ly_do='1 camera lệch 2°, vẫn bắt được')
    lay('co_san_2', 'phat_hien', key=tre, ly_do='lệch 2° có sẵn từ đầu')
    lay('dot_ngot_1', 'phat_hien', key=tre, ly_do='góc 1°, nhỏ nhất bắt được')
    lay('mot_cam_5', 'bo_sot', ly_do='1 camera lệch 5° nhưng bỏ sót')
    return out[:n_max]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataroot', required=True)
    ap.add_argument('--version', default='v1.0-trainval')
    ap.add_argument('--val', required=True)
    ap.add_argument('--gs', required=True)
    ap.add_argument('--out', default=str(Path(__file__).resolve().parent))
    ap.add_argument('--canh', default=None, help='scene-xxxx:tag,scene-yyyy:tag (mặc định: tự chọn)')
    ap.add_argument('--ten-goc', default='goc', help='tên lần chạy không lệch trong --gs (bản mini cũ: yaw_+0)')
    a = ap.parse_args()
    root, out = Path(a.dataroot), Path(a.out)
    tab = lambda n: json.load(open(root / a.version / f'{n}.json', encoding='utf-8'))
    print('Đọc bảng nuScenes...')
    scene_tab = {s['name']: s for s in tab('scene')}
    sample = {s['token']: s for s in tab('sample')}
    sensor = {s['token']: s['channel'] for s in tab('sensor')}
    calib = {c['token']: c for c in tab('calibrated_sensor')}
    log_map = {lt: m['filename'] for m in tab('map') for lt in m['log_tokens']}
    sd_by_sample = defaultdict(dict)
    for sd in tab('sample_data'):
        if sd['is_key_frame']:
            sd_by_sample[sd['sample_token']][sensor[calib[sd['calibrated_sensor_token']]['sensor_token']]] = sd
    ego = {e['token']: e for e in tab('ego_pose')}
    inst = {i['token']: i for i in tab('instance')}
    cats = {c['token']: c['name'] for c in tab('category')}
    anns = defaultdict(list)
    for an in tab('sample_annotation'):
        anns[an['sample_token']].append(an)

    gs = Path(a.gs)
    rows = doc_csv(gs / 'ket_qua_theo_canh.csv')
    nguong = json.load(open(gs / 'nguong.json', encoding='utf-8'))
    chuoi = {(i['tag'], i['scene']): i for i in json.load(open(gs / 'chuoi.json', encoding='utf-8'))['items']}
    row_of = {(r['tag'], r['scene']): r for r in rows}
    if a.canh:
        chon = [(p.split(':')[0], p.split(':')[1], '') for p in a.canh.split(',')]
    else:
        chon = chon_canh(rows, {k: v['description'] for k, v in scene_tab.items()})
    print('Cảnh chọn:', chon)

    preds = {}

    def pred_of(tag):
        if tag not in preds:
            preds[tag] = json.load(open(Path(a.val) / tag / 'results_nusc.json', encoding='utf-8'))['results']
        return preds[tag]

    D = dict(cams=CAMS, threshold=dict(h1=nguong['h1'], h2=nguong['h2']), nhan=NHAN, scenes={}, maps=[])
    Image.MAX_IMAGE_PIXELS = None
    gop = {}  # một cảnh có thể có nhiều kịch bản
    for sc, tag, ly_do in chon:
        g = gop.setdefault(sc, dict(tags=[], ly_do=[]))
        g['tags'].append(tag)
        if ly_do:
            g['ly_do'].append(ly_do)
    for sc, g in gop.items():
        tag, ly_do = g['tags'][0], '; '.join(g['ly_do'])
        scn = scene_tab[sc]
        toks, t = [], scn['first_sample_token']
        while t:
            toks.append(t); t = sample[t]['next']
        le0 = ego[sd_by_sample[toks[0]]['LIDAR_TOP']['ego_pose_token']]
        ox, oy = le0['translation'][:2]
        (out / 'img' / sc).mkdir(parents=True, exist_ok=True)
        frames, xs, ys = [], [], []
        for k, tok in enumerate(toks):
            sds = sd_by_sample[tok]
            le = ego[sds['LIDAR_TOP']['ego_pose_token']]
            cams = {}
            for c in CAMS:
                sd = sds[c]; ce = ego[sd['ego_pose_token']]; cc = calib[sd['calibrated_sensor_token']]
                K = np.array(cc['camera_intrinsic'], float); K[0] *= IMG_W / sd['width']; K[1] *= IMG_H / sd['height']
                fn = out / 'img' / sc / f'{k:02d}_{c}.jpg'
                if not fn.exists():
                    Image.open(root / sd['filename']).convert('RGB').resize((IMG_W, IMG_H), Image.LANCZOS).save(fn, quality=70, optimize=True)
                cams[c] = dict(Re=[round(v, 5) for v in qmat(ce['rotation']).ravel()],
                               te=[r2(ce['translation'][0] - ox), r2(ce['translation'][1] - oy), r2(ce['translation'][2])],
                               Rc=[round(v, 5) for v in qmat(cc['rotation']).ravel()], tc=[round(v, 4) for v in cc['translation']],
                               K=[round(v, 3) for v in K.ravel()])
            gt = []
            for an in anns[tok]:
                dn = DET.get(cats[inst[an['instance_token']]['category_token']])
                if dn is None or an['num_lidar_pts'] + an['num_radar_pts'] == 0:
                    continue
                x, y, z = an['translation']
                if math.hypot(x - le['translation'][0], y - le['translation'][1]) > 55:
                    continue
                w, l, h = an['size']
                gt.append([dn, r2(x - ox), r2(y - oy), r2(z), r2(w), r2(l), r2(h), round(yaw_of(an['rotation']), 3)])
            # điểm LiDAR trong hệ xe (x tiến, y trái), dm, int16, bỏ mặt đất thấp, tối đa N_PTS điểm
            ld = sds['LIDAR_TOP']; lc = calib[ld['calibrated_sensor_token']]
            pts = np.fromfile(root / ld['filename'], dtype=np.float32).reshape(-1, 5)[:, :3]
            pts = pts @ qmat(lc['rotation']).T + np.array(lc['translation'])
            keep = (np.abs(pts[:, 0]) < 55) & (np.abs(pts[:, 1]) < 55) & (pts[:, 2] > 0.25) & (pts[:, 2] < 4.0)
            pts = pts[keep]
            if len(pts) > N_PTS:
                pts = pts[np.random.default_rng(k).choice(len(pts), N_PTS, replace=False)]
            (out / 'lidar' / sc).mkdir(parents=True, exist_ok=True)
            np.round(pts[:, :2] * 10).astype('<i2').tofile(out / 'lidar' / sc / f'{k:02d}.bin')
            xs.append(le['translation'][0]); ys.append(le['translation'][1])
            frames.append(dict(t=round((sample[tok]['timestamp'] - sample[toks[0]]['timestamp']) * 1e-6, 2),
                               ego=[r2(le['translation'][0] - ox), r2(le['translation'][1] - oy), round(yaw_of(le['rotation']), 4)],
                               cams=cams, gt=gt))
        # bản đồ vùng đường đi được quanh quỹ đạo
        mask = Image.open(root / log_map[scn['log_token']])
        x0, x1, y0, y1 = min(xs) - MAP_MARGIN, max(xs) + MAP_MARGIN, min(ys) - MAP_MARGIN, max(ys) + MAP_MARGIN
        Hm = mask.size[1]
        crop = mask.crop((int(x0 / 0.1), int(Hm - y1 / 0.1), int(x1 / 0.1), int(Hm - y0 / 0.1)))
        w_out, h_out = int((x1 - x0) / MAP_RES_OUT), int((y1 - y0) / MAP_RES_OUT)
        crop = crop.convert('L').resize((w_out, h_out), Image.BILINEAR)
        rgba = Image.new('RGBA', crop.size, (255, 255, 255, 0)); rgba.putalpha(crop)
        (out / 'map').mkdir(exist_ok=True); rgba.save(out / 'map' / f'{sc}.png', optimize=True)

        runs = {}
        for tg in dict.fromkeys(['goc'] + g['tags']):
            P = pred_of(tg)
            tg_gs = a.ten_goc if tg == 'goc' else tg  # tên của lần chạy không lệch trong kết quả giám sát
            r = row_of.get((tg_gs, sc), {})
            ch = chuoi.get((tg_gs, sc))
            kb = json.load(open(Path(a.val) / tg / 'kich_ban.json', encoding='utf-8'))['canh'].get(sc) \
                if (Path(a.val) / tg / 'kich_ban.json').exists() else (ch or {}).get('truth')
            runs[tg] = dict(
                label=NHAN.get(tg, tg), truth=kb,
                pred=[[[b['detection_name'], r2(b['translation'][0] - ox), r2(b['translation'][1] - oy), r2(b['translation'][2]),
                        r2(b['size'][0]), r2(b['size'][1]), r2(b['size'][2]), round(yaw_of(b['rotation']), 3), r2(b['detection_score'])]
                       for b in P.get(t2, []) if b['detection_score'] >= SCORE] for t2 in toks],
                monitor=None if ch is None else dict(idx1=ch['idx1'], s1=ch['s1'], idx2=ch['idx2'], h2=ch['h2']),
                ket_qua={k: r.get(k) for k in ['loai', 'bao_dong', 'nhanh', 'H1', 'H2', 'H2_camera', 'H2_goc', 'tre_khung', 'dung_camera']})
        D['scenes'][sc] = dict(desc=scn['description'], ly_do=ly_do, tag=tag, frames=frames, runs=runs,
                               map=dict(file=f'map/{sc}.png', x0=r2(x0 - ox), y1=r2(y1 - oy), res=MAP_RES_OUT, w=w_out, h=h_out))
        print(f'{sc} ({tag}, {ly_do}): {len(frames)} khung')
    (out / 'data.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print('data.json', round((out / 'data.json').stat().st_size / 1e6, 2), 'MB')


if __name__ == '__main__':
    main()
