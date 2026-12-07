# Dựng lại báo cáo PDF

```powershell
cd "D:\3DOD\streampert1\bao_cao_pdf"
python tao_bao_cao.py
```

Lệnh này tự in PDF bằng Microsoft Edge (chạy ẩn, hai lượt để điền số trang mục lục), đóng số trang bằng PyMuPDF và ghi đè `..\BAO_CAO_DU_AN.pdf`.

- `noi_dung.html`: toàn bộ chữ của báo cáo. Ký hiệu `<<eq:...>>`, `<<fig:...|chú thích>>`, `<<tab:...|chú thích>>`, `<<alg:...|tên>>` được thay bằng công thức, hình, bảng, thuật toán đã đánh số theo chương; `[[eq:...]]`, `[[fig:...]]`, `[[tab:...]]` là tham chiếu chéo.
- `tao_bao_cao.py`: số liệu, công thức (MathML), biểu đồ (SVG), bảng sinh từ dữ liệu, kiểu trình bày. Số liệu theo cảnh (độ trễ phát hiện, góc ước lượng) được đọc trực tiếp từ `ket_qua_theo_canh.csv` và `uoc_luong_canh.json` trong `thử nghiệm dự án lớn\val_day_du\`.
- Font: Times New Roman cho chữ, Cambria Math cho công thức (có sẵn trên Windows).
- Thư mục `_tam\` chỉ chứa file trung gian, xoá được.
