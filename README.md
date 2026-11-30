# LimitLock — Sức bền của hàng chờ

Theo dõi hàng chờ trên HOSE và kiểm chứng điểm số — đề tài **“Sức mạnh hàng chờ trần/sàn”**.

*Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.*

<!-- Chờ ảnh giao diện của dự án tại docs/img/hero.png.
![Giao diện LimitLock](docs/img/hero.png)
-->

## Chạy nhanh

> **Xem được ngay với dữ liệu có sẵn. Không cần khóa SSI, không cần dữ liệu thô.**

**Bước 1:** Giải nén toàn bộ gói vào thư mục có quyền ghi. **Không cần cài Python trước.**

**Bước 2:** **Bấm đúp `run.bat`**. Hoặc mở PowerShell tại thư mục dự án và chạy:

```powershell
.\run.bat
```

**Trình duyệt:** http://localhost:8501 · **Dừng ứng dụng:** Ctrl+C.

<details>
<summary><strong>Dùng macOS/Linux</strong></summary>

```sh
chmod +x run.sh && ./run.sh
```

</details>

Bộ chạy hiện 3 bước: **Python → kiểm tra/cài requirements.txt → Streamlit**. Thiếu Python sẽ tự tải bản 3.13 vào `.runtime/`; thư viện đã có không cài lại. Lần đầu cần Internet. DB ưu tiên `data/hct_demo.db`, nếu không có thì dùng `data/hct.db`.

## Mục lục

- [Nên bấm thử gì?](#nên-bấm-thử-gì)
- [Giao diện gồm gì?](#giao-diện-gồm-gì)
- [Dữ liệu và luồng xử lý](#dữ-liệu-và-luồng-xử-lý)
- [Chạy lại kiểm chứng](#chạy-lại-kiểm-chứng)
- [Kiểm thử](#kiểm-thử)
- [Lỗi thường gặp](#lỗi-thường-gặp)

## Nên bấm thử gì?

1. Giữ **Phát lại**, chọn **23/11/2026 · test**.
2. Vào **Chương 1 → Tổng quan**, bấm **Phát**, rồi dừng ở một mốc.
3. Mở **Danh sách mã**, bấm một dòng để xem diễn biến và so sánh mã ở **Chương 2**.
4. Mở **Chương 3 → Kết quả chính**; dùng **Chú giải chỉ số** ở thanh bên khi cần.

## Giao diện gồm gì?

| Phần | Cho biết gì |
|---|---|
| **Chương 1 · Bức tranh thị trường** | Mã kẹt trần/sàn, điểm S và chất lượng dữ liệu. |
| **Chương 2 · Câu chuyện một mã** | Diễn biến hàng chờ, so sánh mã và cảnh báo yếu đi. |
| **Chương 3 · Kiểm chứng mô hình** | So S với các cách đơn giản, độ nhạy và giới hạn. |
| **Chú giải chỉ số** | Ý nghĩa chỉ số, cách tính điểm và giờ giao dịch. |

## Dữ liệu và luồng xử lý

| Nội dung | Thông tin |
|---|---|
| Nguồn và giờ | SSI FastConnect v3 · WebSocket + REST · UTC+7. |
| Huấn luyện — 3 phiên | 17, 18, 19/11/2026. |
| Kiểm tra — 2 phiên | 20, 23/11/2026; không dùng tương lai để huấn luyện. |
| Có trong gói | DB đã xử lý cho giao diện, bảng và hình kiểm chứng. |
| Không kèm gói | `data/raw_v3.db` khoảng 3,2 GB. Bản gọn không thay dữ liệu thô để dựng lại lưới. |

```mermaid
flowchart LR
    A["SSI v3 / Mock"] --> B["DB thô"] --> C["Làm sạch → Lưới → Điểm S"] --> D["DB đã xử lý"]
    D --> E["Giao diện Streamlit"]
    D --> F["Kiểm chứng → CSV / PNG"]
```

**Để xem bài, chỉ cần mở giao diện với DB đã xử lý.** Chưa đủ căn cứ nói S hơn các phương án đơn giản; khoảng tin cậy chỉ tham khảo vì ít nhóm mã × ngày. Xem [báo cáo chính thức](docs/OFFICIAL_REAL_20261117_23.txt) và [nhật ký kiểm chứng](docs/VERIFICATION_LOG.md).

## Chạy lại kiểm chứng

**Tùy chọn, dùng dữ liệu mô phỏng; không cần khóa hoặc raw_v3.db.** Sau khi chạy nhanh, dùng lệnh Windows:

```bat
.venv\Scripts\python -m hct demo
```

Đợi golden PASS và lệnh kết thúc. Đối chiếu `fixtures/golden_mock.json`: **420 quan sát huấn luyện / 231 kiểm tra / 169 nhãn dương; AUC S ≈ 0,7721**. Kết quả ở `out/mock/results/`, DB mock riêng trong `out/mock/`, không ghi đè DB thật.

Lệnh macOS/Linux và cách dựng lại dữ liệu thật bằng mô hình cố định: [hướng dẫn bổ sung](docs/RUN_DETAILS.md).

## Chế độ Trực tiếp

| Muốn làm gì? | Cần gì? |
|---|---|
| Xem các phiên đã lưu | Chọn **Phát lại**, không cần khóa. |
| Thu dữ liệu mới | Khóa SSI của riêng bạn; tự copy `.env.example` thành `.env`, điền trên máy; **không gửi hoặc nộp `.env`**. |
| Xem điểm cập nhật | Collector, tiến trình live và DB làm việc có mô hình huấn luyện từ các ngày trước. |

Trong Trực tiếp, nút **Bật/Tắt** điều khiển bộ thu; Bật cần cấu hình hợp lệ, đúng ngày/giờ giao dịch và không có bộ thu ngoài giao diện. Chỉ collector đọc khóa. Đã kiểm bằng SDK giả, chưa kiểm collector trong repo bằng API thật. Xem [hướng dẫn trực tiếp](docs/RUN_DETAILS.md#trực-tiếp-thu-tin-và-cập-nhật-điểm).

## Đối chiếu yêu cầu đề

| Yêu cầu | Nằm ở đâu |
|---|---|
| SSI v3, ba endpoint REST | `hct/sources/ssi.py`: danh sách HOSE, master data, OHLC ngày. |
| WebSocket có lưu trữ | `hct/collector.py`: lưu nguyên văn `raw_messages`. |
| 5 phiên, UTC+7, chất lượng dữ liệu | `data/`, `hct/timeutil.py`, `hct/data/`; Chương 1. |
| Tái lập và golden | `hct/cli.py`, `fixtures/golden_mock.json`, `tests/test_repro.py`. |
| Chia theo thời gian, không nhìn trước | `hct/analytics/split.py`, `tests/test_nolook.py`. |
| An toàn và miễn trừ | `tests/test_security.py`, `tools/audit_secrets.py`, `.env.example`, `hct/app/main.py`. |

## Cấu trúc thư mục

```text
├── run.bat / run.sh       # Bộ chạy nhanh
├── requirements.txt / config.yaml / .streamlit/  # Thư viện và cấu hình
├── hct/                  # Collector, xử lý, tính điểm, giao diện
├── data/                 # DB giao diện; gói không kèm DB thô
├── fixtures/             # Dữ liệu mẫu và golden
├── tests/                # Test, AppTest và SDK giả
├── tools/                # Sinh mock, quét bí mật, đóng gói
├── docs/                 # Đặc tả và hướng dẫn chi tiết
├── assets/               # Nền; hình và phông khác ở hct/app/assets/
└── out/official_real_20261117_23_01/  # CSV, PNG, báo cáo chính thức
```

## Kiểm thử

Lượt chạy toàn bộ gần nhất: **314 test xanh**, gồm mock/golden, tái lập, AppTest và SDK giả. Lệnh Windows:

```bat
.venv\Scripts\python -m pytest -q
```

Không cần khóa thật. Bản không có Git bỏ qua riêng test tệp Git đang theo dõi. Lệnh macOS/Linux, kiểm tra nhanh và đóng gói: [hướng dẫn chi tiết](docs/RUN_DETAILS.md#kiểm-thử-và-đóng-gói).

## Lỗi thường gặp

| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| Không tải/mở được | Mất mạng hoặc thư mục không cho ghi. | Kiểm tra Internet, giải nén vào thư mục có quyền ghi rồi chạy lại; xem [hướng dẫn](docs/RUN_DETAILS.md). |
| Cổng 8501 bận | Ứng dụng khác đang dùng cổng. | Ctrl+C tắt bản cũ hoặc [dùng cổng 8502](docs/RUN_DETAILS.md#khi-cổng-8501-đang-được-sử-dụng). |
| Không thấy dữ liệu | Thiếu `data/` hoặc ngày Trực tiếp chưa có tin. | Giải nén đầy đủ, chọn Phát lại và ngày đã lưu. |
| Nút Bật mờ | Thiếu cấu hình, cuối tuần/ngoài giờ hoặc có bộ thu khác. | Đọc lý do cạnh nút; để xem bài, chọn Phát lại. |

---
**Tác giả — MSSV:** K244141648 · **Họ tên:** Lê Anh Thư

*Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.*
