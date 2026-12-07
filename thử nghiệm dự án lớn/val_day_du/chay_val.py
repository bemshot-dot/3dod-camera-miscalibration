"""Chạy StreamPETR trên nuScenes val ĐẦY ĐỦ (150 cảnh) với các kịch bản lệch camera, trên máy Vast.

Mỗi kịch bản:
  1. Tạo file info đã "làm sai" extrinsic (sensor2lidar_rotation) theo kịch bản, kèm file sự thật kich_ban.json
     (cảnh nào lệch, lệch bao nhiêu độ, từ khung nào, camera nào).
  2. Chạy tools/dist_test.sh của StreamPETR trên 1 GPU (giữ đúng thứ tự khung cho bộ nhớ thời gian), chấm mAP/NDS.
  3. Thu kết quả: results_nusc.json (thu gọn: chỉ giữ hộp có điểm >= --giu-diem), metrics_summary.json, summary.json.
Có nhiều GPU thì các kịch bản chạy song song, mỗi GPU một kịch bản. Chạy lại lệnh thì kịch bản đã xong được bỏ qua.
Cuối cùng xuất meta_val.json (metadata gọn) để chạy bộ giám sát ở bất cứ đâu.

Kịch bản (dấu góc ± và camera được bốc ngẫu nhiên theo từng cảnh, cố định bằng hạt giống):
  goc          không lệch                                       (chọn ngưỡng + đo báo nhầm)
  dot_ngot_5   cả 6 camera lệch ±5° từ khung 20                  (H1: camera vừa bị va)
  mot_cam_5    MỘT camera ngẫu nhiên lệch ±5° từ khung 20        (chỉ đúng camera nào)
  dot_ngot_2, dot_ngot_1, mot_cam_2                              (góc nhỏ hơn)
  tam_thoi_5   cả 6 camera lệch ±5° ở khung 15–19 rồi trở lại đúng
  co_san_5, co_san_2   lệch ±5°, ±2° từ đầu cảnh                 (H2: lệch có sẵn)

Chạy (trong môi trường của StreamPETR, Python 3.8):
    /workspace/env/bin/python chay_val.py --repo /workspace/StreamPETR --gpus 0,1 --out /workspace/ket_qua_val

Thử không cần GPU (chỉ tạo file info và in lệnh):  thêm --kho
"""
import argparse
import glob
import hashlib
import json
import os
import pickle
import queue
import shutil
import subprocess
import sys
import threading
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

CAMS = ['CAM_FRONT', 'CAM_FRONT_RIGHT', 'CAM_BACK_RIGHT', 'CAM_BACK', 'CAM_BACK_LEFT', 'CAM_FRONT_LEFT']
CKPT_NAME = 'stream_petr_r50_flash_704_bs2_seq_428q_nui_60e'

# Thứ tự = thứ tự ưu tiên chạy: hết thời gian giữa chừng thì vẫn có các kịch bản quan trọng nhất.
KICH_BAN = {
    'goc':        dict(goc=0),
    'dot_ngot_5': dict(goc=5, tu=20, cam='tat_ca'),
    'mot_cam_5':  dict(goc=5, tu=20, cam='mot'),
    'co_san_5':   dict(goc=5, tu=0, cam='tat_ca'),
    'dot_ngot_2': dict(goc=2, tu=20, cam='tat_ca'),
    'mot_cam_2':  dict(goc=2, tu=20, cam='mot'),
    'tam_thoi_5': dict(goc=5, tu=15, den=20, cam='tat_ca'),
    'co_san_2':   dict(goc=2, tu=0, cam='tat_ca'),
    'dot_ngot_1': dict(goc=1, tu=20, cam='tat_ca'),
    # "phát hiện rồi sửa calib": như kịch bản gốc, rồi xoay ngược −θ̂ (ước lượng H2 cả cảnh, file --sua) cho cả 6 camera
    'goc_sua':      dict(goc=0, sua='goc'),
    'co_san_2_sua': dict(goc=2, tu=0, cam='tat_ca', sua='co_san_2'),
    'co_san_5_sua': dict(goc=5, tu=0, cam='tat_ca', sua='co_san_5'),
}


def qmat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def xoay_xe(deg, truc='yaw'):
    """Phép xoay trong HỆ TOẠ ĐỘ XE (x trước, y trái, z lên)."""
    c, s = np.cos(np.deg2rad(deg)), np.sin(np.deg2rad(deg))
    return {'yaw': np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]]),
            'pitch': np.array([[c, 0., s], [0., 1., 0.], [-s, 0., c]]),
            'roll': np.array([[1., 0., 0.], [0., c, -s], [0., s, c]])}[truc]


def boc(ten_canh, kich_ban, hat, n):
    """Số ngẫu nhiên 0..n-1 cố định theo (cảnh, kịch bản, hạt giống): chạy lại luôn ra cùng kết quả."""
    h = hashlib.sha256(f'{hat}|{kich_ban}|{ten_canh}'.encode()).hexdigest()
    return int(h[:8], 16) % n


def ten_canh(dataroot, version):
    f = Path(dataroot) / version / 'scene.json'
    if not f.exists():
        return {}
    return {s['token']: s['name'] for s in json.load(open(f, encoding='utf-8'))}


def tao_kich_ban(tag, kb, infos_goc, names, dst_pkl, dst_truth, hat, truc='yaw', sua=None):
    """Ghi file info đã làm sai extrinsic + file sự thật. Không sửa infos_goc."""
    import copy
    data = copy.deepcopy(infos_goc)
    infos = data['infos']
    by_scene = defaultdict(list)
    for i, inf in enumerate(infos):
        by_scene[inf['scene_token']].append(i)
    truth = {'ten': tag, 'truc': truc, 'mo_ta': kb, 'canh': {}}
    n_sua = 0
    for sc_tok, ids in by_scene.items():
        ids.sort(key=lambda i: infos[i]['timestamp'])
        name = names.get(sc_tok, sc_tok)
        th_sua = float((sua or {}).get(name, 0.0))
        if th_sua:
            # sửa calib: xoay ngược −θ̂ mọi camera, mọi khung (tính trước phép làm lệch vì hai phép yaw giao hoán)
            R_s = xoay_xe(-th_sua, truc)
            for i in ids:
                L = qmat(infos[i]['lidar2ego_rotation'])
                for ci in infos[i]['cams'].values():
                    ci['sensor2lidar_rotation'] = (L.T @ R_s @ L) @ np.asarray(ci['sensor2lidar_rotation'], dtype=np.float64)
            truth.setdefault('sua', {})[name] = th_sua
        if not kb.get('goc'):
            continue
        # dấu góc / camera bốc theo tên kịch bản GỐC để trùng cảnh lệch với lần chạy chưa sửa
        tag_boc = kb.get('sua', tag)
        dau = 1 if boc(name, tag_boc, hat + '|dau', 2) == 0 else -1
        deg = dau * float(kb['goc'])
        cams = list(CAMS) if kb['cam'] == 'tat_ca' else [CAMS[boc(name, tag_boc, hat + '|cam', len(CAMS))]]
        tu, den = kb.get('tu', 0), kb.get('den', 10 ** 9)
        if tu >= len(ids):
            continue  # cảnh quá ngắn, không có khung nào bị lệch
        truth['canh'][name] = {'goc': deg, 'khung_lech': tu, 'khung_het': kb.get('den'), 'camera': cams,
                               'so_khung': len(ids)}
        R_e = xoay_xe(deg, truc)
        for k, i in enumerate(ids):
            if not (tu <= k < den):
                continue
            L = qmat(infos[i]['lidar2ego_rotation'])
            R_l = L.T @ R_e @ L  # cùng phép xoay, viết trong hệ LiDAR
            for cam, ci in infos[i]['cams'].items():
                if cam in cams:
                    ci['sensor2lidar_rotation'] = R_l @ np.asarray(ci['sensor2lidar_rotation'], dtype=np.float64)
            n_sua += 1
    with open(dst_pkl, 'wb') as f:
        pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
    with open(dst_truth, 'w', encoding='utf-8') as f:
        json.dump(truth, f, ensure_ascii=False, indent=1)
    return n_sua, len(infos), len(truth['canh'])


def thu_gon(src, dst, giu_diem):
    """Chỉ giữ hộp có điểm >= giu_diem và các trường cần dùng, làm tròn số: file nhỏ đi nhiều lần."""
    d = json.load(open(src, encoding='utf-8'))
    r = lambda v, n: [round(float(x), n) for x in v]
    out = {}
    for tok, boxes in d['results'].items():
        out[tok] = [{'sample_token': tok, 'translation': r(b['translation'], 3), 'size': r(b['size'], 3),
                     'rotation': r(b['rotation'], 5), 'velocity': r(b.get('velocity', [0, 0]), 3),
                     'detection_name': b['detection_name'], 'detection_score': round(float(b['detection_score']), 4),
                     'attribute_name': b.get('attribute_name', '')}
                    for b in boxes if b['detection_score'] >= giu_diem]
    with open(dst, 'w', encoding='utf-8') as f:
        json.dump({'meta': d.get('meta', {}), 'results': out}, f)


def chay_mot(tag, pkl, gpu, a, cfg_src_text, log_lock):
    """Chạy đánh giá một kịch bản trên một GPU; trả về dict tóm tắt hoặc ném lỗi."""
    repo = Path(a.repo)
    out = Path(a.out) / tag
    out.mkdir(parents=True, exist_ok=True)
    cfg_rel = f'projects/configs/StreamPETR/_val_{tag}.py'  # mỗi kịch bản một tên config -> thư mục test/ riêng
    (repo / cfg_rel).write_text(cfg_src_text + f"\n# --- chay_val.py ---\ndata['workers_per_gpu'] = {a.workers}\n",
                                encoding='utf-8')
    env = os.environ.copy()
    env['CUDA_VISIBLE_DEVICES'] = str(gpu)
    # cổng riêng cho mỗi lần chạy (cho phép nhiều luồng trên cùng một GPU, ví dụ --gpus 0,0)
    env['PORT'] = str(29500 + 17 * int(gpu) + int.from_bytes(os.urandom(2), 'little') % 2000)
    env['STREAMPETR_NO_MEMORY'] = '0'
    env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env.get('PATH', '')
    cmd = a.lenh_test or 'bash tools/dist_test.sh {cfg} {ckpt} 1 --eval bbox --cfg-options data.test.ann_file={pkl}'
    cmd = cmd.format(cfg=cfg_rel, ckpt=a.ckpt, pkl=pkl, tag=tag)
    with log_lock:
        print(f'[GPU {gpu}] {tag}: bắt đầu\n    $ {cmd}', flush=True)
    if a.kho:
        return None
    pattern = str(repo / 'test' / f'_val_{tag}' / '**' / 'metrics_summary.json')
    truoc = set(glob.glob(pattern, recursive=True))
    start = time.time()
    with open(out / 'test.log', 'w') as f:
        r = subprocess.run(cmd, cwd=repo, shell=True, env=env, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode:
        raise RuntimeError(f'{tag}: lệnh lỗi (mã {r.returncode}), xem {out / "test.log"}')
    sau = glob.glob(pattern, recursive=True)
    found = [p for p in sau if p not in truoc] or [p for p in sau if os.path.getmtime(p) >= start - 1]
    if not found:
        raise RuntimeError(f'{tag}: không thấy metrics_summary.json mới, xem {out / "test.log"}')
    summ = Path(max(found, key=os.path.getmtime))
    res_json = next((p for p in [summ.parent / 'results_nusc.json', summ.parent.parent / 'results_nusc.json'] if p.exists()), None)
    if res_json is None:
        raise RuntimeError(f'{tag}: không thấy results_nusc.json cạnh {summ}')
    shutil.copy2(summ, out / 'metrics_summary.json')
    thu_gon(res_json, out / 'results_nusc.tmp', a.giu_diem)
    m = json.load(open(summ, encoding='utf-8'))
    s = {'tag': tag, 'mAP': round(100 * m['mean_ap'], 2), 'NDS': round(100 * m['nd_score'], 2),
         'mATE': round(m['tp_errors']['trans_err'], 4), 'mAOE': round(m['tp_errors']['orient_err'], 4),
         'mAVE': round(m['tp_errors']['vel_err'], 4),
         'AP': {c: round(100 * v, 1) for c, v in m['mean_dist_aps'].items()},
         'giay': round(time.time() - start), 'gpu': gpu}
    json.dump(s, open(out / 'summary.json', 'w', encoding='utf-8'), indent=1)
    os.replace(out / 'results_nusc.tmp', out / 'results_nusc.json')  # có file này = kịch bản đã xong
    with log_lock:
        print(f'[GPU {gpu}] {tag}: xong sau {s["giay"] / 60:.1f} phút | mAP {s["mAP"]:.1f} | NDS {s["NDS"]:.1f}', flush=True)
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', default='/workspace/StreamPETR')
    ap.add_argument('--ckpt', default=None, help=f'mặc định <repo>/ckpts/{CKPT_NAME}.pth')
    ap.add_argument('--config', default=f'projects/configs/StreamPETR/{CKPT_NAME}.py', help='config gốc (đường dẫn trong repo)')
    ap.add_argument('--ann', default=None, help='file info val gốc; mặc định <repo>/data/nuscenes/nuscenes2d_temporal_infos_val.pkl')
    ap.add_argument('--dataroot', default=None, help='mặc định <repo>/data/nuscenes')
    ap.add_argument('--version', default='v1.0-trainval')
    ap.add_argument('--out', default='/workspace/ket_qua_val')
    ap.add_argument('--gpus', default='0', help='danh sách GPU, ví dụ 0,1,2,3; mỗi GPU chạy một kịch bản một lúc')
    ap.add_argument('--kich-ban', default=','.join(KICH_BAN), help='các kịch bản cần chạy, cách nhau bởi dấu phẩy')
    ap.add_argument('--hat', default='3dod-2026', help='hạt giống bốc dấu góc và camera')
    ap.add_argument('--workers', type=int, default=4, help='số worker đọc dữ liệu mỗi GPU')
    ap.add_argument('--giu-diem', type=float, default=0.2, help='chỉ giữ hộp có điểm tin cậy >= giá trị này')
    ap.add_argument('--khong-meta', action='store_true', help='không xuất meta_val.json ở cuối')
    ap.add_argument('--kho', action='store_true', help='chạy khô: chỉ tạo file info, in lệnh, không chạy mô hình')
    ap.add_argument('--sua', default=None, help='json {kịch bản gốc: {tên cảnh: θ̂ độ}} cho các kịch bản *_sua')
    ap.add_argument('--lenh-test', default=None, help='(để thử) thay lệnh đánh giá; có {cfg} {ckpt} {pkl} {tag}')
    a = ap.parse_args()

    repo = Path(a.repo)
    a.ckpt = a.ckpt or str(repo / 'ckpts' / f'{CKPT_NAME}.pth')
    a.dataroot = a.dataroot or str(repo / 'data' / 'nuscenes')
    a.ann = a.ann or str(Path(a.dataroot) / 'nuscenes2d_temporal_infos_val.pkl')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tags = [t.strip() for t in a.kich_ban.split(',') if t.strip()]
    bad = [t for t in tags if t not in KICH_BAN]
    assert not bad, f'Không có kịch bản {bad}; các kịch bản: {list(KICH_BAN)}'
    for p, what in [(a.ann, 'file info val'), (repo / a.config, 'config'), (a.ckpt, 'checkpoint')]:
        if not Path(p).exists() and not (a.kho and what == 'checkpoint'):
            sys.exit(f'Thiếu {what}: {p}')

    infos = pickle.load(open(a.ann, 'rb'))
    names = ten_canh(a.dataroot, a.version)
    n_scene = len({i['scene_token'] for i in infos['infos']})
    print(f'File info: {len(infos["infos"])} khung, {n_scene} cảnh; tên cảnh: {"có" if names else "KHÔNG (dùng token)"}')
    if n_scene < 150:
        print(f'CHÚ Ý: chỉ có {n_scene} cảnh (val đầy đủ có 150).')

    pkl_dir = out / '_info'; pkl_dir.mkdir(exist_ok=True)
    viec = []
    for tag in tags:
        if (out / tag / 'results_nusc.json').exists():
            print(f'{tag}: đã có kết quả, bỏ qua'); continue
        (out / tag).mkdir(exist_ok=True)
        pkl = pkl_dir / f'val_{tag}.pkl'
        if KICH_BAN[tag].get('sua'):
            assert a.sua, f'{tag} cần --sua'
            bang = json.load(open(a.sua, encoding='utf-8'))[KICH_BAN[tag]['sua']]
            n, tot, nc = tao_kich_ban(tag, KICH_BAN[tag], infos, names, pkl, out / tag / 'kich_ban.json', a.hat, sua=bang)
            print(f'{tag}: đã tạo file info, lệch {n}/{tot} khung ở {nc} cảnh, sửa {sum(1 for v in bang.values() if v)} cảnh')
        elif KICH_BAN[tag].get('goc'):
            n, tot, nc = tao_kich_ban(tag, KICH_BAN[tag], infos, names, pkl, out / tag / 'kich_ban.json', a.hat)
            print(f'{tag}: đã tạo file info, sửa {n}/{tot} khung ở {nc} cảnh')
        else:
            pkl = Path(a.ann)
            json.dump({'ten': tag, 'truc': 'yaw', 'mo_ta': KICH_BAN[tag], 'canh': {}},
                      open(out / tag / 'kich_ban.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        viec.append((tag, str(pkl)))

    cfg_text = (repo / a.config).read_text(encoding='utf-8')
    gpus = [g.strip() for g in a.gpus.split(',') if g.strip()]
    q = queue.Queue()
    for v in viec:
        q.put(v)
    lock, loi, xong = threading.Lock(), [], []

    def tho(gpu):
        while True:
            try:
                tag, pkl = q.get_nowait()
            except queue.Empty:
                return
            try:
                s = chay_mot(tag, pkl, gpu, a, cfg_text, lock)
                if s:
                    xong.append(s)
            except Exception as e:  # một kịch bản lỗi không chặn các kịch bản khác
                with lock:
                    print(f'[GPU {gpu}] LỖI: {e}', flush=True)
                loi.append(tag)

    t0 = time.time()
    threads = [threading.Thread(target=tho, args=(g,)) for g in gpus]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f'\nHết {(time.time() - t0) / 60:.1f} phút. Xong {len(xong)} kịch bản; lỗi: {loi or "không"}')

    # Bảng mAP các kịch bản đã có
    rows = []
    for tag in KICH_BAN:
        f = out / tag / 'summary.json'
        if f.exists():
            s = json.load(open(f, encoding='utf-8'))
            rows.append(f"| {tag} | {s['mAP']:.1f} | {s['NDS']:.1f} | {s['mATE']:.3f} | {s['mAOE']:.3f} | {s['giay'] / 60:.0f} |")
    if rows:
        txt = '\n'.join(['# StreamPETR trên nuScenes val đầy đủ theo kịch bản lệch', '',
                         '| Kịch bản | mAP | NDS | mATE | mAOE | Phút chạy |', '|---|---|---|---|---|---|'] + rows)
        (out / 'bang_map.md').write_text(txt, encoding='utf-8')
        print(txt)

    if not a.khong_meta and not a.kho and (out / 'goc' / 'results_nusc.json').exists() and not (out / 'meta_val.json').exists():
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import meta_gon
        toks = list(json.load(open(out / 'goc' / 'results_nusc.json', encoding='utf-8'))['results'])
        print('Đang xuất meta_val.json (đọc bảng nuScenes đầy đủ, có thể mất vài phút)...')
        n = meta_gon.xuat(a.dataroot, a.version, toks, out / 'meta_val.json')
        print(f'Đã ghi meta_val.json: {n} khung')
    if loi:
        sys.exit(1)


if __name__ == '__main__':
    main()
