# Hero và điều hướng hành trình — 25/11/2026

## Đã sửa

1. Nút Chương 2 ở Chương 1 vốn nhận chuột nhưng chỉ chạy lại fragment; tab ở
   ngoài fragment không cập nhật. `jump` nay xếp chuyển chương vào trạng thái
   pending; nhánh fragment yêu cầu chạy lại app để cập nhật tab. Vẫn dùng
   `st.button` thật, không thay bằng HTML, không đặt lại mã/ngày/bộ lọc.
   Chương 2 → 3 dùng cùng cơ chế. Các lớp trang trí không nhận chuột, nút ở
   lớp trên cùng trong thẻ.
   Nếu bảng còn lựa chọn, nút đọc lại lựa chọn native tại lúc bấm, kể cả sau
   khi đã đổi mã riêng ở Chương 2; không lấy nhầm mã cuối trong dropdown.
2. La bàn lấy từ ảnh có sẵn bằng CSS background và mask mềm, không cắt một
   hình chữ nhật lộ cạnh. Ảnh và nội dung căn giữa dọc; dải trang trí nền mờ
   dùng chung bán kính thẻ. Không chỉnh hoặc sinh lại ảnh gốc.
3. Hero phủ ảnh bò/gấu có sẵn bằng cover, căn khung để thấy đầu và thân bò,
   dùng gradient trái và tiêu đề lớn. Ba KPI kính mờ hiển thị chính số đếm
   của thẻ thị trường tại mốc/bộ lọc hiện tại; `st.empty` cập nhật cả khi chỉ
   fragment thị trường chạy lại. Thiếu dữ liệu thì hiện `—`. Không tính lại S.
4. Pill nguồn là một phần tử riêng có chấm trạng thái, không dùng hộp alert
   lồng hộp. Chấm thật xanh, mock vàng; nhãn nguồn giữ nguyên ý nghĩa. Xóa
   ảnh hưởng margin âm của Markdown để pill/ngày/Làm mới cùng hàng, cao 48 px.

## Kiểm tra

Python Playwright, Edge headless, không Computer Use. Dùng cùng DB/ngày
23/11/2026 trước và sau. Mỗi bộ có hero và hành trình của Chương 1/2 ở
1440/1920 px: **8 ảnh trước + 8 ảnh sau**, đã mở và đối chiếu.

Ảnh và JSON kiểm tra: `out/ui_check/hero_journey/{before,after}/`.
Trang đối chiếu: `out/ui_check/hero_journey/index.html`.
Công cụ: `python tools/ui_hero_check.py --phase before` hoặc `--phase after`
(Streamlit dùng cổng 8510; Playwright chỉ cần cho QA, không thêm thư viện app).

- Trước: nút Chương 1 nhận chuột nhưng không đổi tab ở cả hai độ rộng; hero
  cao khoảng 160–213 px và pill có nền con khác màu.
- Sau: hero **280 px tại 1440**, khoảng **318 px tại 1920**; đầu bò không bị
  cắt. Cả bốn phép bấm hành trình chuyển đúng chương, giữ ngày/mã đã chọn;
  `elementFromPoint` xác nhận nút không bị che. Ba ô điều khiển đều 48 px và
  độ lệch hàng dưới 1 px.
- Kiểm thêm luồng thật trên trình duyệt: đổi mốc bằng bàn phím cập nhật hero
  khớp thẻ thị trường, bấm ô mã native, đổi sang mã khác ở chi tiết rồi quay
  lại hành trình vẫn mở mã đang chọn ở bảng. AppTest mô phỏng riêng trạng
  thái native này vì nó không giữ widget dataframe không hỗ trợ qua mỗi run.
- AppTest kiểm cùng luồng, ngày không mặc định, bộ lọc, mã đang chọn và nhãn
  thật/mock. Không đổi DB, công thức, ngưỡng, cấu hình tài chính, golden hoặc
  kết quả kiểm chứng. Không có TODO quyết định hoặc mục [U] mới.

Chưa phát hiện lỗi còn lại trong bốn mục ở hai độ rộng đã kiểm. Không mở rộng
phạm vi collector hoặc Giai đoạn 7.

## Kết quả cuối

`python -m pytest -q -p no:cacheprovider`: **254 passed in 616.40s (10:16)**,
gồm AppTest, golden, reproducibility và SDK giả. Log UTF-8:
`out/ui_check/pytest_hero_journey_release.txt`. Đối chiếu chỉ đọc xác nhận
models (1), scores (6084), observations (310), eval_results (131) giữ nguyên
so với DB kiểm chứng chính thức. Không có thay đổi công thức hoặc dữ liệu.
