# TODO hoàn thiện báo cáo Logic Analyzer

> File này chỉ theo dõi các việc còn lại của báo cáo. Toàn bộ công việc đo,
> schema dữ liệu, output và tiêu chí bàn giao benchmark đã được tách sang
> [`benchmark.md`](benchmark.md). Hãy gửi **chỉ file đó** cho đồng nghiệp
> đang giữ sản phẩm.

## 1. Placeholder xử lý sau

Các placeholder chưa chặn việc chuẩn bị benchmark và được giữ lại để nhóm
bổ sung khi có ảnh gốc:

| ID | Vị trí báo cáo | Nội dung cần bổ sung | File mong đợi |
|---|---|---|---|
| RPT-01 | Chương 2, `fig:input_schematic` | Sơ đồ nguyên lý/continuity tầng đầu vào | `input_frontend_schematic.png` hoặc PDF/SVG |
| RPT-02 | Chương 3, `fig:enclosure_packaging` | Ảnh vỏ sản phẩm hoàn thiện | `enclosure_front.jpg`, `enclosure_back.jpg` |
| RPT-03 | Chương 4, `fig:test_setup` | Setup ba board và thiết bị tham chiếu | `setup_overview.jpg`, `setup_annotated.png` |
| RPT-04 | Chương 4, `fig:result_uart` | Waveform và Data Table UART | `uart_waveform.png`, `uart_decode.csv` |
| RPT-05 | Chương 4, `fig:result_i2c` | I2C write/read địa chỉ `0x40` | `i2c_waveform.png`, `i2c_decode.csv` |
| RPT-06 | Chương 4, `fig:result_spi` | SPI mode 0: CS/SCK/MOSI/MISO | `spi_waveform.png`, `spi_decode.csv` |
| RPT-07 | Chương 4, `fig:result_pc_features` | Data Table, search, trigger, hover và export | `pc_features.png` hoặc 2–3 ảnh rõ từng chức năng |

- [ ] Thay placeholder bằng ảnh có độ phân giải đủ cho bản in.
- [ ] Giữ ảnh gốc và ghi nguồn/thời điểm chụp.
- [ ] Kiểm tra caption giải thích được nội dung, không chỉ lặp tên hình.
- [ ] Kiểm tra mọi hình đều được dẫn chiếu trong phần văn bản.

## 2. Việc cần làm trong lúc chờ benchmark

- [ ] Hoàn thiện sơ đồ nguyên lý/continuity của A0–A7 → 200 Ω →
  74HC245N → PA0–PA7.
- [ ] Chốt mapping cố định A0–A7 ↔ PA0–PA7 ↔ CH1–CH8; mapping
  UART/I2C/SPI thay đổi theo session và không cần cố định.
- [ ] Xác nhận VCC, DIR, `/OE`, chiều A/B của 74HC245N và dải điện áp đã
  thử an toàn.
- [ ] Khóa dependency của ứng dụng PC bằng `requirements.txt`.
- [ ] Chạy lại pytest và integration test GUI trên môi trường demo chính thức.
- [ ] Xác nhận runtime Live cho trigger, hover, decode, Data Table, search,
  Freeze và export.
- [ ] Không mô tả CAN/OneWire hoặc các extension “coming soon” là tính năng
  hoàn chỉnh.

## 3. Sau khi nhận gói benchmark

Nguồn yêu cầu duy nhất: [`benchmark.md`](benchmark.md).

- [ ] Kiểm tra cấu trúc ZIP và `SHA256SUMS.txt`.
- [ ] Mở `DELIVERY_STATUS.md` và ghi nhận PASS/FAIL/SKIPPED của B0–B7.
- [ ] Kiểm tra `validation_report.json` của từng session.
- [ ] Kiểm tra hash source/ELF và mở ngẫu nhiên raw/log.
- [ ] Chạy lại script phân tích từ raw data.
- [ ] Điền các bảng Chương 4 từ file summary, không chép tay từ ảnh.
- [ ] Gắn rõ nhãn **đã đo**, **suy ra từ cấu hình** hoặc **chưa xác nhận**.
- [ ] Cập nhật Tóm tắt, Chương 4 và Kết luận bằng số liệu đã xác minh.
- [ ] Giữ lại kết quả thất bại, timeout và giới hạn đo trong báo cáo.
- [ ] Build PDF hai lần và kiểm tra reference/citation.
- [ ] Rà toàn bộ “PLACEHOLDER”, “Chờ đo” và “Chưa xác nhận”.

## 4. Tiêu chí đóng báo cáo

- [ ] Mỗi số liệu benchmark truy được tới session và raw source cụ thể.
- [ ] Mọi latency có định nghĩa \(t_0/t_1\), đơn vị và uncertainty.
- [ ] Kết luận zero-loss chỉ xuất hiện khi có sequence/sample counter.
- [ ] Kết quả dưới 1 µs có thiết bị tham chiếu phù hợp.
- [ ] Không còn placeholder ngoài mục được chủ động hoãn.
- [ ] PDF cuối build sạch và được rà trực quan từng trang.
