import pytest
from autodetect_fast import profile_channels, detect_uart, detect_i2c, detect_spi
from analyzer.detector import ProtocolDetector

def test_i2c_no_false_spi_or_uart():
    """
    Tạo tín hiệu I2C thật trên CH0 (SCL) và CH1 (SDA) trên hệ thống 8 kênh.
    Các kênh còn lại (CH2..CH7) ở mức 0 (dead).
    Đảm bảo:
    - SCL (tần số cao) không bị nhận nhầm là UART.
    - Không bị nhận nhầm là SPI trên kênh dead.
    - I2C được nhận diện đúng.
    """
    n_samples = 1000
    raw = bytearray(n_samples)
    
    # Thiết lập SCL (CH0) và SDA (CH1)
    # I2C Idle: SCL=1, SDA=1
    for i in range(n_samples):
        raw[i] = 0b00000011 # CH0=1, CH1=1 (all others 0)

    # Start condition: SDA đi xuống khi SCL=1
    for i in range(10, 20):
        raw[i] = 0b00000001 # SCL=1, SDA=0

    # Một chuỗi SCL toggles (100kHz ở 1MHz sample rate -> chu kỳ 10 samples: 5 high, 5 low)
    # SDA thay đổi trạng thái khi SCL=0
    sda_val = 0
    for cycle in range(20):
        start_idx = 20 + cycle * 10
        # SCK = 0 (samples 0..4)
        if cycle % 3 == 0:
            sda_val = 1 - sda_val
        for i in range(start_idx, start_idx + 5):
            raw[i] = (sda_val << 1) | 0 # CH0=0, CH1=sda_val
        # SCK = 1 (samples 5..9)
        for i in range(start_idx + 5, start_idx + 10):
            raw[i] = (sda_val << 1) | 1 # CH0=1, CH1=sda_val

    # Stop condition: SDA đi lên khi SCL=1
    stop_start = 20 + 20 * 10
    for i in range(stop_start, stop_start + 10):
        raw[i] = 0b00000001 # SCL=1, SDA=0
    for i in range(stop_start + 10, stop_start + 20):
        raw[i] = 0b00000011 # SCL=1, SDA=1

    # Chạy autodetect
    profiles = profile_channels(bytes(raw), num_channels=8)
    
    # 1. Kiểm tra SCL không bị nhận nhầm là UART
    uart_res = detect_uart(profiles, sample_rate=1_000_000)
    if uart_res:
        # Nếu có phát hiện UART, nó không được phép nằm trên kênh SCL (CH0)
        uart_channels = [r['channel'] for r in uart_res]
        assert 0 not in uart_channels, f"False UART detection on SCL channel: {uart_res}"

    # 2. Kiểm tra SPI không bị phát hiện sai (vì các kênh CS khác đều có toggles == 0)
    spi_res = detect_spi(profiles, bytes(raw))
    assert spi_res is None, f"False SPI detection found: {spi_res}"

    # 3. Kiểm tra I2C được nhận diện thành công
    i2c_res = detect_i2c(profiles, bytes(raw))
    assert i2c_res is not None
    assert i2c_res['scl_ch'] == 0
    assert i2c_res['sda_ch'] == 1


def test_conflict_resolution_i2c_wins():
    """
    Test bộ giải quyết xung đột (conflict resolver) trong ProtocolDetector.
    Nếu có xung đột giữa một ứng viên I2C (confidence cao) và UART (confidence thấp hơn hoặc giả),
    I2C sẽ thắng.
    """
    n_samples = 1000
    raw = bytearray(n_samples)
    for i in range(n_samples):
        raw[i] = 0b00000011

    # Start condition
    for i in range(10, 20):
        raw[i] = 0b00000001

    # Chu kỳ SCL / SDA
    sda_val = 0
    for cycle in range(30):
        start_idx = 20 + cycle * 10
        if cycle % 4 == 0:
            sda_val = 1 - sda_val
        for i in range(start_idx, start_idx + 5):
            raw[i] = (sda_val << 1) | 0
        for i in range(start_idx + 5, start_idx + 10):
            raw[i] = (sda_val << 1) | 1

    # Stop condition
    stop_start = 20 + 30 * 10
    for i in range(stop_start, stop_start + 10):
        raw[i] = 0b00000001
    for i in range(stop_start + 10, stop_start + 20):
        raw[i] = 0b00000011

    # Khởi tạo ProtocolDetector và chạy detect_all
    detector = ProtocolDetector(sample_rate=1_000_000, num_channels=8)
    candidates = detector.detect_all(bytes(raw))

    # I2C phải thắng và được chọn, không bị đè bởi UART giả lập
    protocols = [c.protocol for c in candidates]
    assert "I2C" in protocols
    assert "UART" not in protocols or all(c.channels.get('TX') != 0 for c in candidates if c.protocol == 'UART')
