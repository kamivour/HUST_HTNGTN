# Kế hoạch triển khai viết Báo cáo Bài tập lớn Logic Analyzer

Tài liệu này chi tiết hóa kế hoạch viết các chương cơ sở lý thuyết và phân công công việc của đề tài "Thiết kế và xây dựng thiết bị Logic Analyzer đơn giản" dựa trên thông tin tiến độ và lý thuyết trong `report/refs/ProgressionReport1.md` và mẫu định dạng trong `report/refs/Reference.pdf`. Các mục 1--4 lưu kế hoạch ban đầu; mục 5 lưu baseline 15/07; **mục 6 là kế hoạch hiện hành theo snapshot tích hợp ngày 19/07/2026**. Đặc tả benchmark dùng để bàn giao đã được tách thành nguồn duy nhất tại [`benchmark.md`](benchmark.md).

---

## 1. Nguyên tắc thống nhất xưng hô và thuật ngữ

Để đảm bảo báo cáo có tính chuyên nghiệp và đồng bộ, nhóm thống nhất các nguyên tắc viết sau:

*   **Xưng hô**: Sử dụng đại từ nhân xưng **"Chúng em"** khi nói về hành động của nhóm thực hiện đề tài (phù hợp với văn phong báo cáo bài tập lớn/đồ án đại học).
*   **Thuật ngữ chuyên ngành**:
    *   **Logic Analyzer**: Giữ nguyên tên tiếng Anh (không dịch sang tiếng Việt để tránh tối nghĩa).
    *   **Oscilloscope**: Giữ nguyên tên tiếng Anh.
    *   **Sampling Rate**: Sử dụng "Tốc độ lấy mẫu" hoặc "Tần số lấy mẫu".
    *   **Waveform**: Sử dụng "Dạng sóng tín hiệu".
    *   **Buffer / Memory Buffer**: Sử dụng "Bộ đệm / Bộ nhớ đệm".
    *   **Trigger**: Sử dụng "Bộ kích khởi" hoặc giữ nguyên "Trigger" trong ngữ cảnh kỹ thuật.
    *   **Protocol Decode**: Sử dụng "Giải mã giao thức".

---

## 2. Kế hoạch triển khai chi tiết các phần

### Phần 1: Kế hoạch và Phân công công việc
*   **Mục tiêu**: Xây dựng bảng phân công nhiệm vụ rõ ràng cho 4 thành viên nhóm dựa trên `report/refs/ProgressionReport1.md`.
*   **Nội dung**:
    *   Sử dụng môi trường `table` và `tabular` trong LaTeX để vẽ bảng phân công công việc với 3 cột: Thành viên, Nhiệm vụ chính, và Chi tiết công việc.
    *   Căn chỉnh dòng và cột cân đối ở giữa trang.

### Phần 2: Lời mở đầu
*   **Mục tiêu**: Nêu bật bối cảnh, lý do chọn đề tài, mục tiêu và giới hạn của đề tài môn học "Hệ thống nhúng và Thiết kế giao tiếp nhúng".
*   **Nội dung**:
    *   **Bối cảnh**: Sự phát triển của các hệ thống nhúng và nhu cầu giao tiếp giữa các chip/ngoại vi (UART, I2C, SPI).
    *   **Vấn đề**: Khó khăn trong việc gỡ lỗi (debug) tín hiệu số tốc độ cao nếu chỉ dùng LED hoặc debug qua phần mềm; sự đắt đỏ của các dòng máy Oscilloscope/Logic Analyzer chuyên dụng đối với sinh viên.
    *   **Giải pháp**: Tự thiết kế một thiết bị Logic Analyzer đơn giản bằng cách khai thác sức mạnh của MCU STM32F103C8T6 (Bluepill) kết hợp phần mềm hiển thị PyQt5 trên máy tính.
    *   **Đồng bộ xưng hô**: Đảm bảo toàn bộ văn bản sử dụng đại từ "Chúng em".

### Phần 3: Chương 1: Cơ sở lý thuyết
Nhóm sẽ chia nhỏ Chương 1 thành các mục sau để viết chi tiết và sâu sắc về mặt kỹ thuật:

*   **1.1 Khái niệm chung**:
    *   Định nghĩa Logic Analyzer: Vai trò thu thập và hiển thị tín hiệu số đa kênh theo thời gian.
    *   So sánh chi tiết Logic Analyzer với Oscilloscope:
        *   *Oscilloscope*: Đo điện áp liên tục (Analog), hiển thị dạng sóng thực, độ phân giải biên độ cao, thích hợp khảo sát nhiễu/méo dạng sóng.
        *   *Logic Analyzer*: Đo các ngưỡng logic (0 và 1), hiển thị timing, hỗ trợ nhiều kênh (8-16+ kênh), giải mã giao thức tự động, thích hợp debug truyền thông số.
*   **1.2 Nguyên lý hoạt động và Lấy mẫu**:
    *   Cơ chế lấy mẫu (Sampling) theo xung nhịp Clock.
    *   Bộ đệm lưu trữ (Memory Buffer) và vai trò giải tỏa độ trễ truyền dữ liệu qua USB CDC.
    *   Định lý lấy mẫu Nyquist-Shannon: Tần số lấy mẫu tối thiểu phải lớn hơn hoặc bằng 2 lần tần số tín hiệu lớn nhất ($f_s \ge 2 \times f_{max}$) để tránh hiện tượng chồng phổ (aliasing).
*   **1.3 Các giao thức truyền thông số cơ bản**:
    *   **UART**: Truyền nhận bất đồng bộ, cấu trúc khung truyền (Start bit, Data bits, Parity, Stop bit), cách giải mã dựa trên tốc độ Baudrate.
    *   **I2C**: Truyền nhận đồng bộ 2 dây (SDA, SCL), cơ chế Master/Slave, địa chỉ hóa thiết bị, các bit Start, Stop, ACK/NACK.
    *   **SPI**: Truyền nhận đồng bộ 4 dây (MOSI, MISO, SCK, CS), truyền dữ liệu song song toàn song công (full-duplex).
*   **1.4 Các thông số kỹ thuật cốt lõi**:
    *   *Sampling Rate (Tốc độ lấy mẫu)*: Tác động đến độ mịn và khả năng chụp bắt tín hiệu tần số cao.
    *   *Timing Accuracy (Độ chính xác thời gian)*: Phụ thuộc vào sai số của thạch anh/Clock trên vi điều khiển.
    *   *Record Depth (Độ sâu bộ đệm)*: Dung lượng RAM trên MCU dùng để lưu trữ các mẫu trước khi truyền lên PC.
    *   *USB Bandwidth (Băng thông USB)*: Giới hạn tốc độ truyền tải thời gian thực từ phần cứng lên phần mềm PC.
    *   *Signal Integrity (Độ toàn vẹn tín hiệu)*: Các vấn đề nhiễu chéo (crosstalk), suy hao đường truyền khi lấy mẫu tốc độ cao.

---

## 3. Nhật ký làm rõ yêu cầu (Resolved Questions)

1.  **Về Xưng hô**: Thống nhất dùng cụm **"Nhóm chúng em"** hoặc **"Chúng em"** xuyên suốt báo cáo.
2.  **Về Lời mở đầu**: Không cần chi tiết bối cảnh HUST, chỉ tập trung vào vai trò, ứng dụng thực tế và lý do xây dựng Logic Analyzer.
3.  **Về Lý thuyết STM32 và USB**: Chuyển toàn bộ lý thuyết phần cứng chọn lọc (STM32, USB CDC) sang Chương 2 để đi thẳng vào phần thực hiện.

---

## 4. Kế hoạch chi tiết Chương 2: Thiết kế hệ thống

Chương 2 sẽ được triển khai thành các nội dung chính sau:

### 2.1 Khảo sát và lựa chọn vi điều khiển
*   **Nội dung**: Bảng so sánh 4 ứng viên: Arduino Nano (ATmega328P), ESP32 (WROOM-32), Pi Pico (RP2040), và STM32 Bluepill (STM32F103C8T6).
*   **Phân tích**: Giải thích chi tiết các ưu điểm/nhược điểm từng con. Đưa ra lập luận thuyết phục chọn STM32 Bluepill làm sự lựa chọn tối ưu nhất cho thiết bị LA đơn giản với mục tiêu 1MSa/s và 8 kênh.

### 2.2 Sơ đồ kiến trúc tổng quan hệ thống
*   **Nội dung**: Mô tả thiết kế kiến trúc phân tầng từ phần cứng (STM32) $\rightarrow$ Cầu nối dữ liệu (USB CDC) $\rightarrow$ Phần mềm PC (PyQt5).
*   **Hình ảnh**: Đặt placeholder cho sơ đồ khối kiến trúc hệ thống (`fig:sodo_khoi`).

### 2.3 Thiết kế phần cứng và đóng gói thiết bị
*   **Nội dung**:
    *   **Cấu hình Clock & Timer**: Giải thích cách thiết lập Clock hệ thống 72MHz, bộ chia USB Clock 48MHz (Prescaler /1.5). Cấu hình Timer 2 với bộ chia PSC=0, ARR=71 để tạo ra tần số kích hoạt lấy mẫu chính xác 1MHz.
    *   **Tầng đệm đầu vào**: Tám đầu đo A0--A7 đi qua 8 điện trở nối tiếp 200 Ω và một 74HC245N trước PA0--PA7. Các đầu đo tương đương, không gắn giao thức cố định. Mô tả đúng vai trò buffer/tri-state và hạn dòng/ringing; không gọi đây là level shifter hoặc bảo vệ 5 V khi chưa xác nhận VCC, DIR, `/OE`.
    *   **Cấu hình GPIO & DMA**: Source hiện hành thiết lập PA0--PA7 ở chế độ **Input Pull-up** và sử dụng DMA1 Channel 2 chuyển byte thấp của thanh ghi `GPIOA->IDR` sang RAM ở tốc độ 1MHz. Cần mô tả đúng lựa chọn Pull-up theo code mới, không dùng thông tin Pull-down/NOPULL từ các snapshot cũ.
    *   **USB Circuit & Re-enumeration**: Thiết kế kéo chân PA12 xuống đất bằng phần mềm để giả lập rút/cắm USB giúp Windows nhận diện lại thiết bị một cách tự động.
*   **Hình ảnh**: Đặt placeholder cho sơ đồ nguyên lý/đấu nối (`fig:schematic`) và thiết kế vỏ hộp đóng gói. Không viết phần PCB layout vì nhóm dùng board STM32 Bluepill có sẵn.

### 2.4 Thiết kế phần mềm hiển thị trên PC
*   **Nội dung**: Kiến trúc đa luồng của phần mềm PyQt5: `SerialWorker` nhận raw USB CDC, luồng GUI vẽ waveform, raw capture buffer, Freeze/scroll, Zoom/Pan/Markers và bộ decoder nội bộ trong `analyzer/` + `protocols/`. Source hiện tại không tích hợp `libsigrokdecode` vào luồng chạy chính.
*   **Hình ảnh**: Đặt placeholder cho lưu đồ thuật toán phần mềm (`fig:luong_phan_mem`).

---

## 5. Baseline và kế hoạch tại mốc 15/07/2026

### 5.1 Baseline source dùng để viết báo cáo

Source hiện hành nằm trong bốn clone độc lập:

| Khối | Đường dẫn | Branch / commit |
|---|---|---|
| Thiết bị Logic Analyzer | `src/Logic-Analyzer/blink-led/` | `blink-led` / `8e3854a` |
| Board master tạo giao tiếp | `src/Logic-Analyzer/create-signal/` | `create-signal` / `50ed119` |
| Phần mềm PC | `src/Logic-Analyzer/logic-analyzer/TKN-main/` | `logic-analyzer` / `4bb85e2` |
| Board slave phản hồi | `src/Logic-Analyzer/receive-signal/` | `receive-signal` / `7c3f710` |

Monorepo cũ được giữ tại `src/Logic-Analyzer_backup/` chỉ để đối chiếu. Không tiếp tục dùng các đường dẫn `firmware-device/`, `firmware-siggen/`, `pc-app/` khi trích code mới.

### 5.2 Kiến trúc sản phẩm/testbench đang hiểu từ code

```
Create_Signal (Master)  <── UART + I2C + SPI ──>  Receive_Signal (Slave)
                └────── các đường bus được Logic Analyzer quan sát ──────┘
                                           │
                              Blink-led / Logic Analyzer
                                           │ USB CDC
                                           ▼
                                      App PyQt5
```

*   `blink-led` vẫn là sản phẩm đo cốt lõi.
*   `create-signal` và `receive-signal` tạo testbench hai chiều để sinh đủ UART TX/RX, I2C write/read và SPI MOSI/MISO.
*   App PC nhận raw byte, mỗi bit là một kênh, lưu tối đa 5 triệu mẫu và hiển thị/giải mã một cửa sổ dữ liệu.
*   Sơ đồ trên là suy luận từ source; phải xác nhận với nhóm trước khi đưa thành hình chính thức trong báo cáo.

### 5.3 Tiến độ kỹ thuật đã xác nhận

- [x] Logic Analyzer: 8 kênh, 1MSa/s, TIM2 + DMA1 Channel 2, buffer vòng 10.000 byte, USB CDC.
- [x] Mạch thực tế có 74HC245N và 8 điện trở nối tiếp 200 Ω cho tám kênh.
- [x] Đầu vào PA0--PA7 đã đổi sang Pull-up.
- [x] Master UART/I2C đã đổi sang giao tiếp hai chiều với slave.
- [x] Bổ sung SPI1 Master mode 0, 1,125Mbit/s.
- [x] Bổ sung firmware slave UART/I2C/SPI trên board STM32 thứ ba.
- [x] App thêm raw capture buffer 5 triệu mẫu, Freeze/Resume, scrollbar và tìm vùng nhiều transition.
- [x] App có 4 decoder hoàn chỉnh: UART, I2C, SPI, I2S.
- [x] Smoke test decoder pass; script auto-detect I2C pass.
- [ ] Test UART CSV chưa đồng bộ với interface `detect_uart()` mới trả list candidate.
- [ ] Bug mất mẫu/USB busy đang được thành viên nhóm tiếp tục sửa; chờ lần update source sau.
- [ ] Chưa rebuild firmware trong môi trường báo cáo và chưa có số liệu đo phần cứng độc lập.

### 5.4 Nội dung cần sửa trong báo cáo

1.  **Chương 2 — Kiến trúc hệ thống**:
    *   Vẽ lại sơ đồ thành bốn khối: master, slave, Logic Analyzer, app PC.
    *   Phân biệt rõ “sản phẩm Logic Analyzer” với hai board thuộc testbench.
    *   Sửa GPIO đầu vào thành Pull-up và mô tả chính xác 4 decoder hoàn chỉnh.
2.  **Chương 3 — Triển khai firmware**:
    *   Sửa mục firmware sinh tín hiệu từ 2 task thành 3 task UART/I2C/SPI.
    *   Thêm mục firmware `receive-signal` với ba task slave và payload phản hồi.
    *   Cập nhật mục app PC với capture buffer, Freeze/scroll và multi-UART Auto-Detect.
3.  **Chương 3 — Kịch bản kiểm thử**:
    *   Đổi mô hình từ hai board sang ba board.
    *   Thay bảng đấu nối 3 tín hiệu cũ bằng bảng đầy đủ 8 đường UART/I2C/SPI và GND.
    *   Bổ sung quy trình và ảnh kết quả SPI, UART hai chiều và I2C write/read.
4.  **Chương 4 — Đánh giá**:
    *   Đo tốc độ mẫu thực, sai số timing, thông lượng USB, dấu hiệu mất chunk và tải CPU/RAM của app.
    *   Phân tích giới hạn software trigger, input 3,3V, hardcode 1MHz và thiếu sequence number/timestamp.

### 5.5 Thông tin cần nhóm cung cấp/xác nhận

1.  **Sơ đồ đấu nối thực tế ba board**: ghi hoán vị các dây UART TX/RX,
    I2C SCL/SDA, SPI CS/SCK/MOSI/MISO vào A0--A7 trong session. Không có
    mapping giao thức cố định vì Auto-Detect thử mọi tổ hợp kênh.
2.  **Nguồn và mức điện áp**: cách cấp nguồn cho ba board, có nối chung GND không, I2C dùng điện trở pull-up ngoài hay chỉ pull-up nội; riêng 74HC245N cần xác nhận VCC, DIR, `/OE`, mapping A/B và dải điện áp đầu vào an toàn.
3.  **Vai trò chính thức của `receive-signal`**: là một phần sản phẩm bàn giao hay chỉ là thiết bị kiểm thử/DUT phụ trợ.
4.  **Bằng chứng thử nghiệm**: ảnh lắp mạch, ảnh waveform/Auto-Detect UART-I2C-SPI, payload kỳ vọng và payload quan sát được.
5.  **Tiêu chí hoàn thành Chương 4**: số liệu nhóm đã đo được, thiết bị đo tham chiếu và cấu hình PC dùng khi thử băng thông.

### 5.6 Thứ tự công việc tiếp theo

1.  Nhận và xác nhận sơ đồ/bảng đấu dây từ nhóm.
2.  Pull bản bugfix mới, đối chiếu riêng thay đổi firmware USB và app.
3.  Cập nhật `report/main.tex` cho Chương 2--3 theo source đã chốt.
4.  Thêm ảnh kết quả và viết Chương 4 từ số liệu thực nghiệm.
5.  Viết lời kết, tài liệu tham khảo và build LaTeX hai pass để kiểm tra toàn bộ cross-reference.

---

## 6. Kế hoạch hiện hành theo snapshot tích hợp 19/07/2026

### 6.1 Source dùng làm nguồn sự thật

| Khối | Đường dẫn hiện hành | Trạng thái so với baseline 15/07 |
|---|---|---|
| Logic Analyzer | `src/Logic-Analyzer/Logic-Analyzer-firmware/` | firmware đo không đổi |
| Master | `src/Logic-Analyzer/Logic-Analyzer-create-signal/` | sửa I2C/SPI trong `main.c` |
| PC app | `src/Logic-Analyzer/Logic-Analyzer-logic-analyzer/` | bản hybrid đã tích hợp `update_ref`: hover timing, marker, trigger/export Demo và real-time call |
| Slave | `src/Logic-Analyzer/Logic-Analyzer-receive-signal/` | thêm recovery I2C/SPI |

Bốn thư mục là snapshot chuyển qua Drive, không còn `.git`. `src/update_ref/` chỉ giữ bản đồng nghiệp làm nguồn đối chiếu, không dùng trực tiếp để build/chạy. Mọi benchmark phải ghi:

- hash hoặc bản sao đóng băng của source;
- hash file ELF đã flash;
- timestamp build;
- cấu hình `.ioc` và giá trị thực trong `main.c`;
- ảnh hoặc log tần số thực sau flash.

Không dùng tên thư mục cũ `blink-led/`, `create-signal/`, `logic-analyzer/TKN-main/`, `receive-signal/` khi viết đường dẫn hiện hành.

### 6.2 Tiến độ kỹ thuật đã xác nhận

- [x] App dùng NumPy arrays 5 triệu sample/kênh và chỉ render viewport.
- [x] Multi-analyzer, Data Table, Search, click-to-jump.
- [x] Soft trigger pattern tám kênh.
- [x] Decoded export CSV/JSON và module raw VCD/CSV.
- [x] Hover timing hiển thị pulse width, period, frequency và duty cycle.
- [x] Xác nhận tầng đầu vào có 74HC245N và 8 × 200 Ω.
- [x] Xác nhận tám đầu đo ngoài mang nhãn A0--A7; có thể cắm đủ dây giao
  thức vào bất kỳ kênh nào và dùng Auto-Detect để suy ra protocol/vai trò.
- [x] Marker tự chọn đúng đơn vị µs/ms/s.
- [x] Sample rate app được khai báo tập trung ở `LogicAnalyzer.sample_rate`.
- [x] Trigger, decode và raw export lấy được dữ liệu Demo qua raw-byte adapter.
- [x] Real-time decode gọi đúng `_decode_realtime()` và vẫn tắt mặc định.
- [x] Real-time decode chỉ cộng viewport offset một lần cho mỗi annotation object.
- [x] 33 unit tests pass; smoke/CSV scripts pass.
- [x] Capture thật nhận SPI, I2C và hai UART.
- [x] Master giảm SPI xuống 281,25kHz trong `main.c`.
- [x] Master/slave có recovery I2C/SPI cơ bản.
- [ ] Chưa sửa `USBD_BUSY` và chưa có sequence/timestamp.
- [ ] Chưa chạy lại GUI/pytest sau tích hợp 19/07 vì môi trường hiện tại thiếu PyQt5, NumPy và pytest.
- [ ] Chưa đồng bộ SPI prescaler giữa `Create_Signal.ioc` và `main.c`.
- [ ] Chưa sửa UART master receive 10 byte trong khi slave trả 8 byte.
- [ ] Chưa có số liệu channel skew, sample-rate error, latency và dropped sample.

### 6.3 Thứ tự sửa trước benchmark chính thức

1.  **Đóng băng pin mapping**: xác nhận continuity A0--A7 → 200 Ω →
    74HC245N A/B → PA0--PA7 → CH1--CH8; ghi riêng hoán vị giao thức của
    từng session, nguồn, GND, pull-up, VCC, DIR và `/OE`.
2.  **Đồng bộ build**: sửa `.ioc`/`main.c`, clean build, lưu ELF/hash và đo clock thực.
3.  **Tạo benchmark firmware/app instrumentation**:
    *   đếm `USBD_BUSY`;
    *   thêm block sequence và sample counter trong build benchmark;
    *   timestamp các mốc PC bằng `time.perf_counter_ns()`;
    *   không thay đổi code production cho đến khi format benchmark được thống nhất.
4.  **Chạy integration test GUI** cho hover timing, real-time, export và trigger ở cả Demo/Live.
5.  **Chạy benchmark ngắn** để kiểm tra setup và schema log.
6.  **Chạy benchmark chính thức**, khóa file raw/log và lập bảng Chương 4.
7.  **Chỉ sau khi có số liệu** mới viết kết luận độ chính xác, latency và giới hạn thiết bị.

### 6.4 Tài liệu vận hành

- Tổng quan: [`../docs/overview.md`](../docs/overview.md)
- Hướng dẫn: [`../docs/guide.md`](../docs/guide.md)
- Chi tiết kỹ thuật: [`../docs/technical-details.md`](../docs/technical-details.md)

---

## 7. Kế hoạch benchmark timing, latency và channel skew

> **Trạng thái: bản lưu lịch sử.** Kế hoạch có hiệu lực, checklist thao tác,
> schema, output và tiêu chí nghiệm thu nằm đầy đủ trong
> [`benchmark.md`](benchmark.md). Khi có khác biệt, luôn theo
> `benchmark.md`; không gửi riêng mục 7 này cho người chạy phép đo.

### 7.1 Mục tiêu và thuật ngữ

Benchmark phải trả lời riêng các câu hỏi sau:

1.  **Channel-to-channel skew**: cùng một cạnh vật lý đi vào nhiều kênh thì edge sample của CH1--CH8 lệch nhau bao nhiêu?
2.  **Sampling accuracy**: sample rate thực tế có đúng 1MHz không, sai số ppm và jitter theo thời gian là bao nhiêu?
3.  **Protocol response latency**: độ trễ chức năng giữa tín hiệu request và response của UART/I2C/SPI là bao nhiêu?
4.  **Acquisition latency**: từ lúc cạnh xuất hiện ở input đến lúc khối chứa cạnh sẵn sàng gửi USB.
5.  **Transport latency**: thời gian qua USB CDC, driver và `SerialWorker`.
6.  **Display/decode latency**: từ lúc chunk vào app đến lúc waveform/annotation cập nhật.
7.  **Data integrity**: có mất sample/chunk, đảo thứ tự hoặc timeline giả liên tục không?

Không gọi tất cả các đại lượng trên là “latency giữa các kênh”. Báo cáo phải dùng đúng tên:

```text
channel skew       = chênh thời điểm quan sát cùng một sự kiện trên hai kênh
response latency   = thời gian từ request đến response của DUT
pipeline latency   = thời gian sự kiện đi qua thiết bị đo và app
timing error       = sai số của timestamp/period so với thiết bị tham chiếu
```

### 7.2 Mô hình nguồn gốc latency

Mô hình end-to-end:

```text
T_total =
    T_source_response
  + T_wire_and_input
  + T_sample_quantization
  + T_DMA_batch
  + T_USB
  + T_host_read
  + T_Qt_queue
  + T_GUI_refresh
  + T_decode
```

Các thành phần dự kiến từ source, cần kiểm chứng:

| Thành phần | Giá trị/biên dự kiến | Nguồn |
|---|---:|---|
| Sample quantization | 0--1µs | sample rate 1MHz |
| DMA batch wait | xấp xỉ 0--5ms, trung bình ~2,5ms | half-buffer 5.000 sample |
| USB transfer/queue | chưa biết | CDC FS, khối 5.000 byte, `USBD_BUSY` |
| Host read | phụ thuộc chunk; timeout 50ms khi thiếu data | pyserial |
| Qt signal queue | chưa biết | worker thread → GUI thread |
| GUI refresh phase | 0--33ms | timer 33ms |
| Real-time decode phase | 0--500ms + decode time | interval 500ms; đã sửa lời gọi, cần integration test |
| I2C write→read | khoảng 20ms + RTOS/HAL | `osDelay(20)` |
| SPI CS↓→clock | khoảng 2ms + RTOS phase | `osDelay(2)`, slave poll 1ms |
| UART master wire TX | khoảng 1,128ms | 13 byte × 10 bit / 115200 |
| UART slave wire reply | khoảng 0,694ms | 8 byte × 10 bit / 115200 |
| UART master receive wait | có thể tới 50ms | master đợi 10 byte, slave trả 8 |

Đây là giả thuyết trước đo, không phải kết quả benchmark.

### 7.3 Điều kiện tiên quyết và thiết bị

#### Bắt buộc

- bảng pin CH1--CH8 đã xác nhận;
- tất cả board chung GND;
- dây cùng loại, ghi chiều dài;
- nguồn 3,3V và pull-up I2C được ghi rõ;
- VCC, DIR, `/OE` và mapping A/B của 74HC245N được đo/ghi rõ;
- tám điện trở nối tiếp được xác nhận 200 Ω và dung sai nếu đọc được;
- ELF/hash và source hash;
- PC/OS/CPU/RAM, cổng USB, hub, cáp USB;
- Oscilloscope hoặc Logic Analyzer tham chiếu có sample rate ít nhất 10 lần nhanh hơn feature cần đo; để đo dưới 1µs nên ưu tiên ≥100MSa/s;
- function generator hoặc GPIO timer tạo cạnh lặp ổn định;
- probe/channel deskew của thiết bị tham chiếu nếu có.

#### Instrumentation cần bổ sung

1.  Firmware Logic Analyzer benchmark:
    *   biến đếm tổng block;
    *   biến đếm `USBD_BUSY` và transmit fail;
    *   sequence number tăng mỗi half-buffer;
    *   sample counter 64-bit hoặc tối thiểu 32-bit có xử lý wrap;
    *   tùy chọn toggle debug GPIO tại callback Half/Full.
2.  Protocol stream benchmark:
    *   frame cố định gồm magic/version/sequence/sample counter/payload length/payload;
    *   parser PC ghi rõ frame thiếu, trùng và sai thứ tự;
    *   không dùng raw stream cũ để tuyên bố “zero loss”.
3.  App benchmark:
    *   `t_read_done`: ngay sau `serial.read`;
    *   `t_slot_enter/exit`: đầu/cuối `_on_serial_data`;
    *   `t_plot_start/end`;
    *   `t_decode_start/end`;
    *   log bằng `perf_counter_ns()`, không dùng clock wall-time.

Nếu chưa bổ sung metadata, chỉ đo được throughput và waveform quan sát; không thể chứng minh chính xác dropped sample hoặc absolute transport latency.

### 7.4 Benchmark B0 — đóng băng cấu hình

Trước mỗi session:

1.  clean build ba firmware;
2.  ghi hash source, `.ioc`, ELF;
3.  flash và reset;
4.  đo SYSCLK/sample PWM/SPI SCK bằng thiết bị tham chiếu;
5.  chụp ảnh pin mapping;
6.  lưu manifest:

```text
session_id
date_time
operator
source_hashes
elf_hashes
board_ids
pin_mapping
power_and_pullups
input_buffer_vcc_dir_oe
input_frontend_mapping
series_resistor_values
wire_lengths
reference_instrument
pc_os_usb_port
```

Nếu SCK thực không khớp 281,25kHz hoặc sample clock không khớp build, dừng session và sửa drift trước.

### 7.5 Benchmark B1 — channel-to-channel skew

#### Mục tiêu

Đo mọi cặp trong 8 kênh, tổng cộng `C(8,2) = 28` cặp, cho cạnh lên và cạnh xuống.

#### Setup

1.  Chia **cùng một output** từ function generator hoặc timer GPIO sang cả tám đầu nối của tầng bảo vệ.
2.  Dây từ điểm chia đến đầu nối có cùng loại và chiều dài gần bằng nhau.
3.  Tín hiệu phải đi qua đúng 8 điện trở 200 Ω và 8 channel 74HC245N như cấu hình sử dụng thật.
4.  Thiết bị tham chiếu đo điểm chia, đầu ra 74HC245N và ít nhất hai chân PA; deskew probe trước.
5.  Tắt các nguồn tín hiệu khác để giảm crosstalk.

#### Ma trận

| Tần số | Cạnh | Số edge tối thiểu |
|---:|---|---:|
| 1kHz | rising/falling | 10.000 mỗi loại |
| 10kHz | rising/falling | 10.000 mỗi loại |
| 50kHz | rising/falling | 10.000 mỗi loại |
| 100kHz | rising/falling | 10.000 mỗi loại |
| 250kHz | rising/falling | 10.000 mỗi loại, chỉ khảo sát giới hạn |

#### Công thức

Với edge thứ `k`:

```text
Δn_ij[k] = edge_sample_j[k] - edge_sample_i[k]
skew_ij[k] = Δn_ij[k] × 1µs
```

Báo cáo cho mỗi cặp:

- mode và tỷ lệ cùng sample;
- min, max, median;
- P95, P99;
- mean và standard deviation;
- histogram theo đơn vị sample;
- rising và falling riêng.

#### Tách nguồn sai lệch

Lặp ba phép kiểm tra:

1.  **Đổi dây giữa hai kênh**: sai lệch đi theo dây → dây/probe.
2.  **Đổi mapping đầu nối nhưng giữ dây**: sai lệch đi theo channel 74HC245N/điện trở/layout → tầng đệm đầu vào.
3.  **Bypass có kiểm soát chỉ trong benchmark an toàn**: so sánh trước/sau tầng đệm ở mức 3,3 V để ước lượng propagation delay; không bypass khi chưa có giới hạn điện áp rõ ràng.
4.  **Đổi channel tham chiếu**: kiểm tra thuật toán edge matching.

Vì thiết bị có độ phân giải 1µs, kết quả `0 sample` chỉ chứng minh `|skew quan sát| < khoảng một sample`, không chứng minh skew vật lý bằng 0. Skew dưới 1µs phải lấy từ Oscilloscope/reference instrument.

### 7.6 Benchmark B2 — sample-rate accuracy và jitter

#### Nguồn chuẩn

- ưu tiên function generator có timebase đã biết;
- phép self-test phụ: TIM3/PB0 10kHz loopback, nhưng vì TIM2 và TIM3 cùng nguồn clock nên không dùng self-test để đánh giá sai số HSE tuyệt đối.

#### Tần số

1kHz, 10kHz, 50kHz, 100kHz và 250kHz; mỗi mức thu ít nhất 10.000 chu kỳ.

Với `N_samples` trong khoảng tham chiếu `T_ref`:

```text
f_s,measured = N_samples / T_ref
error_ppm = (f_s,measured - 1.000.000) / 1.000.000 × 10^6
period_error[k] = N_period[k] / f_s,nominal - T_ref[k]
```

Báo cáo:

- sample rate trung bình;
- error ppm;
- period histogram;
- Allan deviation nếu có đủ dữ liệu dài;
- thay đổi sau 1, 5 và 10 phút để quan sát nhiệt/clock drift.

### 7.7 Benchmark B3 — latency giữa các tín hiệu giao thức

#### UART

Mốc:

```text
t0 = kết thúc stop bit cuối của "HELLO_SLAVE\r\n" trên master TX
t1 = cạnh start bit đầu của "ACK_OK\r\n" trên slave TX
T_uart_response = t1 - t0
```

Đo thêm:

- thời gian wire của request và reply;
- khoảng cách giữa các transaction;
- timeout master do nhận 10 byte trong khi reply chỉ 8 byte.

Chạy hai cấu hình:

1.  **As-is** để phản ánh sản phẩm hiện tại.
2.  **Benchmark-fixed** với master nhận đúng 8 byte để tách timeout khỏi latency slave.

#### I2C

Mốc:

```text
t0 = STOP của write 4 byte
t1 = START của read 4 byte
T_i2c_turnaround = t1 - t0
```

Kỳ vọng có thành phần chủ động khoảng 20ms. Đo:

- write duration;
- STOP→read START;
- read duration;
- clock stretching;
- NACK/recovery events.

#### SPI

Mốc:

```text
T_cs_to_sck = first SCK edge - CS falling edge
T_frame = CS rising edge - first SCK edge
T_miso_setup = sampling SCK edge - MISO transition liên quan
```

Đo riêng:

- CS↓→SCK đầu, kỳ vọng khoảng 2ms cộng scheduling;
- SCK period/frequency;
- MOSI/MISO alignment theo mode 0;
- CS hold sau clock cuối;
- frame rỗng/truncated.

Với SPI 281,25kHz, một chu kỳ chỉ khoảng 3,56µs; LA 1MHz có thể không đủ để đo setup/hold chính xác. Dùng reference instrument cho số dưới 1µs.

#### Thống kê

Mỗi giao thức chạy tối thiểu:

- 10.000 transaction cho latency distribution;
- 60 giây warm-up trước ghi số liệu;
- ba session flash/reset độc lập;
- median, P95, P99, min/max, standard deviation;
- log timeout/error/recovery cùng timestamp.

### 7.8 Benchmark B4 — acquisition và DMA batching

Mục tiêu là tách sample timing khỏi thời điểm block sẵn sàng:

1.  Toggle một debug GPIO trong callback Half/Full.
2.  Reference instrument đo:
    *   cạnh input;
    *   debug callback pulse;
    *   vị trí cạnh trong half-buffer.
3.  Tính:

```text
T_input_to_callback = t_callback - t_input_edge
T_expected_batch = samples_remaining_in_half / 1MHz
T_callback_overhead = T_input_to_callback - T_expected_batch
```

Quét cạnh qua nhiều vị trí trong half-buffer để kiểm tra khoảng 0--5ms. Báo cáo riêng callback Half và Full.

### 7.9 Benchmark B5 — USB throughput và data integrity

#### Tải

| Case | Pattern | Thời lượng |
|---|---|---:|
| Idle | tất cả kênh ổn định | 60s |
| Low activity | PWM 10kHz một kênh | 60s |
| Protocol mix | UART + I2C + SPI | 5 phút |
| Worst toggle | nhiều bit đổi mỗi sample/chu kỳ nhanh | 5 phút |
| Soak | protocol mix hoặc worst case | ≥10 phút |

#### Metrics

```text
throughput_Bps
block_count
USBD_BUSY_count
transmit_fail_count
sequence_gap_count
duplicate_or_reordered_count
received_samples
expected_samples
loss_rate = missing_samples / expected_samples
```

Lưu ý: payload raw luôn 1 byte/sample nên activity không làm giảm băng thông; pattern chỉ thay đổi tải decoder/plot và khả năng phát hiện sai mẫu.

Test thêm:

- USB trực tiếp vs qua hub;
- hai cáp USB;
- Windows power-saving on/off;
- app bình thường, Freeze, decode và export;
- buffer chưa đầy vs rollover sau 5 giây.

### 7.10 Benchmark B6 — PC, GUI và decode latency

Instrument host bằng `perf_counter_ns()`:

```text
T_unpack = t_slot_exit - t_slot_enter
T_worker_to_slot = t_slot_enter - t_read_done
T_plot = t_plot_end - t_plot_start
T_decode = t_decode_end - t_decode_start
T_host_visible = t_plot_end - t_read_done
```

Ma trận:

| Buffer | Viewport | Analyzer | Điều kiện |
|---:|---:|---|---|
| 100k | 2k | none | live |
| 5M | 2k | none | rollover |
| 5M | 20k | none | zoom out |
| 5M | 2k | UART | manual decode |
| 5M | 2k | UART+I2C+SPI | multi-analyzer |
| 5M | 2k | all detected | data table/search |

Ghi:

- CPU process/system;
- RSS/peak RAM;
- GUI frame interval;
- handler/plot/decode median, P95, P99;
- số Qt event bị backlog;
- thời gian app không phản hồi;
- số sample/chunk bị bỏ khi Freeze.

Chạy trên cấu hình PC dùng để demo chính thức; nếu có thể chạy thêm một PC yếu hơn để đánh giá độ nhạy.

### 7.11 Benchmark B7 — end-to-end latency

Absolute physical-edge→GUI latency không thể đo chính xác chỉ bằng raw stream hiện tại vì MCU và PC không có chung epoch.

Hai phương án:

1.  **Đo thành phần rồi cộng distribution**:
    *   physical edge→DMA callback bằng reference instrument;
    *   callback→USB receive bằng frame timestamp/sequence benchmark;
    *   host receive→plot bằng `perf_counter_ns()`.
2.  **Đồng bộ benchmark hai chiều**:
    *   PC gửi sync command;
    *   firmware timestamp command bằng cycle counter và toggle GPIO;
    *   ước lượng clock offset từ nhiều round-trip, dùng minimum RTT;
    *   frame sample mang timestamp MCU;
    *   tính edge timestamp MCU→PC→plot.

Nếu không làm một trong hai phương án, báo cáo chỉ được ghi “GUI refresh interval” hoặc “estimated latency”, không được ghi một số end-to-end chính xác.

### 7.12 Uncertainty budget

Mỗi bảng kết quả cần kèm:

| Nguồn uncertainty | Cách xử lý |
|---|---|
| Quantization 1µs | báo cáo theo sample và giới hạn ±1 sample cho edge |
| Reference timebase | lấy từ spec/calibration của thiết bị tham chiếu |
| Probe deskew | deskew trước, ghi residual |
| Dây/probe propagation | dùng dây bằng nhau, cable swap |
| 74HC245N propagation/channel mismatch | đo trước và sau tầng đệm, đổi mapping channel |
| 200 Ω + input capacitance | ghi dung sai điện trở, đo rise/fall và cạnh lên/xuống riêng |
| Edge threshold/rise time | đo rising/falling riêng |
| RTOS tick 1ms | log phase/jitter, không coi `osDelay` là thời gian tuyệt đối |
| DMA batching 5ms | tách theo vị trí sample trong half-buffer |
| USB scheduling | đo distribution và sequence gap |
| Host scheduler | lặp nhiều lần, báo percentile |
| GUI timer 33ms | tách khỏi decode/transport |
| Clock drift | warm-up và session dài |

### 7.13 Schema dữ liệu và đầu ra Chương 4

Mỗi CSV event:

```text
session_id
test_id
run_id
source
edge_or_event
channel
sample_index
sequence
mcu_timestamp
host_timestamp_ns
reference_timestamp
status
notes
```

Đầu ra bắt buộc:

1.  bảng 28 cặp channel skew;
2.  histogram skew rising/falling;
3.  sample-rate error và jitter;
4.  UART/I2C/SPI response latency P50/P95/P99;
5.  latency budget theo từng tầng;
6.  throughput, `USBD_BUSY`, sequence gap và loss rate;
7.  CPU/RAM/GUI latency theo buffer và decoder load;
8.  ảnh setup, pin mapping và reference waveform;
9.  bảng giới hạn đo: giá trị đo được, uncertainty và nguyên nhân;
10. kết luận tách rõ “đã đo”, “suy ra”, “chưa xác nhận”.

### 7.14 Tiêu chí kết thúc benchmark

Benchmark chỉ được coi là hoàn thành khi:

- setup và binary có thể tái lập từ manifest;
- có ít nhất ba session độc lập;
- có raw/log gốc và script phân tích;
- mọi số latency có định nghĩa t0/t1;
- có percentile và uncertainty, không chỉ một ảnh waveform;
- dropped sample được kiểm tra bằng sequence, không suy đoán từ hình;
- kết quả dưới 1µs có reference instrument phù hợp;
- số liệu bất thường được giữ lại và giải thích, không xóa khỏi dataset;
- `report/main.tex` chỉ dùng số đã truy ngược được về session/log.

---

## 8. Trạng thái báo cáo sau lần tái cấu trúc 19/07/2026

- [x] `report/main.tex` là file điều phối; các phần build nằm trong
  `report/chapters/`.
- [x] Bổ sung Tóm tắt, mục tiêu, phạm vi, tiêu chí đánh giá và ranh giới
  sản phẩm/testbench.
- [x] Chương 1 đổi thành “Cơ sở lý thuyết và công nghệ nền tảng”.
- [x] Chương 2 có yêu cầu thiết kế, sơ đồ kiến trúc TikZ, phần cứng
  74HC245N + 8 × 200 Ω, testbench và app hiện hành.
- [x] Chương 3 đồng bộ firmware analyzer/master/slave, app và trạng thái
  kiểm thử ngày 18--19/07.
- [x] Đưa phần hoàn thiện/đóng vỏ sản phẩm vào Chương 3; ảnh thực tế giữ
  placeholder để nhóm bổ sung.
- [x] Chương 4 có quy trình, manifest, phương pháp đo, uncertainty và bảng
  chờ điền cho sample rate, channel skew, protocol latency, DMA, USB và GUI.
- [x] Viết kết luận, đối chiếu mục tiêu và hướng phát triển.
- [x] Bổ sung 10 tài liệu tham khảo chính.
- [x] Build `report/main.pdf` hai pass thành 38 trang; không còn undefined
  reference/citation, LaTeX warning hoặc overfull box.
- [ ] Thay placeholder bằng schematic/continuity, ảnh vỏ, ảnh setup và ảnh
  waveform/data table UART-I2C-SPI.
- [x] Thêm bốn ảnh board MCU vào `report/images/mcu/` theo tên ghi trong
  `report/README.md`; bảng so sánh đã dùng ảnh thật và ghi nguồn/giấy phép.
- [ ] Điền số benchmark chỉ sau khi hoàn thành các điều kiện mục 7.
- [x] Tách checklist bàn giao, framework benchmark, schema và output cụ thể
  thành tài liệu độc lập [`benchmark.md`](benchmark.md).
- [x] Giữ các việc hoàn thiện ảnh và báo cáo sau benchmark tại
  [`todo.md`](todo.md).
