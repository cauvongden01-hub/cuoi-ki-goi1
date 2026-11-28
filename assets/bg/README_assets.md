# Nền chuyển động

Đặt clip của bạn tại đây với tên **bg.webm** (ưu tiên) hoặc **bg.mp4**.
Streamlit phục vụ tệp qua static serving đã bật trong `.streamlit/config.toml`.
Chạy từ thư mục dự án: `streamlit run hct/app/main.py`.

- 1280×720 hoặc 1920×1080; 10–15 giây, lặp mượt, chuyển động nhẹ.
- Không chữ, không âm thanh; tông tím lavender – kem – champagne.
- Dưới 8 MB; WebM hoặc MP4 H.264 để tối ưu hiệu năng.
- Chỉ phủ phần nội dung, giữ tỷ lệ bằng `cover`, không chặn chuột.
- Công tắc Nền động ở sidebar mặc định bật; chế độ giảm chuyển động của
  hệ điều hành dùng gradient tĩnh. Không có clip cũng dùng gradient.

Phiên bản này không tự đổi GIF cũ thành video và không sửa tệp GIF gốc.
Video dùng trong ảnh QA là clip gradient thử riêng ở `out/ui_check/qa_video/`,
không phải video bạn cung cấp và không được đưa vào nền mặc định của app.
