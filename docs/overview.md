# Tổng quan dự án Logic Analyzer

> Cập nhật theo source tích hợp ngày **19/07/2026**. Đây là tài liệu tổng quan nhanh; thông số đầy đủ nằm trong [technical-details.md](technical-details.md), cách vận hành nằm trong [guide.md](guide.md), và kế hoạch đo kiểm nằm trong [../agents/planning.md](../agents/planning.md).

## 1. Mục tiêu

Dự án xây dựng một Logic Analyzer đơn giản, chi phí thấp, có khả năng:

- lấy mẫu đồng thời 8 tín hiệu số;
- truyền dữ liệu thô liên tục lên máy tính bằng USB CDC;
- hiển thị waveform, zoom/pan, marker, measurement và timing khi rê chuột;
- tự nhận diện hoặc giải mã thủ công UART, I2C, SPI và I2S;
- dùng hai board STM32 khác làm testbench master/slave để tạo tín hiệu hai chiều.

Sản phẩm đo cốt lõi gồm board **Logic Analyzer** và **app PC**. Hai board `Create_Signal` và `Receive_Signal` là thiết bị tạo/nhận tín hiệu phục vụ kiểm thử, không phải một phần bắt buộc của thiết bị đo khi dùng với DUT khác.

## 2. Kiến trúc hệ thống

```mermaid
flowchart LR
    M["STM32 Create_Signal<br/>Master UART / I2C / SPI"]
    S["STM32 Receive_Signal<br/>Slave UART / I2C / SPI"]
    B["Input front-end 8 CH<br/>8 × 200 Ω + 74HC245N"]
    L["STM32 Logic Analyzer<br/>PA0–PA7, 8 CH, 1 MSa/s"]
    P["PC app<br/>PyQt5 + pyqtgraph"]

    M <-->|"UART TX/RX<br/>I2C SCL/SDA<br/>SPI CS/SCK/MOSI/MISO"| S
    M -. "các đường bus được mắc song song để quan sát" .-> B
    S -. "các đường bus được mắc song song để quan sát" .-> B
    B -->|"8 đường đã đệm"| L
    L -->|"USB FS CDC<br/>1 byte/sample"| P
```

Tầng đầu vào đã được nhóm xác nhận từ ảnh mạch lắp ráp ngày 19/07/2026: một 74HC245N dạng DIP-20, tám điện trở nối tiếp 200 Ω và tám đầu đo ngoài được đánh nhãn **A0–A7**. Các đầu đo không dành riêng cho giao thức nào; người dùng có thể nối các dây UART/I2C/SPI/I2S vào bất kỳ A0–A7 nào nếu đã nối đủ dây. Bảng continuity qua các chân A/B của IC tới PA0–PA7, mức DIR, `/OE` và VCC vẫn chưa được xác nhận.

## 3. Các khối mã nguồn hiện hành

| Khối | Đường dẫn | Vai trò |
|---|---|---|
| Firmware Logic Analyzer | `src/Logic-Analyzer/Logic-Analyzer-firmware/` | TIM2 kích DMA đọc PA0–PA7, gửi raw sample qua USB CDC |
| Firmware master | `src/Logic-Analyzer/Logic-Analyzer-create-signal/` | FreeRTOS tạo UART/I2C/SPI và yêu cầu phản hồi |
| App PC | `src/Logic-Analyzer/Logic-Analyzer-logic-analyzer/` | Nhận USB CDC, lưu/vẽ mẫu, trigger, decode, export |
| Firmware slave | `src/Logic-Analyzer/Logic-Analyzer-receive-signal/` | FreeRTOS phản hồi UART/I2C/SPI |
| Bản monorepo cũ | `src/Logic-Analyzer_backup/` | Chỉ dùng để đối chiếu lịch sử |

Bốn thư mục hiện hành là snapshot chép từ Drive và **không có `.git`**. Baseline Git ngày 15/07 vẫn được nhận diện bằng các commit:

- `blink-led`: `8e3854a`;
- `create-signal`: `50ed119`;
- `logic-analyzer`: `4bb85e2`;
- `receive-signal`: `7c3f710`.

## 4. Luồng dữ liệu chính

1. Mỗi đường tín hiệu đi vào một đầu A0–A7, qua điện trở nối tiếp 200 Ω và một kênh 74HC245N trước PA0–PA7.
2. TIM2 trên board Logic Analyzer phát yêu cầu DMA mỗi 1 µs.
3. DMA1 Channel 2 đọc byte thấp của `GPIOA->IDR`; một byte chứa trạng thái đồng thời của PA0–PA7.
4. Buffer vòng STM32 có 10.000 byte. Callback Half/Full chia thành hai khối 5.000 byte.
5. Mỗi khối được chuyển cho USB Full-Speed CDC.
6. `SerialWorker` trên PC đọc tối đa 16.384 byte/lần và phát signal sang GUI.
7. App lưu tối đa 5.000.000 raw sample, đồng thời unpack thành tám mảng NumPy để hiển thị.
8. AnalyzerService nhận raw bytes và gọi decoder UART, I2C, SPI hoặc I2S.

Format dữ liệu:

```text
sample byte bit 0 = CH1 = A0 = PA0
sample byte bit 1 = CH2 = A1 = PA1
...
sample byte bit 7 = CH8 = A7 = PA7
```

Không có header, timestamp hay sequence number trong stream hiện tại.

App profile cả tám bit rồi thử các kênh/tổ hợp kênh để nhận diện UART, I2C,
SPI hoặc I2S và đề xuất vai trò của từng dây. Vì vậy mapping giao thức không
cố định theo đầu A0–A7. UART cần ít nhất đường tín hiệu đang quan sát; I2C
cần SCL và SDA; SPI full-duplex cần CS, SCK, MOSI và MISO; I2S cần SCK, WS
và SD. Auto-Detect là heuristic nên vẫn phải kiểm tra candidate/confidence
hoặc dùng Manual Analyzer khi tín hiệu quá ngắn, nhiễu hay ngoài cấu hình hỗ
trợ.

## 5. Cấu hình nổi bật

| Thông số | Giá trị hiện tại |
|---|---:|
| MCU | STM32F103C8T6 / Blue Pill |
| Clock hệ thống | 72 MHz từ HSE 8 MHz × PLL9 |
| Clock USB | 48 MHz |
| Số kênh | 8 |
| Tốc độ lấy mẫu | 1.000.000 sample/s |
| Độ phân giải thời gian theo sample | 1 µs |
| Input | PA0–PA7, Input Pull-up |
| Tầng đệm | 74HC245N, 8 kênh, ngõ ra ba trạng thái |
| Điện trở đầu vào | 8 × 200 Ω nối tiếp |
| Buffer STM32 | 10.000 byte = 10 ms |
| Khối gửi USB | 5.000 byte = 5 ms dữ liệu |
| Raw payload | 1 byte/sample = 1 MB/s |
| Buffer PC | 5.000.000 sample ≈ 5 s |
| Cửa sổ hiển thị mặc định | 2.000 sample |
| GUI refresh | 33 ms, xấp xỉ 30 FPS |
| Decoder | UART, I2C, SPI, I2S |

## 6. Testbench giao thức

### UART

- USART1, PA9 TX / PA10 RX, 115200 baud, 8N1.
- Master gửi `HELLO_SLAVE\r\n` (13 byte).
- Slave trả `ACK_OK\r\n` (8 byte).
- Master hiện yêu cầu nhận 10 byte, không khớp payload phản hồi 8 byte; phép đo latency phải tính cả timeout hoặc sửa riêng benchmark build.

### I2C

- I2C1, PB6 SCL / PB7 SDA, 100 kHz, địa chỉ 7-bit `0x40`.
- Master gửi `01 02 03 04`, chờ chủ động 20 ms rồi đọc 4 byte.
- Slave trả phép đảo bit: `FE FD FC FB`.
- MSP có comment “bật pull-up nội” nhưng chỉ đổi trường `Pull` sau khi đã gọi `HAL_GPIO_Init()` và không init lại chân; không được coi pull-up nội là đang hoạt động. Testbench cần điện trở pull-up ngoài đã xác nhận.

### SPI

- SPI1 mode 0, 8 bit, MSB first, full-duplex.
- PA4 CS, PA5 SCK, PA6 MISO, PA7 MOSI.
- Master gửi `AA BB CC DD`.
- Slave ban đầu trả `11 22 33 44`, sau đó trả `rx + 1`.
- `main.c` master dùng prescaler 256, tương đương 281,25 kHz khi PCLK2 = 72 MHz.
- `Create_Signal.ioc` vẫn lưu prescaler 64, tương đương 1,125 MHz; không regenerate CubeMX trước khi đồng bộ hai cấu hình.

## 7. Trạng thái xác minh

Các kết quả runtime dưới đây được ghi tại snapshot 18/07:

Kết quả kiểm tra trên PC:

- `pytest`: **33 passed**, một cảnh báo `datetime.utcnow()`;
- decoder smoke test: pass UART/I2C/SPI/I2S;
- UART CSV: nhận CH0, 115200 baud, confidence khoảng 91,49%;
- Saleae CSV: nhận I2C SCL=CH1, SDA=CH0;
- capture thật 2.310.144 mẫu: nhận SPI, I2C và hai UART;
- GUI Demo và Live đều khởi tạo được ở chế độ offscreen;
- benchmark phần mềm: nạp 5 triệu mẫu khoảng 51 ms, trượt buffer thêm 16 KiB khoảng 3,8 ms trên máy kiểm tra.

Firmware chưa được rebuild độc lập trong môi trường báo cáo vì chưa có ARM GCC/Make trong PATH. Các ELF đi kèm có timestamp mới hơn source tương ứng.

Tích hợp tĩnh ngày 19/07 đã thêm hover timing, sửa đơn vị marker, dùng sample rate tập trung, sửa trigger/export với Demo data và sửa lời gọi real-time decode. Toàn bộ file Python qua kiểm tra cú pháp; chưa chạy lại GUI/pytest do interpreter hiện tại thiếu PyQt5, NumPy và pytest.

## 8. Hạn chế quan trọng

1. Firmware Logic Analyzer không đổi so với baseline 15/07 và vẫn bỏ qua `USBD_BUSY`; có nguy cơ mất cả khối 5.000 mẫu.
2. Stream không có sequence number/timestamp nên app không phát hiện được mất mẫu.
3. Băng thông raw yêu cầu 1 MB/s liên tục, khá sát khả năng thực tế của USB FS CDC.
4. Real-time decode đã gọi đúng hàm và tránh double-offset annotation, nhưng chưa được integration test sau tích hợp.
5. Hover timing chỉ tìm cạnh trong cửa sổ ±50 ms và phải được kiểm tra hiệu năng với capture 5 triệu mẫu.
6. Trigger và raw export Demo đã dùng raw-byte adapter mới nhưng chưa được GUI test trong môi trường hiện tại.
7. Freeze hiện bỏ qua các chunk mới, vì vậy là dừng thu phía app chứ không chỉ đóng băng khung nhìn.
8. SPI 281,25 kHz chỉ có khoảng 3,56 sample/chu kỳ tại 1 MSa/s, cao hơn mức ≤100 kHz mà tài liệu app xem là giải mã tin cậy.
9. Đã có tầng đệm 74HC245N và 8 × 200 Ω, nhưng đây không phải level shifter/cách ly chuyên dụng; VCC, DIR, `/OE`, mapping và dải điện áp an toàn chưa được xác nhận.

Các hạn chế trên phải được giữ trong phần đánh giá của báo cáo cho đến khi có source sửa lỗi và kết quả benchmark phần cứng.
