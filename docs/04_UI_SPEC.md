# Giao diện HCT — cập nhật UX 28/11/2026

## Phạm vi bất biến

Chỉ trình bày dữ liệu đã lưu. Không đổi schema, công thức, mốc, ngưỡng,
trọng số chính thức, golden, mô hình hoặc kết quả kiểm chứng. UI truy vấn
hct.db chỉ đọc, không fit/evaluate hay gọi API thị trường.

## Khung và hành trình

- Sidebar tím đậm: HCT ANALYTICS, ba chương dọc, tốc độ phát lại,
  Chú giải chỉ số, Nền động. Không có hàng tab chính ngang.
- Hero 250 px: ảnh Bull & Bear cover, thấy bò, overlay trái để chữ rõ.
  Tiêu đề cố định và một câu phụ ngắn theo chương.
- Một hàng điều khiển trong hero: Phát lại/Trực tiếp, một pill nguồn,
  ngày train/test, Làm mới, tin gần nhất. Header trong suốt không chặn chuột.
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
| 1 · Bức tranh thị trường | Tổng quan | Bốn thẻ số thật, 12 mốc, Phát/Dừng, bộ lọc đồng thời, phân bố S |
| | Danh sách mã | Chọn dòng mở Chương 2, CSV đủ số gốc |
| | Chưa chấm điểm | Mã/lý do thiếu điểm ở mốc đang xem |
| | Dữ liệu & giải thích | Chất lượng cả phiên, chú giải dùng chung, nguồn, UTC+7 |
| 2 · Câu chuyện một mã | Diễn biến | S/Q/D chung giờ, dấu yếu đi và giờ, vùng mức theo model |
| | So sánh mã | Tối đa ba mã, S 0–100 |
| | Các lần cảnh báo | Các lần yếu đi và điều quan sát sau 15 phút giao dịch |
| 3 · Kiểm chứng mô hình | Kết quả chính | Nhóm tất cả/phía/mốc, AUC/Brier đã lưu, CI có sẵn, một kết luận |
| | So sánh cặp | Bổ sung sau khi thấy kết quả; hiệu AUC/CI đã lưu; khoảng chứa 0 chưa phân biệt được |
| | Độ nhạy trọng số | Độ nhạy chính thức, sandbox có nhãn không thay kiểm chứng |
| | Giới hạn | Số phiên, nhóm/phía, phạm vi suy rộng; nhãn stream 14:45:30, DEC-1 giữ nguyên |

## Trạng thái và cách đọc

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
lệnh live xử lý SQLite chạy riêng.

## Kiểm tra

AppTest ba chương/mọi tab con năm phiên, mặc định có điểm, không None/nan,
mỗi biểu đồ có Cách đọc, hành trình/chọn dòng đúng. Headless 17/23, hai kích thước,
bật/tắt clip QA; kiểm font, căn hàng, tràn/cắt/scroll, nội dung so footer.
Audit: out/ui_check/UX_AUDIT.md.
