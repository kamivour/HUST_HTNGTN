# Hướng dẫn sử dụng và kiểm thử Logic Analyzer

> Áp dụng cho source tích hợp ngày **19/07/2026**. Trigger/export Demo và lời gọi real-time đã được sửa ở mức source; cần chạy integration test GUI trước khi dùng để lấy số liệu chính thức.

## 1. Chuẩn bị

### Phần cứng

- 01 STM32F103C8T6 chạy firmware Logic Analyzer;
- 01 tầng đệm đầu vào dùng 74HC245N;
- 08 điện trở nối tiếp 200 Ω, mỗi kênh một điện trở;
- 01 cáp USB dữ liệu kết nối Logic Analyzer với PC;
- DUT cần quan sát; hoặc hai board `Create_Signal` và `Receive_Signal` nếu dùng testbench của nhóm;
- dây nối ngắn, chung GND;
- điện trở pull-up ngoài cho I2C;
- nên có Oscilloscope hoặc Logic Analyzer tham chiếu khi benchmark timing.

Không nối tín hiệu chưa biết mức điện áp vào đầu đo. Tầng 74HC245N và 200 Ω giúp đệm/hạn dòng nhưng không phải cách ly galvanic, cầu chia áp hay level shifter bảo đảm chịu 5 V. Chỉ sử dụng mức logic 3,3 V cho đến khi xác nhận VCC, DIR, `/OE` và dải điện áp an toàn của mạch thực tế.

### Phần mềm

- STM32CubeIDE để mở/build/flash ba firmware;
- Python 3.10 trở lên; bản đã kiểm tra thành công là Python 3.12;
- các package:

```powershell
PyQt5
pyqtgraph
numpy
pyserial
pytest
```

## 2. Build và flash firmware

Mở từng project bằng STM32CubeIDE:

| Board | Project |
|---|---|
| Logic Analyzer | `src/Logic-Analyzer/Logic-Analyzer-firmware/` |
| Master tạo tín hiệu | `src/Logic-Analyzer/Logic-Analyzer-create-signal/` |
| Slave phản hồi | `src/Logic-Analyzer/Logic-Analyzer-receive-signal/` |

Quy trình:

1. Import project hiện có vào STM32CubeIDE.
2. Chọn đúng target STM32F103C8T6.
3. Build cấu hình `Debug`.
4. Flash qua ST-Link.
5. Reset board.

Lưu ý riêng với `Create_Signal`:

- `Core/Src/main.c` đang dùng SPI prescaler 256;
- `Create_Signal.ioc` vẫn ghi prescaler 64;
- không bấm Generate Code từ CubeMX trước khi sửa `.ioc` về cùng giá trị, nếu không SPI có thể quay lại 1,125 MHz.

## 3. Đấu nối testbench

### Master ↔ Slave

| Giao thức | Master | Slave | Ghi chú |
|---|---|---|---|
| UART | PA9 TX | PA10 RX | đấu chéo |
| UART | PA10 RX | PA9 TX | đấu chéo |
| I2C | PB6 SCL | PB6 SCL | bus dùng chung |
| I2C | PB7 SDA | PB7 SDA | bus dùng chung |
| SPI | PA4 CS | PA4 CS input | active-low |
| SPI | PA5 SCK | PA5 SCK | mode 0 |
| SPI | PA7 MOSI | PA7 MOSI | master → slave |
| SPI | PA6 MISO | PA6 MISO | slave → master |
| Nguồn tham chiếu | GND | GND | bắt buộc nối chung |

Các đường trên cần được mắc song song vào tám đầu đo **A0–A7** của board
Logic Analyzer. Không có đầu cố định cho UART, I2C hoặc SPI: có thể cắm từng
dây vào bất kỳ A0–A7 nào, miễn mỗi dây dùng một đầu riêng và đã cắm đủ dây
của giao thức. Từ đầu đo, tín hiệu đi qua điện trở 200 Ω và một kênh
74HC245N rồi mới tới PA0–PA7. App hiển thị chúng theo thứ tự CH1–CH8 và
Auto-Detect sẽ đề xuất protocol cùng vai trò kênh. Vẫn phải ghi hoán vị
A0–A7 đã dùng trong mỗi session để kiểm tra kết quả và benchmark.

### Tầng đệm đầu vào Logic Analyzer

Trước khi đấu DUT:

1. Xác nhận VCC/GND của 74HC245N bằng đồng hồ.
2. Xác nhận DIR đặt theo chiều đầu đo → STM32.
3. Xác nhận `/OE` đang ở mức cho phép output; nếu có jumper/switch thì ghi lại trạng thái.
4. Đo continuity cho đủ tám đường A0–A7 tới điện trở, chân A/B và PA0–PA7.
5. Xác nhận giá trị tám điện trở là 200 Ω.

Điện trở 200 Ω ở đây là điện trở nối tiếp bảo vệ/damping, không thay thế điện trở pull-up I2C.

### Kiểm tra trước khi cấp nguồn

1. Ba board dùng chung GND.
2. Không có hai output push-pull nối ngược nhau.
3. UART TX/RX được đấu chéo.
4. I2C có pull-up ngoài phù hợp và không bị giữ thấp. Source hiện tại không cấu hình lại GPIO sau dòng comment bật pull-up nội, nên không dựa vào pull-up nội.
5. SPI CS ở mức cao khi idle.
6. Logic Analyzer chỉ quan sát song song, không được dùng PA0–PA7 làm output.
7. VCC, DIR và `/OE` của 74HC245N đã được đo và ghi vào manifest.
8. Không áp tín hiệu 5 V/1,8 V khi chưa xác nhận ngưỡng và đường bảo vệ.

## 4. Cài và chạy app PC

Từ thư mục gốc project:

```powershell
cd src\Logic-Analyzer\Logic-Analyzer-logic-analyzer
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install PyQt5 pyqtgraph numpy pyserial pytest
.\.venv\Scripts\python.exe main.py
```

Trên Linux:

```bash
cd src/Logic-Analyzer/Logic-Analyzer-logic-analyzer
python3 -m venv .venv
.venv/bin/python -m pip install PyQt5 pyqtgraph numpy pyserial pytest
.venv/bin/python main.py
```

App mở hộp thoại chọn:

- **Demo Mode**: waveform mô phỏng nội bộ;
- **Live Signal Mode**: nhận raw sample từ STM32 USB CDC.

## 5. Kết nối Live Signal

1. Cắm cáp USB của board Logic Analyzer.
2. Chọn **Live Signal Mode**.
3. Nhấn `↺` để quét cổng.
4. Chọn đúng `COMx` trên Windows hoặc `/dev/ttyACM*` trên Linux.
5. Nhấn `Connect`.
6. Chờ waveform xuất hiện và kiểm tra bộ đếm sample trên status bar.

Cấu hình host hiện tại:

```text
line coding: 2.000.000 baud, 8N1
read timeout: 50 ms
read chunk: tối đa 16.384 byte
RX buffer yêu cầu: 1 MiB nếu driver hỗ trợ
GUI refresh: 33 ms (~30 FPS)
```

Vì đây là USB CDC, giá trị baud chủ yếu là line coding của cổng COM ảo; raw throughput thực tế phụ thuộc USB, firmware, driver và hệ điều hành.

## 6. Quan sát waveform

- Tick chọn/bỏ chọn CH1–CH8 để ẩn/hiện kênh; thứ tự hiển thị tương ứng
  A0–A7.
- Kéo ngang để pan.
- Cuộn chuột hoặc dùng nút zoom để phóng to/thu nhỏ.
- Dùng Marker để đánh dấu hai vị trí và đọc khoảng cách thời gian.
- Dùng Range để khoanh vùng quan tâm.
- Measurement hỗ trợ Frequency, Period, Pulse Width High/Low và Duty Cycle.
- Rê chuột lên một kênh để xem pulse width; nếu có đủ hai cạnh kế tiếp, status bar hiển thị thêm period, frequency và duty cycle.

Trục X dựa trên sample index với giả định cố định 1 sample = 1 µs. Nếu mất mẫu USB, timeline vẫn liên tục giả tạo vì stream không có sequence number.

Hover timing cập nhật tối đa khoảng 30 lần/giây và tìm cạnh trong phạm vi ±50 ms quanh con trỏ. Nếu xung dài hơn cửa sổ này, app chỉ báo giới hạn dưới thay vì coi biên cửa sổ là cạnh thật.

### Freeze

`Freeze` hiện làm `_on_serial_data()` bỏ qua chunk mới. Điều này có nghĩa:

- dữ liệu đang có được giữ để xem;
- dữ liệu USB đến trong lúc Freeze không được đưa vào capture buffer;
- Resume không khôi phục phần đã bỏ qua;
- đây không phải hardware trigger hay cơ chế pause thiết bị.

Không dùng Freeze khi mục tiêu là kiểm tra tính liên tục hoặc đếm dropped sample.

## 7. Giải mã giao thức

### Auto-Detect thủ công

1. Cắm đủ các dây cần thiết vào các đầu A0–A7 bất kỳ:
   - UART: một dây cho mỗi chiều TX cần quan sát;
   - I2C: SCL và SDA;
   - SPI full-duplex: CS, SCK, MOSI và MISO;
   - I2S: SCK, WS và SD.
2. Zoom/pan đến viewport có đủ transaction.
3. Nhấn `Auto-Detect`.
4. Kiểm tra protocol, vai trò dây và channel mapping mà app đề xuất.
5. Chấp nhận để app decode toàn bộ raw buffer.
6. Xem annotation trên waveform và các frame trong Data Table.

Auto-Detect profile cả tám kênh và thử các tổ hợp vai trò, do đó không yêu
cầu một mapping giao thức cố định. Với source hiện tại, UART auto-detect chỉ
so khớp các baud thông dụng 9.600–115.200; SPI Auto-Detect mặc định mode 0.
Capture quá ngắn, thiếu cạnh hoặc nhiễu có thể nhận sai/không nhận; khi đó
dùng Manual Decode.

Auto-Detect ghi đè file `debug_capture.raw` trong working directory. Sao lưu capture quan trọng trước khi chạy.

### Manual Decode

Nhấn `Manual`, sau đó cấu hình:

| Protocol | Channel | Tham số chính |
|---|---|---|
| UART | TX | baud, data bits, parity, stop bits |
| I2C | SCL, SDA | mapping kênh |
| SPI | CS, SCK, MOSI, MISO | mode, bits/word, bit order |
| I2S | SCK, WS, SD | word size, format |

Giá trị cho testbench hiện tại:

```text
UART: 115200, 8 data bits, no parity, 1 stop bit
I2C: 100 kHz, address 0x40
SPI: mode 0, 8 bit, MSB first, CS active-low, SCK 281,25 kHz theo main.c
```

### Data Table

- Dùng ô Search để lọc theo hex, ASCII hoặc tóm tắt frame.
- Click một hàng để nhảy waveform đến frame đó.
- Có thể xóa từng Analyzer instance trong Settings Panel.
- Bảng nằm dưới waveform trong splitter dọc; kéo thanh phân cách để thay đổi chiều cao.

### Real-time Decode

1. Thêm ít nhất một Analyzer instance.
2. Trong Settings Panel, bật `Live Auto-Detect`.
3. Chọn interval 100–5.000 ms; mặc định 500 ms.
4. Theo dõi annotation trên viewport hiện tại.

Chế độ này tắt mặc định. Lời gọi sai tên hàm và double-offset annotation đã được sửa ở mức source; không dùng kết quả real-time làm số liệu báo cáo trước khi integration test xác minh.

## 8. Export

### Decoded CSV/JSON

1. Chạy Auto-Detect hoặc Manual Decode.
2. Nhấn `Export`.
3. Chọn `Export Decoded Data`.
4. Chọn CSV hoặc JSON và vị trí lưu.

Tính năng này đã có unit test.

### Raw VCD/CSV

1. Nhấn `Export`.
2. Chọn raw VCD hoặc raw CSV.
3. Chọn vị trí lưu.

App dùng `LogicAnalyzer.sample_rate` làm nguồn cấu hình chung. Trong Demo mode, tám mảng channel được đóng gói thành một byte mỗi mẫu trước khi export; trong Live mode, app dùng raw capture buffer.

## 9. Soft Trigger

Soft Trigger chỉ tìm pattern trong dữ liệu đã thu:

- `X`: bỏ qua kênh;
- `0`/`1`: mức logic;
- `↑`: cạnh lên;
- `↓`: cạnh xuống;
- `↕`: bất kỳ cạnh nào.

Trong Live mode, chức năng có thể pan tới hit và tự Freeze. Demo mode dùng cùng raw-byte adapter với export nên có thể tìm cạnh trên dữ liệu mô phỏng. Đây vẫn là hậu xử lý sau capture, không phải hardware trigger.

## 10. Tốc độ tín hiệu nên dùng

Với sample rate 1 MHz:

| Protocol | Mức khuyến nghị |
|---|---:|
| UART | ≤115200 baud |
| I2C | ≤100 kHz |
| SPI | ≤100 kHz để có nhiều sample/clock |
| I2S | WS ≤10 kHz; SCK theo tài liệu app ≤640 kHz nhưng cần kiểm chứng riêng |

Nyquist 500 kHz chỉ là giới hạn lý thuyết tối thiểu. Decode số tin cậy thường cần 4–8 sample trên mỗi bit/chu kỳ, không chỉ 2 sample.

SPI testbench hiện chạy 281,25 kHz nên chỉ có khoảng 3,56 sample/chu kỳ; có thể quan sát nhưng không nên dùng làm chuẩn để tuyên bố decode tin cậy.

## 11. Chạy kiểm thử phần mềm

```powershell
cd src\Logic-Analyzer\Logic-Analyzer-logic-analyzer
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider tests -q
.\.venv\Scripts\python.exe tests\run_decoder_smoke.py
.\.venv\Scripts\python.exe tests\test_csv_autodetect.py
.\.venv\Scripts\python.exe tests\test_all_autodetect.py
```

Kết quả xác nhận ngày 18/07:

- pytest: 33 passed;
- smoke test: pass;
- UART CSV: CH0, 115200;
- Saleae CSV: I2C SCL=CH1, SDA=CH0.

## 12. Lỗi đã biết và cách tránh

| Hiện tượng | Nguyên nhân hiện tại | Cách tránh tạm thời |
|---|---|---|
| Real-time chưa được xác minh runtime | mới sửa lời gọi và offset ở mức source | dùng decode thủ công cho số liệu chính thức |
| Hover không đo hết xung dài | cửa sổ tìm cạnh giới hạn ±50 ms | dùng hai Timing Marker |
| Tính năng tích hợp 19/07 chưa có runtime test | môi trường hiện tại thiếu PyQt5/NumPy/pytest | chạy lại checklist GUI trước benchmark |
| Mất đoạn waveform | firmware bỏ qua `USBD_BUSY` | benchmark dropped sample; chưa có workaround bảo đảm |
| SPI thay đổi lại 1,125 MHz | `.ioc` và `main.c` lệch nhau | sửa `.ioc` trước khi Generate Code |
| UART master chờ lâu | nhận 10 byte nhưng slave chỉ trả 8 byte | sửa độ dài benchmark build hoặc tính timeout vào kết quả |
| Timeline không báo lỗ hổng | stream không có sequence/timestamp | không kết luận continuity nếu chưa instrument |

## 13. Dữ liệu cần ghi lại khi thử nghiệm

Mỗi lần thử cần lưu:

- ngày giờ;
- source snapshot/commit hoặc hash file;
- board và firmware đã flash;
- continuity A0–A7 ↔ PA0–PA7 ↔ CH1–CH8 và hoán vị dây của session;
- mức điện áp và pull-up;
- VCC 74HC245N, trạng thái DIR/`/OE`, mapping A/B và giá trị 8 điện trở;
- model Oscilloscope/Logic Analyzer tham chiếu;
- PC, hệ điều hành, cổng USB/hub và cáp;
- protocol/rate/payload;
- file raw, decoded CSV/JSON, ảnh waveform;
- số lần lặp và mọi lỗi quan sát được.

Toàn bộ checklist, schema, output và kế hoạch bàn giao benchmark nằm trong
[../agents/benchmark.md](../agents/benchmark.md). Có thể gửi riêng file đó
cho người đang giữ sản phẩm.
