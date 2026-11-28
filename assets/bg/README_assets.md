# Nền chuyển động

Mặc định dùng **bg.gif** đã cung cấp, giữ nguyên byte và tốc độ gốc.
Thứ tự chọn: **bg.gif → bg.webm → bg.mp4**. Nếu muốn dùng video thay GIF,
đổi tên hoặc chuyển GIF ra khỏi thư mục này, rồi đặt clip với tên tương ứng.
Streamlit phục vụ tệp qua static serving đã bật trong `.streamlit/config.toml`.
Chạy từ thư mục dự án: `streamlit run hct/app/main.py`.

- 1280×720 hoặc 1920×1080; 10–15 giây, lặp mượt, chuyển động nhẹ.
- Không chữ, không âm thanh; tông tím lavender – kem – champagne.
- Dưới 8 MB; WebM hoặc MP4 H.264 để tối ưu hiệu năng.
- Chỉ phủ phần nội dung, giữ tỷ lệ bằng `cover`, không chặn chuột.
- Công tắc Nền động mặc định bật. Giảm chuyển động dùng ảnh đầu của GIF
  hoặc gradient với video; tắt công tắc hoặc không có tệp thì dùng gradient.

Không tự đổi GIF thành video và không sửa tốc độ hay nội dung GIF gốc.
Video dùng trong ảnh QA là clip gradient thử riêng ở `out/ui_check/qa_video/`,
không phải video bạn cung cấp và không được đưa vào nền mặc định của app.
