# Một DB cho giao diện

Từ thư mục `hct-codex-pack`, tạo lại DB đủ 5 phiên bằng raw mở chỉ đọc và mô hình chính thức đã fit:

```powershell
python -m hct batch --raw data/raw_v3.db --db data/hct.db --frozen-model data/official_real_20261117_23_01/hct_official.db
```

Lệnh lấy chính danh sách train/test từ mô hình đã lưu (17–19/11 train, 20 và 23/11 test). Chỉ sao chép các phiên đó và lịch sử OHLC đến ngày test cuối vào snapshot riêng. Clean → grid → score chạy lại bằng ECDF, ngưỡng, calibrator đã đóng băng, không fit hoặc evaluate lại. Điểm từng phút và mọi quan sát phải bằng đúng bản chính thức; khác một giá trị sẽ dừng trước khi thay DB. Model, observations và eval_results được giữ cùng nhau trong DB thống nhất. Kết quả chính thức không thay đổi.

DB cũ được backup; thay các bảng dẫn xuất trong một transaction SQLite WAL để không để giao diện đọc phải DB dở dang. Manifest và các tệp trung gian nằm trong thư mục `data/hct_batch_.../` do lệnh in ra. Raw và DB đối chiếu không bị ghi. DB đối chiếu là đầu vào mô hình/kiểm tra, không phải một lựa chọn nguồn trong giao diện.

Mở giao diện:

```powershell
streamlit run hct/app/main.py
```

Giao diện mặc định chỉ đọc `data/hct.db`, có một ô ngày kèm nhãn train/test, mặc định ngày cuối. Chương 2 lấy chuỗi của ngày đang xem; Chương 3 luôn lấy kết quả chính thức chung từ model, kèm danh sách ngày train/test. Không còn mục “Bộ dữ liệu”. Override cũ trỏ vào `official_real_*/hct_official.db` được bỏ qua để quay về DB thống nhất.

Phát lại và Trực tiếp dùng cùng DB. Trực tiếp luôn chuyển sang hôm nay; khi chưa có dữ liệu live hôm nay thì hiện thông báo trống, không lấy một ngày lịch sử làm dữ liệu trực tiếp. Bộ xử lý `hct live` dùng model đã fit, bổ sung dữ liệu ngày hiện tại và giữ các phiên/bảng kiểm chứng trước đó. Thu thị trường bằng collector là tiến trình riêng do người dùng chủ động chạy.

Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.
