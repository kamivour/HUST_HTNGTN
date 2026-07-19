import sys
sys.path.append('.')
from analyzer import AnalyzerService

# Đọc file capture mới nhất
with open('debug_capture.raw', 'rb') as f:
    raw = f.read()

print(f"Loaded new capture: {len(raw)} samples")

# Chạy auto-detect và giải mã
service = AnalyzerService(sample_rate=1_000_000, num_channels=8)
results = service.autodetect_and_decode(raw)

print(f"\nAuto-detected and decoded {len(results)} protocols:")
for idx, result in enumerate(results):
    print(f"\n--- Protocol {idx+1}: {result.protocol} ---")
    print(f"Config: {result.config}")
    print(f"Stats: {result.stats}")
    print(f"Total frames: {len(result.frames)}")
    print(f"Total annotations: {len(result.annotations)}")
    
    # In ra 15 frame đầu tiên
    print("First few decoded frames:")
    for f_idx, frame in enumerate(result.frames[:15]):
        data_hex = ""
        if result.protocol == "UART" and "byte" in frame.fields:
            data_hex = f"0x{frame.fields['byte']:02X} ('{frame.fields.get('ascii', '.')}')"
        elif result.protocol == "SPI":
            mosi_bytes = frame.fields.get("mosi_bytes", [])
            miso_bytes = frame.fields.get("miso_bytes", [])
            data_hex = f"MOSI: " + " ".join([f"0x{b:02X}" for b in mosi_bytes])
            data_hex += " | MISO: " + " ".join([f"0x{b:02X}" for b in miso_bytes])
        elif result.protocol == "I2C":
            byte_list = frame.fields.get("bytes", [])
            if byte_list:
                addr_byte = byte_list[0]
                addr = addr_byte >> 1
                is_read = bool(addr_byte & 1)
                rw_str = "Read" if is_read else "Write"
                payload = byte_list[1:]
                payload_str = " ".join([f"0x{b:02X}" for b in payload])
                data_hex = f"Addr: 0x{addr:02X} ({rw_str}) | Data: {payload_str}"
            else:
                data_hex = "Empty I2C Frame"
        
        print(f"  Frame {f_idx+1} at {frame.start_sample}-{frame.end_sample}: {frame.summary} -> {data_hex}")
