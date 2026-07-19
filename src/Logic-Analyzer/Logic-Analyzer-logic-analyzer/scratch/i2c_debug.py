import sys
sys.path.append('.')
from analyzer import AnalyzerService

with open('debug_capture.raw', 'rb') as f:
    raw = f.read()

service = AnalyzerService(sample_rate=1_000_000, num_channels=8)
results = service.autodetect_and_decode(raw)

for idx, result in enumerate(results):
    if result.protocol == "I2C":
        print(f"\n--- I2C Frame Debug ---")
        for f_idx, frame in enumerate(result.frames[:5]):
            print(f"Frame {f_idx+1} fields: {frame.fields}")
            print(f"Summary: {frame.summary}")
