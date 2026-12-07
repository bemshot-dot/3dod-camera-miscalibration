# Slide và báo cáo dự án

Báo cáo đầy đủ: `../BAO_CAO_DU_AN.pdf`.

Thư mục này là bản sao mã nguồn của bộ slide (14 slide):
- `project/deck.json`: thứ tự slide, `project/deck.css`: kiểu chữ và màu, `project/slides/*.html`: từng slide (ghi chú lời nói nằm trong thẻ `<aside>`).
- `xem_slide.html`: xem cả bộ slide kèm ghi chú trên máy. Mở bằng PowerShell:

```powershell
python -m http.server 8771 --directory "D:\3DOD\streampert1\slide"
```

rồi vào `http://localhost:8771/xem_slide.html`. Cần mạng để tải font; không có mạng thì chữ dùng font thay thế.

