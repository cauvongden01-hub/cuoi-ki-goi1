# Tài nguyên giao diện

Hướng dẫn hiện tại: [assets/bg/README_assets.md](assets/bg/README_assets.md).
Ưu tiên `assets/bg/bg.webm`, sau đó `bg.mp4`; thiếu clip dùng gradient.
GIF cũ giữ nguyên, không còn tự chọn làm nền theo yêu cầu UX mới.

- Hero: `hct/app/assets/bull-bear-header.png`, cover và gradient trái sang phải.
- Be Vietnam Pro cục bộ ở `hct/app/assets/fonts/`, kèm OFL và nguồn.
  Merriweather giữ như tài nguyên cũ, không dùng trong giao diện hiện tại.
- Static serving đã bật. Tệp xuất theo hash vào `hct/app/static/`;
  không cần mạng để tải font/ảnh/video.
- Video dưới nội dung, không nhận chuột; lớp phủ kem và thẻ sáng giữ dữ liệu dễ đọc.
  Tắt Nền động để gỡ video khỏi trang.
- Giảm chuyển động dùng gradient; source video chỉ được chọn khi không yêu cầu giảm chuyển động.

Chạy `streamlit run hct/app/main.py`. Sau đổi theme, Ctrl+C chạy lại và Ctrl+F5.
Không thêm thư viện runtime. Không đặt khóa hoặc dữ liệu thị trường vào assets/commit.
