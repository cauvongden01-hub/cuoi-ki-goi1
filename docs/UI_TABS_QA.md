# Kiểm tra bố cục tab — 27/11/2026

Đây là báo cáo lịch sử của bố cục bốn tab. Yêu cầu khôi phục ba chương sau
đó đã thay thế bố cục này; xem [UI_NARRATIVE_QA.md](UI_NARRATIVE_QA.md).

Thay thế bố cục ba chương kéo dài bằng bốn tab chính. Không thay dữ liệu, DB, công thức, ngưỡng, golden hoặc kết quả kiểm chứng.

| Tab chính | Tab con |
|---|---|
| Thị trường | Tổng quan; Danh sách mã; Chưa chấm điểm |
| Một mã | Diễn biến; So sánh mã; Các lần cảnh báo |
| Kiểm chứng | Kết quả chính; So sánh cặp; Độ nhạy trọng số; Giới hạn |
| Dữ liệu & giải thích | Chất lượng và từ điển chung, không chia thêm tab |

## Bố cục và kiểm tra headless

- Playwright headless chụp đủ 11 màn hình ở 1440×900 và 1920×1080: 22 ảnh trong `out/ui_check/tabs/after/`, có `index.html` và kết quả đo JSON. Công cụ chạy lại: `python tools/ui_tabs_check.py --help`.
- Đã xem bộ ảnh: không tràn ngang, không phải cuộn trang, nội dung không chạm chân trang. Thanh đầu trang cao khoảng 118 px. Không dùng cách giấu phần nội dung tràn để đạt kiểm tra.
- Bảng dài và từ điển cuộn bên trong khung cố định; đây là cuộn có chủ đích. Tab rỗng hiển thị thông báo, không bịa dữ liệu.
- Đã bỏ sidebar điều hướng, hero lớn, khối hành trình và mô tả lặp. Miễn trừ chỉ xuất hiện một lần ở chân trang cố định. Ảnh nền trang giữ độ mờ thấp.
- Mỗi biểu đồ có hai dòng “Cách đọc” và “Ý nghĩa”; chú thích và tooltip dùng chung `hct/app/help_texts.py`.

## Tương tác và tính toàn vẹn

- Chọn hàng bằng ô chọn dòng của bảng mở đúng tab Một mã → Diễn biến, giữ mã và ngày đang xem. Giữ sắp xếp, bộ lọc và xuất CSV với độ chính xác gốc.
- Kiểm tra headless chuyển Phát lại → Trực tiếp → Phát lại, giữ ngày phát lại; thanh đầu trang Trực tiếp khi trống vẫn khoảng 118 px.
- AppTest đi qua mọi tab/tab con cho đủ năm ngày 17, 18, 19, 20, 23/11; kiểm tra thiếu dữ liệu, nguồn mock/thật, dữ liệu cũ, chọn mốc/phía/mã và miễn trừ duy nhất.
- Bảng không hiện chuỗi `None`/`nan`; biểu đồ đều có phần hướng dẫn. Thử nghiệm trọng số chỉ đổi bản xem trước; kết quả chính thức đọc từ dữ liệu đã lưu.
- Lịch sử cảnh báo chỉ trình bày các cờ cảnh báo và kết quả theo lưới đã lưu; không fit, không chạy lại evaluate hay bootstrap dữ liệu thật.
- Đối chiếu chỉ đọc với DB chính thức: `models` 1 dòng, `scores` 6.084 dòng, `observations` 310 dòng, `eval_results` 131 dòng đều giống nguyên bản.

Không còn tab phải cuộn toàn trang ở hai kích thước đã kiểm tra. Màn hình thấp hơn 900 px hoặc phóng to chữ có thể cần cuộn để giữ khả năng đọc.

Kiểm thử đầy đủ: `python -m pytest -q -p no:cacheprovider` — **248 passed in 589.61s (9:49)**. Log UTF-8: `out/ui_check/pytest_tabs_final.txt`.
