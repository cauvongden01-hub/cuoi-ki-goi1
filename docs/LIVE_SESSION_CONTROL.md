# Thu và chấm điểm bằng một nút

- Bật tạo một tiến trình giám sát riêng. Nó đọc mô hình đã lưu từ DB Phát lại ở chế độ chỉ đọc, kiểm tra nguồn real, cấu hình và ngày huấn luyện trước hôm nay, rồi chép nguyên tham số sang `data/hct_live.db`. Không fit hoặc evaluate.
- Tiến trình giám sát chạy collector và `python -m hct live --every 30`. Chỉ collector được đọc cấu hình khóa; giao diện, bộ giám sát và scorer không đọc khóa, không chuyển khóa bằng tham số, không lưu stdout/stderr.
- Trực tiếp đọc `hct_live.db` cạnh DB Phát lại; Phát lại giữ đường dẫn `HCT_DB`/cấu hình đang dùng (`hct.db`, hoặc `hct_demo.db` trong gói). Không tự rơi về DB Phát lại khi chưa có dữ liệu trực tiếp.
- DB live không được trùng, liên kết cứng hoặc liên kết tượng trưng sang DB nguồn/DB thô. CLI live cũng từ chối tên `hct.db`/`hct_demo.db`. Tệp `data/hct_live.db*` bị loại khỏi danh sách đóng gói.
- PID của tiến trình giám sát được ghi dưới khóa liên tiến trình. Nhấn Bật lặp, nhiều tab và Streamlit rerun không tạo thêm nhóm. Các worker dùng cùng dấu dừng; phát hiện tiến trình ngoài giao diện gồm collector, live và tiến trình giám sát khác.
- Tắt chỉ gửi tín hiệu tới nhóm do giao diện tạo. Nếu có thêm tiến trình ngoài giao diện, vẫn có thể dừng nhóm của mình; không dừng tiến trình bên ngoài. Khi cần cưỡng bức trên Windows, chỉ tác động cây tiến trình thuộc nhóm đã xác nhận.
- Thiếu dữ liệu/master đầu phiên: scorer chờ chu kỳ sau. Thiếu hoặc sai mô hình: dừng với trạng thái lỗi đã làm sạch, không tự huấn luyện hay sửa tham số.
- Một worker thoát bất thường, khởi chạy worker thứ hai thất bại, người dùng Tắt hoặc đến 15:00: giám sát dừng và chờ cả hai; quá hạn mới terminate/kill. Worker còn theo dõi chủ sở hữu và dấu dừng, có thời gian flush rồi tự thoát nếu chủ bị hạ hoặc quá 15:00, không phụ thuộc việc mở trang Streamlit.
- Tiến trình giám sát cũng theo dõi máy chủ Streamlit đã tạo nó. Đóng cửa sổ chạy Streamlit sẽ dừng nhóm; đóng riêng tab trình duyệt không tắt máy chủ.

## Kiểm tra

Kiểm thử dùng DB tổng hợp, SDK giả và tiến trình con giả; không đọc cấu hình khóa thật hoặc gọi API thật. Bao gồm kiểm tra DB Phát lại không thay đổi, nguồn/ngày mô hình, từ chối liên kết cứng, chuyển DB trong AppTest, dừng cả nhóm, worker chết, chủ bị hạ, giới hạn 15:00, chu kỳ 30 giây và loại tệp live khỏi ZIP. Trên Windows, test hạ tiến trình giả cần quyền taskkill; sandbox có thể báo Access denied.

Lượt toàn bộ cuối: **350 passed, 1 skipped**, 953,26 giây. Một test cũ về tạm dừng được đổi sang cập nhật DB live giả, kèm kiểm tra DB Phát lại không thay đổi. Test Unix bỏ qua trên Windows. Audit nội dung dự định nộp và lịch sử Git PASS; không chạy với SDK hoặc khóa thật.
