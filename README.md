# LimitLock — Sức bền của hàng chờ

Ứng dụng theo dõi hàng chờ trên HOSE và kiểm chứng điểm số, thuộc đề tài **“Sức mạnh hàng chờ trần/sàn”**.

*Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.*

<!-- Chờ ảnh giao diện của dự án tại docs/img/hero.png; khi có tệp, bật dòng ảnh bên dưới.
![Giao diện LimitLock: tổng quan hàng chờ trên HOSE](docs/img/hero.png)
-->

**Mục lục:** [Chạy nhanh](#chạy-nhanh) · [Bấm thử](#nên-bấm-thử-gì) · [Giao diện](#giao-diện-gồm-gì) · [Dữ liệu](#dữ-liệu) · [Kiểm chứng](#chạy-lại-kiểm-chứng) · [Trực tiếp](#chế-độ-trực-tiếp) · [Kiểm thử](#kiểm-thử) · [Xử lý lỗi](#lỗi-thường-gặp)

## Chạy nhanh

**1. Cài Python.** Dùng **Python 3.12–3.13**, khuyên dùng **3.13** (đã kiểm thử), từ [python.org](https://www.python.org/downloads/). Trên Windows, chọn **Add Python to PATH**. Giải nén toàn bộ gói trước khi chạy.

**2. Mở LimitLock.** Trên Windows, bấm đúp **run.bat**, hoặc mở PowerShell tại thư mục dự án:

```powershell
.\run.bat
```

Trên macOS/Linux, mở terminal tại thư mục dự án:

```sh
chmod +x run.sh && ./run.sh
```

Lần đầu cần Internet để tự cài thư viện; lần sau bỏ qua nếu đã cài xong và requirements không đổi. Trình duyệt sẽ tự mở; nếu chưa mở, vào **http://localhost:8501**. Giữ cửa sổ lệnh chạy; nhấn **Ctrl+C** để tắt.

**Không cần khóa SSI hoặc dữ liệu thô.** Bộ chạy dùng `data/hct_demo.db` nếu có, nếu không dùng `data/hct.db`. Xem [hướng dẫn bổ sung](docs/RUN_DETAILS.md) khi cần chạy thủ công hoặc đổi cổng.

## Nên bấm thử gì?

1. Giữ chế độ **Phát lại**, chọn **23/11/2026 · test**.
2. Ở **Chương 1 → Tổng quan**, bấm **Phát** rồi dừng ở một mốc để xem bảng và biểu đồ.
3. Vào **Danh sách mã**, bấm một dòng để mở đúng mã ở **Chương 2**.
4. Xem **Diễn biến** và **So sánh mã** để theo dõi hàng chờ trong ngày.
5. Mở **Chương 3 → Kết quả chính**; dùng **Chú giải chỉ số** ở thanh bên nếu gặp từ chưa rõ.

## Giao diện gồm gì?

| Phần | Cho biết gì |
|---|---|
| Chương 1 · Bức tranh thị trường | Mã kẹt trần/sàn, phân bố điểm S, danh sách mã và chất lượng dữ liệu. |
| Chương 2 · Câu chuyện một mã | Diễn biến hàng chờ, so sánh mã và các lần cảnh báo yếu đi. |
| Chương 3 · Kiểm chứng mô hình | Khả năng dự báo của S so với các cách đơn giản, độ nhạy và giới hạn. |
| Chú giải chỉ số | Ý nghĩa chỉ số, cách tính điểm, thuật ngữ kiểm chứng và giờ giao dịch. |

## Dữ liệu

- **Nguồn:** SSI FastConnect v3, kết hợp **WebSocket + REST**; thời gian hiển thị theo **UTC+7**.
- **5 phiên:** 17, 18, 19, 20, 23/11/2026. Ba phiên **17–19 huấn luyện**; hai phiên **20 và 23 kiểm tra**. Không dùng dữ liệu tương lai để huấn luyện.
- **Gói nộp:** DB đã xử lý cho giao diện. Dữ liệu thô `data/raw_v3.db` khoảng **3,2 GB không kèm gói**; bản gọn giữ nguyên kết quả hiển thị, không thay thế dữ liệu thô để dựng lại lưới.
- **Giới hạn:** chưa đủ căn cứ nói S hơn các phương án đơn giản; khoảng tin cậy chỉ tham khảo vì ít nhóm mã × ngày. Xem [báo cáo chính thức](docs/OFFICIAL_REAL_20261117_23.txt) và [nhật ký kiểm chứng](docs/VERIFICATION_LOG.md).

## Chạy lại kiểm chứng

**Tùy chọn — chỉ dùng dữ liệu mô phỏng, không cần khóa hoặc raw_v3.db.** Sau khi chạy nhanh, dùng lệnh Windows:

```bat
.venv\Scripts\python -m hct demo
```

Hoặc trên macOS/Linux:

```sh
.venv/bin/python -m hct demo
```

Lệnh chạy đủ các bước và đối chiếu `fixtures/golden_mock.json`: **420 quan sát huấn luyện / 231 kiểm tra / 169 nhãn dương; AUC S ≈ 0,7721**. Đợi golden PASS và lệnh kết thúc; kết quả ở `out/mock/results/`, DB mock nằm riêng trong `out/mock/`, không ghi đè DB thật.

Xem [các lệnh bổ sung](docs/RUN_DETAILS.md) nếu đã kích hoạt môi trường hoặc có dữ liệu thô thật để dựng lại bằng mô hình cố định.

## Chế độ Trực tiếp

**Tùy chọn, cần tài khoản SSI và khóa của riêng bạn.** Tự copy `.env.example` thành `.env`, điền khóa trên máy mình; **không gửi hoặc nộp `.env`**. Giao diện không đọc khóa; chỉ tiến trình collector tự đọc cấu hình.

Chọn **Trực tiếp**, dùng nút **Bật/Tắt**, hoặc tự chạy collector theo [hướng dẫn trực tiếp](docs/RUN_DETAILS.md#trực-tiếp-thu-tin-và-cập-nhật-điểm). Nút Bật cần cấu hình hợp lệ, đúng ngày/giờ giao dịch và không có bộ thu ngoài giao diện. Muốn xem điểm mới còn cần tiến trình live và DB làm việc chứa mô hình từ các ngày trước.

Không có khóa thì dùng **Phát lại**, vẫn xem được toàn bộ phiên đã lưu. Collector trong repo đã kiểm bằng SDK giả, chưa kiểm bằng API thật.

## Đối chiếu yêu cầu đề

| Yêu cầu | Nằm ở đâu |
|---|---|
| SSI v3, ba endpoint REST | `hct/sources/ssi.py`: danh sách HOSE, master data, OHLC ngày. |
| WebSocket có lưu trữ | `hct/collector.py`: lưu nguyên văn vào `raw_messages`. |
| Đủ 5 phiên, giờ UTC+7 | DB giao diện trong `data/`; `hct/timeutil.py`. |
| Chất lượng dữ liệu | `hct/data/`; Chương 1 → Chất lượng dữ liệu. |
| Tái lập và golden | `hct/cli.py`, `fixtures/golden_mock.json`, `tests/test_repro.py`. |
| Kiểm chứng theo thời gian, không nhìn trước | `hct/analytics/split.py`, `tests/test_nolook.py`. |
| Không đặt lệnh, không khóa trong mã | `tests/test_security.py`, `tools/audit_secrets.py`, `.env.example`. |
| Câu miễn trừ | `hct/app/main.py`, đầu và cuối README. |

## Cấu trúc thư mục

```text
├── run.bat / run.sh       # Bộ chạy nhanh
├── requirements.txt      # Thư viện cần cài
├── config.yaml           # Cấu hình nghiệp vụ
├── .streamlit/           # Cấu hình giao diện
├── hct/                  # Collector, xử lý, tính điểm và giao diện
├── data/                 # DB giao diện; gói không kèm DB thô
├── fixtures/             # Dữ liệu mẫu và golden
├── tests/                # Test tự động, AppTest và SDK giả
├── tools/                # Sinh mock, quét bí mật, đóng gói
├── docs/                 # Đặc tả và hướng dẫn chi tiết
├── assets/               # Nền; hình và phông khác ở hct/app/assets/
└── out/official_real_20261117_23_01/  # CSV, PNG, báo cáo chính thức
```

## Kiểm thử

Windows:

```bat
.venv\Scripts\python -m pytest -q
```

macOS/Linux:

```sh
.venv/bin/python -m pytest -q
```

Lượt chạy gần nhất: **314 test xanh**, gồm mock/golden, tái lập, AppTest và SDK giả; không cần khóa thật. Bản giải nén không có Git bỏ qua riêng test tệp Git đang theo dõi. Xem [kiểm tra nhanh và đóng gói](docs/RUN_DETAILS.md#kiểm-thử-và-đóng-gói).

## Lỗi thường gặp

| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| Không chạy được bộ mở ứng dụng | Thiếu Python, sai phiên bản hoặc chưa bật PATH. | Cài Python 3.12–3.13, bật PATH rồi mở lại terminal. |
| Cổng 8501 bận | Một ứng dụng khác đang dùng cổng. | Tắt bản cũ bằng Ctrl+C hoặc [chạy ở cổng 8502](docs/RUN_DETAILS.md#khi-cổng-8501-đang-được-sử-dụng). |
| Không thấy dữ liệu | Giải nén thiếu `data/` hoặc đang xem ngày Trực tiếp chưa có tin. | Giải nén toàn bộ gói, chọn Phát lại và một ngày đã lưu. |
| Nút Bật mờ | Thiếu cấu hình, cuối tuần/ngoài giờ hoặc có bộ thu khác. | Đọc lý do cạnh nút; nếu chỉ xem bài, chọn Phát lại. |

---

**Tác giả — MSSV:** __________ · **Họ tên:** __________

*Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.*
