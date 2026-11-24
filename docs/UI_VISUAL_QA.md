# Rà soát trình bày HCT Analytics — 25/11/2026

Điều chỉnh tiếp theo cho bảng AUC/Brier: bỏ Ghi chú lặp, dùng một cảnh báo
về số cụm, badge/tooltip trong bảng chính HTML, và giữ bảng native có sắp xếp
trong mục mở rộng. Hiện kết luận và bảng paired bootstrap **đã lưu**, kiểm
đúng nguồn/mô hình/split trước khi đọc; không tính lại. Ảnh kiểm tra riêng:
`out/ui_check/validation_table_20261125.png`. Giới hạn canvas bên dưới vẫn
áp dụng cho các bảng native khác, không áp dụng cho ô CI HTML này.
Kiểm thử sau điều chỉnh: **248 passed in 617.69s (10:17)**; log UTF-8 ở
`out/ui_check/pytest_validation_presentation.txt`.

## Phạm vi

Chỉ sửa `hct/app/`, theme Streamlit, kiểm thử trình bày và công cụ chụp ảnh.
Không chạy nhập/làm sạch/lưới/chấm điểm/fit/evaluate trong DB đang sử dụng.
Không đổi cấu hình tài chính, schema, fixture, golden hay kết quả kiểm chứng.
Các kiểm thử tính toán vẫn chạy trên dữ liệu thử riêng như trước.

## Thay đổi

- Banner: nhãn nguồn, ngày và Làm mới cùng hàng, cao 48 px, căn giữa và cách đều.
- Dùng Be Vietnam Pro cho tiêu đề, bảng và Plotly; khai báo Google Fonts và kèm
  font cục bộ theo SIL OFL để không phụ thuộc mạng khi hiển thị dấu tiếng Việt.
- Đồng nhất bo góc, bóng đổ, padding và baseline expander. Chất lượng dữ liệu
  tự giãn chiều cao. Ở 1440 px bảng chính dùng toàn chiều rộng; biểu đồ và chất
  lượng đặt cạnh nhau bên dưới để không mất cột. Ở 1920 px giữ hai cột.
- Một hàm bảng native dùng chung: sọc nhẹ, mã đậm, màu Phía/Mức/cảnh báo,
  nền dòng chọn, định dạng số, dấu `—` cho dữ liệu thiếu và thông báo bảng rỗng.
  AUC/Brier tốt nhất được chọn theo số đầy đủ trước khi định dạng.
- Giữ sắp xếp, chọn dòng và CSV; bấm ô cũng mở đúng mã Chương 2.
  CSV lấy khung dữ liệu gốc, không lấy số đã làm tròn để trình bày.
- Phân bố S: histogram Trần/Sàn, nền theo q33/q67 đã lưu, dải điểm từng mã
  có hover Mã/S/Q, đường đánh dấu mã đang chọn.
- Một mã: S với vùng mức, điểm cảnh báo và gap; Q/D ở hai trục con cùng thời
  gian, hover đồng bộ; giữ so sánh nhiều mã và không nối qua gap.
- Kiểm chứng: AUC/Brier cạnh nhau, số trên cột, đường AUC=0,5, khoảng tin cậy
  có sẵn trong DB; biểu đồ độ nhạy dùng đúng biến thể đã lưu. Nhóm dưới 20
  có nhãn “chưa kết luận”, không vẽ số thay thế.
- Giữ nhãn nguồn đúng real/mock, cảnh báo, hành trình, bộ lọc, phát lại và
  câu học thuật ở chân mỗi chương. Không dùng mockup làm ảnh nền toàn bộ.

## Kiểm tra ảnh

Python Playwright chạy Edge headless, không dùng Computer Use. Chụp trước
thay đổi từ HEAD `e49edc5`, sau thay đổi từ mã hiện tại, cùng DB chỉ đọc và
cùng mã được chọn từ DB cho mỗi ngày.

Ma trận mỗi bộ: 2 ngày (17 và 23/11/2026) × 3 chương × 2 độ rộng
(1440, 1920 px) × 2 mức (100%, 67%) = **24 ảnh**, tổng **48 ảnh**.
67% được mô phỏng bằng viewport CSS và device-pixel-ratio tương đương;
không thao tác menu zoom trình duyệt.

- `out/ui_check/before/`: ảnh trước.
- `out/ui_check/after/`: ảnh sau; `checks.json` ghi hình học, font và ngoại lệ.
- `out/ui_check/review/`: ảnh ghép để đối chiếu và danh sách ảnh đã mở.
- `out/ui_check/interactions/`: kiểm tra tương tác bổ sung.
- `out/ui_check/index.html`: trang đối chiếu từng cặp trước/sau.

Đã mở các ảnh, sửa tiếp một vòng khi phát hiện font chưa tải, bảng hẹp,
chú thích trục giờ chồng nhau và số AUC trùng thanh sai số. Ảnh sau không
tràn ngang trang; ba ô banner cùng chiều cao/cùng hàng; font tiếng Việt tải
thành công. Bảng dài vẫn cuộn native thay vì kéo dài toàn trang.

Công cụ chạy lại (cần Playwright cho QA và Edge đã cài; không thêm phụ thuộc
runtime của ứng dụng):

```powershell
python -m streamlit run hct/app/main.py --server.port 8510 --server.headless true
python tools/ui_check.py --phase after
```

## Giới hạn trình bày

- Native `st.dataframe` giữ chọn ô/dòng và sắp xếp nhưng không hỗ trợ badge
  HTML bo tròn hay tooltip tùy ý từng ô. Dùng ô nền màu, ký hiệu và nền dòng;
  lý do dữ liệu thiếu được giải thích ở cột Lý do và trợ giúp tiêu đề cột.
  Hover và tiêu đề cột giữ khả năng native; không thể áp CSS hover hàng hay
  viền trái riêng vào canvas như với bảng HTML.
  Không thêm aggrid/custom component. Thanh S giữ native progress với nền ô
  theo mức; không giả lập bảng bằng ảnh hoặc HTML làm mất tương tác.
- DB chỉ lưu CI AUC(S). Các cột AUC baseline/Brier không có thanh sai số
  nếu chưa có CI chính thức. Không tính thêm bootstrap hoặc dùng CI hiệu AUC
  thay cho CI của từng phương án.
- Không thêm số so với phiên trước, yêu thích hay minh họa thiếu tài nguyên.
  Không phát sinh quyết định nghiệp vụ mới hoặc chạm mục [U].

## Kết quả kiểm thử

`python -m pytest -q -p no:cacheprovider`: **244 passed in 645.65s (10:45)**,
gồm AppTest, golden, reproducibility, tài chính và SDK giả. Các kiểm thử mới
kiểm định dạng không có None/nan, số gốc/CSV không đổi, highlight theo số đầy
đủ, CI chỉ từ dữ liệu lưu, biểu đồ nhóm nhỏ, gap và chọn ô/dòng đúng mã.
Log UTF-8: `out/ui_check/pytest_final.txt`. Không còn lỗi chặn đã phát hiện;
các khác biệt native được liệt kê ở trên.
