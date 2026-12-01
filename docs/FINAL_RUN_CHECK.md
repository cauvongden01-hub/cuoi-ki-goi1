# Kiểm tra chạy và hướng dẫn nộp bài — 01/12/2026

## Không có cấu hình khóa

- Chỉ kiểm tra sự tồn tại và đổi tên `.env` thành `.env.bak`; không mở nội dung. Khôi phục bằng `finally`; đã xác nhận khôi phục thành công.
- AppTest mở giao diện trên DB demo 5 phiên, chuyển sang Trực tiếp. Đồng hồ kiểm tra cố định vào thứ Ba, 10:00 UTC+7 để không bị điều kiện ngoài giờ che trường hợp thiếu cấu hình.
- Nút Bật bị vô hiệu hóa, như trong trình duyệt. Thử gọi trực tiếp hàm khởi động cũng không tạo tiến trình hay PID. Tiến trình và SDK giả, không gọi SSI hoặc kiểm tra khóa thật.
- Hiện: “Chế độ Trực tiếp cần khóa API riêng (xem README, mục Chế độ Trực tiếp). Chế độ Phát lại vẫn dùng bình thường.” Chuyển lại Phát lại không lỗi.
- Kiểm thử hồi quy riêng không tạo tệp cấu hình khóa. Bộ kiểm thử hiện có dùng tệp rỗng và SDK giả trong thư mục tạm, không dùng khóa thật.

## Phép đo Windows

Chạy bản sao sạch theo danh sách tệp được phép nộp, không chứa `.env` hay DB thô. Lệnh:

```bat
run.bat --headless --port 8569
```

| Đại lượng | Kết quả |
|---|---:|
| Lần đầu cài thư viện trong môi trường ảo chưa có thư viện, đến khi máy chủ sẵn sàng | 285,07 giây (4 phút 45 giây) |
| Lần thứ hai: môi trường và thư viện đã có | 9,64 giây |
| Tệp trong gói trước cài | 79.393.396 byte |
| Sau cài, gồm môi trường và bộ nhớ đệm cục bộ | 887.256.996 byte |
| Khuyến nghị dung lượng trống | Ít nhất 2 GB |

Máy đo đã có Python 3.13 64-bit và môi trường ảo trống; không tính thời gian tải Python hoặc tạo môi trường ảo ban đầu. Bộ nhớ đệm gói có thể được dùng lại. Dừng phép đo khi HTTP health của Streamlit trả 200, không tính thời gian trình duyệt tải biểu đồ. Tốc độ mạng, ổ đĩa và máy khác có thể làm thay đổi thời gian. Bản cài thử được dừng sau mỗi lượt, không dừng tiến trình của người dùng. AppTest độc lập sau cài đã PASS, xác nhận đủ 5 phiên và giao diện không cần DB thô hoặc khóa.

## Rà soát Mac và Linux

Bộ chạy dùng uv để tải Python 3.13 nếu máy chưa có Python 3.12–3.13 phù hợp. uv chọn theo hệ điều hành và kiến trúc, gồm Mac Intel và Apple Silicon; bản tải nằm riêng trong thư mục dự án. Chưa chạy thử trên máy Mac/Linux thật.

- `bash run.sh` không cần quyền thực thi của tệp; script dùng cú pháp shell POSIX và kết thúc dòng LF.
- Tìm Python 3.12–3.13 64-bit, tạo môi trường `.venv` qua `venv`, cài đúng `requirements.txt` bằng pip trước khi mở Streamlit.
- Nếu thiếu Python: tải trình cài uv bằng curl/wget qua HTTPS. uv chọn bản Python theo nền tảng/kiến trúc, không gắn cứng Windows hay chip Intel. Đây là cơ chế dùng cho macOS Intel, Apple Silicon và Linux.
- Đường dẫn được đặt trong dấu nháy; dùng thư mục dự án và `.venv/bin/python`. Không gọi PowerShell, cmd hay tệp EXE trong `run.sh`.
- Chưa có máy macOS/Linux để chạy thử thật. Test tích hợp Unix được bỏ qua trên Windows; không coi rà soát mã là kiểm thử trên Mac.
- Không cần sửa hành vi `run.sh`; README và hướng dẫn bổ sung đã dùng `bash run.sh`, có cách mở Terminal và xử lý lỗi thông dụng.

## An toàn và phạm vi

Phiên xem trực tiếp là thứ Hai–thứ Sáu, 09:00–14:45 (UTC+7). Bộ thu hiện tại tự dừng lúc 15:00; phần 14:45–15:00 dành cho hoàn tất thu, không thêm mốc chấm điểm.

## Sinh lại hướng dẫn offline

Chỉ người bảo trì cần thư viện phát triển; `run.bat` không cài thêm thư viện này. Sau khi đã có môi trường Python, chạy:

```sh
python -m pip install -r requirements-dev.txt
python tools/build_guide.py
```

`HUONG_DAN.html` được sinh từ README, có ảnh PNG nhúng và CSS nội bộ. Không cần mạng để đọc; các liên kết tài liệu bổ sung vẫn trỏ vào thư mục `docs` đi kèm gói. Khối Mermaid được bỏ ở bản HTML. Script đóng gói tự sinh lại HTML trước khi chọn tệp và nén, đồng thời đưa `DOC_TOI_TRUOC.txt` vào gốc ZIP.

Không sửa công thức, mốc, ngưỡng, DB hoặc kết quả kiểm chứng. Kiểm tra cuối quét nội dung dự định nộp và lịch sử Git; không quét bằng cách mở `.env`.

## Kết quả cuối

- Toàn bộ pytest sau bổ sung hướng dẫn offline: **PASS — 328 passed, 1 skipped**, 995,48 giây. Test tích hợp Unix bỏ qua trên Windows.
- `tools/audit_secrets.py`: **PASS**, 165 tệp văn bản trong nội dung được phép nộp và 549 đối tượng văn bản của lịch sử Git trước commit hướng dẫn offline; không có vị trí nghi vấn. `.env`, DB thô và môi trường ảo không nằm trong danh sách được nộp.
- AppTest độc lập trên bản cài sạch: **PASS**, đủ 5 phiên.
- Playwright headless 1440/1920 px: câu hướng dẫn thiếu khóa hiện đầy đủ, Bật bị vô hiệu hóa, không lỗi; ảnh ở `out/ui_check/final_no_keys_1440.png` và `out/ui_check/final_no_keys_1920.png`.
- README: liên kết ảnh/tệp và mục lục hợp lệ; lưu UTF-8, không còn chỗ trống chờ số đo.
