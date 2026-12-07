"""Gom kết quả val đầy đủ thành bao_cao_val/data.json cho trang index.html.

python xuat_bao_cao.py --gs ..\\ket_qua_giam_sat_val --val ..\\ket_qua_val
Xem: python -m http.server 8766 --directory bao_cao_val  →  http://localhost:8766
"""
import argparse
import csv
import json
import math
from pathlib import Path


def so(x):
    if x in (None, ''):
        return None
    try:
        v = float(x)
    except ValueError:
        return {'True': True, 'False': False}.get(x, x)
    return None if math.isnan(v) else (int(v) if v.is_integer() else v)


def doc_csv(p):
    with open(p, encoding='utf-8-sig') as f:
        return [{k: so(v) for k, v in r.items()} for r in csv.DictReader(f)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gs', required=True, help='thư mục ra của giam_sat_val.py')
    ap.add_argument('--val', default=None, help='thư mục ket_qua_val (để lấy mAP, kich_ban.json)')
    ap.add_argument('--out', default=str(Path(__file__).parent / 'data.json'))
    ap.add_argument('--nhan', default='nuScenes val đầy đủ')
    a = ap.parse_args()
    gs = Path(a.gs)
    d = dict(nhan=a.nhan, nguong=json.load(open(gs / 'nguong.json', encoding='utf-8')),
             canh=doc_csv(gs / 'ket_qua_theo_canh.csv'), danh_doi=doc_csv(gs / 'duong_danh_doi.csv'),
             chuoi=json.load(open(gs / 'chuoi.json', encoding='utf-8')), map=[], kich_ban={})
    if a.val:
        for p in sorted(Path(a.val).glob('*/summary.json')):
            s = json.load(open(p, encoding='utf-8'))
            if 'mAP' in s:
                d['map'].append(dict(tag=p.parent.name, **{k: s.get(k) for k in
                                ['mAP', 'NDS', 'mATE', 'mASE', 'mAOE', 'giay']}))
        for p in sorted(Path(a.val).glob('*/kich_ban.json')):
            k = json.load(open(p, encoding='utf-8'))
            d['kich_ban'][p.parent.name] = dict(mo_ta=k.get('mo_ta'), truc=k.get('truc'))
    json.dump(d, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('Đã ghi', a.out, f"({len(d['canh'])} dòng cảnh, {len(d['chuoi']['items'])} chuỗi, {len(d['map'])} mAP)")


if __name__ == '__main__':
    main()
