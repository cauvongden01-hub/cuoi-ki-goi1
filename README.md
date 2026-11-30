<div align="center">

# 🔒 LimitLock

### Sức bền của hàng chờ

Đo xem một mã đang **kẹt trần hoặc kẹt sàn** trên HOSE có giữ được hàng chờ đến cuối phiên hay không.

![Python](https://img.shields.io/badge/Python-3.12_to_3.13-6D4AA8?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![HOSE](https://img.shields.io/badge/Exchange-HOSE-2E9E6B?style=for-the-badge)
![SSI](https://img.shields.io/badge/Data-SSI_FastConnect_v3-E8833A?style=for-the-badge)
![Tests](https://img.shields.io/badge/Tests-314_passed-2E9E6B?style=for-the-badge)

*Đề tài: **Sức mạnh hàng chờ trần/sàn***

<sub>Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.</sub>

</div>

<p align="center"><img src="docs/img/hero.png" alt="Giao diện LimitLock" width="100%"></p>

**🧭 Đi nhanh tới:** [🚀 Chạy nhanh](#-chạy-nhanh) · [👆 Bấm thử](#-nên-bấm-thử-gì) · [🧩 Giao diện](#-giao-diện-gồm-gì) · [📊 Kết quả](#-kết-quả-trong-30-giây) · [🗂️ Dữ liệu](#️-dữ-liệu-và-luồng-xử-lý) · [🔴 Trực tiếp](#-chế-độ-trực-tiếp) · [✅ Đối chiếu đề](#-đối-chiếu-yêu-cầu-đề) · [🩺 Lỗi thường gặp](#-lỗi-thường-gặp)

---

## 🚀 Chạy nhanh

> [!TIP]
> **Xem được ngay với dữ liệu có sẵn.** Không cần khóa SSI, không cần dữ liệu thô, không cần cài Python trước.

**Bước 1.** Giải nén toàn bộ gói vào một thư mục có quyền ghi.

**Bước 2.** **Bấm đúp `run.bat`**, hoặc mở PowerShell tại thư mục dự án và chạy:

```powershell
.\run.bat
```

Trình duyệt tự mở **http://localhost:8501**. Dừng ứng dụng bằng `Ctrl+C`.

<details>
<summary><b>🍎 Dùng macOS / Linux</b></summary>

```sh
chmod +x run.sh && ./run.sh
```

</details>

> [!NOTE]
> Bộ chạy làm 3 việc: **Python → kiểm tra/cài `requirements.txt` → mở Streamlit**. Thiếu Python thì tự tải bản 3.13 vào `.runtime/`. Lần đầu cần Internet, các lần sau chạy ngay. Cơ sở dữ liệu ưu tiên `data/hct_demo.db`, nếu không có thì dùng `data/hct.db`.

## 👆 Nên bấm thử gì?

1. Giữ chế độ **Phát lại**, chọn **23/11/2026 · test**.
2. Vào **Chương 1 → Tổng quan**, bấm **Phát**, rồi bấm **Dừng** ở một mốc giờ để xem kỹ.
3. Mở **Danh sách mã**, bấm một dòng để xem diễn biến và so sánh mã ở **Chương 2**.
4. Mở **Chương 3 → Kết quả chính**. Gặp từ lạ thì bấm **Chú giải chỉ số** ở thanh bên.

## 🧩 Giao diện gồm gì?


<table>
  <tr>
    <td width="33%" align="center"><img src="docs/img/chuong1_tongquan.png" alt="Chương 1: tổng quan thị trường lúc 10:30 ngày 23/11/2026" width="100%"><br><sub><b>Chương 1</b> · Bức tranh thị trường</sub></td>
    <td width="33%" align="center"><img src="docs/img/chuong2_dienbien.png" alt="Chương 2: diễn biến hàng chờ mã DCL" width="100%"><br><sub><b>Chương 2</b> · Diễn biến một mã</sub></td>
    <td width="33%" align="center"><img src="docs/img/chuong3_ketqua.png" alt="Chương 3: kết quả kiểm chứng ngoài mẫu" width="100%"><br><sub><b>Chương 3</b> · Kết quả kiểm chứng</sub></td>
  </tr>
</table>

| | Phần | Cho biết gì |
|:-:|---|---|
| 📊 | **Chương 1** · Bức tranh thị trường | Mã kẹt trần/sàn, điểm S, danh sách mã, chất lượng dữ liệu |
| 📈 | **Chương 2** · Câu chuyện một mã | Diễn biến hàng chờ, so sánh mã, dấu hiệu yếu đi |
| ✅ | **Chương 3** · Kiểm chứng mô hình | So S với các cách đơn giản, độ nhạy, giới hạn |
| 📖 | **Chú giải chỉ số** | Ý nghĩa chỉ số, cách tính điểm, giờ giao dịch |

**Điểm S (0–100)** cho biết hàng chờ chắc đến mức nào, ghép từ ba dấu hiệu: hàng chờ **dày** so với bình thường (R), đang **dày thêm hay mỏng đi** (T), đã **kẹt bao lâu** (D). Mức hiển thị: 🟠 Mỏng · 🟣 Vừa · 🟢 Dày.

## 📊 Kết quả trong 30 giây

Học trên 3 phiên (17–19/11), kiểm tra trên 2 phiên (20 và 23/11): 160 quan sát, 18 nhóm mã × ngày.

| Phương án | AUC (cao hơn là tốt) | Brier (thấp hơn là tốt) |
|---|:-:|:-:|
| 🟣 **S (điểm của đồ án)** | **0,930** | **0,106** |
| ⚪ logit_RTD | 0,929 | 0,106 |
| ⚪ raw_Q | 0,905 | 0,118 |
| ⚪ imbalance3 | 0,877 | 0,159 |

> [!IMPORTANT]
> **Kết luận trung thực:** S dự báo khá tốt (mức đoán bừa là 0,5) và ngang các cách đơn giản, nhưng **chưa đủ căn cứ để nói S hơn hẳn**. Chỉ có 18 nhóm nên khoảng tin cậy chỉ để tham khảo, và gần như toàn bộ quan sát kiểm tra là kẹt sàn.
> Chi tiết: [báo cáo chính thức](docs/OFFICIAL_REAL_20261117_23.txt) · [nhật ký kiểm chứng](docs/VERIFICATION_LOG.md).

## 🗂️ Dữ liệu và luồng xử lý

| | |
|---|---|
| 🌐 **Nguồn và giờ** | SSI FastConnect v3 · WebSocket + REST · UTC+7 |
| 🟣 **Huấn luyện (3 phiên)** | 17, 18, 19/11/2026 |
| 🟠 **Kiểm tra (2 phiên)** | 20, 23/11/2026, không dùng dữ liệu tương lai để huấn luyện |
| 📦 **Có trong gói** | Cơ sở dữ liệu đã xử lý cho giao diện, bảng và hình kiểm chứng |
| 🚫 **Không kèm gói** | `data/raw_v3.db` (khoảng 3,2 GB). Bản gọn không thay dữ liệu thô để dựng lại lưới |

```mermaid
flowchart LR
    A["SSI v3 / Mock"] --> B["DB thô"] --> C["Làm sạch → Lưới → Điểm S"] --> D["DB đã xử lý"]
    D --> E["Giao diện Streamlit"]
    D --> F["Kiểm chứng → CSV / PNG"]
    classDef src fill:#FCE9D6,stroke:#E8833A,color:#5a3410
    classDef proc fill:#E9E0F7,stroke:#6D4AA8,color:#2d1d4f
    classDef out fill:#DDF3E8,stroke:#2E9E6B,color:#12402b
    class A,B src
    class C,D proc
    class E,F out
```

**Để xem bài, chỉ cần mở giao diện với cơ sở dữ liệu đã xử lý.**

<details>
<summary><b>🔁 Chạy lại kiểm chứng</b> trên dữ liệu mô phỏng (tùy chọn, không cần khóa)</summary>

<br>

Sau khi chạy nhanh một lần, trên Windows:

```bat
.venv\Scripts\python -m hct demo
```

Đợi báo **golden PASS** và lệnh kết thúc. Kết quả đối chiếu `fixtures/golden_mock.json`: **420 quan sát huấn luyện, 231 kiểm tra, 169 nhãn dương; AUC S ≈ 0,7721**. Kết quả nằm ở `out/mock/results/`, DB mô phỏng riêng ở `out/mock/`, không ghi đè dữ liệu thật.

Lệnh macOS/Linux và cách dựng lại dữ liệu thật bằng mô hình cố định: [hướng dẫn bổ sung](docs/RUN_DETAILS.md).

</details>

## 🔴 Chế độ Trực tiếp

| Muốn làm gì? | Cần gì? |
|---|---|
| 👀 Xem các phiên đã lưu | Chọn **Phát lại**, không cần khóa |
| 📡 Thu dữ liệu mới | Khóa SSI **của riêng bạn**: sao chép `.env.example` thành `.env` và điền trên máy mình |
| 📈 Xem điểm cập nhật | Collector, tiến trình live và DB làm việc có mô hình huấn luyện từ các ngày trước |

> [!WARNING]
> **Không gửi hoặc nộp tệp `.env`.** Chỉ collector đọc khóa, giao diện không đọc khóa.

Trong chế độ Trực tiếp, nút **Bật/Tắt** điều khiển bộ thu. Nút **Bật** cần cấu hình hợp lệ, đúng ngày và giờ giao dịch, và chưa có bộ thu nào chạy ngoài giao diện. Collector trong kho đã kiểm bằng SDK giả, chưa kiểm bằng API thật. Xem [hướng dẫn trực tiếp](docs/RUN_DETAILS.md#trực-tiếp-thu-tin-và-cập-nhật-điểm).

## ✅ Đối chiếu yêu cầu đề

| Yêu cầu | Nằm ở đâu |
|---|---|
| 🌐 SSI v3, ba endpoint REST | `hct/sources/ssi.py`: danh sách HOSE, master data, OHLC ngày |
| 📡 WebSocket có lưu trữ | `hct/collector.py`: lưu nguyên văn `raw_messages` |
| 🕖 5 phiên, UTC+7, chất lượng dữ liệu | `data/`, `hct/timeutil.py`, `hct/data/`; Chương 1 |
| 🔁 Tái lập và golden | `hct/cli.py`, `fixtures/golden_mock.json`, `tests/test_repro.py` |
| ⏳ Chia theo thời gian, không nhìn trước | `hct/analytics/split.py`, `tests/test_nolook.py` |
| 🛡️ An toàn và miễn trừ | `tests/test_security.py`, `tools/audit_secrets.py`, `.env.example`, `hct/app/main.py` |

<details>
<summary><b>📁 Cấu trúc thư mục</b></summary>

```text
├── run.bat / run.sh       # Bộ chạy nhanh
├── requirements.txt / config.yaml / .streamlit/  # Thư viện và cấu hình
├── hct/                   # Collector, xử lý, tính điểm, giao diện
├── data/                  # DB giao diện; gói không kèm DB thô
├── fixtures/              # Dữ liệu mẫu và golden
├── tests/                 # Test, AppTest và SDK giả
├── tools/                 # Sinh mock, quét bí mật, đóng gói
├── docs/                  # Đặc tả và hướng dẫn chi tiết
├── assets/                # Nền; hình và phông khác ở hct/app/assets/
└── out/official_real_20261117_23_01/  # CSV, PNG, báo cáo chính thức
```

</details>

<details>
<summary><b>🧪 Kiểm thử</b></summary>

<br>

Lượt chạy toàn bộ gần nhất: **314 test xanh**, gồm mock/golden, tái lập, AppTest và SDK giả. Lệnh Windows:

```bat
.venv\Scripts\python -m pytest -q
```

Không cần khóa thật. Bản không có Git bỏ qua riêng test tệp Git đang theo dõi. Lệnh macOS/Linux, kiểm tra nhanh và đóng gói: [hướng dẫn chi tiết](docs/RUN_DETAILS.md#kiểm-thử-và-đóng-gói).

</details>

## 🩺 Lỗi thường gặp

| Hiện tượng | Nguyên nhân | Cách xử lý |
|---|---|---|
| 🔌 Không tải/mở được | Mất mạng hoặc thư mục không cho ghi | Kiểm tra Internet, giải nén vào thư mục có quyền ghi rồi chạy lại; xem [hướng dẫn](docs/RUN_DETAILS.md) |
| 🚧 Cổng 8501 bận | Ứng dụng khác đang dùng cổng | `Ctrl+C` tắt bản cũ hoặc [dùng cổng 8502](docs/RUN_DETAILS.md#khi-cổng-8501-đang-được-sử-dụng) |
| 🕳️ Không thấy dữ liệu | Thiếu `data/` hoặc ngày Trực tiếp chưa có tin | Giải nén đầy đủ, chọn **Phát lại** và một ngày đã lưu |
| 🔒 Nút **Bật** bị mờ | Thiếu cấu hình, cuối tuần/ngoài giờ, hoặc có bộ thu khác | Đọc lý do cạnh nút. Để xem bài thì chọn **Phát lại** |

---

<div align="center">

**Tác giả:** MSSV `K244141648` · Họ tên **Lê Anh Thư**

<sub>Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.</sub>

</div>
