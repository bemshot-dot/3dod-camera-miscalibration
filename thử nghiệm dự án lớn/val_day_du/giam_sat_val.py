"""Đánh giá bộ giám sát lệch camera (H1 + H2, như giam_sat_lech.py) trên nhiều cảnh, có tách cảnh hiệu chỉnh.

Giao thức (định sẵn TRƯỚC khi xem kết quả):
  - Cảnh của kịch bản `goc` (không lệch) chia làm hai phần cố định: cứ 3 cảnh (xếp theo tên) lấy 1 làm cảnh HIỆU CHỈNH,
    2 cảnh còn lại làm cảnh ĐÁNH GIÁ. Với val đầy đủ: 50 cảnh hiệu chỉnh, 100 cảnh đánh giá.
  - Ngưỡng H1, H2 chọn y như giam_sat_lech.py: margin × giá trị lớn nhất trên các cảnh hiệu chỉnh.
  - Mọi con số phát hiện / báo nhầm chỉ tính trên CẢNH ĐÁNH GIÁ.
  - Thêm đường cong đánh đổi: nhân cả hai ngưỡng với hệ số f (0,5 → 2) để thấy báo nhầm và phát hiện đổi ra sao.

Sự thật (cảnh nào lệch, góc, khung, camera) đọc từ <results>/<tag>/kich_ban.json do chay_val.py ghi.
Nếu không có file đó (kết quả mini cũ), suy từ tên tag như các script cũ.

Chạy với kết quả val đầy đủ (trên laptop cũng được, chỉ cần meta_val.json):
    python giam_sat_val.py --results ket_qua_val --meta ket_qua_val/meta_val.json --out ket_qua_giam_sat_val
Kiểm tra lại kết quả mini cũ (phải ra 16/18 như trước):
    python giam_sat_val.py --results ../streampetr_results --dataroot D:/3DOD/data/nuscenes --version v1.0-mini \
        --calib-tag train_base --out ket_qua_kiem_tra_mini

Tương thích Python 3.8.
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import phat_hien_lech as P  # noqa: E402
import uoc_luong_lech_h2_camera as H2  # noqa: E402
from uoc_luong_lech_h2 import true_angle  # noqa: E402

FRAME_SEC = 0.5
NMAX, ZCLIP, K = 30, 4.0, 0.5  # như giam_sat_lech.py
H1_ARGS = dict(score=0.3, match=4.0, rmin=8.0, rmax=45.0, static_only=True, vmax=1.0, min_pairs=3, no_prop=True)
H2_ARGS = dict(score=0.3, match=4.0, rmin=6.0, rmax=45.0, vmax=1.0, min_move=1.0, min_pairs=5,
               min_frames=4, window=10, turn_max=5.0, turn_cooldown=4, se_max=1.0)
F_LIST = [0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.2, 1.5, 2.0]


# ------------------------------------------------------------------ đọc dữ liệu
def load_meta(a):
    if a.meta:
        import meta_gon
        return meta_gon.nap(a.meta)
    return P.NuscMeta(a.dataroot, a.version)


def su_that(results_dir, tag):
    """dict tên cảnh -> {goc, khung_lech, khung_het, camera}; cảnh không có trong dict = không lệch."""
    f = Path(results_dir) / tag / 'kich_ban.json'
    if f.exists():
        return json.load(open(f, encoding='utf-8'))['canh'], None
    ang, onset = true_angle(tag)  # kết quả cũ: suy từ tên tag, áp cho mọi cảnh
    if ang is None:
        return {}, None
    cams = ['CAM_FRONT'] if 'front' in tag else list(P.CAMS)
    end = 20 if tag.startswith('D_') else None
    return None, dict(goc=ang, khung_lech=onset or 0, khung_het=end, camera=cams)


# ------------------------------------------------------------------ tín hiệu (chạy song song theo tag)
_META = None


def _init(meta):
    global _META
    _META = meta


def tinh_tin_hieu(job):
    """Cho một tag và danh sách cảnh: tín hiệu H1 (x, n, idx) và chuỗi khớp H2 theo khung."""
    tag, path, scenes = job
    preds = json.load(open(path, encoding='utf-8'))['results']
    by = _META.scenes(preds)
    h1a, h2a = argparse.Namespace(**H1_ARGS), argparse.Namespace(**H2_ARGS)
    out = {}
    for sc in scenes:
        toks = by.get(sc)
        if not toks or len(toks) < 3:
            continue
        rows = P.scene_signal(_META, preds, toks, h1a)
        h1 = (np.array([r['ALL'] for r in rows]), np.array([r['n_ALL'] for r in rows]), np.array([r['idx'] for r in rows]))
        out[sc] = dict(h1=h1, h2=H2.scene_fits(_META, preds, toks, h2a), n_khung=len(toks))
    return tag, out


# ------------------------------------------------------------------ chính
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--results', required=True, help='thư mục chứa <tag>/results_nusc.json')
    ap.add_argument('--meta', default=None, help='meta_val.json (xuất bởi chay_val.py / meta_gon.py)')
    ap.add_argument('--dataroot', default=None, help='dùng khi không có --meta')
    ap.add_argument('--version', default='v1.0-trainval')
    ap.add_argument('--out', default='ket_qua_giam_sat_val')
    ap.add_argument('--goc', default='goc', help='tag của lần chạy không lệch, dùng để tách cảnh hiệu chỉnh')
    ap.add_argument('--calib-tag', default=None, help='(kiểu cũ) dùng TOÀN BỘ cảnh của tag này để hiệu chỉnh')
    ap.add_argument('--chia', type=int, default=3, help='cứ N cảnh lấy 1 làm cảnh hiệu chỉnh')
    ap.add_argument('--margin', type=float, default=1.2)
    ap.add_argument('--jobs', type=int, default=max(1, min(8, (os.cpu_count() or 2) - 1)))
    a = ap.parse_args()
    assert a.meta or a.dataroot, 'Cần --meta hoặc --dataroot'
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    meta = load_meta(a)
    files = {f.parent.name: f for f in sorted(Path(a.results).glob('*/results_nusc.json')) if not f.parent.name.startswith('nomem')}
    assert files, f'Không thấy */results_nusc.json trong {a.results}'
    truth = {t: su_that(a.results, t) for t in files}

    # ---- chia cảnh hiệu chỉnh / đánh giá
    def scene_list(tag):
        return list(meta.scenes(json.load(open(files[tag], encoding='utf-8'))['results']))
    if a.calib_tag:
        assert a.calib_tag in files, f'Không có tag {a.calib_tag}'
        calib_pairs = [(a.calib_tag, s) for s in scene_list(a.calib_tag)]
        eval_jobs = {t: scene_list(t) for t in files if t != a.calib_tag}
        mo_ta_chia = f'hiệu chỉnh trên toàn bộ {len(calib_pairs)} cảnh của `{a.calib_tag}` (kiểu cũ)'
    else:
        assert a.goc in files, f'Không có lần chạy gốc `{a.goc}`'
        all_sc = sorted(scene_list(a.goc))
        cal = set(all_sc[::a.chia])
        ev = [s for s in all_sc if s not in cal]
        calib_pairs = [(a.goc, s) for s in sorted(cal)]
        eval_jobs = {t: ev for t in files}
        mo_ta_chia = f'{len(cal)} cảnh hiệu chỉnh (1/{a.chia} cảnh của `{a.goc}`, xếp theo tên), {len(ev)} cảnh đánh giá'
    print('Chia cảnh:', mo_ta_chia)

    jobs = {}
    for t, s in calib_pairs:
        jobs.setdefault(t, set()).add(s)
    for t, ss in eval_jobs.items():
        jobs.setdefault(t, set()).update(ss)
    job_list = [(t, str(files[t]), sorted(ss)) for t, ss in jobs.items()]
    print(f'Tính tín hiệu cho {len(job_list)} lần chạy, {sum(len(j[2]) for j in job_list)} cặp (lần chạy, cảnh), {a.jobs} tiến trình...')
    if a.jobs > 1:
        with ProcessPoolExecutor(a.jobs, initializer=_init, initargs=(meta,)) as ex:
            sig = dict(ex.map(tinh_tin_hieu, job_list))
    else:
        _init(meta)
        sig = dict(map(tinh_tin_hieu, job_list))
    print(f'Xong tín hiệu sau {time.time() - t0:.0f}s')

    # ---- ngưỡng trên cảnh hiệu chỉnh (y như giam_sat_lech.py)
    cal = [sig[t][s] for t, s in calib_pairs if s in sig.get(t, {})]
    v = np.concatenate([d['h1'][0] * np.sqrt(np.minimum(d['h1'][1], NMAX)) for d in cal])
    v = v[np.isfinite(v)]
    scale = max(1.4826 * float(np.median(np.abs(v - np.median(v)))), 0.05)
    z1 = lambda x, n: np.clip(np.nan_to_num(x * np.sqrt(np.minimum(n, NMAX)) / scale), -ZCLIP, ZCLIP)
    stat1 = lambda d: P.cusum(z1(d['h1'][0], d['h1'][1]), K)[0]
    s2_floor = float(np.percentile([f['fits'][c][2] for d in cal for f in d['h2'] for c in f['fits']], 25))
    W = H2_ARGS['window']

    def h2_tracks(d):
        """Mỗi camera: (θ trượt, |z| đã lọc) theo khung."""
        res = {}
        for c in P.CAMS:
            _, _, thw, zw, n, sew = H2.track(d['h2'], c, s2_floor, W)
            res[c] = (thw, np.where((n >= H2_ARGS['min_frames']) & (sew <= H2_ARGS['se_max']), np.abs(zw), 0.0))
        return res

    h1_max_cal = max(stat1(d).max() for d in cal)
    h2_max_cal = max(z.max() for d in cal for _, z in h2_tracks(d).values())
    h1_thr, h2_thr = a.margin * h1_max_cal, a.margin * h2_max_cal
    print(f'Ngưỡng H1 = {h1_thr:.2f}, ngưỡng H2 = {h2_thr:.2f}')

    # ---- chuẩn bị chuỗi thống kê cho mọi cặp đánh giá
    items = []
    for tag, scenes in eval_jobs.items():
        cases, default = truth[tag]
        for sc in scenes:
            d = sig.get(tag, {}).get(sc)
            if d is None:
                continue
            tr = default if cases is None else cases.get(sc)
            items.append(dict(tag=tag, scene=sc, truth=tr, n_khung=d['n_khung'], s1=stat1(d), idx1=d['h1'][2],
                              h2=h2_tracks(d), idx2=np.array([f['idx'] for f in d['h2']])))

    # ---- xuất chuỗi tín hiệu từng cảnh cho trang báo cáo (bao_cao_val/)
    def _l(x):
        return [None if not np.isfinite(v) else round(float(v), 3) for v in np.asarray(x, dtype=float)]
    chuoi = [dict(tag=it['tag'], scene=it['scene'], truth=it['truth'], idx1=[int(i) for i in it['idx1']], s1=_l(it['s1']),
                  idx2=[int(i) for i in it['idx2']], h2={c: dict(theta=_l(th), z=_l(z)) for c, (th, z) in it['h2'].items()})
             for it in items]
    json.dump(dict(h1=h1_thr, h2=h2_thr, cams=list(P.CAMS), items=chuoi),
              open(out / 'chuoi.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    def danh_gia(it, f):
        """Kết quả một cặp (lần chạy, cảnh) với ngưỡng nhân hệ số f."""
        hit = np.nonzero(it['s1'] > f * h1_thr)[0]
        f1 = int(it['idx1'][hit[0]]) if len(hit) else None
        f2 = cam2 = th2 = None
        for c in P.CAMS:
            thw, zz = it['h2'][c]
            h = np.nonzero(zz > f * h2_thr)[0]
            if len(h) and (f2 is None or it['idx2'][h[0]] < f2):
                f2, cam2, th2 = int(it['idx2'][h[0]]), c, float(thw[h[0]])
        cands = [(x, s) for x, s in [(f1, 'H1'), (f2, 'H2')] if x is not None]
        fa, src = min(cands) if cands else (None, None)
        tr = it['truth']
        r = dict(H1=f1, H2=f2, H2_camera=cam2, H2_goc=None if th2 is None else round(th2, 2), bao_dong=fa, nhanh=src)
        if tr is None:
            r['loai'] = 'bao_nham' if fa is not None else 'dung_im'
            return r
        on = tr['khung_lech']
        if fa is None:
            r['loai'] = 'bo_sot'
        elif fa < on:
            r['loai'] = 'bao_som'
        else:
            r['loai'] = 'phat_hien'
            r['tre_khung'] = fa - on
        if len(tr['camera']) == 1 and cam2 is not None and (f2 is None or f2 >= on):
            r['dung_camera'] = cam2 == tr['camera'][0]
        if th2 is not None and f2 is not None and f2 >= on:
            r['dung_dau'] = bool(np.sign(th2) == np.sign(tr['goc']))
        return r

    # ---- bảng theo cảnh ở ngưỡng chính (f = 1)
    import pandas as pd
    rows = []
    for it in items:
        tr = it['truth']
        r = danh_gia(it, 1.0)
        rows.append(dict(tag=it['tag'], scene=it['scene'], so_khung=it['n_khung'],
                         goc_that=None if tr is None else tr['goc'], khung_lech=None if tr is None else tr['khung_lech'],
                         camera_that=None if tr is None else ('cả 6' if len(tr['camera']) == 6 else ','.join(tr['camera'])),
                         **r))
    res = pd.DataFrame(rows)
    res.to_csv(out / 'ket_qua_theo_canh.csv', index=False, encoding='utf-8-sig')

    # ---- tóm tắt theo kịch bản
    def pct(k, n):
        return f'{k}/{n} ({100 * k / n:.0f}%)' if n else '–'
    lines = ['# Bộ giám sát lệch camera trên nhiều cảnh', '',
             f'- Chia cảnh: {mo_ta_chia}.',
             f'- Ngưỡng (margin {a.margin} × lớn nhất trên cảnh hiệu chỉnh): H1 = {h1_thr:.2f}, H2 = {h2_thr:.2f}.',
             '- Mọi con số dưới đây chỉ tính trên cảnh đánh giá.', '',
             '## Báo nhầm (cảnh không lệch)', '']
    clean = res[res.goc_that.isna()]
    n_fa = int((clean.loai == 'bao_nham').sum())
    gio = clean.so_khung.sum() * FRAME_SEC / 3600
    lines += [f'- {pct(n_fa, len(clean))} cảnh không lệch có báo động; tổng thời gian lái {gio * 60:.0f} phút '
              f'→ khoảng {n_fa / gio:.1f} lần báo nhầm mỗi giờ.' if gio > 0 else '- Không có cảnh không lệch để đo.', '']
    lines += ['## Phát hiện (cảnh có lệch)', '',
              '| Kịch bản | Số cảnh | Phát hiện | Báo trước khi lệch | Độ trễ trung vị | Đúng camera (khi chỉ 1 camera lệch) | Đúng dấu góc (H2) |',
              '|---|---|---|---|---|---|---|']
    tong_det = tong_n = 0
    for tag, g in res[res.goc_that.notna()].groupby('tag', sort=False):
        n = len(g); det = int((g.loai == 'phat_hien').sum()); som = int((g.loai == 'bao_som').sum())
        tong_det += det; tong_n += n
        tre = g.tre_khung.dropna() if 'tre_khung' in g else pd.Series(dtype=float)
        dc = g.dung_camera.dropna() if 'dung_camera' in g else pd.Series(dtype=float)
        dd = g.dung_dau.dropna() if 'dung_dau' in g else pd.Series(dtype=float)
        lines.append(f"| {tag} | {n} | {pct(det, n)} | {som} | "
                     f"{'–' if tre.empty else f'{tre.median():.0f} khung ({tre.median() * FRAME_SEC:.1f} s)'} | "
                     f"{'–' if dc.empty else pct(int(dc.astype(bool).sum()), len(dc))} | "
                     f"{'–' if dd.empty else pct(int(dd.astype(bool).sum()), len(dd))} |")
    lines += ['', f'**Tổng:** phát hiện {pct(tong_det, tong_n)} trường hợp lệch; báo nhầm {pct(n_fa, len(clean))} cảnh không lệch.', '']

    # ---- đường cong đánh đổi
    roc = []
    for f in F_LIST:
        rr = [(it, danh_gia(it, f)) for it in items]
        c = [r for it, r in rr if it['truth'] is None]
        p = [r for it, r in rr if it['truth'] is not None]
        fa_k = sum(r['loai'] == 'bao_nham' for r in c) + 0
        som_k = sum(r['loai'] == 'bao_som' for r in p)
        det_k = sum(r['loai'] == 'phat_hien' for r in p)
        tre = [r['tre_khung'] for r in p if 'tre_khung' in r]
        roc.append(dict(he_so=f, bao_nham_canh=fa_k, so_canh_sach=len(c), ti_le_bao_nham=fa_k / max(len(c), 1),
                        bao_nham_moi_gio=fa_k / gio if gio else np.nan, bao_som=som_k,
                        phat_hien=det_k, so_canh_lech=len(p), ti_le_phat_hien=det_k / max(len(p), 1),
                        tre_trung_vi_khung=float(np.median(tre)) if tre else np.nan))
    roc = pd.DataFrame(roc)
    roc.to_csv(out / 'duong_danh_doi.csv', index=False, encoding='utf-8-sig')
    lines += ['## Đánh đổi báo nhầm / phát hiện khi đổi ngưỡng', '',
              'Hệ số f nhân vào cả hai ngưỡng (f = 1 là ngưỡng chính ở trên).', '',
              '| f | Báo nhầm (cảnh) | Báo nhầm / giờ | Báo trước khi lệch | Phát hiện | Trễ trung vị |', '|---|---|---|---|---|---|']
    for r in roc.itertuples():
        lines.append(f'| {r.he_so:g} | {r.bao_nham_canh}/{r.so_canh_sach} | {r.bao_nham_moi_gio:.1f} | {r.bao_som} | '
                     f'{r.phat_hien}/{r.so_canh_lech} ({100 * r.ti_le_phat_hien:.0f}%) | '
                     f"{'–' if not np.isfinite(r.tre_trung_vi_khung) else f'{r.tre_trung_vi_khung:.0f} khung'} |")

    # ---- mAP từng kịch bản (nếu có summary.json)
    maps = []
    for tag in files:
        f = Path(a.results) / tag / 'summary.json'
        if f.exists():
            s = json.load(open(f, encoding='utf-8'))
            if 'mAP' in s:
                maps.append(f"| {tag} | {s['mAP']:.1f} | {s['NDS']:.1f} | {s.get('mATE', float('nan')):.3f} | {s.get('mAOE', float('nan')):.3f} |")
    if maps:
        lines += ['', '## Độ chính xác của StreamPETR theo kịch bản (toàn bộ cảnh)', '',
                  '| Lần chạy | mAP | NDS | mATE | mAOE |', '|---|---|---|---|---|'] + maps

    (out / 'tom_tat.md').write_text('\n'.join(lines), encoding='utf-8')
    json.dump(dict(h1=h1_thr, h2=h2_thr, margin=a.margin, scale_h1=scale, s2_floor=s2_floor, chia=mo_ta_chia,
                   calib=[f'{t}/{s}' for t, s in calib_pairs]),
              open(out / 'nguong.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 4.5))
        ax.plot(roc.bao_nham_moi_gio, 100 * roc.ti_le_phat_hien, 'o-', color='#2459c4')
        for r in roc.itertuples():
            ax.annotate(f'f={r.he_so:g}', (r.bao_nham_moi_gio, 100 * r.ti_le_phat_hien), fontsize=8,
                        xytext=(4, -10), textcoords='offset points')
        ax.set_xlabel('Báo nhầm mỗi giờ lái (cảnh đánh giá)')
        ax.set_ylabel('Tỉ lệ phát hiện (%)')
        ax.set_title('Đánh đổi khi đổi ngưỡng bộ giám sát')
        ax.grid(alpha=0.3)
        fig.tight_layout(); fig.savefig(out / 'duong_danh_doi.png', dpi=130); plt.close(fig)
    except Exception as e:
        print('Không vẽ được đồ thị:', e)

    print('\n'.join(lines))
    print(f'\nĐã lưu vào {out.resolve()} sau {time.time() - t0:.0f}s')


if __name__ == '__main__':
    main()
