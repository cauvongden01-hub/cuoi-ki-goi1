<div align="center">

# LimitLock

### Sức bền của hàng chờ

Đo xem một mã đang **kẹt trần hoặc kẹt sàn** trên HOSE có giữ được hàng chờ đến cuối phiên hay không.

![Python](https://img.shields.io/badge/Python-3.12_to_3.13-6D4AA8?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![HOSE](https://img.shields.io/badge/Exchange-HOSE-2E9E6B?style=for-the-badge)
![SSI](https://img.shields.io/badge/Data-SSI_FastConnect_v3-E8833A?style=for-the-badge)
![Tests](https://img.shields.io/badge/Tests-324_passed%2C_1_skipped-2E9E6B?style=for-the-badge)

*Đề tài: **Sức mạnh hàng chờ trần và sàn***

<sub>Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.</sub>

</div>

## Hướng dẫn nhanh (không cần biết code)

> [!TIP]
> Chọn **Phát lại** để xem ngay 5 phiên đã lưu sẵn: 17, 18, 19, 20 và 23/11/2026. **Không cần khóa API, VS Code hay cài Python trước.**

### Bạn cần gì?

- Máy **Windows 10/11, macOS hoặc Linux**, có trình duyệt web.
- Có Internet ở lần chạy đầu để bộ chạy tự tải Python nếu thiếu và cài thư viện.
- Dành **ít nhất 2 GB** dung lượng trống. Bản cài đo được **887 MB (khoảng 0,89 GB)**; nên chừa thêm chỗ cho tải và giải nén. Không cần phần mềm soạn code.

### Bước 1: Giải nén

Trên Windows, bấm chuột phải tệp ZIP → **Extract All…** → **Extract**. Nên chọn thư mục ngắn, không dấu, chẳng hạn `C:\LimitLock`. Bạn sẽ thấy `run.bat`, `run.sh`, `README.md` và thư mục `data`.

Trên Mac, bấm đúp tệp ZIP. Trên Linux, mở tệp ZIP rồi chọn **Extract / Giải nén**. Hãy giải nén toàn bộ gói, không chạy tệp ngay bên trong ZIP.

### Bước 2: Chạy

**Windows**

1. Mở thư mục vừa giải nén trong **File Explorer**.
2. Bấm đúp **run.bat**. Một cửa sổ đen sẽ hiện ra.
3. Nếu Windows hiện **Windows protected your PC**, bấm **More info → Run anyway** *chỉ khi bạn tin cậy nguồn gói này*. Đây là cảnh báo về tệp chưa được Windows xác nhận, không phải bằng chứng rằng mọi tệp BAT đều an toàn.

**Mac / Linux**

Terminal là cửa sổ gõ lệnh. Bạn không cần hiểu lập trình, chỉ cần làm bốn bước:

1. Trên Mac, nhấn **Cmd + Space**, gõ **Terminal**, nhấn **Enter**. Trên Linux, mở ứng dụng **Terminal** từ danh sách ứng dụng.
2. Gõ `cd `, nhớ có dấu cách sau `cd`, rồi kéo thư mục vừa giải nén vào cửa sổ Terminal.
3. Nhấn **Enter** để chuyển vào thư mục đó.
4. Gõ lệnh sau rồi nhấn **Enter**; không cần cấp quyền bằng `chmod`:

```sh
bash run.sh
```

Bộ chạy tự tìm Python 3.12–3.13 phù hợp. Nếu thiếu, nó dùng uv để tải Python 3.13 theo hệ điều hành và kiến trúc máy (gồm Mac Intel và Apple Silicon), riêng trong thư mục dự án. **Windows đã chạy thử; Mac/Linux mới rà soát mã, chưa chạy thử trên máy thật.**

### Bước 3: Chờ trang mở

**Đừng đóng cửa sổ đen / Terminal.** Các dòng chữ đang chạy là quá trình cài thư viện và mở ứng dụng.

Đo thực tế trên Windows: **cài thư viện và mở lần đầu khoảng 4 phút 45 giây**, chạy lại **khoảng 10 giây**. Máy đo đã có Python và môi trường ảo chưa cài thư viện. Nếu phải tạo môi trường, tải cả Python hoặc mạng chậm, hãy chờ thêm. Mốc đo là lúc máy chủ sẵn sàng, chưa gồm thời gian trình duyệt tải và vẽ biểu đồ; xem [chi tiết phép đo](docs/FINAL_RUN_CHECK.md).

Khi sẵn sàng, trình duyệt tự mở trang **LimitLock**. Nếu không tự mở, mở Chrome, Edge hoặc Safari và gõ **http://localhost:8501** vào thanh địa chỉ.

### Bước 4: Xem gì?

Giữ **Phát lại**, chọn ngày **2026-11-23 · test**. Sau đó thử lần lượt:

1. **Chương 1 → Tổng quan:** xem mã nào đang xếp hàng chờ ở trần/sàn và hàng chờ dày hay mỏng. Bấm **Phát**, rồi **Dừng** ở một mốc giờ.
2. **Chương 1 → Danh sách mã:** bấm một dòng để mở **Chương 2**. Bạn sẽ thấy hàng chờ của mã thay đổi theo thời gian; điểm **S từ 0–100**, càng cao thì hàng chờ tổng hợp càng mạnh.
3. **Chương 3 → Kết quả chính:** xem S dự đoán tốt đến đâu, so với các cách đơn giản hơn. Gặp từ lạ, bấm **Chú giải chỉ số** ở thanh bên để đọc giải thích bằng lời thường.

### Cách tắt

Đóng cửa sổ đen / Terminal, hoặc bấm vào cửa sổ đó rồi nhấn **Ctrl+C**. Đóng riêng tab trình duyệt chưa dừng ứng dụng.

### Nếu gặp lỗi

| Bạn thấy gì? | Cách xử lý |
|---|---|
| Windows chặn tệp | Nếu tin cậy nguồn gói, chọn **More info → Run anyway**. Không tắt phần mềm bảo vệ máy. |
| Cổng 8501 đang bận | Đóng cửa sổ LimitLock cũ, hoặc làm theo [cách đổi sang cổng 8502](docs/RUN_DETAILS.md#khi-cổng-8501-đang-được-sử-dụng). |
| Không có Internet ở lần đầu | Kết nối mạng rồi chạy lại cùng tệp; không cần giải nén lại. |
| Cửa sổ đen tắt ngay | Mở thư mục bằng File Explorer, gõ `cmd` vào thanh địa chỉ, Enter; gõ `run.bat`, Enter để giữ và đọc thông báo lỗi. |
| Trang trắng hoặc “chưa có dữ liệu” | Chờ trang tải xong, làm mới; chọn **Phát lại**, ngày **23/11/2026**. Nếu vẫn thiếu, giải nén lại đầy đủ thư mục `data`. |
| Mac / Linux báo “Permission denied” | Dùng **bash run.sh** thay vì **./run.sh**. |
| Mac hỏi cài “Command Line Developer Tools” | Bấm **Install**, chờ xong rồi chạy lại. Đây có thể là yêu cầu của Python do macOS cung cấp. |
| Mac / Linux báo thiếu Python | `run.sh` sẽ thử tự tải. Nếu không thành công, cài Python 3.13 từ **python.org**, rồi chạy lại. |

> [!NOTE]
> **Chế độ Trực tiếp là tùy chọn, có thể bỏ qua.** Xem lại 5 phiên không cần khóa. Trực tiếp cần tài khoản SSI riêng; nên dùng trong phiên thứ Hai–thứ Sáu, **09:00–14:45 (UTC+7)**. Bộ thu hiện tại tự dừng lúc 15:00; khoảng 14:45–15:00 dành cho hoàn tất thu, không phải thêm mốc chấm điểm. Muốn thử, xem [Chế độ Trực tiếp](#truc-tiep) bên dưới.

<p align="center"><img src="docs/img/hero.png" alt="Giao diện LimitLock" width="100%"></p>

## Mục lục

- [Hướng dẫn nhanh](#hướng-dẫn-nhanh-không-cần-biết-code)
- [Giao diện](#giao-dien)
- [Kết quả](#ket-qua)
- [Dữ liệu](#du-lieu)
- [Trực tiếp](#truc-tiep)
- [Đối chiếu yêu cầu](#doi-chieu)
- [Nếu gặp lỗi](#nếu-gặp-lỗi)

---

<a id="giao-dien"></a>

## 🧩 Giao diện gồm gì?

<table>
  <tr>
    <td width="33%" align="center"><img src="docs/img/chuong1_tongquan.png" alt="Chương 1: tổng quan thị trường lúc 10:30 ngày 23/11/2026" width="100%"><br><sub><b>Chương 1</b> · Bức tranh thị trường</sub></td>
    <td width="33%" align="center"><img src="docs/img/chuong2_dienbien.png" alt="Chương 2: diễn biến hàng chờ mã DCL" width="100%"><br><sub><b>Chương 2</b> · Diễn biến một mã</sub></td>
    <td width="33%" align="center"><img src="docs/img/chuong3_ketqua.png" alt="Chương 3: kết quả kiểm chứng ngoài mẫu" width="100%"><br><sub><b>Chương 3</b> · Kết quả kiểm chứng</sub></td>
  </tr>
</table>

| Phần | Cho biết gì |
|---|---|
| **Chương 1** · Bức tranh thị trường | Mã kẹt trần/sàn, điểm S, danh sách mã, chất lượng dữ liệu |
| **Chương 2** · Câu chuyện một mã | Diễn biến hàng chờ, so sánh mã, dấu hiệu yếu đi |
| **Chương 3** · Kiểm chứng mô hình | So S với các cách đơn giản, độ nhạy, giới hạn |
| **Chú giải chỉ số** | Ý nghĩa chỉ số, cách tính điểm, giờ giao dịch |

**Điểm S (0–100)** cho biết hàng chờ chắc đến mức nào, ghép từ ba dấu hiệu: hàng chờ **dày** so với bình thường (R), đang **dày thêm hay mỏng đi** (T), đã **kẹt bao lâu** (D). Mức hiển thị: 🟠 Mỏng · 🟣 Vừa · 🟢 Dày.

<a id="ket-qua"></a>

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

<a id="du-lieu"></a>

## 🗂️ Dữ liệu và luồng xử lý

| | |
|---|---|
|  **Nguồn và giờ** | SSI FastConnect v3 · WebSocket + REST · UTC+7 |
|  **Huấn luyện (3 phiên)** | 17, 18, 19/11/2026 |
|  **Kiểm tra (2 phiên)** | 20, 23/11/2026, không dùng dữ liệu tương lai để huấn luyện |
|  **Có trong gói** | Cơ sở dữ liệu đã xử lý cho giao diện, bảng và hình kiểm chứng |
|  **Không kèm gói** | `data/raw_v3.db` (khoảng 3,2 GB). Bản gọn không thay dữ liệu thô để dựng lại lưới |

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

<a id="truc-tiep"></a>

## 🔴 Chế độ Trực tiếp

| Muốn làm gì? | Cần gì? |
|---|---|
|  Xem các phiên đã lưu | Chọn **Phát lại**, không cần khóa |
|  Thu dữ liệu mới | Khóa SSI **của riêng bạn**: sao chép `.env.example` thành `.env` và điền trên máy mình |
|  Xem điểm cập nhật | Collector, tiến trình live và DB làm việc có mô hình huấn luyện từ các ngày trước |

> [!WARNING]
> **Không gửi hoặc nộp tệp `.env`.** Chỉ collector đọc khóa, giao diện không đọc khóa.

Nếu có tài khoản SSI riêng, bạn tự cấu hình trên máy mình:

1. Trong File Explorer / Finder, sao chép **.env.example** và đổi tên **bản sao** thành **.env**. Bật hiển thị phần mở rộng để tránh tên `.env.txt`.
2. Mở bản sao bằng **Notepad** hoặc trình soạn văn bản thuần; dán khóa của chính bạn sau dấu `=` tương ứng rồi lưu lại. Không chia sẻ tệp này.
3. Chạy lại `run.bat` hoặc `bash run.sh`, chọn **Trực tiếp**. Khóa chỉ điền trong tệp này; trang web không có ô nhập khóa để hạn chế lộ khóa.

Trong chế độ Trực tiếp, nút **Bật/Tắt** điều khiển bộ thu. Nút **Bật** cần cấu hình hợp lệ, đúng ngày và giờ giao dịch, và chưa có bộ thu nào chạy ngoài giao diện. Collector trong kho đã kiểm bằng SDK giả, chưa kiểm bằng API thật. Xem [hướng dẫn trực tiếp](docs/RUN_DETAILS.md#trực-tiếp-thu-tin-và-cập-nhật-điểm).

<a id="doi-chieu"></a>

## ✅ Đối chiếu yêu cầu đề

| Yêu cầu | Nằm ở đâu |
|---|---|
|  SSI v3, ba endpoint REST | `hct/sources/ssi.py`: danh sách HOSE, master data, OHLC ngày |
|  WebSocket có lưu trữ | `hct/collector.py`: lưu nguyên văn `raw_messages` |
|  5 phiên, UTC+7, chất lượng dữ liệu | `data/`, `hct/timeutil.py`, `hct/data/`; Chương 1 |
|  Tái lập và golden | `hct/cli.py`, `fixtures/golden_mock.json`, `tests/test_repro.py` |
|  Chia theo thời gian, không nhìn trước | `hct/analytics/split.py`, `tests/test_nolook.py` |
|  An toàn và miễn trừ | `tests/test_security.py`, `tools/audit_secrets.py`, `.env.example`, `hct/app/main.py` |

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

Lượt chạy toàn bộ gần nhất: **324 test đạt, 1 test bỏ qua** (16 phút 36 giây), gồm mock/golden, tái lập, AppTest và SDK giả. Test tích hợp Unix được bỏ qua vì máy kiểm tra là Windows. Lệnh Windows:

```bat
.venv\Scripts\python -m pytest -q
```

Không cần khóa thật. Test dùng SDK giả; không gọi SSI thật. Bản không có Git bỏ qua riêng test tệp Git đang theo dõi. Lệnh macOS/Linux, kiểm tra nhanh và đóng gói: [hướng dẫn chi tiết](docs/RUN_DETAILS.md#kiểm-thử-và-đóng-gói).

</details>

---

<div align="center">

**Tác giả:** MSSV `K244141648` · Họ tên **Lê Anh Thư**

<sub>Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.</sub>

</div>
