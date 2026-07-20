# Chi tiết kỹ thuật Logic Analyzer

> Nguồn sự thật: source tích hợp trong `src/Logic-Analyzer/` ngày **19/07/2026**. Thông số “suy ra” được tính từ cấu hình source; thông số phần cứng chưa có sơ đồ/BOM được đánh dấu “chưa xác nhận”.

## 1. Phạm vi và phiên bản

| Thành phần | Đường dẫn hiện hành | Baseline Git 15/07 |
|---|---|---|
| Logic Analyzer firmware | `Logic-Analyzer-firmware/` | `blink-led@8e3854a` |
| Master firmware | `Logic-Analyzer-create-signal/` | `create-signal@50ed119` |
| PC app | `Logic-Analyzer-logic-analyzer/` | `logic-analyzer@4bb85e2` |
| Slave firmware | `Logic-Analyzer-receive-signal/` | `receive-signal@7c3f710` |

Snapshot hiện tại không còn metadata `.git`. Firmware Logic Analyzer không đổi so với baseline; master và slave có thay đổi cục bộ nhận qua Drive. App là bản hybrid tích hợp có chọn lọc từ `src/update_ref/`; ba firmware trong `update_ref` giống hệt source hiện hành.

## 2. Firmware thiết bị Logic Analyzer

### 2.1 MCU và clock

| Thông số | Giá trị |
|---|---:|
| MCU/board | STM32F103C8T6 / Blue Pill |
| Nguồn oscillator | HSE 8 MHz, HSI vẫn bật |
| PLL | HSE × 9 |
| SYSCLK/HCLK | 72 MHz |
| APB1 | 36 MHz; timer APB1 nhận 72 MHz |
| APB2 | 72 MHz |
| USB clock | PLL / 1,5 = 48 MHz |
| Flash latency | 2 wait states |

### 2.2 Input và sample format

| Thông số | Giá trị |
|---|---|
| Nhãn đầu đo bên ngoài | A0–A7 |
| Kênh vật lý | PA0–PA7 |
| Số kênh | 8 |
| GPIO mode | Input |
| Pull | Pull-up nội |
| Thanh ghi nguồn DMA | byte thấp của `GPIOA->IDR` |
| Sample format | 1 byte/sample, bit n = An = CH(n+1) = PAn |
| Tầng đệm đầu vào | 01 × 74HC245N, 8 kênh |
| Điện trở nối tiếp | 8 × 200 Ω, mỗi kênh một điện trở |
| Level shifting | không có level shifter chuyên dụng được xác nhận |

Một lần đọc `GPIOA->IDR` chứa cả tám bit, vì vậy firmware không quét tuần tự từng pin. Về mặt số hóa, tám kênh dùng chung một sample instant. Sai lệch vật lý vẫn có thể xuất hiện do dây, driver nguồn, input buffer và thời điểm tín hiệu vượt ngưỡng.

### 2.2a Tầng đệm và bảo vệ đầu vào

Thông tin do nhóm xác nhận từ mạch lắp ráp ngày 19/07/2026:

| Hạng mục | Giá trị/trạng thái |
|---|---|
| IC | 74HC245N, DIP-20 |
| Chức năng IC | octal bus transceiver không đảo, ngõ ra ba trạng thái |
| Điện trở | 8 × 200 Ω nối tiếp, một điện trở mỗi kênh |
| Chuỗi tín hiệu dự kiến | A0–A7 → 200 Ω → 74HC245N → PA0–PA7 |
| Số kênh | 8 |
| VCC 74HC245N | chưa xác nhận từ ảnh |
| DIR | chưa xác nhận mức cố định và chiều A→B/B→A |
| `/OE` | chưa xác nhận cách kéo mức/điều khiển |
| Mapping A/B ↔ PA0–PA7 | chưa có bảng continuity chính thức |

Vai trò:

- 74HC245N đệm các đường đo và tránh nối trực tiếp DUT vào GPIO STM32;
- `/OE` có thể đưa tám output về trạng thái trở kháng cao và cách ly hai bus;
- DIR chọn chiều truyền; trong Logic Analyzer phải cố định theo chiều đầu đo → STM32;
- tám điện trở 200 Ω hạn dòng tức thời và giảm ringing trên dây;
- điện trở cùng điện dung đầu vào tạo thành RC nhỏ, có thể làm tăng rise/fall time.

Theo [datasheet SN74HC245 của Texas Instruments](https://www.ti.com/product/SN74HC245), họ IC này dùng nguồn 2–6 V, có tám kênh, ngõ ra ba trạng thái và thời gian trễ lan truyền điển hình khoảng 12 ns. Thông số thực thay đổi theo VCC, tải và linh kiện cụ thể.

Giới hạn:

- đây không phải cách ly galvanic;
- 200 Ω không phải cầu chia áp;
- mạch không tự bảo đảm khả năng chịu 5 V khi 74HC245N được nuôi 3,3 V;
- chưa được coi là hỗ trợ input 1,8 V/5 V cho đến khi xác nhận VCC, ngưỡng VIH/VIL, DIR, `/OE` và đo thực tế;
- trễ và độ dốc cạnh của tám channel 74HC245N phải được tính vào benchmark channel skew.

### 2.3 Timer lấy mẫu

| Thông số | Giá trị |
|---|---:|
| Timer | TIM2 |
| Clock timer | 72 MHz |
| Prescaler | 0 |
| Auto-reload/Period | 71 |
| Tần số update | `72 MHz / (0+1) / (71+1) = 1 MHz` |
| Chu kỳ sample | 1 µs |
| Counter mode | Up |
| Auto-reload preload | Disable |

Giới hạn lượng tử hóa cạnh: một transition bất đồng bộ có thể được gán vào sample kế tiếp, tạo sai số pha trong khoảng xấp xỉ 0–1 µs. Chính thiết bị không phân giải được skew nhỏ hơn một sample.

### 2.4 DMA và buffer

| Thông số | Giá trị |
|---|---|
| DMA | DMA1 Channel 2, TIM2 update |
| Hướng | Peripheral-to-memory |
| Peripheral increment | Disable |
| Memory increment | Enable |
| Alignment | byte → byte |
| Mode | Circular |
| Priority | Low |
| IRQ priority | 0, subpriority 0 |
| Buffer | `uint8_t rx_buffer[10000]` |
| Half-buffer | 5.000 byte/sample |

Giá trị suy ra:

- toàn buffer biểu diễn 10 ms dữ liệu;
- mỗi callback Half/Full xuất hiện sau 5 ms dữ liệu;
- độ trễ batching từ một sample đến khi half-buffer tương ứng đầy nằm xấp xỉ 0–5 ms, trung bình khoảng 2,5 ms nếu vị trí cạnh phân bố đều;
- đây chưa bao gồm USB queue, driver host và GUI.

Callback DMA chỉ đặt cờ. Vòng lặp chính kiểm tra cờ rồi gọi `CDC_Transmit_FS()` cho khối 5.000 byte.

### 2.5 USB CDC

| Thông số | Giá trị |
|---|---|
| USB | Full-Speed, 12 Mbit/s signaling |
| Class | CDC Virtual COM Port |
| Data endpoint | EP1 IN `0x81`, EP1 OUT `0x01` |
| Max packet | 64 byte |
| Control packet | 8 byte |
| VID | 1155 decimal = `0x0483` |
| PID | 22336 decimal = `0x5740` |
| Product | `STM32 Virtual ComPort` |
| Manufacturer | `STMicroelectronics` |
| Interfaces/configurations | 1 / 1 |
| Self-powered descriptor | 1 trong `usbd_conf.h`; cần xác nhận có khớp board thực tế |
| USB IRQ | priority 0, subpriority 0 |

Raw payload cần:

```text
1.000.000 sample/s × 1 byte/sample = 1.000.000 byte/s = 8 Mbit/s payload
```

Con số 12 Mbit/s là tốc độ signaling, không phải payload CDC chắc chắn đạt được. Protocol overhead, USB frame scheduling, driver và phần mềm làm giảm headroom.

Lỗi dữ liệu cốt lõi: firmware không kiểm tra giá trị trả về của `CDC_Transmit_FS()`. Nếu USB còn `TxState`, hàm trả `USBD_BUSY` và khối 5.000 sample bị bỏ qua. Stream không có sequence number nên PC không nhận ra lỗ hổng.

### 2.6 PWM tự kiểm tra

| Thông số | Giá trị |
|---|---:|
| Timer/pin | TIM3 Channel 3 / PB0 |
| Prescaler | 71 |
| Period | 99 |
| Pulse | 50 |
| Tần số | 10 kHz |
| Duty | 50% |

PB0 có thể loopback sang một kênh input để kiểm tra period lý thuyết 100 sample/chu kỳ.

### 2.7 USB re-enumeration

Trước khi init USB, firmware cấu hình PA12 output push-pull, pull-up, kéo thấp và chờ 50 ms để mô phỏng disconnect. Sau đó `MX_GPIO_Init()`/USB init trả chân về chức năng USB.

## 3. Firmware Create_Signal — master

### 3.1 Nền tảng

| Thông số | Giá trị |
|---|---:|
| MCU | STM32F103C8T6 |
| Clock | HSE 8 MHz × PLL9 = 72 MHz |
| RTOS | FreeRTOS qua CMSIS-RTOS v1 |
| Tick rate | 1.000 Hz = 1 ms/tick |
| Max priorities | 7 |
| FreeRTOS heap | 5.000 byte |
| PendSV priority | 15 |

Task:

| Task | Priority | Stack value trong `osThreadDef` |
|---|---|---:|
| defaultTask | Normal | 128 |
| UartTask | BelowNormal | 256 |
| I2cTask | BelowNormal | 192 |
| SpiTask | BelowNormal | 192 |

Các HAL call giao thức đang chạy blocking trong task.

### 3.2 UART master

| Thông số | Giá trị |
|---|---|
| Peripheral/pin | USART1: PA9 TX, PA10 RX |
| Cấu hình | 115200 baud, 8 data, no parity, 1 stop, oversampling 16 |
| Mode/flow control | TX_RX, no hardware flow control |
| Payload TX | ASCII `HELLO_SLAVE\r\n`, 13 byte |
| TX timeout | 100 ms |
| RX request | 10 byte |
| RX timeout | 50 ms |
| `osDelay` sau transaction | 100 ms |

Ở 8N1, thời gian wire lý thuyết:

- TX 13 byte: `13 × 10 / 115200 ≈ 1,128 ms`;
- slave reply 8 byte: `8 × 10 / 115200 ≈ 0,694 ms`.

Master yêu cầu 10 byte trong khi slave chỉ gửi 8 byte, vì vậy lời gọi receive có thể chờ hết timeout 50 ms. Không được dùng thời gian vòng lặp UART làm latency phản hồi thuần nếu chưa sửa mismatch này.

### 3.3 I2C master

| Thông số | Giá trị |
|---|---|
| Peripheral/pin | I2C1: PB6 SCL, PB7 SDA |
| Clock | 100 kHz, duty cycle 2 |
| Address mode | 7-bit |
| Slave address | `0x40` |
| Clock stretching | cho phép (`NoStretchMode = Disable`) |
| Payload write | `01 02 03 04` |
| HAL timeout | 100 ms cho write và read |
| Delay write→read | 20 ms |
| Delay sau transaction | 150 ms |
| Recovery | DeInit/Init theo status/state |

Điều kiện recovery hiện loại trừ `HAL_ERROR` trong hai nhánh status. Comment và biểu thức không thống nhất; cần sửa trước khi dùng số liệu lỗi bus.

MSP có comment bật pull-up nội sau khi init. Cần kiểm tra thực tế vì việc gán lại `GPIO_InitStruct.Pull` sau `HAL_GPIO_Init()` không tự cấu hình lại chân nếu không gọi init lần nữa.

### 3.4 SPI master

| Thông số | Giá trị |
|---|---|
| Peripheral | SPI1 |
| Pin | PA4 CS GPIO, PA5 SCK, PA6 MISO, PA7 MOSI |
| Mode | Master, 2-line, mode 0 |
| Word/bit order | 8 bit, MSB first |
| NSS | Software |
| Prescaler trong `main.c` | 256 |
| SCK suy ra | 72 MHz / 256 = 281,25 kHz |
| Payload | `AA BB CC DD` |
| Delay CS↓→transfer | 2 ms |
| HAL timeout | 100 ms |
| Delay sau transaction | 200 ms |

Thời gian 32 clock lý thuyết: `32 / 281250 ≈ 113,78 µs`.

Drift cấu hình: `.ioc` vẫn ghi prescaler 64 và 1,125 Mbit/s. Giá trị chạy phụ thuộc binary đã build từ source nào; phải đo SCK và ghi hash/ELF trước benchmark.

## 4. Firmware Receive_Signal — slave

### 4.1 Nền tảng/task

Clock và FreeRTOS giống master: 72 MHz, tick 1 kHz, 7 priority, heap 5.000 byte.

| Task | Priority | Stack value |
|---|---|---:|
| defaultTask | Normal | 128 |
| UartSlaveTask | BelowNormal | 256 |
| I2cSlaveTask | BelowNormal | 256 |
| SpiSlaveTask | BelowNormal | 256 |

### 4.2 UART slave

| Thông số | Giá trị |
|---|---|
| USART1 | PA9 TX / PA10 RX, 115200 8N1 |
| Receive | blocking 13 byte, timeout 200 ms |
| Reply | `ACK_OK\r\n`, 8 byte |
| Transmit timeout | 100 ms |
| Loop delay | 5 ms |

### 4.3 I2C slave

| Thông số | Giá trị |
|---|---|
| I2C1 | PB6 SCL / PB7 SDA, 100 kHz |
| Address | 7-bit `0x40`; HAL `OwnAddress1 = 0x80` |
| Receive | 4 byte, timeout 500 ms |
| Response | bitwise NOT từng byte |
| Transmit timeout | 50 ms |
| Recovery | DeInit/Init nếu error/state kẹt |
| Loop delay | 1 ms |
| IRQ | EV và ER priority 5 |

Buffer phản hồi khởi tạo `AA 55 12 34`, sau lần nhận hợp lệ được thay bằng `~rx`.

### 4.4 SPI slave

| Thông số | Giá trị |
|---|---|
| SPI1 | Slave, 2-line, mode 0, 8 bit, MSB first |
| NSS | Software; PA4 được đọc như GPIO CS input pull-up |
| SCK/MISO/MOSI | PA5/PA6/PA7 |
| CS poll interval | vòng task có `osDelay(1)` |
| Transfer | 4 byte full-duplex, timeout 100 ms |
| Initial TX | `11 22 33 44` |
| Next TX | `rx + 1` cho từng byte |
| Recovery | reset SPI nếu transfer lỗi và state không Ready |

Master chờ 2 ms sau CS falling để slave polling 1 ms kịp vào `HAL_SPI_TransmitReceive()`. Vì scheduler tick có độ phân giải 1 ms, latency này có jitter theo pha task.

## 5. App PC

### 5.1 Runtime và dependencies

| Thành phần | Giá trị |
|---|---|
| Entry point | `main.py` |
| GUI | PyQt5, style Fusion |
| Plot | pyqtgraph |
| Data | NumPy |
| Serial | pyserial |
| Test | pytest |
| Python đã xác minh | 3.12 |
| Modes | Demo / Live Signal |

### 5.2 SerialWorker

| Thông số | Giá trị |
|---|---:|
| Thread | `QThread` riêng |
| Baud/format | 2.000.000, 8N1 |
| Read timeout | 50 ms |
| Max chunk | 16.384 byte |
| Requested OS RX buffer | 1.048.576 byte, best effort |
| Signal sang GUI | `data_received(bytes)` |

Baud không trực tiếp đặt tốc độ signaling của USB FS, nhưng vẫn là line coding mà host gửi cho CDC.

### 5.3 Capture và hiển thị

| Thông số | Giá trị |
|---|---:|
| Kênh | 8 |
| Sample rate app | `LogicAnalyzer.sample_rate = 1.000.000` Hz |
| Raw capture max | 5.000.000 byte, một byte mỗi mẫu |
| Thời lượng | khoảng 5 s |
| Per-channel arrays | 8 × 5.000.000 `uint8` ≈ 40 MB |
| Raw bytearray | tối đa ≈5 MB |
| Cửa sổ mặc định | 2.000 sample |
| GUI refresh | 33 ms |
| Demo tick | 80 ms |
| Plot debounce | 50 ms |
| Real-time decode interval | 500 ms mặc định |
| Hover timing refresh | tối đa khoảng 30 Hz |
| Hover edge search | ±50.000 sample, tương đương ±50 ms |

Khi buffer đầy, app xóa đầu bytearray và dịch tám mảng channel. Benchmark offscreen trên máy kiểm tra:

- fill 5 triệu mẫu: khoảng 51,31 ms;
- rollover thêm 16.384 mẫu: khoảng 3,84 ms.

Đây chỉ là microbenchmark của một máy; cần benchmark CPU/RAM/GUI thực tế theo kế hoạch chính.

Freeze làm callback `_on_serial_data()` return ngay, nên chunk đến trong lúc Freeze bị bỏ qua.

### 5.4 Decoder và export

Decoder registry:

| Protocol | Khả năng chính |
|---|---|
| UART | baud, data bits, parity, stop bits, invert/autotune |
| I2C | START/STOP, ACK/NACK, address/data, incomplete warning |
| SPI | mode 0–3, MOSI/MISO, MSB/LSB, incomplete frame |
| I2S | SCK/WS/SD, word size, standard/left-justified |

Export module hỗ trợ:

- decoded CSV;
- decoded JSON;
- raw VCD;
- raw CSV.

GUI decoded/raw export cùng dùng `LogicAnalyzer.sample_rate`. Khi `_capture_buf` không có dữ liệu như trong Demo mode, `_raw_data_bytes()` đóng gói tám mảng channel thành raw byte stream trước khi trigger, decode hoặc export.

### 5.5 Tham số cấu hình trên GUI

#### Auto-Detect và mapping tùy ý

Tám đầu đo A0–A7 là tương đương về chức năng, không gắn cố định với một
protocol. `profile_channels()` tạo thống kê cho cả tám bit; detector sau đó
thử mọi kênh hoặc cặp/tổ hợp kênh phù hợp:

- UART: xét từng kênh, idle high, tối thiểu 10 transition và baud thuộc
  9.600/19.200/38.400/57.600/115.200 với sai số tối đa 15%;
- I2C: thử các cặp SCL/SDA khác nhau và kiểm tra quan hệ cạnh;
- SPI: thử CS/SCK và các kênh dữ liệu còn lại; Auto-Detect hiện gán mode 0;
- I2S: thử SCK/WS và chọn SD từ kênh hoạt động còn lại.

`ProtocolDetector` chọn tập candidate không chồng kênh có tổng confidence
tốt nhất. Vì vậy người dùng có thể cắm đủ dây giao thức vào bất kỳ A0–A7
nào. Đây là heuristic, không thay thế bước xác nhận mapping khi capture
ngắn/nhiễu hoặc khi cần số liệu benchmark truy nguyên được.

#### Manual Analyzer

| Protocol | Tham số GUI | Range/options | Default |
|---|---|---|---|
| UART | TX channel | CH1--CH8 | CH1 |
| UART | baud rate | 300--10.000.000, step 9.600 | 115.200 |
| UART | data bits | 5--8 | 8 |
| UART | parity | none/odd/even | none |
| UART | stop bits | 1/1.5/2 | 1 |
| I2C | SCL/SDA | CH1--CH8 | CH1/CH2 |
| SPI | CS/SCK/MOSI/MISO | CH1--CH8 | CH1/CH2/CH3/CH4 |
| SPI | mode | 0--3 | 0 |
| SPI | bits/word | 4--32 | 8 |
| SPI | bit order | msb/lsb | msb |
| I2S | SCK/WS/SD | CH1--CH8 | CH1/CH2/CH3 |
| I2S | word size | 8--32 | 16 |
| I2S | format | i2s/left_justified | i2s |

Decoder UART có config `invert=False`, SPI có `cs_active=0`, nhưng GUI Manual chưa expose hai lựa chọn này.

#### Settings/measurement

| Control | Range/options | Default/ghi chú |
|---|---|---|
| Channel visibility | CH1--CH8 | tất cả bật |
| Timer UI | 0--100.000 ms, step 100 ms | 1.000 ms; handler hiện chủ yếu cập nhật status |
| Soft Trigger mỗi kênh | X, 1, 0, rising, falling, any edge | X |
| Measurement | Frequency, Period, PW-High, PW-Low, Duty Cycle | chọn theo từng kênh |
| Timing Marker | tối đa 2 marker | hiển thị delta-t |
| Hover timing | pulse width, period, frequency, duty cycle | giới hạn cạnh ±50 ms, refresh khoảng 30 Hz |
| Real-time interval | 100--5.000 ms, step 100 ms | 500 ms; tắt mặc định, đã sửa lời gọi |
| Themes | Dark, Light, Ocean, Forest, Sunset, Hacker | Dark |
| Mode shortcut | phím 1 Demo, phím 2 Live, Esc thoát | hộp chọn mode 620×400 |
| Main window | 1.440×820 lúc khởi tạo | có thể resize |

Extensions SPI Flash Decoder, I2C Scanner, UART Logger và I2S Audio Decoder chỉ là placeholder; nút Load Extension hiển thị “coming soon”.

### 5.6 Test đã chạy

| Test | Kết quả |
|---|---|
| pytest 18/07 | 33 passed, 1 warning |
| decoder smoke 18/07 | pass |
| UART CSV 18/07 | CH0, 115200, ~91,49% |
| Saleae CSV 18/07 | I2C SCL=CH1, SDA=CH0 |
| capture 2.310.144 sample 18/07 | SPI + I2C + 2 UART |
| GUI construction 18/07 | Demo/Live pass |
| Python syntax 19/07 | pass toàn bộ app hiện hành |
| GUI integration 19/07 | chưa chạy lại; thiếu PyQt5/NumPy/pytest trong interpreter hiện tại |

Các failure 18/07 về Demo trigger, raw export thiếu `sample_rate`, real-time gọi sai hàm và double-offset annotation đã được sửa ở mức source ngày 19/07. Cần chạy lại integration test để xác nhận runtime. Static check trước đó còn phát hiện `item_store` chưa định nghĩa trong `_draw_annotations()`; hàm hiện không có caller nên mức ưu tiên thấp.

## 6. Giới hạn đo và decode

| Đại lượng | Giá trị/ý nghĩa |
|---|---|
| Sample interval | 1 µs |
| Nyquist lý thuyết | 500 kHz |
| Raw timing resolution | 1 sample = 1 µs |
| UART 115200 | ~8,68 sample/bit |
| I2C 100 kHz | 10 sample/chu kỳ |
| SPI 281,25 kHz | ~3,56 sample/chu kỳ |
| PWM 10 kHz | 100 sample/chu kỳ |

Nyquist không bảo đảm decode giao thức. Với sampling bất đồng bộ và jitter, 4–8 sample/bit hoặc clock là mục tiêu thực tế an toàn hơn.

## 7. Mô hình latency và skew

### 7.1 Latency hiển thị end-to-end

```text
T_total =
    T_source_response
  + T_input_propagation
  + T_sample_quantization
  + T_DMA_half_buffer
  + T_USB_queue_and_transfer
  + T_host_driver_and_read
  + T_Qt_signal_queue
  + T_GUI_refresh
  + T_decode (nếu cần annotation)
```

Thành phần đã biết từ config:

| Thành phần | Khoảng/nguồn |
|---|---|
| Sample quantization | 0–1 µs, do 1 MSa/s và pha cạnh |
| DMA half-buffer | khoảng 0–5 ms, do batch 5.000 sample |
| Serial read | phụ thuộc số byte có sẵn, timeout tối đa 50 ms khi không đủ dữ liệu |
| GUI refresh | tối đa xấp xỉ 33 ms theo pha timer |
| Real-time decode | interval 500 ms cộng thời gian decode; lời gọi đã sửa, chưa integration test |
| UART response | FreeRTOS/HAL + wire time; master còn mismatch 10/8 byte |
| I2C response | có delay master cố định 20 ms |
| SPI start | có delay master 2 ms và slave poll 1 ms |

Không thể tách chính xác USB/host latency bằng stream hiện tại vì không có timestamp/sequence. Cần benchmark firmware hoặc GPIO instrumentation.

### 7.2 Channel-to-channel skew

Định nghĩa đo:

```text
skew(i,j) = (edge_sample_j - edge_sample_i) / 1.000.000
```

Vì cả tám bit được đọc từ cùng `GPIOA->IDR`, source không tạo skew do vòng lặp đọc kênh. Skew quan sát có thể đến từ:

- độ dài và tải dây khác nhau;
- source output driver khác nhau;
- rise/fall time và threshold của từng input;
- crosstalk/noise;
- transition nằm sát biên sample 1 µs;
- mất sample/chunk USB làm timeline sau điểm mất bị dịch.

Nếu hai cạnh thực cách nhau dưới 1 µs, thiết bị có thể ghi cùng sample hoặc lệch một sample tùy pha. Muốn định lượng skew dưới 1 µs phải dùng Oscilloscope/Logic Analyzer tham chiếu nhanh hơn.

## 8. Danh sách lỗi/rủi ro phải theo dõi

1. Bỏ qua `USBD_BUSY`, không retry.
2. Không sequence number/timestamp.
3. Raw payload 1 MB/s sát tải USB FS CDC.
4. DMA gửi trực tiếp buffer đang tiếp tục được dùng vòng tròn; cần xác nhận thời gian USB hoàn tất trước khi DMA ghi lại nửa tương ứng.
5. Hover timing giới hạn tìm cạnh ±50 ms và chưa có benchmark GUI với capture dài.
6. Các sửa đổi trigger/export/realtime ngày 19/07 mới qua kiểm tra cú pháp, chưa qua runtime integration test.
7. Freeze bỏ dữ liệu đang đến.
8. `Create_Signal.ioc` và `main.c` lệch SPI prescaler.
9. I2C master recovery condition loại trừ `HAL_ERROR`.
10. UART master receive 10 byte, slave reply 8 byte.
11. Auto-Detect ghi `debug_capture.raw` vào working directory.
12. Source chứa cache/build/debug artifacts; snapshot hiện hành không có Git metadata.
13. README/checklist của app còn thông số cũ như chunk 4096, số test và trạng thái feature.
14. Đã xác nhận đầu đo A0–A7, 74HC245N và 8 × 200 Ω, nhưng chưa xác nhận VCC, DIR, `/OE`, continuity A/B–PA0–PA7 và dải điện áp đầu vào an toàn.
15. Auto-Detect là heuristic; UART chỉ dò các baud thông dụng và SPI mặc định mode 0 nên vẫn cần Manual Analyzer cho trường hợp ngoài phạm vi.

## 9. Thông tin chưa được xác nhận

- hoán vị A0–A7 dùng cho từng session (không có mapping giao thức cố định
  theo thiết kế);
- sơ đồ/continuity của 74HC245N: VCC, GND, DIR, `/OE`, A0–A7/B0–B7 và PA0–PA7;
- dải điện áp đầu vào đã thử an toàn; không suy ra khả năng chịu 5 V chỉ từ tên IC;
- tất cả board có chung GND trong setup thử chính thức hay không;
- giá trị điện trở pull-up I2C ngoài;
- độ dài/loại dây;
- model Oscilloscope/Logic Analyzer tham chiếu;
- USB hub/cáp/cổng dùng khi test;
- SPI clock thực của binary đang flash;
- sample-rate error thực do sai số HSE;
- tỷ lệ `USBD_BUSY`/mất chunk trong chạy dài;
- channel skew vật lý và latency end-to-end.

Các mục này là đầu vào bắt buộc cho benchmark trong
[../agents/benchmark.md](../agents/benchmark.md).
