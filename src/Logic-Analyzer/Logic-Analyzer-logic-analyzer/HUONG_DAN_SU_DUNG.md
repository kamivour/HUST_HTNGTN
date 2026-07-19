# HƯỚNG DẪN SỬ DỤNG PHẦN MỀM TKN LOGIC ANALYZER

Tài liệu hướng dẫn chi tiết từ lúc khởi động, vận hành giao diện đến phân tích giao thức truyền thông bằng **TKN Logic Analyzer**.

---

## 1. Chuẩn Bị & Khởi Động

### Bước 1: Khởi động môi trường và chạy App
Mở Terminal tại thư mục `src/Logic-Analyzer/Logic-Analyzer-logic-analyzer` và chạy:
```bash
# Nếu dùng virtual environment (khuyến nghị)
source .venv/bin/activate
python main.py

# Nếu chạy trực tiếp bằng python hệ thống
python3 main.py
```
*Giao diện phần mềm sẽ tự động căn chỉnh kích thước tối ưu (90% màn hình laptop của bạn, tối thiểu 800x560px) để không bị tràn khung.*

---

## 2. Giao Diện & Thao Tác Waveform cơ bản

Giao diện chia làm 3 phần chính:
1. **Thanh công cụ Toolbar (Phía trên)**: Điều khiển USB Serial, Tải file dữ liệu mẫu, Nút kích hoạt Decode, Đo đạc nhanh, Xuất dữ liệu.
2. **Khung hiển thị sóng Waveform (Bên trái)**: Hiển thị tín hiệu logic 8 kênh (CH1 - CH8).
3. **Bảng điều khiển Settings Panel (Bên phải)**: Ẩn/hiện kênh, cấu hình bộ kích hoạt (Trigger), bật/tắt Đo đạc (Measurement), lưu/quản lý Marker thời gian, cài đặt Live Auto-Detect và đổi Theme màu sắc.

### Thao tác trực tiếp trên Waveform:
- **Di chuyển ngang (Pan)**: Nhấp giữ chuột trái vào đồ thị và kéo qua trái/phải.
- **Phóng to/Thu nhỏ (Zoom)**: Cuộn bánh xe chuột (Scroll wheel) hoặc dùng các phím tắt `+` (phóng to), `-` (thu nhỏ).
- **Xem thông số thời gian**: Trục X và marker tự chọn đơn vị µs, ms hoặc s.
- **Đo nhanh khi rê chuột**: Đưa chuột lên một kênh để xem pulse width; nếu có đủ cạnh, status bar hiển thị thêm period, frequency và duty cycle.

---

## 3. Các Tính Năng Phân Tích Cơ Bản

### ① Ẩn / Hiện Kênh (Digital Channels)
- Tại góc phải trên cùng (phần **Display**), tích/bỏ tích các ô từ **CH1** đến **CH8** để ẩn hoặc hiện sóng kênh tương ứng giúp màn hình gọn hơn.

### ② Đo đạc tự động (Measurements)
1. Tại phần **② MEASUREMENTS**, chọn Kênh (ví dụ: `CH1`).
2. Chọn Thông số cần đo:
   - `Frequency (Hz)`: Tần số xung.
   - `Period`: Chu kỳ xung với đơn vị tự chọn.
   - `Duty Cycle (%)`: Hệ số chu kỳ.
   - `PW High` / `PW Low`: Thời gian mức cao / mức thấp.
3. Bấm `Add` ➔ Thông số đo thời gian thực sẽ hiển thị tại bảng phía dưới. Bấm chọn hàng và bấm `Delete` để xóa thông số đo.

### ③ Thước đo thời gian (Timing Marker)
Dùng để đo khoảng cách thời gian giữa hai sự kiện (ví dụ: khoảng cách giữa 2 sườn xung):
1. Bấm phím tắt `+` trên bàn phím (hoặc bấm nút `⊕ Add Marker (+)` ở bảng phải) ➔ Một đường thẳng đứng màu vàng (M1) sẽ xuất hiện tại vị trí con trỏ chuột.
2. Di chuyển chuột đến vị trí thứ hai, bấm `+` lần nữa ➔ Đường thẳng đứng thứ hai (M2) xuất hiện.
3. Nhìn vào ô **Δt** màu vàng ở bảng điều khiển bên phải ➔ Khoảng thời gian giữa hai điểm sẽ hiển thị bằng µs, ms hoặc s.
4. Bấm `✕ Clear Markers` để reset thước đo.

### Đo timing bằng Hover

1. Dừng kéo/pan và rê chuột lên waveform của kênh cần đo.
2. Đọc pulse width trên nhãn nổi và status bar.
3. Nếu tìm thấy chu kỳ kế tiếp trong cửa sổ ±50 ms, app hiển thị thêm period, frequency và duty cycle.
4. Với xung dài hơn cửa sổ đo, dùng hai Timing Marker để có kết quả đầy đủ.

### ④ Tạo và Quản lý vùng chọn (Range Mode)
1. Bấm nút `📏 Range` trên Toolbar ➔ Chuyển sang chế độ khoanh vùng.
2. Nhấp giữ chuột trái trên đồ thị và kéo từ điểm đầu đến điểm cuối vùng bạn quan tâm ➔ Thả chuột để lưu vùng chọn.
3. Bấm chọn vùng trong danh sách để zoom nhanh vào vùng đó, hoặc bấm `✕ Clear` trên toolbar để xóa.

---

## 4. Kết Nối Thiết Bị USB Serial ( STM32 )

Nếu có phần cứng USB CDC cắm vào máy tính:
1. Nhìn lên Toolbar, bấm nút quét cổng `↺`.
2. Chọn cổng giao tiếp từ danh sách thả xuống (Ví dụ: `COM3` trên Windows hoặc `/dev/ttyACM0` trên Linux).
3. Bấm **Connect** ➔ Phần cứng bắt đầu đổ dữ liệu nhị phân về máy tính với tốc độ 30 FPS.
4. Tích chọn **Looping** ở bảng phải để liên tục vẽ lại dữ liệu mới nhất.

---

## 5. Giải Mã Giao Thức (Protocol Decoding)

Đây là tính năng cốt lõi hỗ trợ 4 giao thức phổ biến: **UART, I2C, SPI, I2S**.

### Cách 1: Tự Động Nhận Diện (Auto-Detect & Decode) - *Khuyên dùng*
1. Có dữ liệu sóng trên màn hình (dữ liệu demo hoặc dữ liệu thực tế từ USB).
2. Bấm nút `🔍 Auto-Detect` trên Toolbar.
3. Thuật toán thông minh sẽ tự động phân tích tần số xung, số lượng đường truyền và đưa ra dự đoán chính xác nhất.
4. **Kết quả**: Các nhãn giải mã (ví dụ: giá trị byte dạng Hex `0x55`, bit Start, Stop, ACK/NACK) sẽ hiển thị đè trực tiếp lên sườn sóng tương ứng.

### Cách 2: Tự Động Nhận Diện Thời Gian Thực (Live Auto-Detect)
1. Đảm bảo đã kết nối cổng USB (nút Connect chuyển sang màu xanh).
2. Cuộn xuống phần **⑤ REAL-TIME** ở bảng bên phải.
3. Tích chọn **Enabled**.
4. Thiết lập **Interval** (mặc định 500 ms) ➔ Cứ mỗi 0.5 giây, app sẽ tự lấy dữ liệu luồng USB để tự động decode và vẽ kết quả lên màn hình mà không cần bạn phải bấm nút thủ công.

### Cách 3: Giải Mã Thủ Công (Manual Decode)
Nếu muốn tự cấu hình chính xác theo sơ đồ phần cứng của bạn:
1. Bấm nút `⚙️ Manual Decode` trên Toolbar.
2. Một hộp thoại hiện ra, hãy chọn giao thức bạn muốn giải mã:
   - **UART**: Map chân `TX`, chọn Baud rate (ví dụ `115200`), Parity, Stop bit.
   - **I2C**: Map chân `SCL` và `SDA`.
   - **SPI**: Map chân `CS`, `SCK`, `MOSI`, `MISO`. Chọn Mode SPI (0, 1, 2, 3).
   - **I2S**: Map chân `SCK` (Serial Clock), `WS` (Word Select), `SD` (Serial Data).
3. Bấm **Decode** ➔ Kết quả giải mã sẽ lập tức hiển thị.

---

## 6. Kích Hoạt Bộ Kích Mềm (Soft Trigger / Find & Pan)

Bộ kích hoạt mềm giúp tìm và nhảy tới vị trí chứa chuỗi tín hiệu (pattern) mong muốn trên 8 kênh đồng thời:
1. Nhìn xuống mục **Soft Trigger** ở bảng điều khiển bên phải.
2. Chọn điều kiện tìm kiếm cho từng kênh (từ CH1 đến CH8):
   - `X`: Bỏ qua (không xét kênh này).
   - `1` / `0`: Tín hiệu ở mức cao / mức thấp.
   - `↑`: Sườn lên (0 lên 1).
   - `↓`: Sườn xuống (1 xuống 0).
   - `↕`: Sườn thay đổi trạng thái (bất kỳ).
3. Bấm **Find & Pan** ➔ Đồ thị sẽ tự động tìm kiếm vị trí khớp đầu tiên và pan khung nhìn đến điểm đó (căn lề có 10% pre-trigger). Một đường nét đứt màu cam sẽ đánh dấu thời điểm trigger.
4. Bấm **Clear** để xoá bộ lọc trigger và ẩn đường kẻ đánh dấu.
*Lưu ý: Đây là trigger phần mềm (Soft Trigger), chạy trên dữ liệu đã thu thập được từ thiết bị.*

---

## 7. Xuất Dữ Liệu Giải Mã & Sóng Thô (Export)

Sau khi thu mẫu, bạn có thể xuất dữ liệu bằng cách bấm nút `💾 Export` trên Toolbar. Một menu lựa chọn sẽ xuất hiện:
1. **Export Decoded Data (CSV/JSON)**: Lưu kết quả phân tích giao thức (chữ, byte, mã lỗi, start, stop...). Phù hợp để làm báo cáo, nạp Excel.
2. **Export Raw Waveform (VCD)**: Xuất toàn bộ dạng sóng thô sang định dạng **Value Change Dump (.vcd)** tiêu chuẩn. Bạn có thể mở file này bằng các phần mềm xem sóng chuyên nghiệp như **GTKWave**.
3. **Export Raw Waveform (CSV)**: Xuất trạng thái logic thô của 8 kênh theo từng micro giây (mẫu thô).

---

## 8. Tùy Biến Giao Diện (Theme)

Nếu màn hình quá chói hoặc khó nhìn trong tối:
- Cuộn xuống mục cuối cùng ở bảng bên phải (**⑤ APPEARANCE**).
- Chọn một trong các theme màu sắc được cấu hình sẵn:
  - `🌑 Dark`: Giao diện tối chuyên nghiệp (mặc định).
  - `☀️ Light`: Giao diện sáng rõ ràng.
  - `🌊 Ocean`: Xanh đại dương mát mắt.
  - `🌲 Forest`: Xanh lá cây tự nhiên.
  - `🌅 Sunset`: Màu hoàng hôn ấm áp.
  - `👾 Hacker`: Phong cách ma trận đen-xanh lá.

---

## 9. Giới Hạn Đo Đạc & Giải Mã Tin Cậy (Sample Rate 1MHz)

Vì phần cứng STM32 thu mẫu cố định ở tần số **1MHz** (1 mẫu mỗi micro-giây), hệ thống có các giới hạn vật lý theo định lý Nyquist-Shannon:
- **Tần số tối đa đo được**: 500 kHz (Nyquist limit).
- **Giới hạn giải mã tin cậy (Cần tối thiểu 4 - 8 mẫu trên mỗi bit/clock để tránh nhiễu và jitter)**:
  1. **UART**: Tốc độ Baud $\le 115200$ bps (khoảng 8.7 mẫu/bit). Các tốc độ cao hơn (như 921600 hay 1.84M) sẽ không thể giải mã chính xác do số mẫu trên bit $\le 1$.
  2. **I2C**: Tần số SCL $\le 100$ kHz (Standard Mode, cho 5 mẫu mỗi pha clock). Giải mã Fast Mode 400kHz không đảm bảo tin cậy.
  3. **SPI**: Tần số SCK $\le 100$ kHz để bắt được sườn clock và sample dữ liệu chính xác.
  4. **I2S**: WS (sampling rate) $\le 10$ kHz, SCK $\le 640$ kHz. Không hỗ trợ âm thanh chất lượng cao chuẩn CD 44.1kHz trực tiếp.

---

## 10. Đóng Gói Ứng Dụng Thành File `.exe` (PyInstaller)

Để biên dịch và đóng gói ứng dụng host thành một file chạy duy nhất không cần cài đặt Python trên Windows/Linux:
1. Cài đặt thư viện PyInstaller:
   ```bash
   pip install pyinstaller
   ```
2. Chạy lệnh đóng gói (khuyến nghị chạy tại thư mục `TKN-main`):
   ```bash
   pyinstaller --onefile --noconsole --name="TKN_Logic_Analyzer" main.py
   ```
3. File thực thi độc lập sẽ được tạo ra tại thư mục `dist/TKN_Logic_Analyzer.exe` (trên Windows) hoặc `dist/TKN_Logic_Analyzer` (trên Linux).
