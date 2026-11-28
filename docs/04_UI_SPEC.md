# 04 — Ba chương, Merriweather và tab con, cập nhật 28/11/2026

Giao diện biên tập tài chính với ba chương và tab con. Chỉ thay trình bày;
giữ nguyên dữ liệu, công thức, mốc, ngưỡng, schema và kiểm chứng chính thức.
Điểm vào vẫn là `streamlit run hct/app/main.py`.

## Khung chung

- Sidebar tím than: HCT ANALYTICS, ba chương xếp dọc, chương hiện tại nổi bật,
  tốc độ phát lại, nút Chú giải chỉ số mở Chương 1 → Dữ liệu & giải thích,
  công tắc nền động. Không có hàng tab chính ngang hoặc chương thứ tư.
- Hero 240 px kiểu đầu trang biên tập, ảnh Bull & Bear cục bộ làm điểm nhấn
  nhẹ. Merriweather cho toàn UI, bảng và Plotly; font cục bộ có tiếng Việt.
  Tiêu đề lớn, lời dẫn riêng theo ba bước Quan sát → Theo dõi → Đối chiếu;
  chế độ và giờ cập nhật gọn;
  một pill nguồn đúng metadata real/mock, ngày train/test và Làm mới cùng hàng.
- Tab con căn giữa ngay dưới hero, kiểu pill, fade 180 ms. Mỗi chương có
  đúng một thẻ Tiếp tục hành trình thuộc khung trang, nằm sau nội dung tab;
  nút thật chuyển vòng 1 → 2 → 3 → 1, giữ ngày và mã đã chọn.
- Một footer cố định duy nhất: “Công cụ học thuật, không phải khuyến nghị
  đầu tư. Không đặt lệnh.”
- Thiết kế cho 1440×900 và 1920×1080 ở 100%. Không ẩn nội dung tràn trang
  bằng CSS; theo cập nhật 28/11, bảng và chú giải mở đủ dòng, chiều cao theo
  nội dung. Nếu nội dung dài thì cuộn trang thay vì cuộn trong bảng nhỏ.
- Theme giấy sáng/tím than, tím trầm và cam đất cho Trần/Sàn; thẻ/bảng đặc,
  đường viền mảnh, bóng nhẹ. Hình nền tiết chế; dữ liệu là trọng tâm. Chữ đủ
  đọc, caption tối thiểu khoảng 12 px; tách tab thay vì thu nhỏ chữ để nhét.
- Tham khảo nguồn chính thức và quyết định thiết kế tại
  [UI_RESEARCH_MERRIWEATHER.md](UI_RESEARCH_MERRIWEATHER.md).

## Cấu trúc

| Chương ở sidebar | Tab con | Nội dung |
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
| Thị trường | Dữ liệu & giải thích | Số tin nhận/chấp nhận/loại, lý do/chỉ số chất lượng; chú giải Q/R/T/D/S/ΔS, Mỏng/Vừa/Dày, cách chấm, nguồn, UTC+7 |

Các mốc q33/q67 và cảnh báo chỉ đọc từ model đã lưu. Tên hiển thị Mỏng/Vừa/Dày
không đổi mã band hoặc ngưỡng. Mọi số trong UI lấy từ DB hoặc artifact bổ sung
đã xác thực; không chép số minh họa, không gọi API, không nạp khóa.

## Nền chuyển động tùy chọn

Nguồn `assets/bg/bg.gif`, `bg.webm`, `bg.mp4` theo thứ tự ưu tiên. Bản hiện
tại dùng GIF người dùng cung cấp. File được phục vụ tĩnh bằng URL theo nội
dung; `server.enableStaticServing=true`, thư mục phục vụ là `hct/app/static/`.
Không có file thì dùng gradient tĩnh. Xem [README_assets.md](../README_assets.md).

Nền chỉ phủ vùng nội dung dưới hero, bên phải sidebar. Hình chính giữ tỷ lệ
cover, phóng nhẹ 8% quanh tâm (mép có thể xén, không kéo méo); chỉ một lớp
ảnh, không nối mờ hoặc mask hai bên. Giảm độ đậm ảnh và phủ giấy sáng đồng
đều để không cạnh tranh với bảng; bề mặt dữ liệu đặc và dễ đọc.
GIF phát đúng tốc độ gốc, phục vụ file nguyên byte, không còn tăng tốc.
Giữ URL ổn định, không timer Python từ GIF.
Media có `pointer-events:none`. GIF dùng img/picture;
video dùng autoplay/loop/muted/playsinline. Không timer/rerun từ media.
Giữ URL và DOM ổn định qua đổi tab/bộ lọc trong khả năng Streamlit. Công tắc
tắt nền loại media khỏi DOM; giảm chuyển động dùng khung đầu tĩnh cho GIF,
ẩn video và tắt fade. Không ép phát khi người dùng yêu cầu giảm chuyển động.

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

Trong Trực tiếp, sidebar có bộ điều khiển collector tùy chọn (Bật/Tắt và
Đang chạy/Đã dừng/Lỗi). UI không đọc khóa hoặc ghi DB, chỉ yêu cầu tiến
trình collector riêng chạy/dừng. Nút vô hiệu hóa kèm lý do khi thiếu cấu
hình, ngoài giờ hoặc có collector ngoài UI; không tự bật khi chọn chế độ.
Lỗi dùng thông báo cố định, không hiện stdout/stderr/đường dẫn/SDK exception.
Heartbeat 30 giây cập nhật cả trạng thái collector. Xem README mục Chế độ
trực tiếp để phân biệt collector ghi raw và lệnh live xử lý SQLite.

AppTest kiểm ba chương và mọi tab con cho cả 5 phiên, chọn mã/ngày/mốc/bộ lọc, live
trống/cũ/bình thường, phát/dừng/tốc độ, dữ liệu nguồn đúng, CSV số đầy đủ,
trọng số không đổi kết quả chính thức/DB, nút tiếp tục và chú giải, nền có/không
asset và cả ba định dạng, một footer, mỗi biểu đồ có chú
thích, bảng không có None/nan trong phần hiển thị.

`python tools/ui_tabs_check.py --phase after` dùng Playwright headless
(không Computer Use), chụp đúng viewport 1440×900/1920×1080, không tăng chiều
cao để che lỗi. Đo scroll, mép nội dung so với footer, hero và media, chụp
nền bật/tắt cho ngày 17 và 23/11; ảnh/JSON lưu `out/ui_check/chapters/after/`.
