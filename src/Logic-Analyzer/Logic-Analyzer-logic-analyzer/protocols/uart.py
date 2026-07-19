"""
protocols/uart.py — UART Decoder

Xử lý:
- Baud rate: 300 - 10M bps
- Data bits: 5, 6, 7, 8
- Parity: None, Odd, Even
- Stop bits: 1, 1.5, 2
- Idle high, start bit = 0
- Framing error detection
- Back-to-back frames
- Jitter ± vài sample

Thuật toán:
1. Tìm falling edge ứng viên start (1→0)
2. Xác nhận bằng sample tại 0.5 bit
3. Sample data tại 1.5, 2.5, ... bit
4. Check parity (nếu có)
5. Check stop bit (phải = 1)
6. Emit annotation: START, DATA (hex + ASCII), STOP, ERR
"""

import math
import logging
from typing import List, Tuple, Optional
from protocols.abstract import ProtocolDecoder

logger = logging.getLogger("uart_decoder")
from analyzer.models import DecodeResult, Annotation, Frame
from analyzer.timing import (
    extract_channel, get_sample, find_falling_edges,
    sample_at_bit_center, clamp_sample_idx, measure_pulse_widths
)


class UARTDecoder(ProtocolDecoder):
    """UART decoder với hỗ trợ baud rate, parity, stop bits."""

    protocol_name = "UART"

    @classmethod
    def default_config(cls):
        return {
            'channel': 0,
            'baud_rate': 115200,
            'data_bits': 8,
            'parity': 'none',  # none, odd, even
            'stop_bits': 1,
            'invert': False,
        }

    @classmethod
    def required_channels(cls):
        return ['TX']

    def __init__(self, sample_rate: int = 1_000_000, **config):
        super().__init__(sample_rate, **config)
        self.channel = self.config.get('channel', 0)
        self.baud_rate = self.config.get('baud_rate', 115200)
        self.data_bits = self.config.get('data_bits', 8)
        self.parity = self.config.get('parity', 'none')
        self.stop_bits = self.config.get('stop_bits', 1)
        self.invert = self.config.get('invert', False)
        self.ticks_per_bit = sample_rate / self.baud_rate

    def _get_sample(self, raw_bytes: bytes, idx: int) -> int:
        """Lấy mẫu tại vị trí idx, đảo bit nếu self.invert=True."""
        val = get_sample(raw_bytes, idx, self.channel)
        return val ^ 1 if self.invert else val

    def decode(self, raw_bytes: bytes) -> DecodeResult:
        """Giải mã UART từ raw bytes."""
        annotations: List[Annotation] = []
        frames: List[Frame] = []
        warnings: List[str] = []
        stats = {'bytes_decoded': 0, 'errors': 0, 'frames': 0}

        if not raw_bytes or len(raw_bytes) < 10:
            return DecodeResult(
                protocol=self.protocol_name,
                config=self.config,
                annotations=annotations,
                frames=frames,
                stats=stats,
                warnings=['Dữ liệu quá ngắn']
            )

        # ── THUẬT TOÁN DÒ ĐỘ RỘNG BIT TỐI ƯU (AUTOTUNE SWEEP) ──
        nominal_ticks = self.sample_rate / self.baud_rate
        self.ticks_per_bit = nominal_ticks
        
        # Khi invert, tín hiệu idle LOW, start bit là rising edge (0→1)
        # Khi bình thường, idle HIGH, start bit là falling edge (1→0)
        if self.invert:
            from analyzer.timing import find_rising_edges
            falling_edges = find_rising_edges(raw_bytes, self.channel)
        else:
            falling_edges = find_falling_edges(raw_bytes, self.channel)
        if falling_edges:
            best_ticks = nominal_ticks
            max_valid_frames = -1
            
            # Tính khoảng sweep dựa trên baud rate đã cấu hình ± 15%
            # thay vì hard-code 6.0–14.0 (chỉ đúng cho ~115200 baud)
            sweep_min = max(2.0, nominal_ticks * 0.85)
            sweep_max = min(nominal_ticks * 1.15, len(raw_bytes) / 10)
            sweep_step = max(0.1, (sweep_max - sweep_min) / 80)  # ~80 bước quét
            
            sweep_values = []
            t = sweep_min
            while t <= sweep_max:
                sweep_values.append(round(t, 2))
                t += sweep_step
            
            for t in sweep_values:
                valid_frames = 0
                for start_idx in falling_edges:
                    # Kiểm tra nhanh: data_bits=8, parity=none/odd/even, stop_bits=1
                    frame_bits = 1 + self.data_bits + (1 if self.parity != 'none' else 0)
                    
                    # Xác nhận start bit tại 0.5 bit
                    confirm_idx = int(round(start_idx + 0.5 * t))
                    if confirm_idx >= len(raw_bytes) or self._get_sample(raw_bytes, confirm_idx) != 0:
                        continue
                        
                    # Xác nhận stop bit tại tâm stop bit
                    stop_idx = int(round(start_idx + (frame_bits + 0.5) * t))
                    if stop_idx < len(raw_bytes) and self._get_sample(raw_bytes, stop_idx) == 1:
                        valid_frames += 1
                        
                if valid_frames > max_valid_frames:
                    max_valid_frames = valid_frames
                    best_ticks = t
            
            # Chỉ áp dụng nếu tìm thấy ít nhất 1 frame hợp lệ
            if max_valid_frames > 0:
                self.ticks_per_bit = best_ticks
                actual_baud = self.sample_rate / best_ticks
                logger.info(f"[UART DECODER] Channel CH{self.channel+1} Autotune: Best ticks_per_bit = {best_ticks:.2f} "
                            f"(Actual Baud: {actual_baud:.1f} Hz) - decoded {max_valid_frames} frames")

        # Tìm tất cả edge ứng viên start bit
        if self.invert:
            from analyzer.timing import find_rising_edges
            falling_edges = find_rising_edges(raw_bytes, self.channel)
        else:
            falling_edges = find_falling_edges(raw_bytes, self.channel)

        last_frame_end = -1

        for start_idx in falling_edges:
            # Ngăn ngừa giải mã chồng chéo (overlapping frames)
            # Nếu sườn xuống này nằm bên trong frame đang giải mã trước đó, bỏ qua nó!
            if start_idx < last_frame_end:
                continue

            # Bỏ qua nếu start_idx quá gần cuối buffer
            frame_bits = 1 + self.data_bits
            if self.parity != 'none':
                frame_bits += 1
            frame_bits += self.stop_bits
            frame_samples = int(frame_bits * self.ticks_per_bit)

            if start_idx + frame_samples > len(raw_bytes):
                warnings.append(f"Frame bị cắt @ sample {start_idx}")
                continue

            # Xác nhận start bit tại 0.5 bit
            confirm_sample = int(round(start_idx + 0.5 * self.ticks_per_bit))
            confirm_sample = clamp_sample_idx(confirm_sample, len(raw_bytes))

            if self._get_sample(raw_bytes, confirm_sample) != 0:
                continue  # Không phải start bit thực

            # Đây là start bit thực, đánh dấu điểm kết thúc dự kiến của frame
            # để bỏ qua các sườn lật dữ liệu bên trong frame này
            last_frame_end = start_idx + frame_samples

            # Decode frame
            frame_start = start_idx
            frame_annotations: List[Annotation] = []

            # ── CLOCK DATA RECOVERY (CDR): Tự động căn chỉnh pha lấy mẫu cho frame này ──
            # Tìm các sườn lật thực tế trong phạm vi của frame để tính sai lệch pha
            phase_errors = []
            frame_len = int(frame_bits * self.ticks_per_bit)
            
            # Quét tìm edges trong raw_bytes của frame hiện tại
            prev_val = self._get_sample(raw_bytes, start_idx)
            for offset in range(1, frame_len):
                idx = start_idx + offset
                if idx >= len(raw_bytes):
                    break
                curr_val = self._get_sample(raw_bytes, idx)
                if curr_val != prev_val:
                    # Đây là một sườn lật thực tế ở sample `idx`
                    # Tính khoảng cách lý thuyết gần nhất (số chu kỳ bit nguyên)
                    theoretical_bit_idx = round(offset / self.ticks_per_bit)
                    if 0 < theoretical_bit_idx < frame_bits:
                        theoretical_idx = start_idx + theoretical_bit_idx * self.ticks_per_bit
                        phase_err = idx - theoretical_idx
                        # Chỉ lấy các sườn lật có sai số hợp lý (nhỏ hơn 0.5 bit) để tránh nhiễu
                        if abs(phase_err) < 0.4 * self.ticks_per_bit:
                            phase_errors.append(phase_err)
                    prev_val = curr_val
            
            # Tính sai số pha trung bình cho frame này (mặc định = 0.0 nếu không có sườn lật)
            avg_phase_err = sum(phase_errors) / len(phase_errors) if phase_errors else 0.0

            # START bit annotation
            start_end = int(round(start_idx + self.ticks_per_bit + avg_phase_err))
            frame_annotations.append(Annotation(
                start_sample=start_idx,
                end_sample=start_end,
                text="START",
                row="control",
                kind="start",
                severity="info",
                channel=self.channel,
            ))

            # Data bits
            data_value = 0
            for bit_idx in range(self.data_bits):
                # Áp dụng hiệu chỉnh pha CDR (avg_phase_err) vào điểm lấy mẫu
                bit_sample_idx = int(round(start_idx + (bit_idx + 1.5) * self.ticks_per_bit + avg_phase_err))
                bit_sample_idx = clamp_sample_idx(bit_sample_idx, len(raw_bytes))
                bit_sample = self._get_sample(raw_bytes, bit_sample_idx)
                data_value |= (bit_sample << bit_idx)

            data_start = int(round(start_idx + self.ticks_per_bit + avg_phase_err))
            data_end = int(round(start_idx + (self.data_bits + 1) * self.ticks_per_bit + avg_phase_err))
            data_end = min(data_end, len(raw_bytes))

            # ASCII helper
            ascii_char = chr(data_value) if 32 <= data_value <= 126 else '?'
            data_hex = f"0x{data_value:02X}"
            data_text = f"{data_hex} '{ascii_char}'"

            frame_annotations.append(Annotation(
                start_sample=data_start,
                end_sample=data_end,
                text=data_text,
                row="data",
                kind="byte",
                severity="info",
                channel=self.channel,
                fields={'byte': data_value, 'ascii': ascii_char}
            ))

            # Parity bit (nếu có)
            parity_bit_idx = self.data_bits + 1
            if self.parity != 'none':
                parity_sample_idx = int(round(start_idx + (parity_bit_idx + 0.5) * self.ticks_per_bit + avg_phase_err))
                parity_sample_idx = clamp_sample_idx(parity_sample_idx, len(raw_bytes))
                parity_sample = get_sample(raw_bytes, parity_sample_idx, self.channel)
                
                parity_start = int(round(start_idx + parity_bit_idx * self.ticks_per_bit + avg_phase_err))
                parity_end = int(round(start_idx + (parity_bit_idx + 1) * self.ticks_per_bit + avg_phase_err))
                parity_end = min(parity_end, len(raw_bytes))

                expected_parity = data_value.bit_count() % 2
                if self.parity == 'odd':
                    expected_parity = 1 - expected_parity

                parity_ok = (parity_sample == expected_parity)
                parity_text = f"P={parity_sample} {'OK' if parity_ok else 'ERR'}"

                frame_annotations.append(Annotation(
                    start_sample=parity_start,
                    end_sample=parity_end,
                    text=parity_text,
                    row="control",
                    kind="parity",
                    severity="info" if parity_ok else "warning",
                    channel=self.channel,
                    fields={'parity_bit': parity_sample, 'expected': expected_parity, 'ok': parity_ok}
                ))
                parity_bit_idx += 1

            # Stop bit(s)
            stop_bit_idx = parity_bit_idx
            stop_ok = True
            for stop_bit in range(int(self.stop_bits)):
                stop_sample = sample_at_bit_center(
                    raw_bytes, start_idx, stop_bit_idx,
                    self.ticks_per_bit, self.channel
                )
                if stop_sample != 1:
                    stop_ok = False
                    stats['errors'] += 1

                stop_start = int(round(start_idx + stop_bit_idx * self.ticks_per_bit))
                stop_end = int(round(start_idx + (stop_bit_idx + 1) * self.ticks_per_bit))
                stop_end = min(stop_end, len(raw_bytes))

                frame_annotations.append(Annotation(
                    start_sample=stop_start,
                    end_sample=stop_end,
                    text="STOP" if stop_ok and stop_bit == self.stop_bits - 1 else ("STOP ERR" if not stop_ok else ""),
                    row="error" if not stop_ok else "control",
                    kind="framing_error" if not stop_ok else "stop",
                    severity="error" if not stop_ok else "info",
                    channel=self.channel,
                ))
                stop_bit_idx += 1

            # Frame
            frame_end = int(round(start_idx + frame_samples))
            frame_end = min(frame_end, len(raw_bytes))

            if stop_ok:
                frame = Frame(
                    protocol=self.protocol_name,
                    start_sample=frame_start,
                    end_sample=frame_end,
                    summary=f"UART {data_hex}",
                    fields={'byte': data_value, 'ascii': ascii_char, 'baud': self.baud_rate},
                    annotations=frame_annotations,
                )
                frames.append(frame)
                annotations.extend(frame_annotations)
                stats['bytes_decoded'] += 1
                stats['frames'] += 1
            else:
                # Framing error frame
                frame = Frame(
                    protocol=self.protocol_name,
                    start_sample=frame_start,
                    end_sample=frame_end,
                    summary=f"UART ERR {data_hex}",
                    fields={'byte': data_value, 'error': 'framing'},
                    annotations=frame_annotations,
                )
                frames.append(frame)
                annotations.extend(frame_annotations)
                warnings.append(f"Framing error @ sample {start_idx}: expected stop=1, got stop={stop_sample}")

        # In kết quả giải mã được để dễ debug
        if frames:
            ascii_seq = "".join([f.fields.get('ascii', '?') for f in frames])
            hex_seq = " ".join([f"0x{f.fields.get('byte', 0):02X}" for f in frames])
            logger.info(f"[UART DECODER] Channel CH{self.channel+1} -> ASCII: \"{ascii_seq}\" | HEX: [{hex_seq}]")

        return DecodeResult(
            protocol=self.protocol_name,
            config=self.config,
            annotations=annotations,
            frames=frames,
            stats=stats,
            warnings=warnings,
        )
