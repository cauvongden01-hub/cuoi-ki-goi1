# Nền chuyển động HCT Analytics

Chạy từ thư mục `hct-codex-pack`:

```powershell
streamlit run hct/app/main.py
```

`.streamlit/config.toml` đã bật `server.enableStaticServing = true`. Sau khi
đổi cấu hình server, dừng Streamlit bằng Ctrl+C rồi chạy lại lệnh trên.
Không cần collector, API hoặc khóa để hiển thị nền.

## Thay nền

Đặt file trong **`assets/bg/`** ở gốc dự án:

| Tên | Cách hiển thị | Ưu tiên |
|---|---|---|
| `bg.gif` | GIF phát khoảng 10× bản gốc, giữ trọn hình chính, nối nền mềm hai bên | 1 |
| `bg.webm` | Video tự chạy, lặp, tắt tiếng, phát trong trang | 2 |
| `bg.mp4` | Video tự chạy, lặp, tắt tiếng, phát trong trang | 3 |

Hiện tại `bg.gif` là bản ngang **551×309, 9 khung hình** bạn cung cấp, được
sao chép nguyên byte từ `hct/app/assets/bg.gif`, không nén lại hoặc sửa file
gốc. Khi hiển thị, ứng dụng tạo bản phát **khoảng 10×** (thêm khoảng 5 lần so
với bản 2× trước đó) chỉ bằng sửa trường
thời gian của GIF, giữ nguyên dữ liệu nén, màu và từng khung hình. GIF lưu
thời gian theo bước 10 ms nên bản 250 ms/khung dùng xen kẽ 20/30 ms;
một vòng giảm từ 2,25 giây còn 0,23 giây. Bản vuông cũ lưu ở
`assets/bg/archive/bg-square-original.gif`. Khi muốn dùng video, bỏ hoặc đổi tên `bg.gif` để
WebM/MP4 được chọn. Không dùng toàn ảnh mockup làm nền.

Ứng dụng tự phát hiện file, tạo bản phục vụ tĩnh có tên theo nội dung trong
`hct/app/static/`, rồi dùng URL ổn định `/app/static/background-…-10x.gif` (hoặc
WebM/MP4). Không nhúng lại dữ liệu ảnh/video vào mỗi lần đổi bộ lọc. Các bản
phục vụ tĩnh tự sinh không đưa vào Git. Thay file xong bấm **Làm mới** hoặc
khởi động lại Streamlit để nạp bản mới.

Khuyến nghị cho nền bổ sung: **1920×1080 hoặc 1280×720**, dài **10–15 giây**,
lặp mượt, chuyển động nhẹ, không chữ, không âm thanh, tông **lavender – kem –
vàng champagne**, dung lượng **dưới 8 MB**. Ưu tiên **WebM hoặc MP4 H.264**
để tối ưu hiệu năng. Hình chính dùng `contain`, không cắt hoặc kéo méo;
phần dư được nối bằng khung đầu phóng mờ, mép hình chính hòa mềm để không lộ
mảng chữ nhật. Lớp phủ kem khoảng 42–44% làm nền dịu cùng tông; bảng/biểu đồ
dùng nền kem gần đặc để chữ và dữ liệu nổi bật. Không chạy thêm một GIF thứ hai.

## Điều khiển và giới hạn

- **Nền động** trong thanh bên mặc định bật. Tắt công tắc để tạm dừng nền
  động và chuyển sang gradient tĩnh; bật lại sẽ bắt đầu phát lại.
- Khi hệ điều hành bật giảm chuyển động (`prefers-reduced-motion`), GIF dùng
  ảnh tĩnh trích nguyên khung đầu, vẫn thấy núi và ký hiệu chứng khoán;
  sidebar giải thích vì sao ảnh không chạy. Hiệu ứng chuyển tab bị tắt.
  Video bị ẩn bởi CSS và dùng gradient; để dừng
  hẳn việc tải/giải mã video, tắt công tắc Nền động.
- Nền chỉ phủ phần nội dung bên dưới hero, bên phải sidebar, không chặn
  chuột. Overlay kem và các thẻ kính mờ giữ chữ, bảng và biểu đồ dễ đọc.
- Không có file phù hợp thì dùng gradient; không hiện lỗi, không bịa dữ liệu.
- URL và phần tử nền giữ ổn định qua tương tác trong cùng phiên, trong khả
  năng cập nhật DOM của Streamlit. Reload trình duyệt, đổi file hoặc tắt/bật
  nền sẽ khởi động lại; không cam kết giữ thời điểm phát qua các thao tác đó.
- Nền không có timer Python, không tự gây rerun. Phiên Trực tiếp và Phát lại
  vẫn dùng lịch làm mới riêng vốn có của ứng dụng.
