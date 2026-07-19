"""
analyzer/exporter.py — Export decoded data to CSV/JSON

Hỗ trợ xuất DecodeResult thành:
- CSV: timestamp, protocol, channel, frame_data, annotation
- JSON: structured format với metadata
"""

import json
import csv
from typing import List, Dict, Any
from datetime import datetime
from .models import DecodeResult, Annotation, Frame


class ExportFormat:
    """Export format constants."""
    CSV = "csv"
    JSON = "json"


class ProtocolExporter:
    """Export DecodeResult to various formats."""

    def __init__(self, sample_rate: int = 1_000_000):
        self.sample_rate = sample_rate

    def _sample_to_time_ms(self, sample_idx: int) -> float:
        """Convert sample index to time in milliseconds."""
        return (sample_idx / self.sample_rate) * 1000

    def export_to_csv(self, results: List[DecodeResult], filepath: str) -> None:
        """
        Export DecodeResult list to CSV.

        CSV columns:
        - timestamp_ms: Time in milliseconds
        - protocol: Protocol name (UART, I2C, SPI, I2S)
        - summary: Short description of the frame
        - data_hex: Hex representation of data (if applicable)
        - data_ascii: ASCII representation (if applicable)
        - sample_start: Start sample index
        - sample_end: End sample index
        """
        rows = []

        for result in results:
            protocol = result.protocol

            for frame in result.frames:
                time_ms = self._sample_to_time_ms(frame.start_sample)

                data_hex = ""
                data_ascii = ""

                # Extract data based on protocol
                if 'bytes' in frame.fields:
                    # I2C frame usually has multiple bytes
                    byte_list = frame.fields['bytes']
                    data_hex = " ".join([f"0x{b:02X}" for b in byte_list])
                    data_ascii = "".join([chr(b) if 32 <= b <= 126 else '.' for b in byte_list])
                elif 'byte' in frame.fields:
                    # UART frame
                    byte_val = frame.fields['byte']
                    data_hex = f"0x{byte_val:02X}"
                    data_ascii = frame.fields.get('ascii', chr(byte_val) if 32 <= byte_val <= 126 else '.')
                elif 'mosi_bytes' in frame.fields or 'miso_bytes' in frame.fields:
                    mosi_list = frame.fields.get('mosi_bytes', [])
                    miso_list = frame.fields.get('miso_bytes', [])
                    if mosi_list:
                        data_hex += "MOSI: " + " ".join([f"0x{b:02X}" for b in mosi_list]) + "  "
                        data_ascii += "MOSI: " + "".join([chr(b) if 32 <= b <= 126 else '.' for b in mosi_list]) + "  "
                    if miso_list:
                        data_hex += "MISO: " + " ".join([f"0x{b:02X}" for b in miso_list])
                        data_ascii += "MISO: " + "".join([chr(b) if 32 <= b <= 126 else '.' for b in miso_list])
                elif 'mosi' in frame.fields or 'miso' in frame.fields:
                    mosi = frame.fields.get('mosi', None)
                    miso = frame.fields.get('miso', None)
                    if mosi is not None:
                        data_hex += f"MOSI:0x{mosi:02X} "
                    if miso is not None:
                        data_hex += f"MISO:0x{miso:02X} "

                channel = "?"
                if protocol == "UART":
                    channel = f"CH{result.config.get('channel', -1) + 1}"
                elif protocol == "I2C":
                    channel = f"SCL:CH{result.config.get('scl_ch', -1) + 1}, SDA:CH{result.config.get('sda_ch', -1) + 1}"
                elif protocol == "SPI":
                    channel = f"CS:CH{result.config.get('cs_ch', -1) + 1}, CLK:CH{result.config.get('sck_ch', -1) + 1}, MISO:CH{result.config.get('miso_ch', -1) + 1}, MOSI:CH{result.config.get('mosi_ch', -1) + 1}"
                elif protocol == "I2S":
                    channel = f"WS:CH{result.config.get('ws_ch', -1) + 1}, SD:CH{result.config.get('sd_ch', -1) + 1}, SCK:CH{result.config.get('sck_ch', -1) + 1}"

                rows.append({
                    "Time (ms)": f"{time_ms:.3f}",
                    "Protocol": protocol,
                    "Channel": channel,
                    "Frame": frame.summary,
                    "Value (Hex)": data_hex.strip(),
                    "Value (ASCII)": data_ascii,
                    "Sample Start": frame.start_sample,
                    "Sample End": frame.end_sample,
                })

        # Write CSV
        if not rows:
            return

        fieldnames = [
            "Time (ms)", "Protocol", "Channel", "Frame",
            "Value (Hex)", "Value (ASCII)", 
            "Sample Start", "Sample End"
        ]

        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    def export_to_json(self, results: List[DecodeResult], filepath: str) -> None:
        """
        Export DecodeResult list to JSON.

        Structure:
        {
            "metadata": {
                "export_time": "2026-05-21T06:38:16Z",
                "sample_rate": 1000000,
                "protocols": ["UART", "I2C"]
            },
            "results": [
                {
                    "protocol": "UART",
                    "config": {...},
                    "stats": {...},
                    "warnings": [...],
                    "annotations": [...],
                    "frames": [...]
                }
            ]
        }
        """
        export_data = {
            "metadata": {
                "export_time": datetime.utcnow().isoformat() + "Z",
                "sample_rate": self.sample_rate,
                "protocols": list(set(r.protocol for r in results)),
                "total_results": len(results),
            },
            "results": []
        }

        for result in results:
            result_dict = {
                "protocol": result.protocol,
                "config": result.config,
                "stats": result.stats,
                "warnings": result.warnings,
                "annotations": [
                    {
                        "start_sample": ann.start_sample,
                        "end_sample": ann.end_sample,
                        "start_time_ms": self._sample_to_time_ms(ann.start_sample),
                        "end_time_ms": self._sample_to_time_ms(ann.end_sample),
                        "text": ann.text,
                        "kind": ann.kind,
                        "severity": ann.severity,
                        "row": ann.row,
                        "channel": ann.channel,
                        "fields": ann.fields,
                    }
                    for ann in result.annotations
                ],
                "frames": [
                    {
                        "protocol": frame.protocol,
                        "start_sample": frame.start_sample,
                        "end_sample": frame.end_sample,
                        "start_time_ms": self._sample_to_time_ms(frame.start_sample),
                        "end_time_ms": self._sample_to_time_ms(frame.end_sample),
                        "summary": frame.summary,
                        "fields": frame.fields,
                        "annotation_count": len(frame.annotations),
                    }
                    for frame in result.frames
                ],
            }
            export_data["results"].append(result_dict)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

    def export(
        self,
        results: List[DecodeResult],
        filepath: str,
        format: str = ExportFormat.CSV
    ) -> None:
        """
        Export DecodeResult to file.

        Args:
            results: List of DecodeResult
            filepath: Output file path
            format: "csv" or "json"
        """
        if format == ExportFormat.CSV:
            self.export_to_csv(results, filepath)
        elif format == ExportFormat.JSON:
            self.export_to_json(results, filepath)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def export_raw_vcd(self, data: bytes, channel_names: List[str], filepath: str) -> None:
        """
        Xuất dữ liệu sóng thô sang định dạng VCD (Value Change Dump).
        """
        timescale_us = int(1_000_000 / self.sample_rate)
        if timescale_us < 1:
            timescale_us = 1
        
        with open(filepath, 'w') as f:
            f.write("$date\n")
            f.write(f"   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("$end\n")
            f.write("$version\n")
            f.write("   Logic Analyzer Host\n")
            f.write("$end\n")
            f.write(f"$timescale {timescale_us}us $end\n")
            f.write("$scope module top $end\n")
            
            symbols = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
            for ch in range(8):
                ch_name = channel_names[ch] if ch < len(channel_names) else f"CH{ch+1}"
                ch_name = ch_name.replace(" ", "_")
                f.write(f"$var wire 1 {symbols[ch]} {ch_name} $end\n")
                
            f.write("$upscope $end\n")
            f.write("$enddefinitions $end\n")
            
            f.write("#0\n")
            f.write("$dumpvars\n")
            if len(data) > 0:
                val = data[0]
                for ch in range(8):
                    state = (val >> ch) & 1
                    f.write(f"{state}{symbols[ch]}\n")
            f.write("$end\n")
            
            if len(data) > 1:
                last_val = data[0]
                for i in range(1, len(data)):
                    val = data[i]
                    if val == last_val:
                        continue
                    
                    f.write(f"#{i}\n")
                    diff = val ^ last_val
                    for ch in range(8):
                        if (diff >> ch) & 1:
                            state = (val >> ch) & 1
                            f.write(f"{state}{symbols[ch]}\n")
                    last_val = val

    def export_raw_csv(self, data: bytes, channel_names: List[str], filepath: str) -> None:
        """
        Xuất dữ liệu sóng thô sang định dạng CSV.
        """
        with open(filepath, 'w', newline='') as f:
            writer = csv.writer(f)
            header = ["Time (us)"] + [channel_names[ch] if ch < len(channel_names) else f"CH{ch+1}" for ch in range(8)]
            writer.writerow(header)
            
            for i, val in enumerate(data):
                row = [i]
                for ch in range(8):
                    row.append((val >> ch) & 1)
                writer.writerow(row)
