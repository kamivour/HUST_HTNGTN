# ProgressionReport1

| **Thành viên** | **Nhiệm vụ** | **Chi tiết** |
| --- | --- | --- |
| **Trần Trung Hiếu** | Phần cứng | Phát triển Firmware STM32, thiết lập bộ điều khiển DMA, lấy mẫu trực tiếp từ Port IDR. |
| **Nguyễn Lê Việt Anh** | Thuật toán | Phát triển Protocol Decoder (UART, I2C, SPI), thuật toán Auto-detect giao thức. |
| **Vũ Ngọc Tuấn** | Đồ họa/UI | Xây dựng ứng dụng PyQt5, render Waveform thời gian thực, xử lý sự kiện Zoom/Pan. |
| **Đặng Nhật Minh** | Cầu nối | Giao tiếp Serial Bridge, công cụ đo thời gian (Markers), đánh giá hệ thống |

# Lý thuyết

- Logic Analyzer là gì?
    
    Là thiết bị chuyên dụng dùng để thu thập và hiển thị đồng thời nhiều tín hiệu số, giúp quan sát trạng thái logic (0/1) theo thời gian với độ phân giải cao.
    
    Khác với Oscilloscope tập trung vào dạng sóng analog, LA tập trung vào quan hệ **timing** và **giải mã giao thức** (I2C, SPI, UART).
    
- Nguyên lý hoạt động
    
    Sử dụng cơ chế lấy mẫu dựa trên xung Clock (Sampling). Giá trị điện áp tại các chân đầu vào được đo tại mỗi cạnh đồng hồ và ghi giá trị vào bộ nhớ đệm (Buffer).
    
    Để đảm bảo khôi phục được tín hiệu số, tần số lấy mẫu (fs) phải thỏa mãn định lý Nyquist cơ bản: **fs ≥ 2 × fmax**
    
- Yêu cầu chức năng
    - Số kênh thu thập: 8 kênh độc lập
    - Tốc độ lấy mẫu: 1MSa/s (1MHz)
    - Giao thức phân tích: UART, I2C, SPI
    - Giao tiếp máy tính: USB CDC (COM Port)
- Yêu cầu phi chức năng
    - Độ ổn định: Truyền dữ liệu liên tục không bị mất gói trong quá trình đo
    - Phần mềm PC: Giao diện trực quan, vẽ đồ thị dạng sóng (waveform)
    - Bộ đệm phần cứng: Đủ lớn để hấp thụ sai số độ trễ truyền tải của chuẩn USB
- Tìm hiểu thị trường
    
    *Thông qua quá trình nghiên cứu thị trường (trên các sàn TMĐT), nhóm có tìm được một vài MCU có thể tiếp cận được, cụ thể chi tiết như trong bảng dưới đây:*
    
    | **Vi điều khiển** | **Xung nhịp** | **Giao tiếp PC** | **Giá tham khảo** | **Đánh giá mức độ phù hợp** |
    | --- | --- | --- | --- | --- |
    | **Arduino Nano**
     (ATmega328P) | 16 MHz | UART qua IC CH340 | ~70.000đ | **Không đạt:** Xung nhịp quá thấp để lấy mẫu 1MHz cho 8 kênh. |
    | **ESP32 DevKit**
     (WROOM-32) | 240 MHz | UART qua IC CP2102 | ~110.000đ | **Cân nhắc:** Xử lý cực nhanh nhưng dư thừa Wifi/BT, không có Native USB. |
    | **Pi Pico**
     (RP2040) | 133 MHz | Native USB 2.0 | ~130.000đ | **Khá tốt:** Hỗ trợ khối PIO mạnh mẽ |
    | **STM32 Bluepill**
     (STM32F103C8T6) | 72 MHz | Native USB 2.0 | ~75.000đ | Tốc độ xử lí ổn định, giá rẻ, hỗ trợ Native USB |
- Các thông số cần đánh giá
    - Sampling Rate
    - Timing Accuracy
    - Record Depth
    - Bandwidth USB
    - Input Levels
    - Signal Integrity
    - Protocol Decode
- Kiến trúc hệ thống (sơ đồ)
- Một số các giao thức cơ bản và cách giải mã
    - UART
    - I2C
    - SPI

# Tiến độ hiện tại

- Thiết kế phần cứng
    - **Cấu hình Clock**: Hệ thống 72MHz, USB 48MHz (Prescaler /1.5).
    - **Input GPIO**: PA0-PA7 thiết lập Input Pull-down để tránh nhiễu khi không cắm dây.
    - **Timer 2**: PSC=0, ARR=71 tạo nhịp lấy mẫu 1MHz.
    - **USB Circuit**: PA12 giả lập rút/cắm bằng phần mềm để Windows nhận dạng lại thiết bị.
- Hình ảnh sản phẩm phần cứng thực tế
- Phần mềm hiển thị
    - Sử dụng PyQT5
    - Tích hợp thư viện ibsigrokdecode tận dụng thư viện giải mã tín hiệu
    - Latency (chưa có thông số cụ thể)
    - Giao diện thực tế
        - Các chức năng chính