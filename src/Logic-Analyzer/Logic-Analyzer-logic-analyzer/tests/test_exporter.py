"""
tests/test_exporter.py — Exporter unit tests
Chạy: python -m pytest tests/test_exporter.py -v
"""

import pytest
import sys
import os
import tempfile
import json
import csv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyzer.exporter import ProtocolExporter, ExportFormat
from analyzer.models import DecodeResult, Annotation, Frame


def test_export_decoded_csv():
    # Giả lập kết quả decode
    annotations = [
        Annotation(start_sample=10, end_sample=20, text="MOSI: 0xAA", row="data", kind="word", channel=2, fields={"mosi": 0xAA})
    ]
    frames = [
        Frame(protocol="SPI", start_sample=0, end_sample=30, summary="SPI 1 words", fields={"mosi_bytes": [0xAA], "miso_bytes": []}, annotations=annotations)
    ]
    result = DecodeResult(
        protocol="SPI",
        config={"cs_ch": 0, "sck_ch": 1, "mosi_ch": 2, "miso_ch": 3},
        annotations=annotations,
        frames=frames,
        stats={"words_decoded": 1},
        warnings=[]
    )

    exporter = ProtocolExporter(sample_rate=1_000_000)
    
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
        filepath = tmp.name
        
    try:
        exporter.export([result], filepath, format=ExportFormat.CSV)
        
        # Verify file exists
        assert os.path.exists(filepath)
        
        # Verify content
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) == 1
            assert rows[0]["Protocol"] == "SPI"
            assert rows[0]["Channel"] == "CS:CH1, CLK:CH2, MISO:CH4, MOSI:CH3"
            assert "0xAA" in rows[0]["Value (Hex)"]
            assert rows[0]["Sample Start"] == "0"
            assert rows[0]["Sample End"] == "30"
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)


def test_export_decoded_json():
    annotations = [
        Annotation(start_sample=10, end_sample=20, text="MISO: 0x55", row="data", kind="word", channel=3, fields={"miso": 0x55})
    ]
    frames = [
        Frame(protocol="SPI", start_sample=0, end_sample=30, summary="SPI 1 words", fields={"mosi_bytes": [], "miso_bytes": [0x55]}, annotations=annotations)
    ]
    result = DecodeResult(
        protocol="SPI",
        config={"cs_ch": 0, "sck_ch": 1, "mosi_ch": 2, "miso_ch": 3},
        annotations=annotations,
        frames=frames,
        stats={"words_decoded": 1},
        warnings=[]
    )

    exporter = ProtocolExporter(sample_rate=1_000_000)
    
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        filepath = tmp.name
        
    try:
        exporter.export([result], filepath, format=ExportFormat.JSON)
        
        assert os.path.exists(filepath)
        
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        assert "metadata" in data
        assert data["metadata"]["sample_rate"] == 1_000_000
        assert len(data["results"]) == 1
        assert data["results"][0]["protocol"] == "SPI"
        assert len(data["results"][0]["frames"]) == 1
        assert data["results"][0]["frames"][0]["summary"] == "SPI 1 words"
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)


def test_export_raw_vcd():
    # 8 channels data: 0x55 (01010101), 0xAA (10101010)
    raw_data = bytes([0x55, 0x55, 0xAA, 0xAA])
    channel_names = ["CH1", "CH2", "CH3", "CH4", "CH5", "CH6", "CH7", "CH8"]
    
    exporter = ProtocolExporter(sample_rate=1_000_000)
    
    with tempfile.NamedTemporaryFile(suffix=".vcd", delete=False) as tmp:
        filepath = tmp.name
        
    try:
        exporter.export_raw_vcd(raw_data, channel_names, filepath)
        
        assert os.path.exists(filepath)
        
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
            
        assert "$timescale 1us $end" in content
        assert "$var wire 1 a CH1 $end" in content
        assert "$enddefinitions $end" in content
        assert "#0" in content
        assert "$dumpvars" in content
        # Check transition at sample index #2
        assert "#2" in content
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)


def test_export_raw_csv():
    raw_data = bytes([0x01, 0x02, 0x03])
    channel_names = ["CH1", "CH2", "CH3", "CH4", "CH5", "CH6", "CH7", "CH8"]
    
    exporter = ProtocolExporter(sample_rate=1_000_000)
    
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
        filepath = tmp.name
        
    try:
        exporter.export_raw_csv(raw_data, channel_names, filepath)
        
        assert os.path.exists(filepath)
        
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
            
        assert len(rows) == 4  # Header + 3 rows
        assert rows[0] == ["Time (us)", "CH1", "CH2", "CH3", "CH4", "CH5", "CH6", "CH7", "CH8"]
        assert rows[1] == ["0", "1", "0", "0", "0", "0", "0", "0", "0"] # 0x01
        assert rows[2] == ["1", "0", "1", "0", "0", "0", "0", "0", "0"] # 0x02
        assert rows[3] == ["2", "1", "1", "0", "0", "0", "0", "0", "0"] # 0x03
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)
