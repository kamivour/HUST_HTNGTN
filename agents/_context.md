# Trạng thái hiện tại của Báo cáo Bài tập lớn Logic Analyzer

Tài liệu này lưu trữ bối cảnh và tình trạng hiện tại của dự án viết báo cáo bài tập lớn Logic Analyzer (môn học Hệ thống nhúng và Thiết kế giao tiếp nhúng) để hỗ trợ quá trình phát triển tiếp theo. Cập nhật gần nhất: **19/07/2026**.

> Trạng thái hiện hành nằm tại mục **3e** và kế hoạch đo kiểm nằm trong mục **6--7** của `planning.md`. Các mục 2b--2d, 3b và 3c được giữ làm lịch sử, không được dùng thay cho snapshot tích hợp 19/07.

---

## 1. Thông tin chung về tài liệu báo cáo
*   **File nguồn chính**: [`../report/main.tex`](../report/main.tex)
*   **File cấu hình kế hoạch**: [`planning.md`](planning.md)
*   **Báo cáo tiến độ gốc**: [`../report/refs/ProgressionReport1.md`](../report/refs/ProgressionReport1.md)
*   **Tài liệu tham khảo định dạng**: [`../report/refs/Reference.pdf`](../report/refs/Reference.pdf)
*   **Tổng quan dự án**: [`../docs/overview.md`](../docs/overview.md)
*   **Hướng dẫn sử dụng**: [`../docs/guide.md`](../docs/guide.md)
*   **Thông số kỹ thuật**: [`../docs/technical-details.md`](../docs/technical-details.md)
*   **Source hiện hành**: `src/Logic-Analyzer/`, gồm 4 snapshot do nhóm chuyển qua Drive; các thư mục hiện không còn metadata `.git`.
*   **Source cũ để đối chiếu**: `src/Logic-Analyzer_backup/` (monorepo tại commit `0c88ebf`).

---

## 2. Các phần đã hoàn thành (Tính đến ngày 01/06/2026)

### Trang bìa phụ & Cấu hình định dạng chung
*   Việt hóa toàn bộ phần mục lục và danh mục (`MỤC LỤC`, `DANH MỤC HÌNH ẢNH`, `DANH MỤC BẢNG`).
*   Việt hóa các từ khóa mặc định của bảng và hình ảnh (`Bảng 1`, `Hình 1`).
*   Căn giữa toàn bộ tiêu đề chính không đánh số (`LỜI MỞ ĐẦU`, `KẾ HOẠCH VÀ PHÂN CÔNG CÔNG VIỆC`, `LỜI KẾT`, `TÀI LIỆU THAM KHẢO`).
*   Bật hiển thị dấu chấm (dot leaders) cho các chương (sections) trong Mục lục thông qua package `tocloft`.

### Bảng phân công công việc & Lời mở đầu
*   **Phân công công việc**: Bảng phân vai nhiệm vụ chi tiết của 4 thành viên (Trần Trung Hiếu, Nguyễn Lê Việt Anh, Vũ Ngọc Tuấn, Đặng Nhật Minh).
*   **Lời mở đầu**: Nêu rõ lý do thiết kế thiết bị Logic Analyzer (chi phí rẻ, debug đa kênh số trực quan hơn so với Oscilloscope) và mục tiêu đề tài. Thống nhất đại từ nhân xưng xưng hô là **"Nhóm chúng em"**.

### Chương 1: Cơ sở lý thuyết
*   **1.1 Khái niệm chung**: Định nghĩa Logic Analyzer, bảng so sánh trực quan với Oscilloscope.
*   **1.2 Nguyên lý hoạt động**: Cơ chế lấy mẫu (đồng bộ/bất đồng bộ), vai trò bộ nhớ đệm chống tràn RAM, và định lý lấy mẫu Nyquist-Shannon ($f_s \ge 2 \times f_{max}$ được đóng trong hộp màu xanh nổi bật).
*   **1.3 Các giao thức truyền thông số**: Khái niệm và cấu trúc khung truyền của UART, I2C, SPI.
*   **1.4 Các thông số đánh giá**: Sampling Rate, Timing Accuracy, Record Depth, USB Bandwidth, Signal Integrity.

### Chương 2: Thiết kế hệ thống
*   **2.1 Khảo sát và lựa chọn vi điều khiển**: Bảng so sánh 4 MCU (Arduino Nano, ESP32, Pi Pico, STM32 Bluepill) có kèm cột chờ ảnh kích thước cố định (`1.6cm` x `1.2cm`) và phần lập luận chọn STM32F103C8T6 làm lõi của dự án.
*   **2.2 Sơ đồ kiến trúc tổng quan hệ thống**: Sơ đồ phân tầng từ ngoại vi đến GUI và luồng dữ liệu (có placeholder hình `fig:system_architecture`).
*   **2.3 Thiết kế phần cứng và đóng gói thiết bị**:
    *   Cấu hình Clock hệ thống (72MHz), bộ chia USB (48MHz), cấu hình Timer 2 để tạo nhịp lấy mẫu chính xác 1MHz.
    *   Cấu hình PORTA PA0-PA7 ở chế độ Input Pull-down chống nhiễu và sử dụng DMA1 Channel 5 chế độ Circular.
    *   Mạch giả lập rút cắm phần mềm chân PA12 để Re-enumeration.
    *   *Loại bỏ hoàn toàn phần thiết kế mạch in PCB Layout* do nhóm sử dụng trực tiếp board STM32 Bluepill mua sẵn ngoài thị trường.
    *   Có các placeholder hình ảnh: `fig:schematic` (sơ đồ nguyên lý) và `fig:enclosure_packaging` (vỏ hộp 3D).
*   **2.4 Thiết kế phần mềm hiển thị trên PC**: Phân tích luồng PyQt5 đa luồng nhận/vẽ dữ liệu, Zoom/Pan/Markers và tích hợp giải mã `libsigrokdecode` (có placeholder hình `fig:software_flowchart`).

---

## 2b. Cập nhật tiến độ ngày 16/06/2026 (Sửa Ch2 + Viết Ch3)

Sau khi đối chiếu báo cáo với mã nguồn thực tế trong `src/Logic-Analyzer/` (git repo, 3 branch), đã thực hiện:

### Đối chiếu mã nguồn 3 branch
*   **`blink-led`**: Firmware thiết bị Logic Analyzer (lõi thu thập mẫu). TIM2 (PSC=0, ARR=71) tạo nhịp 1MHz, DMA1 Channel 2 copy `GPIOA->IDR`→`rx_buffer[10000]` chế độ Circular, ngắt Half/Full-Transfer → gửi từng nửa 5000 byte qua USB CDC (ping-pong). PA0-7 Input NOPULL. Có TIM3 PWM 10kHz trên PB0 (tín hiệu tự test).
*   **`create-signal`**: Firmware sinh tín hiệu test (board STM32 thứ 2, FreeRTOS). UART1 @115200 8N1 (PA9) phát chuỗi mỗi 20ms; I2C1 @100kHz (PB6/PB7) addr 0x40 gửi `{0xDE,0xAD,0xBE,0xEF}` mỗi 13ms. **KHÔNG có SPI.**
*   **`logic-analyzer`**: App PC (Python/PyQt5/pyqtgraph, thư mục `TKN-main/`). GUI + `SerialWorker` đa luồng. Format: 1 byte = 1 mẫu, bit n = kênh n+1. Module hóa: `analyzer/` (detector, timing, service), `protocols/` (**4 decoder thực tế: UART, I2C, SPI, I2S**), `autodetect_fast.py`. File auto-detect có helper thử nghiệm cho CAN/OneWire nhưng chưa có decoder tương ứng trong registry.

### Sửa Chương 2 cho khớp code thật
*   GPIO PA0-7: sửa từ "Input Pull-down" → **Input NOPULL** (kèm lý do kỹ thuật).
*   DMA: sửa từ "Channel 5" → **Channel 2**; bổ sung chi tiết buffer 10000 byte + cơ chế đệm kép (double-buffering ping-pong).
*   Bổ sung TIM3 PWM 10kHz (PB0) làm nguồn test tích hợp.
*   Phần giải mã phần mềm: cập nhật từ 3 → **4 giao thức có decoder hoàn chỉnh** (UART, I2C, SPI, I2S) + chế độ Auto-Detect (confidence).

### Viết Chương 3: "TRIỂN KHAI VÀ THỬ NGHIỆM HỆ THỐNG" (ĐÃ XONG)
*   Thêm package `listings` + style code vào preamble.
*   3.1 Firmware thu thập (listing C: init DMA-Timer, ping-pong USB CDC).
*   3.2 Firmware sinh tín hiệu (listing C: 2 task FreeRTOS UART+I2C).
*   3.3 App PC (tổ chức module, listing Python SerialWorker, auto-detect).
*   3.4 Kịch bản test (bảng đấu nối 2 board `tab:wiring`, quy trình 5 bước, 2 placeholder ảnh `fig:result_uart` / `fig:result_i2c`).
*   Build: pdflatex 2 pass sạch, 25 trang, không undefined ref.

---

## 2c. Tái cấu trúc mã nguồn thành monorepo (16/06/2026)

Trước đây 3 khối nằm rời trên 3 git branch (lạm dụng branch cho project không liên quan). Đã gộp thành **monorepo 3 thư mục con** trên branch `main` của repo `src/Logic-Analyzer/`:

```
src/Logic-Analyzer/
├── firmware-device/   ← (cũ: branch blink-led)     thiết bị LA, Logic_Analyzer.ioc
├── firmware-siggen/   ← (cũ: branch create-signal)  sinh tín hiệu, Create_Signal.ioc
├── pc-app/            ← (cũ: branch logic-analyzer)  app PC, main.py (đã strip wrapper TKN-main/)
├── docs/              ← PDF đề bài
├── .gitignore         ← bỏ Debug/, __pycache__, *.o/*.d/*.su...
└── README.md          ← mô tả 3 khối + build/chạy + bảng đấu nối
```

*   Đã dọn build artifact (Debug/, __pycache__) → giảm dung lượng ~85%.
*   **Backup**: 3 branch gốc vẫn còn (`create-signal` local + `origin/blink-led`, `origin/logic-analyzer`) → khôi phục được.
*   Git identity local của repo: `kamivour <mjnhpzo2004@gmail.com>`.

> **Ghi chú lịch sử:** monorepo này đã được đổi tên thành `src/Logic-Analyzer_backup/` ngày 15/07/2026. Source hiện hành quay lại cấu trúc 4 clone độc lập theo branch như mục 2d bên dưới.

---

## 2d. Đối chiếu source cập nhật của nhóm (15/07/2026)

Đã clone riêng 4 branch từ `https://github.com/hieudegea1706/Logic-Analyzer.git` vào `src/Logic-Analyzer/`. Mỗi thư mục có Git history và upstream riêng:

```
src/Logic-Analyzer/
├── blink-led/          ← firmware thiết bị Logic Analyzer, commit 8e3854a
├── create-signal/      ← firmware board master sinh/trao đổi tín hiệu, commit 50ed119
├── logic-analyzer/     ← app PC; mã chạy nằm trong TKN-main/, commit 4bb85e2
└── receive-signal/     ← firmware board slave phản hồi, commit 7c3f710
```

### Thay đổi của `blink-led`

*   Lõi lấy mẫu **không đổi**: STM32F103C8T6 @72MHz; TIM2 PSC=0, ARR=71 tạo 1MHz; DMA1 Channel 2 đọc byte thấp `GPIOA->IDR` vào buffer vòng 10.000 byte; Half/Full callback gửi hai khối 5.000 byte qua USB CDC; TIM3/PB0 vẫn phát PWM 10kHz.
*   PA0--PA7 đổi từ `GPIO_NOPULL` trong code cũ (và Pull-down trong file `.ioc` cũ) sang **Input Pull-up** đồng nhất giữa `main.c` và `Logic_Analyzer.ioc`.
*   Xóa mục I2C2 còn sót trong danh sách hàm sinh của `.ioc`; không có thay đổi giao thức USB hoặc cơ chế truyền dữ liệu.
*   Lỗi bỏ qua kết quả `CDC_Transmit_FS()`/`USBD_BUSY` **chưa được sửa** tại snapshot này.

### Thay đổi của `create-signal`

Vai trò đã đổi từ “board phát UART + I2C một chiều” thành **board master giao tiếp hai chiều với board slave** bằng ba giao thức, chạy ba task FreeRTOS mức ưu tiên BelowNormal:

*   **UART1 115200 8N1**: PA9 TX / PA10 RX; gửi `HELLO_SLAVE\r\n` mỗi 100ms và chờ phản hồi.
*   **I2C1 100kHz**: PB6 SCL / PB7 SDA; master địa chỉ slave `0x40`, gửi `{0x01,0x02,0x03,0x04}`, sau đó đọc lại 4 byte; chu kỳ khoảng 150ms.
*   **SPI1 Master mode 0**: PA4 CS, PA5 SCK, PA6 MISO, PA7 MOSI; clock 1,125Mbit/s (PCLK/64); full-duplex 4 byte `{0xAA,0xBB,0xCC,0xDD}` mỗi 200ms.
*   Bổ sung cấu hình SPI1, task `SpiTask`, HAL SPI driver và thay đổi `.ioc`/MSP tương ứng.

### Khối mới `receive-signal`

Đây là firmware cho STM32F103C8T6 thứ ba, chạy FreeRTOS và đóng vai trò slave đối ứng:

*   **UART Slave**: nhận đúng 13 byte từ master, phản hồi `ACK_OK\r\n`.
*   **I2C Slave**: địa chỉ 7-bit `0x40`; nhận 4 byte rồi trả về phép đảo bit từng byte (`~rx`).
*   **SPI Slave mode 0**: cùng các chân PA4--PA7; khi CS xuống thấp, full-duplex 4 byte, ban đầu trả `{0x11,0x22,0x33,0x44}`, sau đó cập nhật phản hồi thành `rx + 1`.
*   Cả master và slave dùng clock hệ thống 72MHz. Các hàm HAL đang chạy blocking bên trong từng task.

### Thay đổi của app PC `logic-analyzer/TKN-main`

*   Thêm raw capture buffer `bytearray` tối đa **5.000.000 mẫu** (xấp xỉ 5 giây nếu giả định 1MHz).
*   Thêm nút **Freeze/Resume**, thanh cuộn ngang để xem lại dữ liệu đã thu, giữ buffer sau khi disconnect và chỉ trích một cửa sổ hiển thị từ capture buffer.
*   Auto-Detect chủ động quét capture buffer để tìm cửa sổ 2.000 mẫu có nhiều transition, tự Freeze và nhảy đến vùng đó trước khi giải mã.
*   Toolbar được rút gọn và đặt trong `QScrollArea` để hạn chế chồng nút khi cửa sổ hẹp.
*   Auto-detect UART đổi từ trả một candidate sang danh sách nhiều candidate, phục vụ nhận diện đồng thời hai đường UART TX/RX; thêm lọc candidate dùng trùng channel, chỉnh confidence I2C và sửa key ánh xạ channel cho I2C/SPI/I2S.
*   Sửa decoder UART để chấp nhận `stop_bits` dạng số thực bằng cách ép `int` khi lặp stop bit.
*   **Giới hạn còn lại:** `_on_serial_data` vẫn bóc bit từng kênh và đẩy vào 8 `deque` để tương thích code cũ; `sample_rate=1_000_000` vẫn hardcode; Trigger vẫn là hậu xử lý; capture buffer phía PC không tự phát hiện mẫu bị rớt ở USB.

### Kiến trúc hệ thống suy ra từ source mới

```
STM32 Create_Signal (Master)  <── UART / I2C / SPI ──>  STM32 Receive_Signal (Slave)
              │                         các đường bus                         │
              └────────────── mắc song song để quan sát ─────────────────────┘
                                           │
                              STM32 Logic Analyzer (8 CH)
                                           │ USB CDC, raw 1 byte/sample
                                           ▼
                              App PC PyQt5/pyqtgraph
```

Đây là kiến trúc **suy ra từ code**. Nhóm sau đó xác nhận tám đầu đo bên
ngoài được đánh nhãn A0--A7 và không có mapping giao thức cố định: tám đường
UART TX/RX, I2C SCL/SDA và SPI CS/SCK/MOSI/MISO có thể cắm theo bất kỳ hoán
vị nào, miễn đủ dây và không dùng trùng đầu đo. App Auto-Detect profile cả
tám kênh rồi thử các tổ hợp vai trò.

### Kết quả kiểm tra tĩnh và test nhanh

*   Cả 4 clone sạch và tracking đúng branch `origin/*`.
*   `tests/run_decoder_smoke.py`: **PASS toàn bộ smoke test** cho UART/I2C/SPI/I2S và AnalyzerService.
*   `tests/test_all_autodetect.py`: **PASS**, nhận diện I2C từ `digital.csv` (SCL=CH1, SDA=CH0).
*   `tests/test_csv_autodetect.py`: **FAIL** do test cũ vẫn coi kết quả `detect_uart()` là dictionary, trong khi code mới trả list candidate. Đây là regression giao diện hàm/test chưa đồng bộ, không phải kết quả kiểm thử phần cứng.
*   Chưa chạy toàn bộ `pytest` vì môi trường hiện tại chưa cài `pytest`; chưa rebuild firmware vì chưa có `arm-none-eabi-gcc`/`make` trong PATH.

---

## 3. Các chương còn lại của báo cáo

1.  **Cần hiệu chỉnh lại Chương 2 và Chương 3 theo snapshot tích hợp 19/07/2026 ở mục 3d**:
    *   Đổi mô hình kiểm thử từ 2 board thành 3 board: master `create-signal`, slave `receive-signal`, thiết bị đo `blink-led`.
    *   Cập nhật đầu vào PA0--PA7 thành Pull-up; cập nhật app chỉ có 4 decoder hoàn chỉnh, không phải 6.
    *   Bổ sung SPI, luồng phản hồi UART/I2C/SPI, capture buffer/Freeze/scroll và bảng đấu nối 8 đường.
2.  **Chương 4: [Tên chương 4] (Đánh giá kết quả & Tối ưu)** — *chờ số liệu đo*:
    *   Bảng kết quả đo (Timing Accuracy thực tế vs lý thuyết, giới hạn băng thông).
    *   Đồ thị so sánh và thảo luận.
3.  **Lời kết và Tài liệu tham khảo** — viết kết luận + cập nhật danh mục tham khảo.
4.  **Ảnh/sơ đồ cần bổ sung**: `fig:schematic`, `fig:enclosure_packaging`, `fig:system_architecture`, `fig:software_flowchart`, `fig:result_uart`, `fig:result_i2c`, kết quả SPI, sơ đồ đấu nối ba board và cột ảnh MCU trong bảng so sánh 2.1.

---

## 3b. Đánh giá độ hoàn thiện của PROJECT Logic Analyzer (snapshot 15/07/2026)

Đánh giá này dựa trên source mới của 4 branch. Nhóm đang có người tiếp tục sửa bug, vì vậy cần đối chiếu lại sau lần pull kế tiếp trước khi chốt Chương 4.

### A. Lỗi/hạn chế nghiêm trọng còn tồn tại

1.  **Có thể mất mẫu khi USB bận (`blink-led`)**: hai lệnh `CDC_Transmit_FS()` vẫn được gọi kiểu fire-and-forget và bỏ qua giá trị trả về. Nếu hàm trả `USBD_BUSY`, khối 5.000 mẫu tương ứng không được retry.
2.  **Băng thông USB rất sát tải yêu cầu**: 1MHz × 1 byte = **1MB/s liên tục** trên USB Full-Speed CDC, chưa có nén hoặc flow control để tạo headroom.
3.  **Không có sequence number/timestamp**: app giả định mọi mẫu cách nhau đúng 1µs. Nếu mất một chunk, app không phát hiện được lỗ hổng và timeline giải mã phía sau bị sai.
4.  **Thông số lấy mẫu hardcode**: firmware cố định TIM2 ở 1MHz và app hardcode `sample_rate=1_000_000`; chưa có giao thức báo cấu hình thực tế từ thiết bị sang PC.

### B. Hiệu năng GUI và cơ chế capture

5.  **Đã cải thiện một phần**: app thêm raw capture buffer 5 triệu byte và `_serial_refresh` chỉ dựng cửa sổ hiển thị khoảng 2.000 mẫu thay vì rebuild toàn bộ deque dài ở mỗi frame.
6.  **Nút thắt cũ chưa loại bỏ hoàn toàn**: `_on_serial_data` vẫn chạy vòng lặp 8 kênh, `.tolist()` và `deque.extend()` cho từng chunk dù luồng hiển thị mới chủ yếu dùng `_capture_buf`. Cần bỏ đường dữ liệu legacy hoặc chuyển hoàn toàn sang NumPy/ring buffer.
7.  **Chi phí khi buffer đầy**: `del self._capture_buf[:excess]` xóa đầu `bytearray` 5MB, có thể gây copy lớn lặp lại khi stream lâu.
8.  **Freeze không phải hardware capture**: dữ liệu vẫn tiếp tục đổ vào capture buffer; Trigger vẫn tìm cạnh trên dữ liệu đã thu, không phải trigger phần cứng có pre/post-trigger xác định.

### C. Những phần đã tiến bộ rõ rệt

9.  **Đã bổ sung SPI end-to-end ở testbench**: master SPI trong `create-signal`, slave SPI trong `receive-signal`, và app đã có SPI decoder mode 0--3.
10. **Đã có testbench hai chiều**: UART và I2C không còn chỉ phát một chiều; board slave phản hồi giúp tạo cả TX/RX, write/read và MOSI/MISO để kiểm thử đầy đủ hơn.
11. **Khả năng xem lại dữ liệu tốt hơn**: capture buffer, Freeze/Resume, scrollbar và tìm vùng nhiều transition giúp thao tác thực tế thuận tiện hơn.
12. **Auto-Detect hướng tới đa giao thức/đa UART**: trả nhiều UART candidate, tránh gán chồng channel và cập nhật nhãn TX/RX. Tuy nhiên test UART CSV chưa được sửa theo interface mới.

### D. Hạng mục còn thiếu để hoàn thiện

13. **Chưa có RLE/nén dữ liệu hoặc flow control** để giảm tải USB.
14. **Chưa có lệnh arm/start/stop và record depth**; thiết bị vẫn stream ngay sau khi khởi động.
15. **Chưa có bảo vệ/ngưỡng đầu vào điều chỉnh**: 8 kênh PA0--PA7 là đầu vào logic 3,3V, không có level-shift cho tín hiệu 5V/1,8V.
16. **Chưa có bằng chứng đo thực nghiệm đầy đủ**: cần ảnh waveform UART/I2C/SPI, số liệu mất mẫu/băng thông, sai số tần số và sơ đồ đấu nối ba board.
17. **I2S chỉ có decoder phần mềm**; testbench STM32 hiện không sinh/nhận I2S.

### E. Việc nên làm tiếp

*   **Ưu tiên 1 — đúng đắn dữ liệu**: hoàn thành bugfix USB busy/mất mẫu; bổ sung bộ đếm chunk hoặc sequence number để PC phát hiện discontinuity.
*   **Ưu tiên 2 — đồng bộ test và app**: cập nhật `test_csv_autodetect.py` theo list UART candidate; chạy lại toàn bộ pytest; loại bỏ đường `deque` legacy nếu không còn consumer.
*   **Ưu tiên 3 — xác nhận phần cứng**: chốt sơ đồ ba board, bảng ánh xạ 8 kênh, pull-up I2C, nguồn/GND và ảnh lắp thực tế.
*   **Ưu tiên 4 — báo cáo**: sửa Chương 2/3 theo kiến trúc master--slave--analyzer; đưa SPI và receiver vào kịch bản test; dùng các giới hạn USB/timestamp/trigger làm nội dung phân tích Chương 4.

> Chưa nên ghi các hạn chế trên thành “đã sửa” trong báo cáo cho đến khi source bugfix mới được pull và kiểm thử lại.

---

## 3c. Snapshot nhận qua Drive và kiểm tra ngày 18/07/2026

Ngày 18/07, nhóm chuyển source đã sửa lỗi qua Drive và thay trực tiếp bốn thư mục. Vì snapshot không có `.git`, việc đối chiếu được thực hiện với bản export chính xác của bốn commit baseline ngày 15/07.

### Cấu trúc source mới

```text
src/Logic-Analyzer/
├── Logic-Analyzer-firmware/
├── Logic-Analyzer-create-signal/
├── Logic-Analyzer-logic-analyzer/
└── Logic-Analyzer-receive-signal/
```

Không cần đổi tên thêm ở thời điểm hiện tại. Khi trích code hoặc ghi đường dẫn trong báo cáo phải dùng cấu trúc trên, không dùng tên `blink-led/`, `TKN-main/` hay các đường dẫn monorepo cũ.

### Kết quả đối chiếu với baseline 15/07

#### Firmware Logic Analyzer

*   `Core/`, `USB_DEVICE/` và `Logic_Analyzer.ioc` không đổi.
*   Vẫn lấy mẫu 8 kênh PA0--PA7 Pull-up tại 1MHz bằng TIM2 + DMA1 Channel 2.
*   Vẫn dùng buffer vòng 10.000 byte và gửi hai khối 5.000 byte qua USB CDC.
*   Lỗi bỏ qua kết quả `CDC_Transmit_FS()`/`USBD_BUSY` **chưa được sửa**.
*   Stream vẫn không có sequence number hoặc timestamp, nên app không thể phát hiện chunk bị mất.

#### Create_Signal

Chỉ `Core/Src/main.c` thay đổi, với 12 dòng thêm và 4 dòng xóa:

*   SPI prescaler trong code đổi từ 64 sang 256, giảm SCK từ 1,125MHz xuống **281,25kHz**.
*   Thêm delay 2ms sau khi kéo CS thấp để slave polling kịp vào hàm SPI.
*   Delay giữa I2C write/read tăng lên 20ms; thêm DeInit/Init để phục hồi ngoại vi.
*   Điều kiện phục hồi I2C hiện loại trừ `HAL_ERROR`, không khớp comment và cần sửa.
*   `Create_Signal.ioc` vẫn giữ prescaler 64/1,125MHz; Generate Code có thể hoàn nguyên thay đổi trong `main.c`.

#### Receive_Signal

Chỉ `Core/Src/main.c` thay đổi, với 32 dòng thêm và 16 dòng xóa:

*   Timeout I2C slave transmit giảm từ 500ms xuống 50ms.
*   Thêm phục hồi I2C bằng DeInit/Init khi error/state bị kẹt.
*   SPI chỉ cập nhật response khi transaction thành công; reset SPI nếu state không Ready.

#### App PC

App là khối thay đổi lớn nhất:

*   Dùng tám mảng NumPy 5 triệu phần tử và raw buffer 5 triệu sample; bỏ đường `deque` legacy ở luồng chính.
*   Reuse curve, chỉ render viewport, downsample/cull item và debounce plot.
*   Thêm multi-analyzer instances, Data Table, Search và click-to-jump.
*   Thêm soft trigger pattern 8 kênh, raw VCD/CSV export và decoded CSV/JSON.
*   Mở rộng auto-detect/decoder, bổ sung test edge case và exporter.
*   Source còn chứa `.pytest_cache`, nhiều `__pycache__`, `scratch/`, `debug_capture.raw` và CSV debug; không coi đây là source cần mô tả trong báo cáo.

### Kết quả kiểm thử

*   `pytest`: **33 passed**, một warning do `datetime.utcnow()`.
*   Decoder smoke test: pass toàn bộ UART/I2C/SPI/I2S.
*   UART CSV: phát hiện CH0, 115200 baud, confidence khoảng 91,49%.
*   Saleae CSV: phát hiện I2C SCL=CH1, SDA=CH0.
*   Capture thật 2.310.144 sample: phát hiện SPI, I2C và hai UART.
*   GUI Demo và Live đều khởi tạo được trong smoke test offscreen.
*   Microbenchmark PC kiểm tra: fill 5 triệu sample khoảng 51,31ms; rollover thêm 16.384 sample khoảng 3,84ms.
*   Chưa rebuild firmware độc lập vì máy báo cáo chưa có ARM GCC/Make; ELF đi kèm mới hơn source tương ứng.

### Regression/lỗi phần mềm đã tái hiện

1.  **Real-time decode crash**: `_serial_refresh()` gọi `_run_autodetect_realtime()` nhưng hàm hiện có tên `_decode_realtime()`.
2.  **Sai offset real-time**: cùng một annotation nằm trong `result.annotations` và `frame.annotations` bị cộng viewport offset hai lần.
3.  **Raw export crash**: `_export_raw_data()` dùng `self.sample_rate` chưa khởi tạo.
4.  **Demo trigger crash**: `_data_len` dựa trên demo arrays nhưng trigger đọc `_capture_buf` rỗng, gây lỗi broadcast NumPy.
5.  **Freeze bỏ dữ liệu**: `_on_serial_data()` return khi Freeze, nên đây là dừng thu phía app chứ không chỉ dừng viewport.
6.  **Debug side effect**: Auto-Detect ghi đè `debug_capture.raw` trong working directory.
7.  Static check phát hiện `item_store` chưa định nghĩa trong `_draw_annotations()`; hàm hiện không có caller nên mức ưu tiên thấp.

### Đánh giá hiện hành

*   Team đã cải thiện thực chất decoder, kiến trúc multi-analyzer và hiệu năng buffer/plot.
*   Không được ghi bug mất mẫu USB là “đã sửa”, vì firmware đo cốt lõi không thay đổi.
*   Không được ghi real-time decode hoặc raw export là “hoạt động hoàn chỉnh” trước khi sửa và chạy integration test.
*   Chương 4 cần đo riêng channel skew, sample-rate error, protocol response latency, acquisition/USB/host/GUI latency và dropped-sample rate theo kế hoạch benchmark mới.

## 3d. Tích hợp `update_ref` ngày 19/07/2026

`src/update_ref/` là bản đồng nghiệp phát triển song song. Đối chiếu hash cho thấy ba firmware trong đó giống hệt source hiện hành; thay đổi chức năng chỉ nằm trong `Logic-Analyzer-logic-analyzer/main.py`.

Đã tích hợp có chọn lọc vào `src/Logic-Analyzer/Logic-Analyzer-logic-analyzer/main.py`:

*   thêm hover timing đo pulse width, period, frequency và duty cycle; giới hạn cập nhật khoảng 30 Hz và chỉ tìm cạnh trong cửa sổ ±50 ms;
*   sửa marker hiển thị đúng đơn vị µs/ms/s;
*   khai báo một nguồn `sample_rate=1.000.000` Hz và dùng lại cho trục thời gian, analyzer, export, bảng decode và timing hover;
*   sửa raw VCD/CSV export dùng sample rate hợp lệ;
*   tạo raw bytes từ tám mảng channel khi chạy Demo, nên soft trigger, manual/realtime decode và raw export không còn phụ thuộc vào `_capture_buf` rỗng;
*   sửa `_serial_refresh()` gọi đúng `_decode_realtime()`;
*   tránh cộng viewport offset hai lần khi cùng một annotation được tham chiếu ở cả result và frame;
*   giữ Data Table dạng splitter dọc, full-width và resize được; không nhận bố trí bảng bảy cột trong sidebar 380 px của `update_ref`;
*   giữ real-time decode nhưng tắt mặc định; không xóa feature như bản đồng nghiệp.

Trạng thái kiểm tra tại máy hiện tại:

*   toàn bộ file Python của app hiện hành qua kiểm tra cú pháp bằng Python 3.14;
*   chưa chạy lại GUI/pytest vì interpreter hiện có chưa cài PyQt5, NumPy và pytest;
*   real-time decode vẫn cần integration test với dữ liệu Live trước khi dùng làm số liệu;
*   firmware vẫn chưa xử lý `USBD_BUSY`, sequence number/timestamp và dropped-sample detection;
*   `src/update_ref/` chỉ là nguồn tham chiếu, không phải source dùng để build/chạy chính.

## 3e. Xác nhận tầng đệm phần cứng đầu vào ngày 19/07/2026

Nhóm cung cấp ảnh mạch lắp ráp và xác nhận:

*   01 IC **74HC245N** dạng DIP-20;
*   08 điện trở **200 Ω**, mỗi kênh một điện trở nối tiếp;
*   08 đầu đo bên ngoài được đánh nhãn **A0--A7**;
*   các đầu A0--A7 tương đương về chức năng, không dành riêng cho
    UART/I2C/SPI/I2S;
*   tầng này nằm giữa tám đầu đo và PA0--PA7 của STM32.

Vai trò được ghi nhận:

*   74HC245N là octal bus transceiver không đảo, ngõ ra ba trạng thái, dùng làm tầng đệm 8 kênh;
*   điện trở 200 Ω hạn dòng tức thời và giảm ringing; không phải cầu chia áp;
*   input path dùng trong tài liệu: `đầu đo → 200 Ω → 74HC245N → PA0–PA7`;
*   tầng này không được mô tả là level shifter/cách ly hoặc “chịu 5 V” khi chưa có đo đạc.

Thông tin còn phải xác nhận bằng continuity/đồng hồ hoặc schematic:

*   VCC và GND thực tế của 74HC245N;
*   mức DIR, `/OE` và chiều A→B/B→A;
*   continuity A0--A7 → điện trở → A/B → PA0--PA7 → CH1--CH8;
*   dải điện áp đầu vào an toàn và ngưỡng VIH/VIL thực tế;
*   sai lệch propagation delay/rise-fall giữa tám kênh trong benchmark skew.

Auto-Detect trong source duyệt toàn bộ tám bit:

*   UART: thử từng kênh và có thể trả nhiều candidate;
*   I2C: thử các cặp SCL/SDA;
*   SPI: thử CS/SCK và chọn các kênh dữ liệu còn lại;
*   I2S: thử SCK/WS và SD.

Do đó người dùng có thể cắm đủ dây giao thức vào A0--A7 theo thứ tự bất kỳ.
Mapping dùng trong từng session vẫn phải được ghi để xác minh kết quả.

## 3f. Cập nhật toàn bộ báo cáo ngày 19/07/2026

`report/main.tex` đã được tái cấu trúc thành file điều phối; nội dung nằm
trong `report/chapters/` và đều là đầu vào trực tiếp để build PDF. Báo cáo
hiện đi theo đúng chuỗi:

1.  tổng quan, mục tiêu, phạm vi và tiêu chí đánh giá;
2.  cơ sở lý thuyết và công nghệ nền tảng;
3.  thiết kế hệ thống;
4.  triển khai và tích hợp;
5.  thực nghiệm và đánh giá;
6.  kết luận và hướng phát triển.

Các thay đổi nội dung chính:

*   phân biệt sản phẩm Logic Analyzer với testbench master--slave;
*   cập nhật đúng ba firmware, UART/I2C/SPI hai chiều và bốn decoder hoàn
    chỉnh UART/I2C/SPI/I2S;
*   bổ sung Data Table, search, soft trigger, hover timing và export;
*   chuyển mục hoàn thiện/đóng vỏ sản phẩm sang Chương 3, sau phần triển
    khai phần mềm; Chương 2 chỉ giữ nội dung thiết kế hệ thống;
*   mô tả đúng rủi ro `USBD_BUSY`, thiếu sequence/timestamp, Freeze bỏ chunk,
    UART 10/8 byte và drift prescaler SPI;
*   thêm phương pháp benchmark sample rate, 28 cặp channel skew, protocol
    response, DMA/USB, GUI và latency end-to-end;
*   mọi số chưa đo được để ô “Chờ đo”, không biến giá trị suy ra thành kết
    quả;
*   giữ placeholder cho schematic/continuity, ảnh vỏ, setup và waveform
    UART/I2C/SPI/app.
*   phục hồi bảng lựa chọn MCU sáu cột theo bản cũ: tên board, hình ngay
    trong từng hàng, clock, giao tiếp PC, giá tham khảo và đánh giá chi tiết;
    bốn ảnh board được đặt trực tiếp từ `report/images/mcu/`, kèm nguồn và
    giấy phép sử dụng trong báo cáo.

`report/main.pdf` đã build hai pass thành **38 trang**. Lần build cuối không
còn undefined citation/reference, LaTeX warning hoặc overfull box.

Tài liệu vận hành và kỹ thuật chi tiết:

*   [`../docs/overview.md`](../docs/overview.md)
*   [`../docs/guide.md`](../docs/guide.md)
*   [`../docs/technical-details.md`](../docs/technical-details.md)
*   [`benchmark.md`](benchmark.md) — tài liệu benchmark độc lập để gửi cho
    người đang giữ sản phẩm: checklist, framework, schema, output và gói bàn
    giao.
*   [`todo.md`](todo.md) — các việc hoàn thiện placeholder và báo cáo sau
    khi nhận kết quả benchmark.

---

## 4. Hướng dẫn biên dịch tài liệu
Để cập nhật Mục lục và các danh mục hình/bảng tự động, hãy biên dịch file nguồn bằng công cụ `pdflatex` tối thiểu **2 lần liên tiếp**. Từ thư mục gốc của workspace, chạy:
```powershell
cd report
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```
 Dữ liệu PDF kết quả sẽ được ghi vào file `report/main.pdf`.
