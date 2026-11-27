# 04 — Giao diện một màn hình, cập nhật 27/11/2026

Thay thế bố cục ba chương trước đây theo yêu cầu mới. Chỉ thay trình bày;
giữ nguyên dữ liệu, công thức, mốc, ngưỡng, schema và kiểm chứng chính thức.
Điểm vào vẫn là `streamlit run hct/app/main.py`.

## Khung chung

- Bốn tab chính cố định phía trên, không sidebar điều hướng, không khối
  “Tiếp tục hành trình”, không giới thiệu chương hoặc chất lượng dữ liệu lặp.
- Header tối đa 120 px: tên, một pill nguồn đúng metadata real/mock, chế độ,
  ngày có nhãn train/test, tốc độ phát lại, Làm mới, giờ cập nhật UTC+7.
- Một footer cố định duy nhất: “Công cụ học thuật, không phải khuyến nghị
  đầu tư. Không đặt lệnh.”
- Mỗi màn hình vừa 1440×900 và 1920×1080 ở 100%. Không ẩn nội dung tràn trang
  bằng CSS; bảng dài/giải thích dài cuộn trong khung có chiều cao cố định.
- Giữ theme lavender/đào/trắng ngà, font Việt cục bộ, ảnh nền rất nhẹ không
  chiếm diện tích. Chữ đủ đọc; giảm nội dung và tách tab thay vì thu nhỏ chữ.

## Cấu trúc

| Tab chính | Tab con | Nội dung |
|---|---|---|
| Thị trường | Tổng quan | 4 thẻ số, 12 mốc, Phát/Dừng, bộ lọc đồng thời, phân bố S |
| | Danh sách mã | Bảng Q/R/T/D/S/ΔS/mức/cảnh báo; chọn dòng/ô mở đúng mã và ngày ở Một mã → Diễn biến; CSV số đầy đủ |
| | Chưa chấm điểm | Bảng mã/lý do tại mốc đã chọn, không bịa điểm |
| Một mã | Diễn biến | S/Q/D cùng thời gian, vùng mức, gap, cảnh báo ΔS; CSV chuỗi gốc |
| | So sánh mã | Tối đa 3 mã trên cùng thang S, không nối qua gap |
| | Các lần cảnh báo | Các cờ cảnh báo đã lưu và diễn biến 15 phút giao dịch kế tiếp từ lưới |
| Kiểm chứng | Kết quả chính | AUC/Brier/CI đã lưu, nhóm toàn bộ/trần/sàn/từng mốc, một kết luận, biểu đồ sai số |
| | So sánh cặp | CSV paired bootstrap bổ sung đã lưu, xác thực cùng nguồn/model/split; bảng và biểu đồ hiệu AUC/CI, mốc 0 |
| | Độ nhạy trọng số | Thanh trượt ghép F_R/F_T/F_D đã lưu để xem thử; đường độ nhạy chính thức không đổi |
| | Giới hạn | Mẫu train/test, cơ cấu hai phía, ít cụm, không suy rộng/nhân quả, DEC-1, đánh giá cảnh báo đã lưu |
| Dữ liệu & giải thích | — | Số tin nhận/chấp nhận/loại, lý do/chỉ số chất lượng; chú giải Q/R/T/D/S/ΔS, Mỏng/Vừa/Dày, cách chấm, nguồn, UTC+7 |

Các mốc q33/q67 và cảnh báo chỉ đọc từ model đã lưu. Tên hiển thị Mỏng/Vừa/Dày
không đổi mã band hoặc ngưỡng. Mọi số trong UI lấy từ DB hoặc artifact bổ sung
đã xác thực; không chép số minh họa, không gọi API, không nạp khóa.

## Ngữ nghĩa cần giữ

- `st.cache_data` và truy vấn SQLite `mode=ro`, `query_only=ON`; Làm mới chỉ
  xóa cache. Giao diện không chạy fit/evaluate/bootstrap hoặc ghi DB.
- Trực tiếp: hôm nay UTC+7, không dùng phút tương lai, đọc lại mỗi 30 giây,
  cảnh báo dữ liệu cũ >3 phút. Checkpoint ưu tiên giờ sàn của luồng raw như
  FR-60, không đổi quy tắc backend. Không có checkpoint thì dùng BookEvent.
- Phát lại: ngày đã lưu, 1x/10x/60x; đúng mốc đã cấu hình, bỏ nghỉ trưa.
- Kiểm chứng luôn là tập test chính thức đã lưu, độc lập ngày đang xem. CI
  chỉ vẽ khi đã có; không dùng CI hiệu AUC thay cho CI của một phương án.
- Bảng paired có nhãn “bổ sung, thêm sau khi đã thấy kết quả”. Không có
  artifact khớp thì báo chưa có, không tính thêm hoặc lấy nhầm bộ khác.
- Thử trọng số giữ nhãn “Thử nghiệm, không thay đổi kết quả kiểm chứng chính
  thức”, chỉ ghép hạng đã lưu trong bộ lọc; không đổi các tab kiểm chứng khác.
- Bảng cảnh báo là phép trình bày diễn biến đã lưu: dùng đúng chân trời
  `alert_horizon_minutes`, bỏ mốc gap khi nhận diện rời biên như kiểm chứng
  hiện hành. Thiếu đủ phút tiếp theo thì chưa biết; không khẳng định trạng
  thái ở phút mất tin. Không sửa cờ cảnh báo hoặc kết quả tổng hợp chính thức.

## Chú thích và trạng thái

`hct/app/help_texts.py` là nguồn chung cho tooltip và bảng giải thích. Mọi
thẻ số/ô chọn/bộ lọc/thanh trượt/nút/cột bảng có `help` hoặc `title` tiếng Việt
ngắn, đời thường. Dưới từng biểu đồ có hai dòng “Cách đọc:” và “Ý nghĩa:”.

Thiếu dữ liệu hiện `—`, không None/nan; bảng rỗng có lời nhắn. Không có DB,
không có model/evaluation, chỉ một lớp hoặc nhóm ít quan sát đều có trạng
thái riêng, không văng lỗi hay tạo điểm giả. Không dùng từ gợi ý mua bán.

## Kiểm tra T-UI

AppTest kiểm mọi tab/tab con cho cả 5 phiên, chọn mã/ngày/mốc/bộ lọc, live
trống/cũ/bình thường, phát/dừng/tốc độ, dữ liệu nguồn đúng, CSV số đầy đủ,
trọng số không đổi kết quả chính thức/DB, một footer, mỗi biểu đồ có chú
thích, bảng không có None/nan trong phần hiển thị.

`python tools/ui_tabs_check.py --phase after` dùng Playwright headless
(không Computer Use), chụp đúng viewport 1440×900/1920×1080, không tăng chiều
cao để che lỗi. Đo scroll, mép nội dung so với footer, header và khối chú
thích; ảnh/JSON lưu `out/ui_check/tabs/after/`.
