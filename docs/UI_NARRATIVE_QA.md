# Khôi phục khung ba chương — 27/11/2026

Cập nhật nền ngày 28/11 sau phản hồi: hiển thị toàn bộ GIF bằng `contain`,
không cắt hình; overlay chỉ khoảng 15%, gradient ở phần dư. Ảnh kiểm mới:
`out/ui_check/background_contain/`. Các mô tả cover của lượt kiểm trước là
lịch sử, không phải cách hiển thị nền động hiện tại.

Yêu cầu mới thay bố cục tab chính ngang của commit `6bd7eeb`, lấy phong cách
khung từ `e8df69b` và giữ tab con, tooltip, bảng và biểu đồ đã cải thiện.
Không sửa backend, DB, công thức, mốc, ngưỡng, mô hình hay kết quả kiểm chứng.

## Cấu trúc cuối

| Chương ở sidebar | Tab con |
|---|---|
| 1 · Bức tranh thị trường | Tổng quan; Danh sách mã; Chưa chấm điểm; Dữ liệu & giải thích |
| 2 · Câu chuyện một mã | Diễn biến; So sánh mã; Các lần cảnh báo |
| 3 · Kiểm chứng mô hình | Kết quả chính; So sánh cặp; Độ nhạy trọng số; Giới hạn |

Sidebar tím đậm có logo chữ, ba nút chương thật, tốc độ phát lại, nút chú
giải và công tắc nền động. Chú giải mở đúng tab con của Chương 1. Hero dùng
ảnh Bull & Bear đã cung cấp, giữ đầu con bò, overlay kem để đọc chữ. Nguồn,
ngày train/test và Làm mới là một hàng widget thật. Không chép số từ mẫu.

Tab con ở giữa ngay dưới hero, dạng pill, fade 180 ms; giảm chuyển động tắt
fade. Một thẻ Tiếp tục hành trình sau phần nội dung, không lặp ở các panel,
chuyển vòng 1 → 2 → 3 → 1, giữ ngày và mã. Một miễn trừ cố định duy nhất.

## Nền và khả năng đọc

`assets/bg/bg.gif` là bản sao nguyên byte từ GIF người dùng cung cấp. Ưu
tiên GIF, rồi WebM, rồi MP4; không có file thì gradient. Phục vụ tĩnh với
URL theo nội dung, không đưa media vào gói widget mỗi lần tương tác. Nền
giữ tỷ lệ cover, chỉ phủ vùng nội dung, không hero/sidebar, không nhận chuột.
Overlay kem và thẻ kính mờ giúp bảng và chữ dễ đọc. Xem README_assets.md.

Công tắc tắt gỡ media, bật lại bắt đầu phát lại. Giảm chuyển động ẩn media
bằng CSS; video ẩn có thể vẫn tải/giải mã, muốn dừng hẳn thì tắt công tắc.
Không có timer Python từ ảnh/video; lịch refresh live/replay giữ nguyên.

## Đối chiếu với mẫu

- Giữ cấu trúc sidebar trái, hero rộng, lavender/kem/champagne, pill, thẻ
  bo góc, bóng nhẹ, bảng và biểu đồ là thành phần có chức năng.
- Khác mẫu: không đặt bảng và toàn bộ biểu đồ/chất lượng lên cùng một trang
  vì yêu cầu tab con và vừa một màn hình. Chất lượng nằm ở tab con riêng.
- Không thêm yêu thích, số so với phiên trước hoặc số minh họa. Hero dùng
  đúng asset Bull & Bear hiện có, không ghép toàn mockup thành ảnh nền.
- Mẫu gốc chỉ có trong hội thoại, không có file mockup trong workspace để
  tạo ảnh ghép đối chiếu tự động. Đã đối chiếu bố cục với ảnh trong yêu cầu;
  bộ ảnh headless lưu riêng để người dùng mở so sánh trực tiếp.
- Bảng nhiều dòng và từ điển cuộn nội bộ. Màn hình nhỏ/thấp hơn các kích
  thước kiểm tra có thể cần cuộn để giữ chữ đọc được.

## Kiểm tra

AppTest kiểm tất cả chương/tab con cho 5 ngày, không lỗi, không None/nan
trong phần hiển thị, mỗi biểu đồ có Cách đọc/Ý nghĩa, một footer. Test riêng
cho nút hành trình/chú giải, giữ ngày/mã, tùy chọn nền và ba định dạng.

Playwright headless chụp ngày 17 và 23/11 ở 1440×900 và 1920×1080, nền bật
và tắt; lưu tại `out/ui_check/chapters/release/`. Không dùng Computer Use.
Lệnh chạy lại: `python tools/ui_tabs_check.py --phase release` sau khi khởi
động Streamlit ở localhost:8510 (hoặc truyền `--url`). Ảnh giữ đúng viewport,
không tăng chiều cao; JSON đo tràn trang, mép dưới, hero, media và chú thích.

Bộ ảnh cuối và gallery là `out/ui_check/chapters/release/` (88 ảnh). Đã xem
qua các trang ảnh tổng hợp trong `out/ui_check/chapters/release_review/`, cùng ảnh
gốc ở hai độ rộng. Sau khi rút padding cảnh báo và căn khung lọc cùng chiều
cao biểu đồ, đã chụp lại các panel thay đổi và ghép số đo vào cùng ma trận:
không cuộn trang, không tràn ngang, không nội dung bị chân trang che, không
exception. Bảng/từ điển vẫn cuộn nội bộ khi dài.

Đã chụp lại toàn bộ ma trận sau khi sửa khoảng trống header của sidebar và
margin âm mặc định của Markdown làm lệch pill nguồn 8 px. Bộ đo cuối còn
kiểm tra nguồn/ngày/Làm mới cùng chiều cao và cùng tọa độ trên.

Lượt chụp cuối hoàn tất ngày 28/11: **88/88** màn hình có scroll = 0,
controlsAligned = true, không exception hoặc tràn ngang. Thời gian chuyển
tab đến khi chụp trung vị **1,44 giây**, lớn nhất **3,43 giây**, trong đó có
**1,3 giây đợi chủ động** của công cụ; đây không phải phép đo FPS. CSS fade
180 ms và tắt fade khi giảm chuyển động đã được kiểm headless riêng, kết
quả `out/ui_check/chapters/fade.json`.

Headless còn xác nhận chọn hàng mở đúng mã; nút thật chuyển vòng ba chương
giữ mã/ngày; GIF giữ nguyên phần tử DOM sau đổi tab và mốc giờ; trong khoảng
đứng yên 2,2 giây không có thay đổi trạng thái chạy script do nền. Khi giảm
chuyển động, media bị ẩn. Kết quả: `out/ui_check/chapters/interactions.json`.
WebM tổng hợp nhỏ tạo bằng MediaRecorder của trình duyệt đã phát lặp, muted,
được phục vụ đúng `video/webm`; kết quả `out/ui_check/video_formats/result.json`.
Ba nhánh GIF/WebM/MP4 cũng được kiểm bằng test markup. Không gọi API thật.

Ảnh hero và font cục bộ cũng được phục vụ bằng URL tĩnh ổn định để không gửi
lại chuỗi base64 lớn trong từng lần đổi bộ lọc. Không thêm thư viện runtime.

Toàn bộ kiểm thử cuối: `python -m pytest -q -p no:cacheprovider` — **254 passed
in 807.47s (13:27)**. Log UTF-8: `out/ui_check/pytest_narrative_final.txt`.
Lượt đầu còn một assertion bám vào hộp `st.info` cũ ở trạng thái mã không
kẹt; trạng thái này nay dùng caption gọn, nên test đã được cập nhật theo
phần trình bày rồi chạy lại toàn bộ. Không sửa logic dữ liệu để làm test xanh.

Đối chiếu chỉ đọc với DB chính thức: `models` 1 dòng, `scores` 6.084 dòng,
`observations` 310 dòng, `eval_results` 131 dòng khớp từng giá trị. Không
chạy fit/evaluate dữ liệu thật, không đọc khóa hoặc chạy collector.
