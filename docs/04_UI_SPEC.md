# Giao diện HCT — cập nhật UX 28/11/2026

## Phạm vi bất biến

Chỉ trình bày dữ liệu đã lưu. Không đổi schema, công thức, mốc, ngưỡng,
trọng số chính thức, golden, mô hình hoặc kết quả kiểm chứng. UI truy vấn
hct.db chỉ đọc, không fit/evaluate hay gọi API thị trường.

## Khung và hành trình

- Sidebar tím đậm: HCT ANALYTICS, ba chương dọc,
  Chú giải chỉ số, Nền động. Không có hàng tab chính ngang.
- Hero 250 px: ảnh Bull & Bear cover, thấy bò, overlay trái để chữ rõ.
  Tiêu đề cố định và một câu phụ ngắn theo chương.
- Công tắc phân đoạn Phát lại/Trực tiếp ở góc trên bên phải hero, tách khỏi
  hàng bên dưới gồm một pill nguồn, ngày train/test và Làm mới. Tin gần nhất
  chỉ ở hero khi Phát lại. Trực tiếp chỉ có một dòng giờ cập nhật ở thanh dưới.
  Ngày Trực tiếp khóa vào hôm nay, có tooltip và dấu ⓘ giải thích.
- Be Vietnam Pro cục bộ cả bảng/Plotly; nội dung từ 14 px, chú thích từ 12 px.
  Trần tím, Sàn cam, dấu yếu đi đỏ; Mỏng/Vừa/Dày dùng đúng ngưỡng đã fit.
- Tab con pill dưới hero, fade 180 ms; câu tóm tắt theo dữ liệu ngay dưới tab.
  Thiết kế 1440×900 và 1920×1080; bảng dài cuộn trong khung,
  không thu nhỏ chữ hoặc ẩn nội dung để ép trang.
- Một thẻ Tiếp tục hành trình cuối chương với nút thật, giữ ngày/mã;
  Chương 3 về Chương 1. Một footer theo luồng, duy nhất:
  “Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.”

## Nội dung

| Chương | Tab con | Nội dung |
|---|---|---|
| 1 · Bức tranh thị trường | Tổng quan | Bốn thẻ số thật, bộ lọc đồng thời, phân bố S; dùng thanh phát chung |
| | Danh sách mã | Chọn dòng mở Chương 2, CSV đủ số gốc |
| | Chất lượng dữ liệu | Ba thẻ tin nhận/chấp nhận/loại, chi tiết cả phiên đủ dòng, nguồn và giờ cập nhật |
| 2 · Câu chuyện một mã | Diễn biến | S/Q/D chung giờ, dấu yếu đi và giờ, vùng mức theo model |
| | So sánh mã | Tối đa ba mã, S 0–100 |
| | Các lần cảnh báo | Các lần yếu đi và điều quan sát sau 15 phút giao dịch |
| 3 · Kiểm chứng mô hình | Kết quả chính | Nhóm tất cả/phía/mốc, AUC/Brier đã lưu, CI có sẵn, một kết luận |
| | So sánh cặp | Bổ sung sau khi thấy kết quả; hiệu AUC/CI đã lưu; khoảng chứa 0 chưa phân biệt được |
| | Độ nhạy trọng số | Độ nhạy chính thức, sandbox có nhãn không thay kiểm chứng |
| | Giới hạn | Số phiên, nhóm/phía, phạm vi suy rộng; nhãn stream 14:45:30, DEC-1 giữ nguyên |

Chú giải chỉ số là trang riêng, mở bằng mục ⓘ dưới ba chương ở sidebar;
mục đang mở được tô nổi bật. Trang có bốn tab con trải đều chiều ngang:
Chỉ số và trạng thái hàng chờ / Cách điểm S được tính / Các thuật ngữ
kiểm chứng / Giờ giao dịch và múi giờ. Mười chỉ số và năm thuật ngữ giữ
nguyên ví dụ minh họa; ba bước chấm điểm đặt trong ba thẻ cao đều nhau,
ngưỡng đã lưu ở hàng riêng bên dưới. Giờ sàn và lưới mốc UTC+7 đặt trong
hai thẻ song song cân đối. Nội dung dùng chung `help_texts.py` với
tooltip. Ví dụ được ghi rõ chỉ để giải thích, không phải dữ liệu của mã.
Quay lại chương giữ ngày/mã; nút hành trình ở Chú giải về chương vừa xem.

Mã chưa chấm chỉ có một dòng mở rộng ngay trên bảng Danh sách mã khi
số lượng lớn hơn không; lý do dùng lời đời thường. Không có tab trống.
Bảng tối đa 12 dòng tự giãn; bảng dài cuộn rõ ràng, có dòng “Cuộn để xem thêm”.
Riêng bảng chất lượng và bảng Chú giải trải đủ mọi dòng, trang cuộn tự nhiên,
không cuộn bên trong bảng. Không ép vừa màn hình bằng cách cắt dòng.
Chú thích dùng chung cỡ 12,5 px, cùng khoảng cách; CSV ở hàng riêng phía dưới.
Lưới dùng khoảng cách 16 px; hành trình cách nội dung 24 px, không ghim đáy.

## Trạng thái và cách đọc

Thanh phát lại dùng chung nằm ngay dưới hero, trước tab con, rộng bằng hero,
cao 72 px ở desktop. Một nút Phát/Dừng (Ctrl+Space), lùi/tiến một mốc,
thanh chọn giờ, tốc độ 1x/10x/60x và trạng thái; không lặp tốc độ ở sidebar.
Dừng hoặc kéo/lùi/tiến giữ nguyên mốc. Cuối 14:45 tự dừng, nút đổi thành
Phát lại từ đầu. Chuyển Chương 1↔2 giữ mốc; Chương 2 đánh dấu mốc trên chuỗi
cả phiên, giữ nguyên các giá trị và CSV. Chương 3 dừng phát, làm mờ/vô hiệu
thanh và ghi “Kiểm chứng dùng cả 5 phiên, không phụ thuộc mốc giờ”.

Giữ nguyên 12 mốc quan sát chính thức. 14:45 chỉ là điểm cuối trên thanh
hiển thị; dùng điểm đã lưu gần nhất không muộn hơn con trỏ, ghi rõ giờ đó,
không tạo thêm quan sát hoặc tính điểm mới.

Trực tiếp thay thanh trượt bằng trạng thái cập nhật và nút Tạm dừng cập nhật.
Tạm dừng giữ bản chụp dữ liệu/metadata trong bộ nhớ phiên Streamlit, ngừng
nhịp tự đọc lại 30 giây; collector và bộ xử lý bên ngoài vẫn chạy. Tiếp tục
đọc lại dữ liệu mới nhất ngay; đổi chế độ thoát trạng thái tạm dừng.
Chú giải không có thanh phát vì không phụ thuộc thời gian.

Trên cùng hàng Trực tiếp còn có nhóm Thu thập: trạng thái chạy/dừng/lỗi,
nút Bật và Tắt cùng kích thước 44 px; lý do bị khóa nằm ngay cạnh. Chỉ một
nút được phép sáng, theo quyền điều khiển của bộ quản lý collector hiện có;
lỗi khi tiến trình đã dừng vẫn được bật lại nếu bộ quản lý cho phép.
Không có nhóm này ở sidebar hoặc trong Phát lại. PID/kiểm tra cấu hình/
giờ giao dịch/tiến trình con/khóa liên tiến trình/dừng sạch giữ nguyên.
Nhịp 30 giây cập nhật trạng thái collector kể cả khi đóng băng dữ liệu hiển thị.
Chưa có dữ liệu hôm nay thì thông báo gợi ý Bấm Bật nếu bộ thu đang dừng và
được phép khởi chạy; các trường hợp khác gợi ý Phát lại. Không in lỗi SDK,
đường dẫn hoặc thông tin khóa lên giao diện.

- Mặc định ngày test mới nhất, mốc cuối có dữ liệu. Chương 2 ưu tiên mã đang
  kẹt có điểm rồi mã có điểm trong ngày; không chọn theo chữ cái.
- Thiếu điểm hợp lệ không vẽ đường trống; thông báo và tối đa ba nút chọn
  mã khác. Chọn dòng/hành trình giữ đúng ngày/mã.
- help_texts.py là nguồn chung cho nhãn, tooltip và giải thích. Nhãn cột
  native dạng gọn; tooltip giữ đầy đủ tên/ký hiệu/đơn vị. Q là số cổ phiếu,
  không thể suy ra số người từ dữ liệu.
- Mỗi biểu đồ/bảng có Cách đọc / Cho thấy ngay dưới. AUC là tỷ lệ xếp đúng cặp;
  Brier nhỏ hơn tốt hơn; CI rộng là chưa chắc. Dưới 20 quan sát giữ chưa kết luận;
  dưới 20 cụm cảnh báo tham khảo một lần. Không bịa CI chưa lưu.
- S cố định 0–100, Q/D từ 0; giờ HH:MM UTC+7, 09:00–14:45.
  Tiêu đề ngoài vùng vẽ, không đè subplot; giữ hover và zoom giờ.
- Bảng chung: sọc nhẹ, màu mức/phía/dấu yếu đi, chọn dòng và sắp xếp thật.
  Số hiển thị làm tròn, CSV đủ số. Thiếu dùng —, không None/nan.
  Canvas native có tooltip theo cột, không tooltip riêng từng ô;
  không thêm component nặng chỉ để đổi đặc tính này.

## Nền và Trực tiếp

Nền ưu tiên bg.gif (tốc độ gốc), rồi WebM/MP4; không chặn chuột, cover giữ
tỷ lệ. Video autoplay/muted/loop/playsinline. Thiếu tệp hoặc tắt thì gradient;
giảm chuyển động dùng ảnh đầu GIF hoặc gradient với video.
Xem assets/bg/README_assets.md; GIF gốc không bị sửa.

Giữ tự làm mới 30 giây, cảnh báo cũ 3 phút, chỉ hôm nay ở Trực tiếp và đúng
nguồn metadata. Điều khiển collector tùy chọn không tự bật: UI không đọc
.env, chỉ quản lý subprocess đã kiểm giả lập. Collector ghi raw;
lệnh live xử lý SQLite chạy riêng. Bật/Tắt quản lý cả hai qua nhóm tiến trình
do UI tạo. Trực tiếp đọc `data/hct_live.db`; Phát lại giữ DB đang cấu hình,
không ghi vào DB Phát lại. Tiến trình ngoài UI không bị dừng. Worker chết,
đóng máy chủ Streamlit hoặc đến 15:00 thì nhóm được dọn sạch; đóng riêng tab
trình duyệt không tắt máy chủ. Xem `LIVE_SESSION_CONTROL.md`.

## Kiểm tra

AppTest ba chương/mọi tab con năm phiên, mặc định có điểm, không None/nan,
mỗi biểu đồ có Cách đọc, hành trình/chọn dòng đúng. Headless 17/23, hai kích thước,
bật/tắt clip QA; kiểm font, căn hàng, tràn/cắt/scroll, nội dung so footer.
Audit: out/ui_check/UX_AUDIT.md.
