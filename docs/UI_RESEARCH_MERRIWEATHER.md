# Thiết kế lại HCT Analytics với Merriweather — 28/11/2026

Mục tiêu: giao diện nghiên cứu tài chính dễ đọc, có cá tính biên tập và
giữ hành trình ba chương. Phân tích dưới đây dựa trên trang sản phẩm/tài
liệu chính thức, không dùng giá thị trường hoặc dữ liệu mẫu từ các website
để điền vào HCT. Đây là quyết định thiết kế, không phải đánh giá đầu tư.

## Nghiên cứu và cách áp dụng

| Nguồn chính thức | Điểm đáng học | Cách áp dụng vào HCT |
|---|---|---|
| [TradingView — screeners walkthrough](https://www.tradingview.com/support/solutions/43000718885-tradingview-screeners-walkthrough/) | Bộ lọc, bảng và biểu đồ là các bước liên tiếp trong một luồng phân tích. | Giữ bộ lọc sát vùng quan sát, thống nhất màu bảng/biểu đồ, chọn dòng để đi sâu vào một mã. |
| [FireAnt — kết quả và thao tác](https://help.fireant.vn/fireant-web/cong-cu/loc/ket-qua/) | Màn kết quả cho biết điều kiện, số mã khớp và cách dùng tiếp kết quả. | Mốc giờ và số mã trong bộ lọc ở đầu bảng; giữ chọn dòng, so sánh và CSV. Không thêm chức năng đặt lệnh hoặc AI. |
| [CoinMarketCap](https://coinmarketcap.com/) | Tách phần tổng quan và các nhóm nội dung khỏi bảng danh sách tài sản. | Bốn thẻ tổng quan tiết chế, tab con phân vai rõ, bảng có thứ bậc và khoảng cách đều. Không sao chép KPI crypto. |
| [CoinGecko](https://www.coingecko.com/) | Bảng dữ liệu có cột nhất quán, công cụ so sánh và phần giải thích hỗ trợ đọc số liệu. | Cột số căn phải, đơn vị rõ, tooltip dùng chung với chú giải; giữ biểu đồ so sánh mã. |
| [Stock Analysis — screener](https://stockanalysis.com/stocks/screener/) | Tìm/lọc kết quả ngay cạnh bảng và các chế độ xem theo nhu cầu. | Duy trì tab con thay vì một trang kéo dài; mỗi tab có một nhiệm vụ, dữ liệu dài cuộn trong bảng. |

Đã thử đọc Yahoo Finance và FT Markets nhưng lần truy cập lần lượt bị giới
hạn 429/403; không dùng hai trang đó làm bằng chứng cho phân tích.

## Hướng thiết kế

- **Biên tập tài chính:** Merriweather làm font chung của giao diện, bảng
  và Plotly. Nền giấy sáng, tím than ở thanh bên, tím trầm và cam đất phân
  biệt Trần/Sàn, điểm nhấn champagne ở thương hiệu.
- **Chữ và dữ liệu:** tiêu đề có thứ bậc; số dùng dạng tabular khi hỗ trợ;
  bảng có hàng sọc rất nhẹ, nhãn mức/cảnh báo rõ. Không dùng hiệu ứng kính
  đậm hoặc bóng lớn để cạnh tranh với các con số.
- **Kể chuyện có mục đích:** Chương 1 Quan sát → Chương 2 Theo dõi → Chương
  3 Đối chiếu. Lời dẫn thay theo chương; nút tiếp tục giải thích bước kế
  tiếp, giữ nguyên ngày/mã đang xem. Có điều hướng trực tiếp ở sidebar.
- **Hình ảnh là nền:** giữ asset Bull & Bear và GIF đã có ở mức nhẹ. Các
  bề mặt dữ liệu đặc, tương phản cao; không còn mask mờ hai mép GIF.
- **Một hệ dùng chung:** biến màu/khoảng cách/bo góc, thẻ, nút, tab, bảng,
  caption và biểu đồ áp dụng đồng bộ ở cả ba chương.

## Phần giữ nguyên

Không đổi DB, nguồn dữ liệu, công thức, điểm số, cảnh báo, mốc, ngưỡng,
golden hay kết quả kiểm chứng. Không fit/evaluate dữ liệu thật, không gọi
API thị trường hoặc đọc khóa. Giữ live/replay, tốc độ, chọn ngày train/test,
chọn hàng mở mã, so sánh nhiều mã, CSV đầy đủ số và thử trọng số ở giao diện.

Giữ một footer miễn trừ và một nhãn nguồn đúng metadata. Không chép nút
mua/bán, dự báo, quảng cáo, mạng xã hội hoặc số liệu của các trang tham khảo.

## Font và kiểm tra

Merriweather variable gốc từ [Google Fonts](https://github.com/google/fonts/tree/main/ofl/merriweather),
giữ nguyên byte và kèm giấy phép OFL. Tải cục bộ tại
`hct/app/assets/fonts/merriweather/`, phục vụ qua static serving. Metadata
và kiểm cmap xác nhận ký tự tiếng Việt và Δ. Không thêm thư viện runtime.

Headless kiểm `FontFace.status=loaded`, family Merriweather trên trang,
chú thích biểu đồ, căn hàng header, cuộn trang và các trạng thái dữ liệu.
Ảnh/JSON cuối lưu `out/ui_check/chapters/merriweather/`.

## Kết quả kiểm tra

- Toàn bộ pytest: **255 passed trong 576,61 giây**; sau chỉnh mật độ nhãn
  trục Q, chạy lại nhóm trình bày: **6 passed trong 3,48 giây**.
- Playwright headless: 88 trạng thái, gồm 11 tab con × hai ngày 17/23 ×
  hai màn hình 1440×900/1920×1080 × bật/tắt nền động. Không tràn ngang,
  không cuộn trang, không lỗi ứng dụng; hero 240 px, header thẳng hàng,
  font Merriweather tải thành công. Đã mở các contact sheet để rà toàn bộ.
- Đối chiếu chỉ đọc với DB kiểm chứng chính thức: models 1 dòng, scores
  6.084 dòng, observations 310 dòng, eval_results 131 dòng, giá trị giống
  nhau. Không chạy lại huấn luyện hoặc evaluate dữ liệu thật.
- GIF giữ nguyên byte và tốc độ gốc. Khung dữ liệu có nền đặc; phần nền
  minh họa nhẹ hơn có chủ ý. Không thêm phụ thuộc runtime.
- Smoke tương tác trình duyệt: chọn dòng mở đúng mã, nút hành trình đi qua
  ba chương và giữ ngày/mã; đổi tab/mốc không thay node nền, nền không gây
  rerun khi chờ; reduced-motion chọn poster và GIF được phục vụ HTTP 200.

Giới hạn: bảng dài cuộn bên trong; chế độ giảm chuyển động của hệ điều
hành dùng ảnh tĩnh. Kiểm tra kích thước màn hình nhỏ hơn phạm vi desktop
trên không phải bằng chứng rằng mọi thiết bị đều vừa một màn hình.
Không phát sinh TODO(decision) hoặc mục [U] nghiệp vụ mới.
