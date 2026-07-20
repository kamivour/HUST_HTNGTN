# Kế hoạch và checklist benchmark Logic Analyzer
> Không chỉ
> gửi ảnh hoặc một bảng Excel đã tính sẵn: gói trả về phải có **manifest,
> source/binary có hash, raw data, log, summary, hình và validation report**
> để mọi kết quả có thể chạy lại và truy ngược.

## 1. Bối cảnh và trạng thái trước đo

### 1.1 Thành phần cần benchmark

| Thành phần | Source hiện hành | Vai trò |
|---|---|---|
| Logic Analyzer firmware | `src/Logic-Analyzer/Logic-Analyzer-firmware/` | Lấy mẫu PA0–PA7 và truyền USB CDC |
| Master firmware | `src/Logic-Analyzer/Logic-Analyzer-create-signal/` | Tạo UART/I2C/SPI request |
| Slave firmware | `src/Logic-Analyzer/Logic-Analyzer-receive-signal/` | Phản hồi UART/I2C/SPI |
| Ứng dụng PC | `src/Logic-Analyzer/Logic-Analyzer-logic-analyzer/` | Nhận, hiển thị, decode và export |

Các snapshot `src/Logic-Analyzer_backup/` và `src/update_ref/` không phải
source dùng để build benchmark.

### 1.2 Cấu hình đã biết

| Hạng mục | Giá trị hiện tại |
|---|---|
| MCU | STM32F103C8T6 Blue Pill, SYSCLK 72 MHz |
| Kênh Logic Analyzer | 8 đầu đo A0–A7; app hiển thị CH1–CH8; GPIO PA0–PA7 được đọc đồng thời |
| Tốc độ lấy mẫu danh định | 1.000.000 sample/s, 1 byte/sample |
| DMA | DMA1 Channel 2 circular, buffer 10.000 sample, half-buffer 5.000 sample |
| USB | USB Full-Speed CDC; firmware hiện chưa xử lý chắc chắn `USBD_BUSY` |
| Tầng đầu vào | 1 × 74HC245N và 8 × điện trở nối tiếp 200 Ω |
| App PC | PyQt5/pyqtgraph, buffer tối đa 5.000.000 sample, refresh khoảng 33 ms |
| Giao thức | UART 115200 8N1; I2C 100 kHz; SPI source hiện suy ra 281,25 kHz |

Đây là thông số cấu hình/suy ra, chưa phải kết quả đo.

### 1.3 Các điểm chưa xác nhận hoặc đang có lỗi

- chưa có clean-build độc lập của ba firmware trong môi trường benchmark;
- đã xác nhận nhãn đầu đo A0–A7 và khả năng cắm tùy ý; chưa xác nhận
  continuity A0–A7 ↔ PA0–PA7 ↔ CH1–CH8;
- chưa ghi VCC, DIR, `/OE` và chiều truyền thực của 74HC245N;
- `.ioc` và `main.c` của master chưa đồng bộ SPI prescaler;
- UART master nhận 10 byte trong khi slave chỉ trả 8 byte;
- stream hiện tại chưa có sequence/timestamp để chứng minh zero-loss;
- `CDC_Transmit_FS()` có thể trả `USBD_BUSY` và làm mất block;
- Freeze của app bỏ chunk đang đến;
- chưa có benchmark phần cứng bằng thiết bị tham chiếu;
- trigger, hover, real-time decode và export cần integration test trên Live.

### 1.4 Quy tắc kết luận

Mọi kết quả phải gắn một trong ba trạng thái:

- **measured**: có raw/log, setup, hash và phương pháp đo;
- **derived**: suy ra từ source/config, không gọi là kết quả benchmark;
- **unverified**: chưa đủ bằng chứng.

Không được dùng “0 sample skew” để kết luận skew vật lý bằng 0; không được
dùng waveform nhìn liên tục để kết luận không mất mẫu; không công bố
absolute edge-to-GUI latency nếu chưa có phương pháp đồng bộ clock.

## 2. Thứ tự ưu tiên

### P0 — phải hoàn thành trước khi đo chính thức

- [ ] Chốt continuity A0–A7 ↔ PA0–PA7 ↔ CH1–CH8.
- [ ] Ghi hoán vị các dây giao thức vào A0–A7 cho từng session; không dùng
  một mapping cố định mặc định.
- [ ] Đo/ghi VCC, DIR, `/OE` của 74HC245N.
- [ ] Ghi giá trị/dung sai tám điện trở và dải điện áp đầu vào đã thử.
- [ ] Chốt GND chung, pull-up I2C, loại/chiều dài dây.
- [ ] Đồng bộ `Create_Signal.ioc` với `main.c`, sau đó clean build.
- [ ] Lưu source snapshot, `.ioc`, ELF và SHA-256 của từng firmware.
- [ ] Đo sample clock/PWM/SPI SCK thực trước khi nhận session.
- [ ] Bổ sung firmware/app instrumentation cho sequence, timestamp và các
  mốc latency.
- [ ] Chạy thử một session ngắn để kiểm tra schema file trước benchmark dài.

### P1 — benchmark và kiểm thử tích hợp

- [ ] B0: đóng băng cấu hình, source, binary, mapping và clock thực.
- [ ] B1: channel-to-channel skew.
- [ ] B2: sample-rate accuracy, timing error và drift.
- [ ] B3: UART/I2C/SPI response latency.
- [ ] B4: acquisition latency và DMA batching.
- [ ] B5: USB throughput và data integrity.
- [ ] B6: PC/GUI/decode latency và tài nguyên.
- [ ] B7: end-to-end latency nếu có phương pháp đồng bộ hợp lệ.
- [ ] Integration test Demo/Live cho trigger, hover, decode, Data Table,
  search, export và Freeze.

### P2 — đóng gói và bàn giao benchmark

- [ ] Chạy phân tích lại từ raw data, không chỉnh tay summary.
- [ ] Sinh `validation_report.json` và sửa mọi failed check.
- [ ] Gắn trạng thái PASS/FAIL/SKIPPED cho từng B0–B7.
- [ ] Tạo ZIP đúng cấu trúc mục 9 và kèm SHA-256.
- [ ] Giữ cả dữ liệu bất thường, timeout và phép đo thất bại.

## 3. Thông tin phần cứng và setup bắt buộc

### 3.1 Continuity và pin mapping

`pin_mapping.csv` phải có ít nhất các cột:

```text
connector_channel,resistor_ohm,resistor_tolerance,
hc245_side,hc245_pin,gpio,software_channel,signal,continuity_status,notes
```

Mỗi đầu A0–A7 phải truy được theo chuỗi:

```text
A0–A7 → điện trở 200 Ω → A/B 74HC245N → PA0–PA7 → CH1–CH8
```

A0–A7 không dành riêng cho giao thức nào. Người chạy có thể cắm đủ dây vào
bất kỳ đầu nào; `signal` trong `pin_mapping.csv` phải ghi đúng hoán vị của
session. Auto-Detect profile toàn bộ tám kênh và thử tổ hợp vai trò, nhưng
vẫn phải đối chiếu candidate/confidence với hoán vị đã ghi.

Ngoài bảng mapping, cần ghi:

- VCC thực của 74HC245N;
- mức logic và chiều của DIR;
- cách kéo/điều khiển `/OE`;
- vị trí GND đầu đo;
- dải điện áp đã thử an toàn;
- không ghi “chịu 5 V”, “cách ly” hoặc “level shifter” nếu chưa có phép đo
  và căn cứ tương ứng.

### 3.2 Ảnh và hồ sơ setup

Ảnh gốc cần giữ EXIF hoặc timestamp, không chỉ gửi ảnh đã chèn vào Word:

- `setup_overview.jpg`: toàn cảnh ba board, nguồn, dây bus, USB và thiết bị
  tham chiếu;
- `setup_annotated.png`: bản chú thích tên từng board, từng nhóm dây và GND;
- `input_frontend_top.jpg`: mặt trên tầng 74HC245N và tám điện trở;
- `input_frontend_bottom.jpg`: mặt dưới/đường dây nếu cần xác nhận continuity;
- ảnh waveform tham chiếu riêng cho UART, I2C, SPI và phép đo timing;
- ảnh rõ đầu nối A0–A7, GND và USB.

Phải ghi thêm:

- model/serial/calibration hoặc timebase accuracy của thiết bị tham chiếu;
- sample rate/timebase đã dùng;
- loại probe, deskew residual;
- loại và chiều dài dây;
- cổng USB, hub, cáp, nguồn và power-saving;
- nhiệt độ phòng nếu phép đo drift kéo dài.

### 3.3 Integration test phần mềm trước đo

- [ ] Cài và khóa dependency bằng `requirements.txt`.
- [ ] Chạy toàn bộ `pytest` trong
  `src/Logic-Analyzer/Logic-Analyzer-logic-analyzer/tests/`.
- [ ] Chạy GUI Demo và Live trên máy demo thật.
- [ ] Xác nhận hover pulse width/frequency/period/duty.
- [ ] Xác nhận soft trigger tìm đúng cạnh và pan đúng vị trí.
- [ ] Xác nhận Data Table search và click-to-jump không cộng offset hai lần.
- [ ] Xác nhận decoded CSV/JSON và raw CSV/VCD mở lại được.
- [ ] Xác nhận real-time decode với dữ liệu Live.
- [ ] Đo và ghi số chunk bị bỏ khi Freeze; hiện code return ngay khi Freeze.
- [ ] Không tính CAN/OneWire hoặc extension “coming soon” là decoder hoàn
  chỉnh.

## 4. Hai firmware phải được giữ riêng

### 4.1 `as-is`

Mục đích: phản ánh đúng sản phẩm hiện tại.

- giữ UART master nhận 10 byte trong khi slave trả 8 byte;
- ghi nhận việc `CDC_Transmit_FS()` có thể trả `USBD_BUSY`;
- không tuyên bố zero-loss vì stream raw chưa có sequence;
- lưu source/ELF/hash riêng, không ghi đè.

### 4.2 `benchmark-fixed`

Mục đích: thêm instrumentation để tách nguồn latency và phát hiện mất dữ
liệu.

Tối thiểu phải có:

- `block_sequence`;
- `first_sample_counter` hoặc sample counter liên tục;
- `payload_length`;
- `USBD_BUSY_count`;
- `transmit_fail_count`;
- tổng callback Half/Full;
- debug GPIO toggle tại callback Half/Full;
- UART master nhận đúng 8 byte cho case latency đã sửa;
- protocol version/magic để parser không nhầm với raw stream cũ.

Không được dùng số từ `benchmark-fixed` để mô tả `as-is` nếu không ghi rõ
khác biệt. Mỗi kết quả phải có trường `firmware_mode`.

## 5. Framework benchmark đề xuất

### 5.1 Thành phần

Framework nên nằm riêng, ví dụ `benchmark/`, không trộn script tạm vào app:

```text
benchmark/
├── README.md
├── requirements.txt
├── config/
│   └── bench.yaml
├── schemas/
│   ├── manifest.schema.json
│   ├── event.schema.json
│   └── summary.schema.json
├── scripts/
│   ├── run.py
│   ├── capture_serial.py
│   ├── import_reference.py
│   ├── analyze.py
│   └── validate_delivery.py
└── tests/
    ├── test_parser.py
    ├── test_sequence_detection.py
    └── test_statistics.py
```

Stack tối thiểu:

- Python 3.11 hoặc 3.12; ghi chính xác phiên bản đã chạy;
- `pyserial`: nhận stream benchmark;
- `numpy`, `pandas`, `scipy`: xử lý edge và thống kê;
- `matplotlib`: histogram, heatmap, drift plot;
- `psutil`: CPU/RAM;
- `PyYAML` hoặc JSON chuẩn cho manifest;
- `pytest`: kiểm tra parser và phép tính;
- PyQt5/pyqtgraph theo đúng môi trường app nếu đo GUI.

Sau khi chạy được, khóa phiên bản:

```powershell
python -m pip freeze > requirements-lock.txt
```

### 5.2 Giao diện chạy tối thiểu

Runner cần có cách chạy không phụ thuộc thao tác thủ công trong code:

```powershell
python benchmark/scripts/run.py `
  --test B1 `
  --session 20260719_190000_B1_S01 `
  --config benchmark/config/bench.yaml `
  --output benchmark-output
```

Phân tích và kiểm tra gói:

```powershell
python benchmark/scripts/analyze.py `
  --session benchmark-output/20260719_190000_B1_S01

python benchmark/scripts/validate_delivery.py `
  benchmark-output/20260719_190000_B1_S01
```

Yêu cầu runner:

- exit code `0` khi hoàn thành, khác `0` khi thiếu thiết bị/file;
- không sửa file raw sau khi capture;
- log cả command line và exception;
- mọi timestamp host dùng `time.perf_counter_ns()`;
- mọi trường thời gian có đơn vị trong tên cột;
- config và schema có `schema_version`.

### 5.3 Cấu trúc output bắt buộc

Mỗi session là một thư mục bất biến:

```text
benchmark-output/
└── 20260719_190000_B1_S01/
    ├── manifest.yaml
    ├── command.txt
    ├── requirements-lock.txt
    ├── hashes.sha256
    ├── config/
    │   ├── bench.yaml
    │   ├── pin_mapping.csv
    │   └── reference_instrument.txt
    ├── firmware/
    │   ├── logic_analyzer.elf
    │   ├── create_signal.elf
    │   ├── receive_signal.elf
    │   └── source_snapshot.zip
    ├── raw/
    │   ├── events.csv
    │   ├── blocks.csv
    │   ├── host_metrics.csv
    │   └── reference/
    ├── processed/
    │   ├── summary.csv
    │   ├── validation_report.json
    │   └── test_specific_outputs.csv
    ├── figures/
    ├── photos/
    └── logs/
        ├── runner.log
        ├── serial.log
        └── errors.log
```

Không bắt buộc mọi test có tất cả file, nhưng `manifest.yaml`,
`hashes.sha256`, `runner.log`, raw data và summary của test đó là bắt buộc.

## 6. Schema dữ liệu

### 6.1 `manifest.yaml`

Các trường tối thiểu:

```yaml
schema_version: 1
session_id: 20260719_190000_B1_S01
test_id: B1
run_id: S01
operator: ""
date_time_iso8601: ""
firmware_mode: as-is-or-benchmark-fixed

source:
  logic_analyzer_sha256: ""
  create_signal_sha256: ""
  receive_signal_sha256: ""
  app_sha256: ""

elf:
  logic_analyzer_sha256: ""
  create_signal_sha256: ""
  receive_signal_sha256: ""

hardware:
  board_ids: []
  input_buffer: 74HC245N
  input_buffer_vcc_V: null
  dir_level: ""
  oe_level: ""
  resistor_nominal_ohm: 200
  resistor_tolerance_percent: null
  pin_mapping_file: config/pin_mapping.csv
  common_ground_confirmed: false
  i2c_pullup_ohm: null
  wire_type: ""
  wire_length_cm: null

reference:
  model: ""
  serial_number: ""
  sample_rate_Sps: null
  timebase_accuracy_ppm: null
  calibration_date: ""
  probe_deskew_residual_ns: null

host:
  os: ""
  cpu: ""
  ram_bytes: null
  python_version: ""
  usb_port: ""
  usb_hub: ""
  usb_cable_id: ""

measured_clocks:
  sample_rate_Sps: null
  pwm_Hz: null
  spi_sck_Hz: null

notes: ""
```

### 6.2 `events.csv`

```text
schema_version,session_id,test_id,run_id,firmware_mode,
source,event_type,protocol,channel,edge,
sample_index,block_sequence,mcu_timestamp_ticks,
host_timestamp_ns,reference_timestamp_ns,status,notes
```

Quy ước:

- index sample là số nguyên;
- timestamp tuyệt đối ghi `_ns`;
- giá trị thiếu để rỗng, không ghi `0`;
- `edge` chỉ dùng `rising`, `falling` hoặc rỗng;
- `status` tối thiểu có `ok`, `timeout`, `missing`, `duplicate`,
  `reordered`, `invalid`.

### 6.3 `blocks.csv`

```text
session_id,run_id,block_sequence,half,
first_sample_counter,payload_length_bytes,
callback_timestamp_ticks,host_read_done_ns,
usbd_busy_count,transmit_fail_count,crc_or_status
```

File này là nguồn để chứng minh sequence gap và loss. Nếu không có
`block_sequence` và `first_sample_counter`, không được ghi “zero loss”.

### 6.4 `host_metrics.csv`

```text
session_id,run_id,case_id,host_timestamp_ns,
cpu_process_percent,cpu_system_percent,rss_bytes,
qt_backlog_count,gui_frame_interval_ms,
freeze_dropped_chunks,notes
```

### 6.5 `summary.csv`

Mỗi hàng là một metric cho một điều kiện:

```text
session_id,test_id,case_id,metric,unit,n,
min,p50,mean,std,p95,p99,max,
uncertainty,method,status,source_file,notes
```

Mọi con số đưa vào báo cáo phải có `source_file` trỏ về raw/log gốc.

## 7. Framework và output cho từng benchmark

### B0 — đóng băng cấu hình

#### Việc làm

- clean build ba firmware;
- lưu source snapshot, `.ioc`, ELF và hash;
- flash/reset độc lập;
- đo sample clock/PWM/SPI SCK;
- chụp pin mapping và setup;
- điền manifest.

#### Output

```text
manifest.yaml
hashes.sha256
config/pin_mapping.csv
firmware/*.elf
firmware/source_snapshot.zip
photos/setup_overview.jpg
photos/setup_annotated.png
raw/reference/clock_measurement.csv
processed/b0_clock_summary.csv
```

#### Đạt khi

- mọi hash có thể kiểm tra lại;
- sample clock/SPI SCK khớp config đã ghi;
- continuity A0–A7 ↔ PA0–PA7 ↔ CH1–CH8 không còn ô chưa xác nhận;
- sai khác `.ioc`/`main.c` đã được sửa hoặc mô tả rõ.

### B1 — channel-to-channel skew

#### Setup và ma trận

- chia cùng một nguồn tới tám đầu nối;
- dây cùng loại/chiều dài;
- đi qua đủ tám điện trở và tám kênh 74HC245N;
- 1, 10, 50, 100, 250 kHz;
- tối thiểu 10.000 cạnh lên và 10.000 cạnh xuống ở mỗi mức;
- ba session flash/reset độc lập;
- thống kê đủ 28 cặp kênh.

#### Output

```text
raw/b1_edges.csv
processed/b1_pair_summary.csv
processed/b1_reference_summary.csv
figures/b1_skew_heatmap_rising.png
figures/b1_skew_heatmap_falling.png
figures/b1_skew_hist_<pair>_<edge>.png
figures/b1_cable_swap_comparison.png
```

`b1_pair_summary.csv`:

```text
session_id,frequency_Hz,edge,channel_i,channel_j,n,
same_sample_ratio,min_samples,p50_samples,mean_samples,
std_samples,p95_samples,p99_samples,max_samples,
reference_p50_ns,reference_p95_ns,uncertainty_ns,notes
```

#### Đạt khi

- đủ 28 cặp × 2 loại cạnh × 5 tần số × 3 session;
- có phép cable swap và đổi mapping để tách sai lệch dây/tầng đệm;
- kết quả dưới 1 µs lấy từ thiết bị tham chiếu ≥100 MSa/s;
- “0 sample” chỉ được kết luận là nhỏ hơn độ phân giải quan sát.

### B2 — sample-rate accuracy và jitter

#### Setup và ma trận

- dùng function generator có timebase đã biết;
- 1, 10, 50, 100, 250 kHz;
- ít nhất 10.000 chu kỳ mỗi mức;
- đo sau warm-up 1, 5 và 10 phút;
- TIM3 loopback chỉ dùng self-test, không dùng đánh giá HSE tuyệt đối.

#### Output

```text
raw/b2_periods.csv
processed/b2_sample_rate_summary.csv
figures/b2_period_hist_<frequency>.png
figures/b2_error_ppm_vs_frequency.png
figures/b2_drift_vs_time.png
```

`b2_sample_rate_summary.csv`:

```text
session_id,frequency_ref_Hz,warmup_s,n_cycles,
reference_interval_s,samples_counted,
sample_rate_measured_Sps,error_ppm,
period_error_mean_ns,period_error_std_ns,
period_error_p95_ns,uncertainty_ppm,notes
```

#### Đạt khi

- có sample rate trung bình, error ppm, jitter/period distribution;
- timebase accuracy và uncertainty của thiết bị tham chiếu được ghi;
- có ít nhất ba session độc lập.

### B3 — UART/I2C/SPI response latency

#### Mốc đo

UART:

```text
t0 = cuối stop bit cuối của HELLO_SLAVE\r\n
t1 = start bit đầu của ACK_OK\r\n
latency = t1 - t0
```

Chạy cả `as-is` và `benchmark-fixed`.

I2C:

```text
t0 = STOP của write 01 02 03 04
t1 = START của read 4 byte
latency = t1 - t0
```

SPI:

```text
t0 = CS falling
t1 = first SCK edge
cs_to_sck = t1 - t0
frame = CS rising - first SCK edge
```

Mỗi protocol:

- 60 giây warm-up;
- tối thiểu 10.000 transaction;
- ba session flash/reset độc lập;
- giữ timeout/error/recovery trong dataset.

#### Output

```text
raw/b3_uart_events.csv
raw/b3_i2c_events.csv
raw/b3_spi_events.csv
raw/reference/b3_<protocol>_scope.csv
processed/b3_protocol_summary.csv
figures/b3_<protocol>_latency_hist.png
figures/b3_uart_as_is_vs_fixed.png
photos/uart_waveform.png
photos/i2c_waveform.png
photos/spi_waveform.png
```

`b3_protocol_summary.csv`:

```text
session_id,firmware_mode,protocol,metric,unit,n,
min,p50,mean,std,p95,p99,max,
timeout_count,error_count,recovery_count,uncertainty,notes
```

#### Đạt khi

- định nghĩa t0/t1 xuất hiện trong file và báo cáo;
- UART as-is không bị trộn với UART fixed;
- SPI setup/hold dưới 1 µs dùng số từ reference instrument;
- có raw waveform đủ để kiểm tra lại phép edge matching.

### B4 — acquisition latency và DMA batching

#### Setup

- debug GPIO toggle tại callback DMA Half và Full;
- thiết bị tham chiếu đo đồng thời cạnh input và debug GPIO;
- ghi vị trí cạnh trong half-buffer;
- quét cạnh qua nhiều vị trí để phủ khoảng chờ 0–5 ms.

#### Output

```text
raw/b4_dma_events.csv
raw/reference/b4_scope.csv
processed/b4_dma_summary.csv
figures/b4_latency_vs_buffer_position.png
figures/b4_half_vs_full_hist.png
```

`b4_dma_events.csv`:

```text
session_id,run_id,callback_half,input_edge_ns,
callback_edge_ns,sample_position_in_half,
expected_batch_ns,input_to_callback_ns,
callback_overhead_ns,status,notes
```

#### Đạt khi

- Half và Full được báo cáo riêng;
- phân bố vị trí cạnh đủ rộng;
- batching và callback/IRQ overhead không bị gộp thành một số.

### B5 — USB throughput và data integrity

#### Case

| Case | Pattern | Thời lượng tối thiểu |
|---|---|---:|
| Idle | tất cả kênh ổn định | 60 s |
| Low activity | PWM 10 kHz một kênh | 60 s |
| Protocol mix | UART + I2C + SPI | 5 phút |
| Worst toggle | nhiều bit thay đổi nhanh | 5 phút |
| Soak | protocol mix/worst case | 10 phút |

Lặp thêm với:

- USB trực tiếp và qua hub;
- ít nhất hai cáp;
- power saving on/off;
- app bình thường, Freeze, decode và export;
- buffer chưa đầy và rollover.

#### Output

```text
raw/blocks.csv
raw/b5_serial_capture.bin
processed/b5_usb_summary.csv
processed/b5_sequence_gaps.csv
figures/b5_throughput_timeline.png
figures/b5_busy_and_loss_by_case.png
```

`b5_usb_summary.csv`:

```text
session_id,case_id,duration_s,throughput_Bps,
block_count,usbd_busy_count,transmit_fail_count,
sequence_gap_count,duplicate_or_reordered_count,
received_samples,expected_samples,missing_samples,
loss_rate,usb_topology,cable_id,app_mode,notes
```

#### Đạt khi

- parser unit test phát hiện được gap/duplicate/reorder nhân tạo;
- raw block log có sequence và sample counter;
- throughput và loss có source file;
- không dùng quan sát waveform để tuyên bố zero-loss.

### B6 — PC, GUI và decode latency

#### Instrumentation

```text
t_read_done
t_slot_enter
t_slot_exit
t_plot_start
t_plot_end
t_decode_start
t_decode_end
```

Tất cả dùng `perf_counter_ns()`.

#### Ma trận

| Buffer | Viewport | Analyzer |
|---:|---:|---|
| 100 k | 2 k | none |
| 5 M | 2 k | none |
| 5 M | 20 k | none |
| 5 M | 2 k | UART |
| 5 M | 2 k | UART+I2C+SPI |
| 5 M | 2 k | all detected/Data Table |

#### Output

```text
raw/b6_host_events.csv
raw/host_metrics.csv
processed/b6_host_summary.csv
figures/b6_latency_by_case.png
figures/b6_cpu_ram_by_case.png
figures/b6_gui_frame_interval.png
```

`b6_host_summary.csv`:

```text
session_id,case_id,buffer_samples,viewport_samples,analyzers,
n,worker_to_slot_p50_ms,worker_to_slot_p95_ms,
unpack_p50_ms,unpack_p95_ms,
plot_p50_ms,plot_p95_ms,
decode_p50_ms,decode_p95_ms,
host_visible_p50_ms,host_visible_p95_ms,
cpu_process_mean_percent,rss_peak_bytes,
qt_backlog_max,freeze_dropped_chunks,notes
```

#### Đạt khi

- chạy trên máy demo chính thức và ghi đủ cấu hình;
- có P50/P95/P99, không chỉ một lần đo;
- đo được chunk bỏ khi Freeze;
- ảnh PC feature dùng chính session đã có log.

### B7 — end-to-end latency

Không thể công bố edge vật lý → GUI tuyệt đối chỉ từ raw stream hiện tại.
Chọn một trong hai phương án:

1. **Đo từng tầng rồi cộng distribution**
   - input edge → DMA callback bằng reference instrument;
   - callback → host read bằng timestamp/sequence benchmark;
   - host read → plot bằng `perf_counter_ns()`.
2. **Đồng bộ hai chiều**
   - PC gửi sync command;
   - MCU timestamp và toggle GPIO;
   - log nhiều round-trip, dùng minimum RTT ước lượng offset;
   - frame mang timestamp MCU.

#### Output

```text
raw/b7_sync_roundtrips.csv
raw/b7_e2e_events.csv
processed/b7_latency_budget.csv
processed/b7_e2e_summary.csv
figures/b7_latency_budget.png
figures/b7_e2e_hist.png
```

`b7_latency_budget.csv`:

```text
session_id,stage,method,unit,n,min,p50,mean,std,p95,p99,max,
uncertainty,status,source_file,notes
```

Nếu không hoàn thành một trong hai phương án, chỉ ghi:

- GUI refresh interval;
- host-visible latency;
- estimated latency budget;

và để absolute end-to-end latency ở trạng thái chưa xác nhận.

## 8. Validation report

`validate_delivery.py` phải sinh
`processed/validation_report.json`, tối thiểu:

```json
{
  "schema_version": 1,
  "session_id": "20260719_190000_B1_S01",
  "manifest_valid": true,
  "hashes_valid": true,
  "raw_files_readable": true,
  "required_row_counts_met": true,
  "sequence_check_available": true,
  "missing_files": [],
  "failed_checks": [],
  "warnings": []
}
```

Không nhận session nếu:

- thiếu manifest/hash;
- file raw không đọc được;
- số lượng edge/transaction thấp hơn yêu cầu mà không giải thích;
- timestamp không có đơn vị;
- số summary không truy được về file raw;
- dữ liệu bất thường bị xóa thay vì gắn `status`.

## 9. Gói đồng nghiệp cần gửi lại

Nên gửi một ZIP duy nhất:

```text
LogicAnalyzer_Benchmark_YYYYMMDD.zip
├── DELIVERY_STATUS.md
├── requirements-lock.txt
├── benchmark-source/
├── sessions/
│   ├── B0_.../
│   ├── B1_.../
│   ├── B2_.../
│   ├── B3_.../
│   ├── B4_.../
│   ├── B5_.../
│   ├── B6_.../
│   └── B7_.../
└── SHA256SUMS.txt
```

`DELIVERY_STATUS.md` cần ghi:

- test nào PASS/FAIL/SKIPPED;
- firmware mode và hash;
- thiết bị tham chiếu;
- khác biệt so với checklist;
- lỗi gặp trong khi chạy;
- file nào dùng trực tiếp cho từng hình/bảng báo cáo.

Không chỉ gửi:

- một file Excel đã tính sẵn;
- ảnh waveform không có raw;
- binary không có source/hash;
- con số latency không định nghĩa t0/t1;
- kết luận “không mất mẫu” không có sequence log.

## 10. Mapping output để nhóm nhập vào báo cáo

| Output | Vị trí cập nhật |
|---|---|
| `pin_mapping.csv` | `tab:wiring`, `tab:channel_mapping`, `fig:input_schematic` |
| B1 summary/figures | `tab:skew_matrix`, mục channel skew |
| B2 summary | `tab:sample_rate_results` |
| B3 summary + screenshots | `tab:protocol_latency`, `fig:result_uart/i2c/spi` |
| B4 summary | `tab:dma_latency` |
| B5 summary | `tab:usb_results` |
| B6 summary + screenshot | `tab:pc_results`, `fig:result_pc_features` |
| B7 budget | `tab:latency_budget` |
| uncertainty của mọi test | `tab:uncertainty_budget` |
| ảnh setup | `fig:test_setup` |

Tên label chỉ giúp nhóm biết output nào sẽ được sử dụng ở đâu. Người chạy
benchmark không cần sửa file LaTeX; chỉ cần bảo đảm file bàn giao đúng tên,
đúng schema và truy ngược được về raw data.

## 11. Tiêu chí hoàn thành cuối cùng

Benchmark chỉ được xem là hoàn thành khi:

- setup có thể tái lập từ manifest và ảnh;
- continuity A0–A7 ↔ PA0–PA7 ↔ CH1–CH8 và hoán vị dây của session được
  xác nhận;
- ba firmware có source/ELF/hash;
- B0–B6 có trạng thái PASS/FAIL rõ ràng; B7 có thể SKIPPED nếu ghi đúng lý
  do không đồng bộ được clock;
- mỗi benchmark chính có ít nhất ba session độc lập, trừ khi mục tương ứng
  quy định khác;
- có raw/log, script phân tích, summary và hình;
- mọi latency có t0/t1 và đơn vị;
- có P50/P95/P99 và uncertainty;
- dropped sample được kiểm tra bằng sequence;
- kết quả dưới 1 µs có reference instrument phù hợp;
- các trường chưa đo được giữ rỗng/null và ghi lý do, không điền `0`;
- `validation_report.json` không có `failed_checks`;
- ZIP cuối có `DELIVERY_STATUS.md`, `SHA256SUMS.txt` và giải nén được;
- mọi số trong summary truy ngược được tới session và raw source cụ thể.
