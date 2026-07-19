"""
USB Logic Analyzer
Left  : waveform plot (drag to pan X / Y)
Right : settings panel
  1. Device Setting  – channel visibility, looping, timer, trigger
  2. Measurement     – +/- keys to zoom
  3. Timing Marker   – + key adds marker; list with Δt
  4. Extensions      – placeholders / future plug-ins
"""

import sys
from typing import Optional, List, Dict, Any
import numpy as np
import collections
from PyQt5 import QtWidgets, QtCore, QtGui
import pyqtgraph as pg
try:
    import serial
    import serial.tools.list_ports
    _HAS_SERIAL = True
except ImportError:
    _HAS_SERIAL = False


# ═══════════════════════════════════════════════════════════════════
#  Helpers
# ═══════════════════════════════════════════════════════════════════
class TimeAxisItem(pg.AxisItem):
    def __init__(self, *args, sample_rate=1_000_000, **kwargs):
        super().__init__(*args, **kwargs)
        self.sample_rate = sample_rate

    def tickStrings(self, values, scale, spacing):
        # Trục X lưu sample index; nhãn được đổi theo sample rate.
        strings = []
        for v in values:
            seconds = v / self.sample_rate
            if v == 0:
                strings.append("0")
            elif seconds < 1e-3:
                strings.append(f"{seconds * 1e6:g} µs")
            elif seconds < 1:
                strings.append(f"{seconds * 1e3:g} ms")
            else:
                strings.append(f"{seconds:g} s")
        return strings


# ═══════════════════════════════════════════════════════════════════
#  Serial Worker  –  đọc raw bytes từ STM32 USB CDC trên thread riêng
# ═══════════════════════════════════════════════════════════════════
class SerialWorker(QtCore.QThread):
    """Background thread: đọc raw bytes từ cổng COM (USB CDC).
    Mỗi byte = 1 sample, bit[n] = kênh n+1."""
    data_received  = QtCore.pyqtSignal(bytes)
    error_occurred = QtCore.pyqtSignal(str)
    CHUNK = 16384

    def __init__(self, port, baudrate=2_000_000, parent=None):
        super().__init__(parent)
        self._port     = port
        self._baudrate = baudrate
        self._running  = False

    def run(self):
        if not _HAS_SERIAL:
            self.error_occurred.emit("pyserial chưa được cài. Chạy: pip install pyserial")
            return
        try:
            ser = serial.Serial(
                self._port, self._baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=0.05,
            )
            try:
                ser.set_buffer_size(rx_size=1_048_576)  # 1 MB RX buffer
            except Exception:
                pass
            self._running = True
            while self._running:
                chunk = ser.read(self.CHUNK)
                if chunk:
                    self.data_received.emit(bytes(chunk))
            ser.close()
        except Exception as exc:
            self.error_occurred.emit(str(exc))

    def stop(self):
        self._running = False
        self.wait(2000)


def _section_title(text):
    lbl = QtWidgets.QLabel(text)
    lbl.setStyleSheet(
        "font-size:12px; font-weight:700; color:#3a6eff; "
        "padding:6px 0 2px 0; letter-spacing:1px;")
    return lbl


def _h_line():
    f = QtWidgets.QFrame()
    f.setFrameShape(QtWidgets.QFrame.HLine)
    f.setStyleSheet("color:#2a3050;")
    return f


# ═══════════════════════════════════════════════════════════════════
#  Colour Themes
# ═══════════════════════════════════════════════════════════════════
THEMES = {
    "🌑 Dark": {
        "win_bg"       : "#0f1120",
        "toolbar_bg"   : "#161926",
        "toolbar_border": "#2a3050",
        "plot_bg"      : "#0d1018",
        "panel_bg"     : "#12151f",
        "panel_border" : "#2a3050",
        "text"         : "#c8d8f0",
        "subtext"      : "#607090",
        "accent"       : "#3a6eff",
        "grid_alpha"   : 0.20,
        "axis_pen"     : "#2a3050",
        "axis_text"    : "#8899bb",
        "swatch"       : "#0f1120",
    },
    "☀️ Light": {
        "win_bg"       : "#f0f2f8",
        "toolbar_bg"   : "#ffffff",
        "toolbar_border": "#d0d6e8",
        "plot_bg"      : "#ffffff",
        "panel_bg"     : "#f5f7fc",
        "panel_border" : "#d0d6e8",
        "text"         : "#1a2040",
        "subtext"      : "#6070a0",
        "accent"       : "#1a5cff",
        "grid_alpha"   : 0.18,
        "axis_pen"     : "#c0c8e0",
        "axis_text"    : "#4050a0",
        "swatch"       : "#f0f2f8",
    },
    "🌊 Ocean": {
        "win_bg"       : "#07192b",
        "toolbar_bg"   : "#0a2035",
        "toolbar_border": "#0e3050",
        "plot_bg"      : "#061525",
        "panel_bg"     : "#081e30",
        "panel_border" : "#0e3050",
        "text"         : "#a0d8ef",
        "subtext"      : "#3a7090",
        "accent"       : "#00b4d8",
        "grid_alpha"   : 0.18,
        "axis_pen"     : "#0e3050",
        "axis_text"    : "#3a8090",
        "swatch"       : "#07192b",
    },
    "🌲 Forest": {
        "win_bg"       : "#0c1a0e",
        "toolbar_bg"   : "#111f13",
        "toolbar_border": "#1e4020",
        "plot_bg"      : "#091409",
        "panel_bg"     : "#0e1c10",
        "panel_border" : "#1e4020",
        "text"         : "#a8d8a8",
        "subtext"      : "#3a6040",
        "accent"       : "#39d353",
        "grid_alpha"   : 0.18,
        "axis_pen"     : "#1e4020",
        "axis_text"    : "#3a7040",
        "swatch"       : "#0c1a0e",
    },
    "🌅 Sunset": {
        "win_bg"       : "#1a0c18",
        "toolbar_bg"   : "#220f1e",
        "toolbar_border": "#50203a",
        "plot_bg"      : "#140810",
        "panel_bg"     : "#1c0d18",
        "panel_border" : "#50203a",
        "text"         : "#f0c0d8",
        "subtext"      : "#805060",
        "accent"       : "#ff6fa8",
        "grid_alpha"   : 0.18,
        "axis_pen"     : "#50203a",
        "axis_text"    : "#906070",
        "swatch"       : "#1a0c18",
    },
    "💻 Hacker": {
        "win_bg"       : "#000000",
        "toolbar_bg"   : "#050505",
        "toolbar_border": "#003300",
        "plot_bg"      : "#000000",
        "panel_bg"     : "#020502",
        "panel_border" : "#003300",
        "text"         : "#00ff41",
        "subtext"      : "#006600",
        "accent"       : "#00ff41",
        "grid_alpha"   : 0.15,
        "axis_pen"     : "#003300",
        "axis_text"    : "#008800",
        "swatch"       : "#000000",
    },
}


# ═══════════════════════════════════════════════════════════════════
#  Dialog – Add Analyzer
# ═══════════════════════════════════════════════════════════════════
class AddAnalyzerDialog(QtWidgets.QDialog):
    PANEL_SS = """
        QDialog  { background:#1e2130; color:#e0e6f0; font-family:Segoe UI; }
        QLabel   { color:#a0b0c8; }
        QComboBox, QSpinBox {
            background:#2a3050; color:#e0e6f0; border:1px solid #3a4570;
            border-radius:4px; padding:4px 8px; font-size:13px; }
        QPushButton {
            background:#3a6eff; color:#fff; border:none; border-radius:5px;
            padding:7px 18px; font-size:13px; font-weight:600; }
        QPushButton:hover { background:#5580ff; }
        QPushButton#cancel { background:#2a3050; color:#a0b0c8; }
        QPushButton#cancel:hover { background:#3a4570; }
    """
    def __init__(self, n_channels, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Analyzer")
        self.setMinimumWidth(380)
        self.setStyleSheet(self.PANEL_SS)
        lay = QtWidgets.QVBoxLayout(self)
        lay.setSpacing(10);  lay.setContentsMargins(22, 18, 22, 18)

        t = QtWidgets.QLabel("🔍  Protocol Analyzer")
        t.setStyleSheet("font-size:15px; font-weight:700; color:#e0e6f0;")
        lay.addWidget(t)

        form = QtWidgets.QFormLayout();  form.setSpacing(8)
        self.proto_combo = QtWidgets.QComboBox()
        self.proto_combo.addItems(["UART", "I2C", "SPI", "I2S"])
        self.proto_combo.currentTextChanged.connect(self._on_proto_change)
        form.addRow("Protocol:", self.proto_combo)

        self._ch_rows = {}
        self._param_rows = {}

        # Channel config area
        self._ch_group = QtWidgets.QGroupBox("Channel Mapping")
        self._ch_lay = QtWidgets.QFormLayout(self._ch_group)
        self._ch_lay.setSpacing(6)
        form.addRow(self._ch_group)

        # Parameter config area
        self._param_group = QtWidgets.QGroupBox("Parameters")
        self._param_lay = QtWidgets.QFormLayout(self._param_group)
        self._param_lay.setSpacing(6)
        form.addRow(self._param_group)

        lay.addLayout(form);  lay.addSpacing(6)

        row = QtWidgets.QHBoxLayout()
        ok = QtWidgets.QPushButton("Decode");  ok.clicked.connect(self.accept)
        ca = QtWidgets.QPushButton("Cancel")
        ca.setObjectName("cancel");  ca.clicked.connect(self.reject)
        row.addWidget(ca);  row.addWidget(ok)
        lay.addLayout(row)

        self._n_channels = n_channels
        self._on_proto_change("UART")

    def _on_proto_change(self, proto):
        # Xóa cũ
        while self._ch_lay.rowCount() > 0:
            self._ch_lay.removeRow(0)
        while self._param_lay.rowCount() > 0:
            self._param_lay.removeRow(0)
        self._ch_rows.clear()
        self._param_rows.clear()

        # Channel mapping theo protocol
        ch_defs = {
            'UART': [('TX', 0)],
            'I2C': [('SCL', 0), ('SDA', 1)],
            'SPI': [('CS', 0), ('SCK', 1), ('MOSI', 2), ('MISO', 3)],
            'I2S': [('SCK', 0), ('WS', 1), ('SD', 2)],
        }
        for ch_name, default in ch_defs.get(proto, []):
            combo = QtWidgets.QComboBox()
            for i in range(self._n_channels):
                combo.addItem(f"CH{i+1}")
            combo.setCurrentIndex(default)
            self._ch_lay.addRow(f"{ch_name}:", combo)
            self._ch_rows[ch_name] = combo

        # Parameters theo protocol
        if proto == 'UART':
            self._add_spin("baud_rate", "Baud rate:", 300, 10_000_000, 115200, 9600)
            self._add_spin("data_bits", "Data bits:", 5, 8, 8, 1)
            self._add_combo("parity", "Parity:", ['none', 'odd', 'even'], 'none')
            self._add_combo("stop_bits", "Stop bits:", ['1', '1.5', '2'], '1')
        elif proto == 'SPI':
            self._add_spin("mode", "Mode (0-3):", 0, 3, 0, 1)
            self._add_spin("bits_per_word", "Bits/word:", 4, 32, 8, 1)
            self._add_combo("bit_order", "Bit order:", ['msb', 'lsb'], 'msb')
        elif proto == 'I2S':
            self._add_spin("word_size", "Word size:", 8, 32, 16, 1)
            self._add_combo("format", "Format:", ['i2s', 'left_justified'], 'i2s')

        self.adjustSize()

    def _add_spin(self, key, label, min_v, max_v, default, step):
        spin = QtWidgets.QSpinBox()
        spin.setRange(min_v, max_v)
        spin.setValue(default)
        spin.setSingleStep(step)
        self._param_lay.addRow(label, spin)
        self._param_rows[key] = spin

    def _add_combo(self, key, label, items, default):
        combo = QtWidgets.QComboBox()
        combo.addItems(items)
        if default in items:
            combo.setCurrentIndex(items.index(default))
        self._param_lay.addRow(label, combo)
        self._param_rows[key] = combo

    def result_data(self):
        proto = self.proto_combo.currentText()
        channels = {name: combo.currentIndex()
                    for name, combo in self._ch_rows.items()}
        params = {}
        for key, widget in self._param_rows.items():
            if isinstance(widget, QtWidgets.QSpinBox):
                params[key] = widget.value()
            elif isinstance(widget, QtWidgets.QComboBox):
                val = widget.currentText()
                if key == 'stop_bits':
                    params[key] = float(val)
                else:
                    params[key] = val
        return dict(protocol=proto, channels=channels, params=params)


# ═══════════════════════════════════════════════════════════════════
#  Right-side Settings Panel
# ═══════════════════════════════════════════════════════════════════
PANEL_SS = """
    QWidget#rightPanel {
        background:#12151f;
        border-left:1px solid #2a3050;
    }
    QLabel       { color:#c8d8f0; font-family:Segoe UI; font-size:11px; }
    QCheckBox    { color:#c8d8f0; font-family:Segoe UI; font-size:11px; spacing:6px; }
    QCheckBox::indicator {
        width:14px; height:14px; border-radius:3px;
        border:1px solid #3a4570; background:#1e2130; }
    QCheckBox::indicator:checked { background:#3a6eff; border-color:#3a6eff; }
    QPushButton  {
        background:#1e2130; color:#8899bb; border:1px solid #2a3050;
        border-radius:5px; padding:3px 8px; font-size:11px; font-family:Segoe UI; }
    QPushButton:hover  { background:#2a3050; color:#e0e6f0; border-color:#3a6eff; }
    QPushButton:checked { background:#1a3a8f; color:#fff; border:2px solid #3a6eff; }
    QComboBox, QSpinBox, QDoubleSpinBox {
        background:#1e2130; color:#c8d8f0; border:1px solid #2a3050;
        border-radius:4px; padding:2px 5px; font-size:11px; }
    QScrollArea  { background:transparent; border:none; }
    QListWidget  {
        background:#0f1120; color:#c8d8f0; border:1px solid #2a3050;
        border-radius:4px; font-size:10px; }
    QListWidget::item:selected { background:#2a3050; color:#fff; }
    QLineEdit    {
        background:#1e2130; color:#c8d8f0; border:1px solid #2a3050;
        border-radius:4px; padding:2px 5px; font-size:11px; }
    QGroupBox    {
        color:#607090; font-size:10px; font-weight:600;
        border:1px solid #2a3050; border-radius:5px; margin-top:8px;
        padding-top:6px; }
    QGroupBox::title { subcontrol-origin:margin; left:8px; }
"""


class SettingsPanel(QtWidgets.QWidget):
    # ── signals ──────────────────────────────────────────────────────
    sig_channel_toggled   = QtCore.pyqtSignal(int, bool)   # ch_idx, visible
    sig_looping_changed   = QtCore.pyqtSignal(bool)
    sig_timer_changed     = QtCore.pyqtSignal(float)        # ms
    sig_trigger_changed   = QtCore.pyqtSignal(int, str)     # ch_idx, edge
    sig_add_marker        = QtCore.pyqtSignal()
    sig_clear_markers     = QtCore.pyqtSignal()
    sig_zoom_in           = QtCore.pyqtSignal()
    sig_zoom_out          = QtCore.pyqtSignal()
    sig_add_measurement   = QtCore.pyqtSignal(int, str)   # ch_idx, metric
    sig_del_measurement   = QtCore.pyqtSignal(int)        # row index
    sig_theme_changed     = QtCore.pyqtSignal(str)        # theme name
    sig_del_analyzer      = QtCore.pyqtSignal(int)

    def __init__(self, n_channels, colors, parent=None, sample_rate=1_000_000):
        super().__init__(parent)
        self.setObjectName("rightPanel")
        self.setStyleSheet(PANEL_SS)
        self.setMinimumWidth(250)
        self.n_channels = n_channels
        self.colors = colors
        self.sample_rate = sample_rate

        # main scroll
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)

        content = QtWidgets.QWidget()
        content.setStyleSheet("background:#12151f;")
        self._content_widget = content          # keep ref for theme updates
        self._vlay = QtWidgets.QVBoxLayout(content)
        self._vlay.setContentsMargins(12, 10, 12, 14)
        self._vlay.setSpacing(4)
        scroll.setWidget(content)

        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        self.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Expanding)

        self._build_device_setting()
        self._build_measurement()
        self._build_timing_marker()
        self._build_extensions()
        self._build_realtime()
        self._build_analyzers()
        self._build_appearance()
        self._vlay.addStretch()

    # ────────────────────────── helpers ──────────────────────────────
    def _add(self, w): self._vlay.addWidget(w)

    # ══════════════════ 1. DEVICE SETTING ════════════════════════════
    def _build_device_setting(self):
        self._add(_section_title("① DEVICE SETTING"))
        self._add(_h_line())

        # — Display sub-group ----------------------------------------
        disp_grp = QtWidgets.QGroupBox("Display")
        disp_lay = QtWidgets.QVBoxLayout(disp_grp)
        disp_lay.setSpacing(4)

        sub_lbl = QtWidgets.QLabel("Digital channels")
        sub_lbl.setStyleSheet("color:#607090; font-size:11px;")
        disp_lay.addWidget(sub_lbl)

        self._ch_checks = []
        grid = QtWidgets.QGridLayout()
        grid.setSpacing(4)
        for i in range(self.n_channels):
            cb = QtWidgets.QCheckBox(f"CH{i+1}")
            cb.setChecked(True)
            color = self.colors[i % len(self.colors)]
            cb.setStyleSheet(
                f"QCheckBox {{ color:{color}; }} "
                f"QCheckBox::indicator:checked {{ background:{color}; border-color:{color}; }}")
            idx = i
            cb.toggled.connect(lambda st, j=idx: self.sig_channel_toggled.emit(j, st))
            self._ch_checks.append(cb)
            grid.addWidget(cb, i // 2, i % 2)
        disp_lay.addLayout(grid)
        self._add(disp_grp)

        # — Functions sub-group --------------------------------------
        fn_grp = QtWidgets.QGroupBox("Functions")
        fn_lay = QtWidgets.QFormLayout(fn_grp)
        fn_lay.setSpacing(6)

        # Looping
        self._loop_cb = QtWidgets.QCheckBox("Enabled")
        self._loop_cb.toggled.connect(self.sig_looping_changed)
        fn_lay.addRow("Looping:", self._loop_cb)

        # Timer (ms)
        self._timer_spin = QtWidgets.QDoubleSpinBox()
        self._timer_spin.setRange(0, 100_000)
        self._timer_spin.setValue(1000)
        self._timer_spin.setSuffix(" ms")
        self._timer_spin.setSingleStep(100)
        self._timer_spin.valueChanged.connect(self.sig_timer_changed)
        fn_lay.addRow("Timer:", self._timer_spin)

        # ── Soft Trigger (Find & Pan) ──
        # T6: Hiển thị nhãn logic trên tooltip, nhưng trên giao diện chỉ hiện X,1,0,↑,↓
        self._pattern_combos = []
        pattern_lay1 = QtWidgets.QHBoxLayout()
        pattern_lay2 = QtWidgets.QHBoxLayout()
        
        for i in range(self.n_channels):
            cb = QtWidgets.QComboBox()
            cb.addItems(["X", "1", "0", "↑", "↓", "↕"])
            cb.setToolTip(f"CH{i+1}")
            cb.setFixedWidth(35)
            # Chia làm 2 dòng (4 kênh mỗi dòng) để khỏi bị quá dài
            if i < 4:
                pattern_lay1.addWidget(QtWidgets.QLabel(f"{i+1}"))
                pattern_lay1.addWidget(cb)
            else:
                pattern_lay2.addWidget(QtWidgets.QLabel(f"{i+1}"))
                pattern_lay2.addWidget(cb)
            self._pattern_combos.append(cb)
            
        fn_lay.addRow("Soft Trigger:", pattern_lay1)
        fn_lay.addRow("", pattern_lay2)

        trig_btn_lay = QtWidgets.QHBoxLayout()
        trig_btn = QtWidgets.QPushButton("Find & Pan")
        trig_btn.setToolTip("Tìm pattern trong dữ liệu hiện tại và nhảy tới")
        trig_btn.clicked.connect(self._emit_trigger)
        
        clear_trig_btn = QtWidgets.QPushButton("Clear")
        clear_trig_btn.setToolTip("Xoá cấu hình bộ kích hoạt (Soft Trigger)")
        clear_trig_btn.clicked.connect(self._clear_trigger)
        
        trig_btn_lay.addWidget(trig_btn)
        trig_btn_lay.addWidget(clear_trig_btn)
        fn_lay.addRow("", trig_btn_lay)

        self._add(fn_grp)
        self._add(QtWidgets.QLabel(""))   # spacer

    def update_trigger_tooltips(self, channel_names):
        """Cập nhật tooltip cho các combo box khi đổi tên kênh (T6)"""
        for i, name in enumerate(channel_names):
            if i < len(self._pattern_combos):
                self._pattern_combos[i].setToolTip(name)

    def _emit_trigger(self):
        pattern = "".join(cb.currentText()[0] for cb in self._pattern_combos)
        # Emit pattern (VD: "XX10↑XXX")
        self.sig_trigger_changed.emit(0, pattern) # Giữ signature int, str để khỏi sửa nhiều chỗ

    def _clear_trigger(self):
        for cb in self._pattern_combos:
            cb.setCurrentIndex(0)
        self.sig_trigger_changed.emit(0, "XXXXXXXX")

    # ══════════════════ 2. MEASUREMENT ═══════════════════════════════
    def _build_measurement(self):
        self._add(_section_title("② MEASUREMENT"))
        self._add(_h_line())

        meas_grp = QtWidgets.QGroupBox("Measurements  ( + to add )")
        m_lay = QtWidgets.QVBoxLayout(meas_grp)
        m_lay.setSpacing(6)

        # ── Picker row ──────────────────────────────────────────────
        pick_row = QtWidgets.QHBoxLayout()
        self._meas_ch = QtWidgets.QComboBox()
        for i in range(self.n_channels):
            self._meas_ch.addItem(f"CH{i+1}")
        self._meas_ch.setFixedWidth(62)

        self._meas_type = QtWidgets.QComboBox()
        self._meas_type.addItems([
            "Frequency", "Period", "PW-High", "PW-Low", "Duty Cycle"])

        add_btn = QtWidgets.QPushButton("+")
        add_btn.setFixedWidth(30)
        add_btn.setStyleSheet(
            "QPushButton{background:#1a3a8f;color:#fff;border:none;"
            "border-radius:4px;font-size:16px;font-weight:700;}"
            "QPushButton:hover{background:#2a5adf;}")
        add_btn.setToolTip("Add measurement (shortcut: + key)")
        add_btn.clicked.connect(self._emit_add_measurement)

        pick_row.addWidget(self._meas_ch)
        pick_row.addWidget(self._meas_type, stretch=1)
        pick_row.addWidget(add_btn)
        m_lay.addLayout(pick_row)

        # ── Measurement list ─────────────────────────────────────────
        self._meas_list = QtWidgets.QTableWidget(0, 3)
        self._meas_list.setHorizontalHeaderLabels(["CH", "Metric", "Value"])
        self._meas_list.horizontalHeader().setStretchLastSection(True)
        self._meas_list.setSelectionBehavior(
            QtWidgets.QAbstractItemView.SelectRows)
        self._meas_list.setEditTriggers(
            QtWidgets.QAbstractItemView.NoEditTriggers)
        self._meas_list.verticalHeader().setVisible(False)
        self._meas_list.setFixedHeight(130)
        self._meas_list.setStyleSheet(
            "QTableWidget{background:#0f1120;color:#c8d8f0;"
            "gridline-color:#2a3050;font-size:11px;}"
            "QHeaderView::section{background:#1a1d2e;color:#607090;"
            "padding:3px;border:none;}")
        m_lay.addWidget(self._meas_list)

        # ── Delete selected row ──────────────────────────────────────
        del_row = QtWidgets.QHBoxLayout()
        del_btn = QtWidgets.QPushButton("🗑  Remove")
        del_btn.clicked.connect(self._emit_del_measurement)
        del_row.addStretch()
        del_row.addWidget(del_btn)
        m_lay.addLayout(del_row)

        # ── View info (updated externally) ───────────────────────────
        self._view_lbl = QtWidgets.QLabel("View: 0 – 200 ms  (200 ms)")
        self._view_lbl.setStyleSheet(
            "color:#3a6eff; font-size:10px; padding-top:2px;")
        m_lay.addWidget(self._view_lbl)

        hint = QtWidgets.QLabel("Zoom: Ctrl + +/−  or  scroll wheel")
        hint.setStyleSheet("color:#404860; font-size:10px;")
        m_lay.addWidget(hint)

        self._add(meas_grp)
        self._add(QtWidgets.QLabel(""))

    def _emit_add_measurement(self):
        self.sig_add_measurement.emit(
            self._meas_ch.currentIndex(),
            self._meas_type.currentText())

    def _emit_del_measurement(self):
        rows = sorted({i.row() for i in self._meas_list.selectedItems()},
                      reverse=True)
        for r in rows:
            self._meas_list.removeRow(r)
            self.sig_del_measurement.emit(r)

    def add_measurement_row(self, ch_name, metric, value):
        row = self._meas_list.rowCount()
        self._meas_list.insertRow(row)
        self._meas_list.setItem(row, 0, QtWidgets.QTableWidgetItem(ch_name))
        self._meas_list.setItem(row, 1, QtWidgets.QTableWidgetItem(metric))
        self._meas_list.setItem(row, 2, QtWidgets.QTableWidgetItem(value))
        self._meas_list.scrollToBottom()

    def set_view_info(self, xmin, xmax):
        self._view_lbl.setText(
            f"View: {xmin:.0f} – {xmax:.0f} ms  ({xmax-xmin:.0f} ms)")

    # ══════════════════ 3. TIMING MARKER ══════════════════════════════
    def _build_timing_marker(self):
        self._add(_section_title("③ TIMING MARKER"))
        self._add(_h_line())

        tm_grp = QtWidgets.QGroupBox("Markers  (press  +  to add)")
        t_lay = QtWidgets.QVBoxLayout(tm_grp)
        t_lay.setSpacing(6)

        hint = QtWidgets.QLabel(
            "Press  +  (or button) to add a marker\nat the current cursor position.\nMax 2 markers → Δt shown.")
        hint.setStyleSheet("color:#607090; font-size:11px;")
        hint.setWordWrap(True)
        t_lay.addWidget(hint)

        add_btn = QtWidgets.QPushButton("⊕  Add Marker  (+)")
        add_btn.clicked.connect(self.sig_add_marker)
        t_lay.addWidget(add_btn)

        clr_btn = QtWidgets.QPushButton("✕  Clear Markers")
        clr_btn.clicked.connect(self.sig_clear_markers)
        t_lay.addWidget(clr_btn)

        # Marker list
        self._marker_list = QtWidgets.QListWidget()
        self._marker_list.setFixedHeight(90)
        t_lay.addWidget(self._marker_list)

        # Δt label
        self._dt_lbl = QtWidgets.QLabel("Δt = —")
        self._dt_lbl.setStyleSheet(
            "color:#ffdd44; font-size:13px; font-weight:700; "
            "padding:4px; background:#1a2040; border-radius:4px;")
        self._dt_lbl.setAlignment(QtCore.Qt.AlignCenter)
        t_lay.addWidget(self._dt_lbl)

        self._add(tm_grp)
        self._add(QtWidgets.QLabel(""))

    def update_marker_panel(self, markers):
        """markers = list of (sample_position, line_obj)."""
        def format_duration(samples):
            seconds = max(0.0, float(samples)) / self.sample_rate
            if seconds < 1e-3:
                return f"{seconds * 1e6:.2f} µs"
            if seconds < 1.0:
                return f"{seconds * 1e3:.3f} ms"
            return f"{seconds:.3f} s"

        self._marker_list.clear()
        for idx, (sample_pos, _) in enumerate(markers):
            time_str = format_duration(sample_pos)
            self._marker_list.addItem(f"M{idx+1}:  {time_str}")
        if len(markers) == 2:
            dt = abs(markers[1][0] - markers[0][0])
            self._dt_lbl.setText(f"Δt = {format_duration(dt)}")
        else:
            self._dt_lbl.setText("Δt = —")

    # ══════════════════ 4. EXTENSIONS ═════════════════════════════════
    def _build_extensions(self):
        self._add(_section_title("④ EXTENSIONS"))
        self._add(_h_line())

        ext_grp = QtWidgets.QGroupBox("Installed Extensions")
        e_lay = QtWidgets.QVBoxLayout(ext_grp)
        e_lay.setSpacing(6)

        extensions = [
            ("📦 SPI Flash Decoder",  False),
            ("📦 I2C Scanner",         False),
            ("📦 UART Logger",         False),
            ("📦 I2S Audio Decoder",  False),
        ]
        for name, enabled in extensions:
            row = QtWidgets.QHBoxLayout()
            lbl = QtWidgets.QLabel(name)
            lbl.setStyleSheet("font-size:11px; color:#607090;")
            btn = QtWidgets.QPushButton("Enable" if not enabled else "Disable")
            btn.setFixedWidth(64)
            btn.setStyleSheet("font-size:10px; padding:2px 6px;")
            row.addWidget(lbl)
            row.addStretch()
            row.addWidget(btn)
            e_lay.addLayout(row)

        add_ext_btn = QtWidgets.QPushButton("⊕  Load Extension…")
        add_ext_btn.clicked.connect(lambda: QtWidgets.QMessageBox.information(
            self, "Extensions", "Extension marketplace – coming soon!"))
        e_lay.addWidget(add_ext_btn)

        self._add(ext_grp)

    def _build_realtime(self):
        self._add(_section_title("⑤ REAL-TIME"))
        self._add(_h_line())

        rt_grp = QtWidgets.QGroupBox("Live Auto-Detect")
        rt_lay = QtWidgets.QFormLayout(rt_grp)
        rt_lay.setSpacing(6)

        self._rt_decode_cb = QtWidgets.QCheckBox("Enabled")
        rt_lay.addRow("Auto-detect:", self._rt_decode_cb)

        self._rt_interval_spin = QtWidgets.QSpinBox()
        self._rt_interval_spin.setRange(100, 5000)
        self._rt_interval_spin.setValue(500)
        self._rt_interval_spin.setSingleStep(100)
        self._rt_interval_spin.setSuffix(" ms")
        rt_lay.addRow("Interval:", self._rt_interval_spin)

        hint = QtWidgets.QLabel("Runs on live USB data with throttling to avoid UI freezes.")
        hint.setStyleSheet("color:#607090; font-size:10px;")
        hint.setWordWrap(True)
        rt_lay.addRow("", hint)

        self._add(rt_grp)
        self._add(QtWidgets.QLabel(""))

    # ══════════════════ 6. ACTIVE ANALYZERS ══════════════════════════
    def _build_analyzers(self):
        self._add(_section_title("⑥ ACTIVE ANALYZERS"))
        self._add(_h_line())
        
        self._analyzer_list = QtWidgets.QListWidget()
        self._analyzer_list.setFixedHeight(120)
        self._analyzer_list.setStyleSheet("""
            QListWidget { background: #0d1018; border: 1px solid #2a3050; border-radius: 4px; padding: 2px; }
            QListWidget::item { color: #a5b4fc; padding: 4px; }
            QListWidget::item:selected { background: #3a6eff; color: white; }
        """)
        self._add(self._analyzer_list)
        
        del_btn = QtWidgets.QPushButton("🗑  Remove Selected")
        del_btn.setStyleSheet("background: #cc4444; color: white; border-radius: 3px; padding: 4px;")
        del_btn.clicked.connect(self._emit_del_analyzer)
        self._add(del_btn)
        self._add(QtWidgets.QLabel(""))
        
    def _emit_del_analyzer(self):
        row = self._analyzer_list.currentRow()
        if row >= 0:
            self.sig_del_analyzer.emit(row)
            
    def update_analyzers(self, analyzer_names):
        self._analyzer_list.clear()
        for name in analyzer_names:
            self._analyzer_list.addItem(name)

    # ══════════════════ 6. APPEARANCE ════════════════════════════════
    def _build_appearance(self):
        self._add(_section_title("⑤ APPEARANCE"))
        self._add(_h_line())

        app_grp = QtWidgets.QGroupBox("Interface Theme")
        a_lay = QtWidgets.QVBoxLayout(app_grp)
        a_lay.setSpacing(6)

        hint = QtWidgets.QLabel("Select a colour theme for the whole interface.")
        hint.setStyleSheet("color:#607090; font-size:10px;")
        hint.setWordWrap(True)
        a_lay.addWidget(hint)

        # ── One button per theme ──────────────────────────────────────────
        self._theme_btns = {}
        grid = QtWidgets.QGridLayout()
        grid.setSpacing(5)
        for idx, (name, t) in enumerate(THEMES.items()):
            btn = QtWidgets.QPushButton(name)
            btn.setCheckable(True)
            btn.setChecked(name == "🌑 Dark")   # default
            # colour swatch as stylesheet border + bg preview
            swatch = t["swatch"]
            accent = t["accent"]
            text_c = t["text"]
            btn.setStyleSheet(
                f"QPushButton{{"
                f"background:{swatch};color:{text_c};"
                f"border:2px solid #2a3050;border-radius:5px;"
                f"padding:4px 6px;font-size:11px;font-weight:600;}}"
                f"QPushButton:checked{{border:2px solid {accent};}}"
                f"QPushButton:hover{{border-color:{accent};}}"
            )
            btn.clicked.connect(lambda _, n=name: self._on_theme_btn(n))
            self._theme_btns[name] = btn
            grid.addWidget(btn, idx // 2, idx % 2)
        a_lay.addLayout(grid)
        self._add(app_grp)
        self._add(QtWidgets.QLabel(""))

    def _on_theme_btn(self, chosen_name):
        # Uncheck all others
        for name, btn in self._theme_btns.items():
            btn.setChecked(name == chosen_name)
        self.sig_theme_changed.emit(chosen_name)

    def mark_theme_active(self, name):
        """Called externally to sync checkbox state."""
        for n, btn in self._theme_btns.items():
            btn.setChecked(n == name)

# ═══════════════════════════════════════════════════════════════════
#  Mode Selection Dialog
# ═══════════════════════════════════════════════════════════════════
class ModeSelectDialog(QtWidgets.QDialog):
    """Màn hình lựa chọn chế độ hoạt động khi khởi động."""

    DIALOG_SS = """
        QDialog {
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:1,
                stop:0 #0b0e1a, stop:1 #0f1830);
        }
        QLabel#title {
            color: #ffffff;
            font-family: Segoe UI;
            font-size: 26px;
            font-weight: 700;
            letter-spacing: 2px;
        }
        QLabel#subtitle {
            color: #607090;
            font-family: Segoe UI;
            font-size: 13px;
        }
        QPushButton#modeBtn {
            background: transparent;
            border: 2px solid #2a3a60;
            border-radius: 16px;
            color: #c8d8f0;
            font-family: Segoe UI;
            font-size: 13px;
            padding: 0px;
            text-align: left;
        }
        QPushButton#modeBtn:hover {
            border-color: #3a6eff;
            background: rgba(58, 110, 255, 0.08);
        }
        QPushButton#modeBtn:pressed {
            background: rgba(58, 110, 255, 0.18);
        }
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.chosen_mode = None
        self.setWindowTitle("USB Logic Analyzer – Select Mode")
        self.setFixedSize(620, 400)
        self.setWindowFlags(QtCore.Qt.Dialog | QtCore.Qt.FramelessWindowHint)
        self.setStyleSheet(self.DIALOG_SS)

        root = QtWidgets.QVBoxLayout(self)
        root.setContentsMargins(48, 40, 48, 40)
        root.setSpacing(0)

        icon_lbl = QtWidgets.QLabel("⚡")
        icon_lbl.setStyleSheet("font-size:36px; color:#3a6eff;")
        icon_lbl.setAlignment(QtCore.Qt.AlignCenter)
        root.addWidget(icon_lbl)

        title = QtWidgets.QLabel("USB Logic Analyzer")
        title.setObjectName("title")
        title.setAlignment(QtCore.Qt.AlignCenter)
        root.addWidget(title)

        sub = QtWidgets.QLabel("Chọn chế độ hoạt động để bắt đầu")
        sub.setObjectName("subtitle")
        sub.setAlignment(QtCore.Qt.AlignCenter)
        root.addWidget(sub)

        root.addSpacing(32)

        cards_row = QtWidgets.QHBoxLayout()
        cards_row.setSpacing(20)

        demo_btn = self._make_card(
            "1", "🎬  Demo Mode",
            "Xem tín hiệu giả lập (không cần thiết bị).\nThử nghiệm tính năng, giao diện, đo lường.",
            "#3a6eff")
        demo_btn.clicked.connect(lambda: self._choose("demo"))

        live_btn = self._make_card(
            "2", "🔌  Live Signal Mode",
            "Kết nối thiết bị thật qua USB CDC.\nHiển thị tín hiệu số thời gian thực.",
            "#00c878")
        live_btn.clicked.connect(lambda: self._choose("live"))

        cards_row.addWidget(demo_btn)
        cards_row.addWidget(live_btn)
        root.addLayout(cards_row)
        root.addStretch()

        hint = QtWidgets.QLabel("Nhấn  1  hoặc  2  trên bàn phím để chọn nhanh")
        hint.setStyleSheet("color:#3a4870; font-size:11px; font-family:Segoe UI;")
        hint.setAlignment(QtCore.Qt.AlignCenter)
        root.addWidget(hint)

    def _make_card(self, shortcut, header, body, accent):
        btn = QtWidgets.QPushButton()
        btn.setObjectName("modeBtn")
        btn.setFixedSize(240, 160)
        btn.setCursor(QtCore.Qt.PointingHandCursor)
        lay = QtWidgets.QVBoxLayout(btn)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)
        badge = QtWidgets.QLabel(shortcut)
        badge.setStyleSheet(f"color:{accent}; font-size:28px; font-weight:700; font-family:'Segoe UI';")
        lay.addWidget(badge)
        head = QtWidgets.QLabel(header)
        head.setStyleSheet(f"color:{accent}; font-size:14px; font-weight:700; font-family:'Segoe UI';")
        lay.addWidget(head)
        desc = QtWidgets.QLabel(body)
        desc.setStyleSheet("color:#8090b0; font-size:11px; font-family:'Segoe UI';")
        desc.setWordWrap(True)
        lay.addWidget(desc)
        lay.addStretch()
        return btn

    def _choose(self, mode):
        self.chosen_mode = mode
        self.accept()

    def keyPressEvent(self, ev):
        if ev.key() == QtCore.Qt.Key_1:
            self._choose("demo")
        elif ev.key() == QtCore.Qt.Key_2:
            self._choose("live")
        elif ev.key() == QtCore.Qt.Key_Escape:
            self.reject()
        else:
            super().keyPressEvent(ev)


# ═══════════════════════════════════════════════════════════════════
#  Main Window
# ═══════════════════════════════════════════════════════════════════
class LogicAnalyzer(QtWidgets.QMainWindow):

    COLORS = [
        '#00BFFF', '#00FF7F', '#FF6347', '#FFD700',
        '#DA70D6', '#FF8C00', '#7FFFD4', '#FF69B4',
    ]

    def __init__(self, mode="demo"):
        super().__init__()
        self._mode = mode   # "demo" | "live"
        title_suffix = "– Demo Mode" if mode == "demo" else "– Live Signal Mode"
        self.setWindowTitle(f"USB Logic Analyzer  {title_suffix}")
        self.setGeometry(80, 80, 1440, 820)
        self._apply_global_style()

        # ── Data ──────────────────────────────────────────────────────────
        self.n_channels    = 8
        self.sample_rate    = 1_000_000
        self.view_samples     = 2000
        self.channel_names = [
            "CH1", "CH2", "CH3", "CH4",
            "CH5", "CH6", "CH7", "CH8",
        ]
        self.data = (
            self._generate_data() if mode == "demo"
            else [np.zeros(5_000_000, dtype=np.uint8)
                  for _ in range(self.n_channels)]
        )
        self._data_len = len(self.data[0]) if mode == "demo" else 0
        self._capture_max = 5_000_000
        self._ch_visible   = [True] * self.n_channels

        # ── Central container ─────────────────────────────────────────────
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root_v = QtWidgets.QVBoxLayout(central)
        root_v.setContentsMargins(0, 0, 0, 0)
        root_v.setSpacing(0)

        # Toolbar
        root_v.addWidget(self._build_toolbar())

        # Body (plot + right panel)
        body = QtWidgets.QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        # ── Plot + Scrollbar ──────────────────────────────────────────────
        plot_container = QtWidgets.QVBoxLayout()
        plot_container.setContentsMargins(0, 0, 0, 0)
        plot_container.setSpacing(0)

        self.graphWidget = pg.PlotWidget(
            background='#0d1018',
            axisItems={'bottom': TimeAxisItem(
                orientation='bottom', sample_rate=self.sample_rate)}
        )
        self.graphWidget.setMouseEnabled(x=True, y=False)
        self.graphWidget.showGrid(x=True, y=False, alpha=0.2)
        self.graphWidget.sigXRangeChanged.connect(self._on_graph_xrange_changed)
        plot_container.addWidget(self.graphWidget, stretch=1)

        # Data scrollbar (hidden by default, shown when Freeze)
        self._data_scrollbar = QtWidgets.QScrollBar(QtCore.Qt.Horizontal)
        self._data_scrollbar.setStyleSheet("""
            QScrollBar:horizontal {
                background:#161926; height:16px; border:none; border-top:1px solid #2a3050;}
            QScrollBar::handle:horizontal {
                background:#3a6eff; min-width:40px; border-radius:3px; margin:2px;}
            QScrollBar::handle:horizontal:hover {background:#5580ff;}
            QScrollBar::add-line, QScrollBar::sub-line {width:0; height:0;}
            QScrollBar::add-page, QScrollBar::sub-page {background:#1e2336;}
        """)
        self._data_scrollbar.setVisible(False)
        self._data_scrollbar.valueChanged.connect(self._on_scroll_changed)
        plot_container.addWidget(self._data_scrollbar)

        plot_widget = QtWidgets.QWidget()
        plot_widget.setLayout(plot_container)
        
        # ── Data Table (B4 & B5) ──────────────────────────────────────────
        self._table_container = QtWidgets.QWidget()
        table_vlay = QtWidgets.QVBoxLayout(self._table_container)
        table_vlay.setContentsMargins(0, 0, 0, 0)
        table_vlay.setSpacing(0)
        
        # Search bar
        search_lay = QtWidgets.QHBoxLayout()
        search_lay.setContentsMargins(10, 5, 10, 5)
        search_lbl = QtWidgets.QLabel("Search Table:")
        search_lbl.setStyleSheet("color: #607090;")
        search_lay.addWidget(search_lbl)
        self._table_search_input = QtWidgets.QLineEdit()
        self._table_search_input.setPlaceholderText("Filter rows by hex, ascii, or frame summary...")
        self._table_search_input.setStyleSheet("background: #12151f; border: 1px solid #2a3050; padding: 4px; color: white;")
        self._table_search_input.textChanged.connect(self._filter_data_table)
        search_lay.addWidget(self._table_search_input)
        
        self._btn_export_csv = QtWidgets.QPushButton("Export CSV/JSON")
        self._btn_export_csv.setStyleSheet("background: #3a6eff; color: white; padding: 4px 12px; border-radius: 3px;")
        self._btn_export_csv.clicked.connect(self._show_export_menu)
        search_lay.addWidget(self._btn_export_csv)
        
        table_vlay.addLayout(search_lay)
        
        # Table widget
        self._data_table = QtWidgets.QTableWidget(0, 7)
        self._data_table.setHorizontalHeaderLabels([
            "Time (ms)", "Protocol", "Channel", "Frame", "Value (Hex)", "Value (ASCII)", "Sample Range"
        ])
        self._data_table.horizontalHeader().setStretchLastSection(True)
        self._data_table.horizontalHeader().setStyleSheet("QHeaderView::section {background: #161926; color: #a5b4fc; border: 1px solid #2a3050; padding: 4px;}")
        self._data_table.setStyleSheet("background: #0d1018; color: #a5b4fc; border: none; gridline-color: #2a3050;")
        self._data_table.verticalHeader().setVisible(False)
        self._data_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self._data_table.cellClicked.connect(self._on_table_cell_clicked)
        table_vlay.addWidget(self._data_table)
        
        # Hide table by default
        self._table_container.setVisible(False)
        
        # Use QSplitter to allow resizing between plot and table
        self._plot_table_splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        self._plot_table_splitter.addWidget(plot_widget)
        self._plot_table_splitter.addWidget(self._table_container)
        self._plot_table_splitter.setStretchFactor(0, 4)
        self._plot_table_splitter.setStretchFactor(1, 1)
        
        body.addWidget(self._plot_table_splitter, stretch=1)

        # ── Right panel ───────────────────────────────────────────────────
        self._panel = SettingsPanel(
            self.n_channels, self.COLORS, sample_rate=self.sample_rate)
        body.addWidget(self._panel)
        root_v.addLayout(body, stretch=1)
        body.setStretch(0, 1)
        body.setStretch(1, 0)

        # ── Status bar ────────────────────────────────────────────────────
        self._status = QtWidgets.QStatusBar()
        self._status.setStyleSheet(
            "QStatusBar{ background:#1a1d2e; color:#607090; font-size:12px; }")
        self.setStatusBar(self._status)

        self._mouse_coord_lbl = QtWidgets.QLabel("")
        self._mouse_coord_lbl.setStyleSheet(
            "color:#3a6eff; font-weight:bold; "
            "font-family:Segoe UI, Consolas; margin-right:15px;")
        self._status.addPermanentWidget(self._mouse_coord_lbl)

        if self._mode == "live":
            self._status.showMessage(
                "🔌  Live Signal Mode  |  Chọn cổng COM rồi nhấn  Connect  để bắt đầu nhận tín hiệu thật")
        else:
            self._status.showMessage(
                "Ready  |  Drag to pan  |  +/− to zoom  |  Click tool buttons to activate")

        # ── Plot init ─────────────────────────────────────────────────────
        self._setup_y_axis()
        self._panel.update_trigger_tooltips(self.channel_names)
        self._plot_waveform()
        self.VIEW_MS = 200
        self.graphWidget.setXRange(0, self.VIEW_MS, padding=0)
        self._update_y_range()

        # ── Measurement store ─────────────────────────────────────────────
        self._measurements = []    # list of (ch_idx, metric)

        # ── Connect panel signals ─────────────────────────────────────────
        self._panel.sig_channel_toggled.connect(self._on_ch_toggle)
        self._panel.sig_looping_changed.connect(self._on_looping)
        self._panel.sig_timer_changed.connect(self._on_timer_change)
        self._panel.sig_trigger_changed.connect(self._on_trigger)
        self._panel.sig_zoom_in.connect(self._zoom_in)
        self._panel.sig_zoom_out.connect(self._zoom_out)
        self._panel.sig_add_measurement.connect(self._on_add_measurement)
        self._panel.sig_del_measurement.connect(self._on_del_measurement)
        self._panel.sig_add_marker.connect(self._add_marker_at_center)
        self._panel.sig_clear_markers.connect(self._clear_markers)
        self._panel.sig_theme_changed.connect(self.apply_theme)
        self._panel.sig_del_analyzer.connect(self._on_del_analyzer)
        self._panel.set_view_info(0, self.VIEW_MS)

        # Real-time decode panel controls
        self._panel._rt_decode_cb.toggled.connect(self._on_realtime_toggled)
        self._panel._rt_interval_spin.valueChanged.connect(self._on_realtime_interval)

        # ── Drag state ────────────────────────────────────────────────────
        self._drag_start_x    = None
        self._drag_start_y    = None
        self._view_start_xrng = None
        self._view_start_yrng = None

        # ── Demo ──────────────────────────────────────────────────────────
        self._demo_running = False
        self._demo_timer   = QtCore.QTimer()
        self._demo_timer.setInterval(80)
        self._demo_timer.timeout.connect(self._demo_tick)

        # ── XRange debounce timer ─────────────────────────────────────────
        self._xrange_debounce_timer = QtCore.QTimer()
        self._xrange_debounce_timer.setSingleShot(True)
        self._xrange_debounce_timer.timeout.connect(self._plot_waveform)

        # ── Looping (repeat demo) ─────────────────────────────────────────
        self._loop_enabled = False
        self._trigger_info  = None       # (ch, edge)

        # ── Real-time auto-detect ─────────────────────────────────────────
        self._realtime_decode_enabled = False
        self._last_decode_time = 0
        self._decode_interval_ms = 500
        self._realtime_analyzer_items = []

        # ── Analyzers ─────────────────────────────────────────────────────
        from analyzer.service import AnalyzerService
        self._analyzer_service = AnalyzerService(
            sample_rate=self.sample_rate, num_channels=self.n_channels)
        self._analyzer_instances = []
        self._analyzer_items = []

        # ── Range management ─────────────────────────────────────────────
        self._range_mode  = False
        self._range_start = None
        self._range_rect  = None
        self._ranges      = []
        self._range_items = []

        # ── Timing markers ────────────────────────────────────────────────
        self._marker_mode  = False
        self._markers      = []          # [(ms, InfiniteLine)]
        self._marker_label = None

        # ── Hover timing measurement ──────────────────────────────────────
        self._hover_line = pg.InfiniteLine(
            angle=90, movable=False,
            pen=pg.mkPen('#8899bb', width=1.5, style=QtCore.Qt.DashLine)
        )
        self._hover_line.setVisible(False)
        self.graphWidget.addItem(self._hover_line)
        self._hover_measure_items = []
        self._hover_timer = QtCore.QElapsedTimer()
        self._hover_timer.start()
        self._hover_interval_ms = 33

        # ── Mouse hook ────────────────────────────────────────────────────
        scene = self.graphWidget.scene()
        scene.mousePressEvent   = self._scene_mouse_press
        scene.mouseMoveEvent    = self._scene_mouse_move
        scene.mouseReleaseEvent = self._scene_mouse_release
        scene.wheelEvent        = self._scene_wheel_event

        # ── Keyboard shortcut ─────────────────────────────────────────────
        self.graphWidget.installEventFilter(self)
        self.installEventFilter(self)

        # ── Serial state ─────────────────────────────────────────────────────
        self._serial_mode = False
        self._serial_worker = None
        self._capture_buf     = bytearray()            # Raw byte capture buffer
        self._serial_new_data = False
        self._frozen          = False                   # Freeze/Pause state
        self._scroll_pos      = 1.0                     # 0.0 = start, 1.0 = end (newest)
        self._serial_timer = QtCore.QTimer()
        self._serial_timer.setInterval(33)  # 30 FPS
        self._serial_timer.timeout.connect(self._serial_refresh)

        # ── Scan COM ports on startup ──────────────────────────────────
        if _HAS_SERIAL:
            self._scan_ports()

        # setGeometry moved to top of __init__

    # ═══════════════════════════════ STYLE ═══════════════════════════════ #
    def _apply_global_style(self):
        """Apply default (Dark) theme on startup."""
        self.apply_theme(list(THEMES.keys())[0])

    def apply_theme(self, name):
        """Apply a named theme to every visual element."""
        t = THEMES.get(name)
        if t is None:
            return
        self._current_theme = name

        # ── Window / global QSS ──────────────────────────────────────────
        win_bg = t["win_bg"]
        text   = t["text"]
        accent = t["accent"]
        subtext = t["subtext"]
        tb_bg  = t["toolbar_bg"]
        tb_brd = t["toolbar_border"]
        pb_bg  = t["panel_bg"]
        pb_brd = t["panel_border"]

        self.setStyleSheet(f"""
            QMainWindow {{ background:{win_bg}; }}
            QWidget      {{ background:{win_bg}; color:{text};
                           font-family:Segoe UI; font-size:11px; }}
            QToolTip     {{ background:{pb_bg}; color:{text};
                           border:1px solid {accent}; }}
            QStatusBar   {{ background:{tb_bg}; color:{subtext};
                           font-size:12px; }}
        """)

        # ── Toolbar widget ────────────────────────────────────────────────
        if hasattr(self, '_toolbar_widget'):
            self._toolbar_widget.setStyleSheet(
                f"background:{tb_bg}; border-bottom:1px solid {tb_brd};")

        # ── Right panel ───────────────────────────────────────────────────
        panel_ss = f"""
            QWidget#rightPanel {{
                background:{pb_bg};
                border-left:1px solid {pb_brd};
            }}
            QLabel       {{ color:{text}; font-family:Segoe UI; font-size:11px; }}
            QCheckBox    {{ color:{text}; font-family:Segoe UI;
                           font-size:11px; spacing:6px; }}
            QCheckBox::indicator {{
                width:14px; height:14px; border-radius:3px;
                border:1px solid {pb_brd}; background:{pb_bg}; }}
            QCheckBox::indicator:checked {{
                background:{accent}; border-color:{accent}; }}
            QPushButton  {{
                background:{pb_bg}; color:{subtext}; border:1px solid {pb_brd};
                border-radius:5px; padding:3px 8px;
                font-size:11px; font-family:Segoe UI; }}
            QPushButton:hover  {{
                background:{tb_bg}; color:{text}; border-color:{accent}; }}
            QPushButton:checked {{
                background:{accent}; color:#fff; border:2px solid {accent}; }}
            QComboBox, QSpinBox, QDoubleSpinBox {{
                background:{pb_bg}; color:{text}; border:1px solid {pb_brd};
                border-radius:4px; padding:2px 5px; font-size:11px; }}
            QScrollArea  {{ background:transparent; border:none; }}
            QListWidget  {{
                background:{win_bg}; color:{text}; border:1px solid {pb_brd};
                border-radius:4px; font-size:10px; }}
            QListWidget::item:selected {{ background:{tb_bg}; color:{text}; }}
            QLineEdit    {{
                background:{pb_bg}; color:{text}; border:1px solid {pb_brd};
                border-radius:4px; padding:2px 5px; font-size:11px; }}
            QGroupBox    {{
                color:{subtext}; font-size:10px; font-weight:600;
                border:1px solid {pb_brd}; border-radius:5px;
                margin-top:8px; padding-top:6px; }}
            QGroupBox::title {{ subcontrol-origin:margin; left:8px; }}
        """
        if hasattr(self, '_panel'):
            self._panel.setStyleSheet(panel_ss)
            # sync inner content widget background via stored reference
            if hasattr(self._panel, '_content_widget'):
                self._panel._content_widget.setStyleSheet(f"background:{pb_bg};")
            self._panel.mark_theme_active(name)

        # ── Plot area ─────────────────────────────────────────────────────
        if hasattr(self, 'graphWidget'):
            self.graphWidget.setBackground(t["plot_bg"])
            self.graphWidget.showGrid(x=True, y=False, alpha=t["grid_alpha"])
            ax = self.graphWidget.getAxis('left')
            ax.setPen(pg.mkPen(t["axis_pen"]))
            ax.setTextPen(pg.mkPen(t["axis_text"]))
            bx = self.graphWidget.getAxis('bottom')
            bx.setPen(pg.mkPen(t["axis_pen"]))
            bx.setTextPen(pg.mkPen(t["axis_text"]))
            # Only re-colour the bottom time label; left label removed (ticks carry channel names)
            self.graphWidget.setLabel(
                'bottom', 'Time (Samples)',
                **{'color': t["subtext"], 'font-size': '11pt'})
            self.graphWidget.getAxis('left').setLabel('')   # keep blank

        if hasattr(self, '_status'):
            self._status.showMessage(f"Theme applied: {name}")

    # ═══════════════════════════ TOOLBAR ══════════════════════════════════ #
    def _build_toolbar(self):
        # Outer container
        outer = QtWidgets.QWidget()
        outer.setFixedHeight(56)
        outer.setStyleSheet("background:#161926; border-bottom:1px solid #2a3050;")
        outer_lay = QtWidgets.QHBoxLayout(outer)
        outer_lay.setContentsMargins(0, 0, 0, 0)
        outer_lay.setSpacing(0)

        # ScrollArea to prevent button overlap when resizing
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea{background:transparent; border:none;}")
        scroll.setFixedHeight(56)

        bar = QtWidgets.QWidget()
        self._toolbar_widget = bar
        bar.setStyleSheet("background:#161926;")
        h = QtWidgets.QHBoxLayout(bar)
        h.setContentsMargins(14, 4, 14, 4);  h.setSpacing(6)

        logo = QtWidgets.QLabel("⚡ Logic Analyzer")
        logo.setStyleSheet("font-size:16px; font-weight:700; color:#3a6eff;")
        h.addWidget(logo);  h.addSpacing(10)

        def vsep():
            s = QtWidgets.QFrame()
            s.setFrameShape(QtWidgets.QFrame.VLine)
            s.setStyleSheet("color:#2a3050;")
            return s

        # Button styles WITHOUT min-width
        N = """QPushButton {
            background:#1e2336; color:#8899bb; border:1px solid #2a3050;
            border-radius:6px; padding:5px 12px; font-size:12px; font-weight:600;}
            QPushButton:hover {background:#2a3050;color:#c8d8f0;border-color:#3a6eff;}"""
        A = """QPushButton {
            background:#1a3a8f; color:#fff; border:2px solid #3a6eff;
            border-radius:6px; padding:5px 12px; font-size:12px; font-weight:700;}"""
        self._BTN_NORMAL = N;  self._BTN_ACTIVE = A

        # ── Mode badge (Live mode only) ─────────────────────────
        if self._mode == "live":
            live_badge = QtWidgets.QLabel("● LIVE")
            live_badge.setStyleSheet(
                "color:#00ff88; font-size:13px; font-weight:700;"
                "background:rgba(0,200,100,0.12); border:1px solid #00c878;"
                "border-radius:6px; padding:3px 10px; font-family:Segoe UI;")
            h.addWidget(live_badge)
            h.addWidget(vsep())

        self._btn_demo = QtWidgets.QPushButton("▶ Demo")
        self._btn_demo.setStyleSheet(N)
        self._btn_demo.clicked.connect(self._toggle_demo)
        if self._mode == "live":
            self._btn_demo.hide()

        # ── Freeze button ─────────────────────────────────────
        self._btn_freeze = QtWidgets.QPushButton("⏸ Freeze")
        self._btn_freeze.setStyleSheet(N)
        self._btn_freeze.setToolTip("Freeze: dừng cập nhật để phân tích + cuộn lại xem")
        self._btn_freeze.clicked.connect(self._toggle_freeze)

        self._btn_analyzer = QtWidgets.QPushButton("🔍 Auto-Detect")
        self._btn_analyzer.setStyleSheet(N)
        self._btn_analyzer.clicked.connect(self._run_autodetect)

        self._btn_manual = QtWidgets.QPushButton("⚙ Manual")
        self._btn_manual.setStyleSheet(N)
        self._btn_manual.clicked.connect(self._run_manual_decode)

        self._btn_range = QtWidgets.QPushButton("📐 Range")
        self._btn_range.setStyleSheet(N);  self._btn_range.setCheckable(True)
        self._btn_range.clicked.connect(self._toggle_range_mode)

        self._btn_marker = QtWidgets.QPushButton("⏱ Marker")
        self._btn_marker.setStyleSheet(N);  self._btn_marker.setCheckable(True)
        self._btn_marker.clicked.connect(self._toggle_marker_mode)

        self._btn_export = QtWidgets.QPushButton("💾 Export")
        self._btn_export.setStyleSheet(N)
        self._btn_export.clicked.connect(self._show_export_menu)

        for btn in (self._btn_demo, self._btn_freeze, self._btn_analyzer,
                    self._btn_manual, self._btn_range, self._btn_marker,
                    self._btn_export):
            h.addWidget(btn);  h.addWidget(vsep())

        # ── Serial Port (USB CDC) ───────────────────────────────────────
        SCS = ("QComboBox{background:#1e2336;color:#c8d8f0;"
               "border:1px solid #2a3050;border-radius:5px;"
               "padding:3px 6px;font-size:12px;}"
               "QComboBox::drop-down{border:none;}"
               "QComboBox QAbstractItemView{background:#1e2336;"
               "color:#c8d8f0;selection-background-color:#2a3050;}")
        BSS = ("QPushButton{background:#1e2336;color:#8899bb;"
               "border:1px solid #2a3050;border-radius:5px;"
               "padding:4px 8px;font-size:13px;font-weight:600;}"
               "QPushButton:hover{background:#2a3050;color:#c8d8f0;"
               "border-color:#3a6eff;}")

        self._port_combo = QtWidgets.QComboBox()
        self._port_combo.setFixedWidth(100)
        self._port_combo.setStyleSheet(SCS)
        self._port_combo.setToolTip("Chọn cổng COM (STM32 USB CDC)")
        if not _HAS_SERIAL:
            self._port_combo.addItem("pyserial n/a")
            self._port_combo.setEnabled(False)

        self._btn_scan = QtWidgets.QPushButton("↺")
        self._btn_scan.setFixedWidth(28)
        self._btn_scan.setStyleSheet(BSS)
        self._btn_scan.setToolTip("Quét / làm mới danh sách cổng COM")
        self._btn_scan.clicked.connect(self._scan_ports)

        _LIVE_CONNECT_SS = (
            "QPushButton{background:#00c878;color:#000;border:none;"
            "border-radius:6px;padding:5px 12px;font-size:12px;font-weight:700;}"
            "QPushButton:hover{background:#00e890;}"
        )
        self._btn_connect = QtWidgets.QPushButton("🔌 Connect")
        self._btn_connect.setStyleSheet(_LIVE_CONNECT_SS if self._mode == "live" else N)
        self._btn_connect.setToolTip("Kết nối / ngắt STM32 qua USB CDC")
        self._btn_connect.setEnabled(_HAS_SERIAL)
        self._btn_connect.clicked.connect(self._toggle_connect)

        h.addWidget(self._port_combo)
        h.addWidget(self._btn_scan)
        h.addWidget(vsep())
        h.addWidget(self._btn_connect)

        h.addStretch()

        # ── Zoom In / Zoom Out ──────────────────────────────────────────
        ZS = """QPushButton{
            background:#1e2336;color:#8899bb;border:1px solid #2a3050;
            border-radius:5px;padding:4px 10px;font-size:14px;font-weight:700;}
            QPushButton:hover{background:#2a3050;color:#c8d8f0;border-color:#3a6eff;}"""

        self._btn_zoom_in  = QtWidgets.QPushButton("🔍 +")
        self._btn_zoom_out = QtWidgets.QPushButton("🔍 −")
        for zb, tt, slot in [
            (self._btn_zoom_in,  "Zoom In  (Ctrl ++)",  self._zoom_in),
            (self._btn_zoom_out, "Zoom Out  (Ctrl +−)", self._zoom_out),
        ]:
            zb.setStyleSheet(ZS)
            zb.setFixedWidth(55)
            zb.setToolTip(tt)
            zb.clicked.connect(slot)
            h.addWidget(zb)

        scroll.setWidget(bar)
        outer_lay.addWidget(scroll)
        return outer

    # ═══════════════════════════ KEY EVENTS ══════════════════════════════ #
    def keyPressEvent(self, ev):
        key  = ev.key()
        ctrl = ev.modifiers() & QtCore.Qt.ControlModifier

        is_plus  = key in (QtCore.Qt.Key_Plus, QtCore.Qt.Key_Equal)
        is_minus = key == QtCore.Qt.Key_Minus

        # Ctrl + / Ctrl -  →  zoom
        if ctrl and is_plus:   self._zoom_in();   return
        if ctrl and is_minus:  self._zoom_out();  return

        # + (no Ctrl) inside Timing Marker mode  →  add marker at centre
        if is_plus and self._marker_mode:
            self._add_marker_at_center();  return

        # + (no Ctrl, no special mode)  →  add measurement from panel picker
        if is_plus:
            self._panel._emit_add_measurement();  return

        super().keyPressEvent(ev)

    def eventFilter(self, obj, ev):
        if ev.type() == QtCore.QEvent.KeyPress:
            self.keyPressEvent(ev)
            return True
        return False

    # ═══════════════════════════ ZOOM ════════════════════════════════════ #
    def _zoom_in(self, anchor_ms=None):
        xr  = self.graphWidget.viewRange()[0]
        mid = anchor_ms if anchor_ms is not None else (xr[0] + xr[1]) / 2
        hw  = (xr[1] - xr[0]) / 2 * 0.7       # shrink by 30 %
        hw  = max(hw, 10)                       # min 10 ms window
        # keep the anchor point fixed: shift window so mid stays under cursor
        ratio = (mid - xr[0]) / max(xr[1] - xr[0], 1e-9)
        x0 = mid - ratio * hw * 2
        x1 = x0 + hw * 2
        max_x = self._data_len if self._data_len > 0 else self.view_samples
        x0 = max(0, x0);  x1 = min(max_x, x1)
        self.graphWidget.setXRange(x0, x1, padding=0)
        self._panel.set_view_info(x0, x1)
        self._status.showMessage(f"Zoom IN  |  {x0:.0f} – {x1:.0f} ms  (scroll down to zoom out)")

    def _zoom_out(self, anchor_ms=None):
        xr  = self.graphWidget.viewRange()[0]
        mid = anchor_ms if anchor_ms is not None else (xr[0] + xr[1]) / 2
        hw  = (xr[1] - xr[0]) / 2 * 1 / 0.7   # expand by ~43 %
        ratio = (mid - xr[0]) / max(xr[1] - xr[0], 1e-9)
        x0 = mid - ratio * hw * 2
        x1 = x0 + hw * 2
        max_x = self._data_len if self._data_len > 0 else self.view_samples
        x0 = max(0, x0);  x1 = min(max_x, x1)
        self.graphWidget.setXRange(x0, x1, padding=0)
        self._panel.set_view_info(x0, x1)
        self._status.showMessage(f"Zoom OUT  |  {x0:.0f} – {x1:.0f} ms  (scroll up to zoom in)")

    def _scene_wheel_event(self, ev):
        """Zoom in/out at the cursor position using the mouse wheel."""
        delta = ev.delta() if hasattr(ev, 'delta') else ev.angleDelta().y()
        vb    = self.graphWidget.getViewBox()
        # Map the cursor scene position to the data (time) coordinate
        scene_pos  = ev.scenePos()
        anchor_ms  = vb.mapSceneToView(scene_pos).x()
        if delta > 0:
            self._zoom_in(anchor_ms=anchor_ms)
        else:
            self._zoom_out(anchor_ms=anchor_ms)
        ev.accept()

    # ══════════════════════════ MEASUREMENT ═══════════════════════════════ #
    def _compute_measurement(self, ch_idx, metric):
        """Tính giá trị đo từ toàn bộ dữ liệu kênh ch_idx."""
        sig    = self.data[ch_idx].astype(float)
        n      = len(sig)
        diff   = np.diff(sig)
        rising = np.where(diff > 0)[0]   # sample index trước cạnh lên

        if metric == "Frequency":
            if len(rising) < 2:
                return "N/A (< 2 edges)"
            avg_period_samples = np.diff(rising).mean()
            freq_hz = self.sample_rate / avg_period_samples
            if freq_hz >= 1_000_000:
                return f"{freq_hz/1_000_000:.3f} MHz"
            elif freq_hz >= 1000:
                return f"{freq_hz/1000:.3f} kHz"
            else:
                return f"{freq_hz:.2f} Hz"

        elif metric == "Period":
            if len(rising) < 2:
                return "N/A (< 2 edges)"
            avg_period_us = np.diff(rising).mean()
            if avg_period_us >= 1000:
                return f"{avg_period_us/1000:.3f} ms"
            else:
                return f"{avg_period_us:.2f} µs"

        elif metric == "PW-High":
            hi_us = int(sig.sum())
            if hi_us >= 1000:
                return f"{hi_us/1000:.2f} ms ({hi_us/n*100:.1f}%)"
            else:
                return f"{hi_us} µs ({hi_us/n*100:.1f}%)"

        elif metric == "PW-Low":
            lo_us = int((1 - sig).sum())
            if lo_us >= 1000:
                return f"{lo_us/1000:.2f} ms ({lo_us/n*100:.1f}%)"
            else:
                return f"{lo_us} µs ({lo_us/n*100:.1f}%)"

        elif metric == "Duty Cycle":
            return f"{sig.mean()*100:.2f} %"

        return "?"

    def _on_add_measurement(self, ch_idx, metric):
        try:
            value = self._compute_measurement(ch_idx, metric)
            self._measurements.append((ch_idx, metric))
            self._panel.add_measurement_row(f"CH{ch_idx+1}", metric, value)
            self._status.showMessage(
                f"Measurement: CH{ch_idx+1} {metric} = {value}")
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._status.showMessage(f"Lỗi đo lường: {e}")

    def _on_del_measurement(self, row):
        if 0 <= row < len(self._measurements):
            self._measurements.pop(row)

    # ══════════════════════════ DEMO ══════════════════════════════════════ #
    def _toggle_demo(self):
        if not self._demo_running:
            self._demo_running = True
            self._demo_timer.start()
            self._btn_demo.setText("⏹  Stop Demo")
            self._btn_demo.setStyleSheet(self._BTN_ACTIVE)
            # Nếu đã đặt trigger thì bắt đầu từ vị trí trigger, không thì từ 0
            win   = self.VIEW_MS
            start = getattr(self, '_trigger_pos_ms', 0)
            x0    = max(0, start - 10)   # hiện 10ms trước trigger
            x1    = x0 + win
            self.graphWidget.setXRange(x0, x1, padding=0)
            self._panel.set_view_info(x0, x1)
            if start > 0:
                self._status.showMessage(
                    f"▶ Demo từ trigger @ {start:.0f} ms – trục thời gian đang tiến…")
            else:
                self._status.showMessage("▶ Demo đang chạy – trục thời gian đang tiến…")
        else:
            self._demo_running = False
            self._demo_timer.stop()
            self._btn_demo.setText("▶  Start Demo")
            self._btn_demo.setStyleSheet(self._BTN_NORMAL)
            self._status.showMessage("Demo stopped")

    def _demo_tick(self):
        """Trượt view window sang phải mỗi tick → trục thời gian chạy tiến.
        Data protocol giữ tĩnh (đã tạo sẵn đủ dài), view cuộn qua data.
        Khi đến cuối: nếu Looping bật thì quay về đầu, không thì dừng demo.
        """
        shift = 6   # số ms tiến mỗi tick (~80ms interval → ~75ms/s thực)
        xr    = self.graphWidget.viewRange()[0]
        yr    = self.graphWidget.viewRange()[1]
        win   = xr[1] - xr[0]          # độ rộng cửa sổ hiện tại

        new_x0 = xr[0] + shift
        new_x1 = xr[1] + shift

        if new_x1 >= self.view_samples:
            if self._loop_enabled:
                # Quay về đầu
                new_x0 = 0
                new_x1 = win
            else:
                # Dừng ở cuối, không cuộn thêm
                new_x0 = max(0, self.view_samples - win)
                new_x1 = self.view_samples
                self._demo_running = False
                self._demo_timer.stop()
                self._btn_demo.setText("▶  Start Demo")
                self._btn_demo.setStyleSheet(self._BTN_NORMAL)
                self._status.showMessage(
                    "Demo ended – nhấn ▶ Start Demo để phát lại, "
                    "hoặc bật Looping để lặp tự động")

        self._plot_waveform()
        self.graphWidget.setXRange(new_x0, new_x1, padding=0)
        self.graphWidget.setYRange(yr[0], yr[1], padding=0)
        self._panel.set_view_info(new_x0, new_x1)
        self._redraw_overlays()
        self._status.showMessage(
            f"⏱  Demo  |  {new_x0:.0f} – {new_x1:.0f} ms  "
            f"| Drag to pan  |  Scroll to zoom")

    # ═══════════════════════ DEVICE SETTING SLOTS ═════════════════════════ #
    def _on_ch_toggle(self, ch_idx, visible):
        self._ch_visible[ch_idx] = visible
        self._plot_waveform()
        xr = self.graphWidget.viewRange()[0]
        yr = self.graphWidget.viewRange()[1]
        self.graphWidget.setXRange(xr[0], xr[1], padding=0)
        self.graphWidget.setYRange(yr[0], yr[1], padding=0)
        self._redraw_overlays()
        state = "ON" if visible else "OFF"
        self._status.showMessage(
            f"CH{ch_idx+1} display {state}")

    def _on_looping(self, enabled):
        self._loop_enabled = enabled
        self._status.showMessage(
            f"Looping {'ENABLED' if enabled else 'DISABLED'}")

    def _on_timer_change(self, ms):
        self._status.showMessage(f"Timer set to {ms:.0f} ms")

    def _raw_data_bytes(self) -> bytes:
        """Trả về dữ liệu 8 kênh ở dạng một byte mỗi mẫu cho cả Demo và Live."""
        n = self._data_len
        if n <= 0:
            return b""
        if len(self._capture_buf) >= n:
            return bytes(self._capture_buf[:n])

        packed = np.zeros(n, dtype=np.uint8)
        for ch in range(min(self.n_channels, len(self.data))):
            channel = np.asarray(self.data[ch][:n], dtype=np.uint8) & 1
            packed |= channel << ch
        return packed.tobytes()

    def _on_trigger(self, dummy_ch, pattern):
        if pattern == "XXXXXXXX":
            self._trigger_info = None
            if hasattr(self, '_trigger_line'):
                self.graphWidget.removeItem(self._trigger_line)
                delattr(self, '_trigger_line')
            self._status.showMessage("Đã tắt trigger.")
            return

        self._trigger_info = (dummy_ch, pattern)
        raw_data = self._raw_data_bytes()
        n = len(raw_data)
        if n < 2: return
        
        self._status.showMessage(f"Đang tìm pattern {pattern}...")
        
        arr = np.frombuffer(raw_data, dtype=np.uint8)
        arr_prev = arr[:-1]
        arr_curr = arr[1:]
        mask = np.ones(n - 1, dtype=bool)
        
        has_edge = False
        
        for ch, pat in enumerate(pattern):
            if pat == 'X':
                continue
                
            ch_prev = (arr_prev >> ch) & 1
            ch_curr = (arr_curr >> ch) & 1
            
            if pat == '1':
                mask &= (ch_curr == 1)
            elif pat == '0':
                mask &= (ch_curr == 0)
            elif pat == '↑':
                mask &= (ch_prev == 0) & (ch_curr == 1)
                has_edge = True
            elif pat == '↓':
                mask &= (ch_prev == 1) & (ch_curr == 0)
                has_edge = True
            elif pat == '↕':
                mask &= (ch_prev != ch_curr)
                has_edge = True

        hits = np.where(mask)[0]
        
        if len(hits) == 0:
            self._status.showMessage(f"Không tìm thấy pattern: {pattern}")
            return
            
        xr = self.graphWidget.viewRange()[0]
        center_pos = int((xr[0] + xr[1]) / 2)
        
        # Tìm vị trí ĐẦU TIÊN sau điểm giữa màn hình hiện tại
        valid_hits = hits[hits > center_pos]
        
        if len(valid_hits) == 0:
            # Wrap around về đầu
            valid_hits = hits
            
        pos = valid_hits[0] + (1 if has_edge else 0)
        self._trigger_pos_ms = pos
        
        # Pan đồ thị (giữ 10% pre-trigger)
        win = xr[1] - xr[0]
        new_x0 = max(0, pos - win * 0.1)
        new_x1 = new_x0 + win
        
        yr = self.graphWidget.viewRange()[1]
        self.graphWidget.setXRange(new_x0, new_x1, padding=0)
        self._plot_waveform()
        self.graphWidget.setYRange(yr[0], yr[1], padding=0)
        
        # C4: Add pg.InfiniteLine marker for trigger position
        if not hasattr(self, '_trigger_line'):
            self._trigger_line = pg.InfiniteLine(angle=90, pen=pg.mkPen('#ffaa00', width=2, style=QtCore.Qt.DashLine))
            self.graphWidget.addItem(self._trigger_line)
        self._trigger_line.setPos(pos)
        
        self._redraw_overlays()
        
        self._status.showMessage(f"Tìm thấy pattern {pattern} tại vị trí {pos:,}.")
        
        # Auto-freeze nếu đang live (để người dùng xem được, không bị trôi)
        if not self._frozen and self._serial_mode:
            self._toggle_freeze()

    def _find_trigger_in_buffer(self, dummy_ch, pattern, last=True) -> Optional[int]:
        """Tìm vị trí trigger trong capture buffer dựa trên pattern."""
        raw_data = self._raw_data_bytes()
        n = len(raw_data)
        if n < 2:
            return None
        
        arr = np.frombuffer(raw_data, dtype=np.uint8)
        arr_prev = arr[:-1]
        arr_curr = arr[1:]
        mask = np.ones(n - 1, dtype=bool)
        
        has_edge = False
        for ch, pat in enumerate(pattern):
            if pat == 'X':
                continue
            ch_prev = (arr_prev >> ch) & 1
            ch_curr = (arr_curr >> ch) & 1
            
            if pat == '1':
                mask &= (ch_curr == 1)
            elif pat == '0':
                mask &= (ch_curr == 0)
            elif pat == '↑':
                mask &= (ch_prev == 0) & (ch_curr == 1)
                has_edge = True
            elif pat == '↓':
                mask &= (ch_prev == 1) & (ch_curr == 0)
                has_edge = True
            elif pat == '↕':
                mask &= (ch_prev != ch_curr)
                has_edge = True
                
        hits = np.where(mask)[0]
        if len(hits) == 0:
            return None
            
        if last:
            idx = hits[-1]
        else:
            idx = hits[0]
            
        return idx + (1 if has_edge else 0)
    # ══════════════════════════ ANALYZER ══════════════════════════════════ #
    def _find_best_signal_window(self, window_size=None):
        """
        Quét toàn bộ capture buffer, tìm vùng có nhiều tín hiệu nhất.
        Trả về (start_index, activity_count) hoặc None nếu buffer rỗng.
        """
        total = len(self._capture_buf)
        if total == 0:
            return None
        if window_size is None:
            window_size = self.view_samples  # 2000
        if total <= window_size:
            return (0, 0)

        best_start = 0
        best_activity = 0
        # Quét buffer với bước nhảy = 1/4 window để không bỏ sót
        step = max(1, window_size // 4)
        for start in range(0, total - window_size, step):
            chunk = self._capture_buf[start:start + window_size]
            # Đếm số lần tín hiệu thay đổi (transitions)
            activity = sum(1 for i in range(1, len(chunk)) if chunk[i] != chunk[i-1])
            if activity > best_activity:
                best_activity = activity
                best_start = start

        return (best_start, best_activity)
    def _on_scroll_changed(self, value):
        if self._data_len == 0: return
        max_val = self._data_scrollbar.maximum()
        if max_val == 0: return
        
        ratio = value / max_val
        total = self._data_len
        win = self.graphWidget.viewRange()[0][1] - self.graphWidget.viewRange()[0][0]
        max_start = max(0, total - win)
        
        start = ratio * max_start
        self.graphWidget.setXRange(start, start + win, padding=0)

    def _on_graph_xrange_changed(self):
        if not hasattr(self, '_analyzer_items'):
            return
        xr = self.graphWidget.viewRange()[0]
        # B6: Bubble text optimization - Hide annotations when zoomed out
        win = xr[1] - xr[0]
        show_text = win < 100_000  # < 100ms
        
        for item in self._analyzer_items:
            if isinstance(item, pg.TextItem) and not getattr(item, 'is_protocol_label', False):
                if not show_text:
                    item.setVisible(False)
                else:
                    # Viewport culling: only show text items inside the current viewport range (+/- padding)
                    pos_x = item.pos().x()
                    pad = max(100, win * 0.05)
                    in_view = (xr[0] - pad <= pos_x <= xr[1] + pad)
                    item.setVisible(in_view)
        
        # Debounce the waveform redraw to let PyQtGraph scale natively during active zoom/pan
        self._xrange_debounce_timer.start(50)

    def _scroll_to_position(self, start_index):
        """
        Di chuyển cửa sổ hiển thị đến vị trí start_index.
        """
        win = self.view_samples
        new_x0 = max(0, start_index - win // 2)
        new_x1 = new_x0 + win
        self.graphWidget.setXRange(new_x0, new_x1, padding=0)
        self._plot_waveform()
        self._redraw_overlays()

    def _run_autodetect(self):
        """Chạy Auto-Detect trên dữ liệu trong Viewport hiện tại, tạo Analyzer Instances."""
        xr = self.graphWidget.viewRange()[0]
        start = max(0, int(xr[0]))
        end = min(self._data_len, int(xr[1]))
        if end - start < 100:
            self._status.showMessage("Vùng hiển thị quá nhỏ để Auto-Detect.")
            return
            
        raw = self._raw_data_bytes()[start:end]
        try:
            with open("debug_capture.raw", "wb") as f:
                f.write(raw)
        except Exception:
            pass
        self._status.showMessage(f"Đang Auto-Detect trên {end - start} mẫu...")
        
        # Gọi service để gợi ý instances (sẽ làm hộp thoại xác nhận sau)
        suggested = self._analyzer_service.suggest_instances(raw)
        
        if not suggested:
            self._status.showMessage("Không phát hiện giao thức nào trong vùng này.")
            return
            
        # Hiển thị dialog xác nhận (D1 & D2)
        msg = "Phát hiện các giao thức sau trong vùng dữ liệu hiện tại:\n\n"
        for inst in suggested:
            # Format channel string
            cfg = inst.config
            if inst.protocol == "UART":
                ch_str = f"CH{cfg.get('channel', -1) + 1}"
            elif inst.protocol == "I2C":
                ch_str = f"SCL:CH{cfg.get('scl_ch', -1) + 1}, SDA:CH{cfg.get('sda_ch', -1) + 1}"
            elif inst.protocol == "SPI":
                ch_str = f"CS:CH{cfg.get('cs_ch', -1) + 1}, CLK:CH{cfg.get('sck_ch', -1) + 1}, MISO:CH{cfg.get('miso_ch', -1) + 1}, MOSI:CH{cfg.get('mosi_ch', -1) + 1}"
            elif inst.protocol == "I2S":
                ch_str = f"WS:CH{cfg.get('ws_ch', -1) + 1}, SD:CH{cfg.get('sd_ch', -1) + 1}, SCK:CH{cfg.get('sck_ch', -1) + 1}"
            else:
                ch_str = str(cfg)
                
            msg += f"- {inst.protocol} ({ch_str})\n"
            
        msg += "\nBạn có muốn thêm và giải mã trên TOÀN BỘ dữ liệu không?"
        
        reply = QtWidgets.QMessageBox.question(
            self, "Kết quả Auto-Detect", msg,
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No
        )
        
        if reply != QtWidgets.QMessageBox.Yes:
            self._status.showMessage("Đã hủy Auto-Detect.")
            return
            
        # Thêm các instance vào danh sách và decode toàn bộ buffer
        self._status.showMessage(f"Đang giải mã {len(suggested)} analyzer...")
        self._analyzer_instances.clear()
        full_buffer = bytes(self._capture_buf[:self._data_len])
        for inst in suggested:
            self._analyzer_service.decode_instance(inst, full_buffer)
            self._analyzer_instances.append(inst)
            
        self._sync_analyzer_list()
        
        protocols = ', '.join([inst.protocol for inst in suggested])
        self._status.showMessage(f"Đã thêm Analyzer: {protocols} (áp dụng trên toàn buffer)")



    def _sync_analyzer_list(self):
        names = [inst.name for inst in self._analyzer_instances]
        self._panel.update_analyzers(names)
        
        # Đồng thời cập nhật nhãn kênh và data table
        self._update_channel_labels_from_results([i.result for i in self._analyzer_instances if i.result])
        self._populate_data_table()
        
        self._clear_analyzer_items(self._analyzer_items)
        for inst in self._analyzer_instances:
            if inst.result and inst.result.annotations:
                self._draw_decode_result(inst.result, self._analyzer_items)
                
        self._redraw_overlays()

    def _on_del_analyzer(self, idx):
        if 0 <= idx < len(self._analyzer_instances):
            proto = self._analyzer_instances[idx].protocol
            del self._analyzer_instances[idx]
            self._sync_analyzer_list()
            self._status.showMessage(f"Đã xóa Analyzer: {proto}")

    def _update_channel_labels_from_results(self, results):
        """
        Sau khi auto-detect, cập nhật nhãn trục Y để hiển thị tên giao thức
        và vai trò của từng kênh.
        Ví dụ: "CH1" → "CH1: UART TX", "CH2" → "CH2: I2C SCL"
        """
        # Khôi phục nhãn gốc trước
        new_names = [f"CH{i+1}" for i in range(self.n_channels)]

        for result in results:
            protocol = result.protocol
            # Lấy channel mapping từ annotations
            ch_role_map = {}  # {ch_index: role_name}

            # Ưu tiên lấy từ config của decoder
            config = result.config
            if protocol == "UART":
                ch = config.get('channel', None)
                if ch is not None:
                    # Kiểm tra xem đã có kênh nào được gán là UART TX chưa
                    has_tx = any("UART TX" in name for name in new_names)
                    ch_role_map[ch] = "UART RX" if has_tx else "UART TX"
            elif protocol == "I2C":
                scl = config.get('scl_ch', None)
                sda = config.get('sda_ch', None)
                if scl is not None:
                    ch_role_map[scl] = "I2C SCL"
                if sda is not None:
                    ch_role_map[sda] = "I2C SDA"
            elif protocol == "SPI":
                for role, key in [("SPI CS",   'cs_ch'),
                                   ("SPI CLK",  'sck_ch'),
                                   ("SPI MOSI", 'mosi_ch'),
                                   ("SPI MISO", 'miso_ch')]:
                    ch = config.get(key, None)
                    if ch is not None:
                        ch_role_map[ch] = role
            elif protocol == "I2S":
                for role, key in [("I2S SCK", 'sck_ch'),
                                   ("I2S WS",  'ws_ch'),
                                   ("I2S SD",  'sd_ch')]:
                    ch = config.get(key, None)
                    if ch is not None:
                        ch_role_map[ch] = role

            # Fallback: lấy channel từ annotations nếu config không có
            if not ch_role_map and result.annotations:
                for ann in result.annotations:
                    ch = ann.channel
                    if ch is not None and 0 <= ch < self.n_channels:
                        ch_role_map[ch] = protocol
                        break  # chỉ lấy kênh đầu tiên nếu không biết role

            # Cập nhật tên
            for ch_idx, role in ch_role_map.items():
                if 0 <= ch_idx < self.n_channels:
                    new_names[ch_idx] = f"CH{ch_idx+1}: {role}"

        self.channel_names = new_names
        self._setup_y_axis()
        self._panel.update_trigger_tooltips(self.channel_names)

    def _reset_channel_labels(self):
        """Đặt lại nhãn kênh về mặc định CH1–CH8."""
        self.channel_names = [f"CH{i+1}" for i in range(self.n_channels)]
        self._setup_y_axis()
        self._panel.update_trigger_tooltips(self.channel_names)
        self._status.showMessage("Đã reset nhãn kênh về mặc định.")



    def _clear_analyzer_items(self, items):
        for item in items:
            self.graphWidget.removeItem(item)
        items.clear()

    def _decode_realtime(self):
        """Decode Real-time: chạy decode cho tất cả các instances đang active."""
        if not self._analyzer_instances:
            return
            
        xr = self.graphWidget.viewRange()[0]
        start = max(0, int(xr[0]))
        end = min(self._data_len, int(xr[1]))
        if end <= start:
            return
            
        raw = self._raw_data_bytes()[start:end]
        self._clear_analyzer_items(self._realtime_analyzer_items)
        
        for inst in self._analyzer_instances:
            self._analyzer_service.decode_instance(inst, raw)
            if inst.result:
                # Decoder trả vị trí tương đối theo viewport. Một Annotation có
                # thể xuất hiện đồng thời ở result.annotations và frame.annotations,
                # vì vậy chỉ dịch mỗi object đúng một lần.
                shifted_annotations = set()
                for ann in inst.result.annotations:
                    ann.start_sample += start
                    ann.end_sample += start
                    shifted_annotations.add(id(ann))
                for fr in inst.result.frames:
                    fr.start_sample += start
                    fr.end_sample += start
                    for ann in fr.annotations:
                        if id(ann) not in shifted_annotations:
                            ann.start_sample += start
                            ann.end_sample += start
                            shifted_annotations.add(id(ann))
                self._draw_decode_result(inst.result, self._realtime_analyzer_items)
                
        self._redraw_overlays()

    def _on_realtime_toggled(self, enabled):
        self._realtime_decode_enabled = enabled
        if not enabled:
            self._clear_analyzer_items(self._realtime_analyzer_items)
        self._status.showMessage(
            f"Real-time auto-detect {'ENABLED' if enabled else 'DISABLED'}")

    def _on_realtime_interval(self, value):
        self._decode_interval_ms = value
        self._status.showMessage(f"Real-time decode interval: {value} ms")

    def _draw_decode_result(self, result, item_store=None):
        """Vẽ DecodeResult lên waveform với tooltip support."""
        from analyzer import AnnotationAdapter

        if item_store is None:
            item_store = self._analyzer_items

        adapter = AnnotationAdapter()
        gui_items = adapter.to_gui_format(result)

        # Tìm channel chính từ annotations để làm fallback và đặt nhãn protocol
        channel = 0
        for item in gui_items:
            if item.get('channel') is not None:
                channel = item['channel']
                break

        row_offsets = {
            'control': 0.35,
            'data': 0.15,
            'error': -0.05,
        }

        for item in gui_items:
            start = item['start']
            row_offset = row_offsets.get(item.get('row', 'data'), 0.15)
            color = item.get('color', '#3a6eff')
            tooltip = item.get('tooltip', '')

            item_channel = item.get('channel')
            if item_channel is not None:
                item_y_base = item_channel * 2 + 1.2
            else:
                item_y_base = channel * 2 + 1.2

            txt = pg.TextItem(text=f" {item['text']} ", color='#ffffff', anchor=(0, 0.5))
            txt.fill = pg.mkBrush(color)
            txt.setPos(start, item_y_base + row_offset)

            # Tooltip support
            if tooltip:
                txt.setToolTip(tooltip)

            self.graphWidget.addItem(txt)
            item_store.append(txt)

        # Protocol label
        label_text = f"[{result.protocol}]"
        if result.warnings:
            label_text += f" ⚠ {len(result.warnings)}"
        lbl = pg.TextItem(text=label_text, color='#ffe080', anchor=(0, 1))
        lbl.is_protocol_label = True
        lbl.setPos(2, channel * 2 + 1.8)

        # Tooltip cho protocol label
        if result.warnings:
            warning_text = "\n".join(result.warnings[:3])
            lbl.setToolTip(f"{result.protocol}\n\nWarnings:\n{warning_text}")
        else:
            stats_text = "\n".join([f"{k}: {v}" for k, v in result.stats.items()])
            lbl.setToolTip(f"{result.protocol}\n\nStats:\n{stats_text}")

        self.graphWidget.addItem(lbl)
        item_store.append(lbl)

    def _run_manual_decode(self):
        """Mở dialog để cấu hình decoder thủ công."""
        dialog = AddAnalyzerDialog(self.n_channels, self)
        if dialog.exec_() != QtWidgets.QDialog.Accepted:
            return

        cfg = dialog.result_data()
        proto = cfg['protocol']
        channels = cfg['channels']
        params = cfg.get('params', {})

        self._status.showMessage(f"Đang tạo Analyzer {proto} thủ công...")

        # Build config mapping
        config = {}
        if proto == 'UART':
            config['channel'] = channels.get('TX', 0)
            config['baud_rate'] = params.get('baud_rate', 115200)
            config['data_bits'] = params.get('data_bits', 8)
            config['parity'] = params.get('parity', 'none')
            config['stop_bits'] = params.get('stop_bits', 1)
        elif proto == 'I2C':
            config['scl_ch'] = channels.get('SCL', 0)
            config['sda_ch'] = channels.get('SDA', 1)
        elif proto == 'SPI':
            config['cs_ch'] = channels.get('CS', 0)
            config['sck_ch'] = channels.get('SCK', 1)
            config['mosi_ch'] = channels.get('MOSI')
            config['miso_ch'] = channels.get('MISO')
            config['mode'] = params.get('mode', 0)
            config['bits_per_word'] = params.get('bits_per_word', 8)
            config['bit_order'] = params.get('bit_order', 'msb')
        elif proto == 'I2S':
            config['sck_ch'] = channels.get('SCK', 0)
            config['ws_ch'] = channels.get('WS', 1)
            config['sd_ch'] = channels.get('SD', 2)

        inst = self._analyzer_service.create_instance(proto, config, name=f"{proto} (Manual)")
        
        try:
            full_buffer = bytes(self._capture_buf[:self._data_len])
            self._analyzer_service.decode_instance(inst, full_buffer)
            self._analyzer_instances.append(inst)
            
            self._sync_analyzer_list()
            
            if inst.result and inst.result.annotations:
                self._status.showMessage(f"Thêm {proto} xong: {len(inst.result.annotations)} annotations")
            else:
                msg = f"Thêm {proto} xong nhưng không tìm thấy dữ liệu"
                if proto == 'SPI':
                    cs_ch = config.get('cs_ch', 0)
                    msg += f" (Không phát hiện cạnh CS active trên CH{cs_ch+1} - kiểm tra lại channel mapping)"
                self._status.showMessage(msg)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._status.showMessage(f"Lỗi decode {proto}: {e}")

    def _draw_annotations(self, channel, proto_name, annotations):
        y_pos = channel * 2 + 1.2
        for ann in annotations:
            start = ann['start']
            text = ann['text']
            txt = pg.TextItem(text=f" {text} ", color='#ffffff', anchor=(0, 0.5))
            txt.fill = pg.mkBrush('#3a6eff')
            txt.setPos(start, y_pos)
            self.graphWidget.addItem(txt)
            item_store.append(txt)

        lbl = pg.TextItem(text=f"[{proto_name}]", color='#ffe080', anchor=(0, 1))
        lbl.setPos(2, channel * 2 + 1.8)
        self.graphWidget.addItem(lbl)
        self._analyzer_items.append(lbl)

    # ══════════════════════════ RANGE ══════════════════════════════════════ #
    def _toggle_range_mode(self, checked):
        self._range_mode = checked
        if checked:
            self._btn_range.setStyleSheet(self._BTN_ACTIVE)
            self._marker_mode = False
            self._btn_marker.setChecked(False)
            self._btn_marker.setStyleSheet(self._BTN_NORMAL)
            self._status.showMessage("Range mode ON – drag to mark a time range")
        else:
            self._btn_range.setStyleSheet(self._BTN_NORMAL)
            if self._range_rect:
                self.graphWidget.removeItem(self._range_rect)
                self._range_rect = None
            self._range_start = None
            self._status.showMessage("Range mode OFF")

    def _open_range_manager(self):
        if not self._ranges:
            QtWidgets.QMessageBox.information(
                self, "Ranges", "No ranges yet. Use 📐 Range Mgmt mode.")
            return
        items = [f"{l}: {s:.1f} – {e:.1f} ms  (Δ{e-s:.1f})"
                 for l, s, e in self._ranges]
        QtWidgets.QInputDialog.getItem(
            self, "Range List", "Saved ranges:", items, 0, False)

    def _start_range_drag(self, sx):
        vb = self.graphWidget.getViewBox()
        self._range_start = vb.mapSceneToView(QtCore.QPointF(sx, 0)).x()
        if self._range_rect:
            self.graphWidget.removeItem(self._range_rect)
        self._range_rect = pg.LinearRegionItem(
            values=[self._range_start, self._range_start],
            brush=pg.mkBrush(60, 100, 255, 50),
            pen=pg.mkPen('#3a6eff', width=1.5), movable=False)
        self.graphWidget.addItem(self._range_rect)

    def _update_range_drag(self, sx):
        if not self._range_rect or self._range_start is None: return
        vb = self.graphWidget.getViewBox()
        cur = vb.mapSceneToView(QtCore.QPointF(sx, 0)).x()
        lo, hi = sorted([self._range_start, cur])
        self._range_rect.setRegion([lo, hi])

    def _finish_range_drag(self, sx):
        if not self._range_rect or self._range_start is None: return
        vb = self.graphWidget.getViewBox()
        cur = vb.mapSceneToView(QtCore.QPointF(sx, 0)).x()
        lo, hi = sorted([self._range_start, cur])
        if hi - lo < 1:
            self.graphWidget.removeItem(self._range_rect)
            self._range_rect = None;  self._range_start = None;  return
        label = f"R{len(self._ranges)+1}"
        self._range_rect.setMovable(True)
        self._ranges.append((label, lo, hi))
        self._range_items.append(self._range_rect)
        self._range_rect = None;  self._range_start = None
        self._status.showMessage(
            f"Range {label}: {lo:.1f} – {hi:.1f} ms  (Δ{hi-lo:.1f} ms)")

    # ══════════════════════════ TIMING MARKERS ════════════════════════════ #
    def _toggle_marker_mode(self, checked):
        self._marker_mode = checked
        if checked:
            self._btn_marker.setStyleSheet(self._BTN_ACTIVE)
            self._range_mode = False
            self._btn_range.setChecked(False)
            self._btn_range.setStyleSheet(self._BTN_NORMAL)
            self._status.showMessage(
                "Timing Marker mode ON – click waveform or press + to add marker")
        else:
            self._btn_marker.setStyleSheet(self._BTN_NORMAL)
            self._status.showMessage("Timing Marker mode OFF")

    def _format_sample_duration(self, samples, precision=2):
        """Định dạng số mẫu thành thời gian theo sample rate hiện hành."""
        seconds = max(0.0, float(samples)) / self.sample_rate
        if seconds < 1e-3:
            return f"{seconds * 1e6:.{precision}f} µs"
        if seconds < 1.0:
            return f"{seconds * 1e3:.{max(precision, 3)}f} ms"
        return f"{seconds:.{max(precision, 3)}f} s"

    def _place_marker_at(self, sample_pos):
        if len(self._markers) >= 2:
            self._clear_markers()
        color = '#ffdd44' if len(self._markers) == 0 else '#ff6644'
        time_str = self._format_sample_duration(sample_pos, precision=1)
        line = pg.InfiniteLine(
            pos=sample_pos, angle=90, movable=True,
            pen=pg.mkPen(color, width=2, style=QtCore.Qt.DashLine),
            label=f"M{len(self._markers)+1}\n{time_str}",
            labelOpts={'color': color, 'position': 0.96,
                       'anchors': [(0.5, 0), (0.5, 0)]})
        line.sigPositionChanged.connect(self._on_marker_dragged)
        self.graphWidget.addItem(line)
        self._markers.append((sample_pos, line))
        self._panel.update_marker_panel(self._markers)

        if len(self._markers) == 2:
            dt  = abs(self._markers[1][0] - self._markers[0][0])
            dt_str = self._format_sample_duration(dt)
            mid = (self._markers[0][0] + self._markers[1][0]) / 2
            yr  = self.graphWidget.viewRange()[1]
            y_top = yr[1] - (yr[1] - yr[0]) * 0.05
            if self._marker_label:
                self.graphWidget.removeItem(self._marker_label)
            self._marker_label = pg.TextItem(
                text=f"Δt = {dt_str}", color='#fff',
                fill=pg.mkBrush(20, 50, 140, 190), anchor=(0.5, 1))
            self._marker_label.setPos(mid, y_top)
            self.graphWidget.addItem(self._marker_label)
            m1_str = self._format_sample_duration(self._markers[0][0], precision=1)
            m2_str = self._format_sample_duration(self._markers[1][0], precision=1)
            self._status.showMessage(
                f"M1:{m1_str}  M2:{m2_str}  Δt={dt_str}")
        else:
            self._status.showMessage(
                f"Marker 1 @ {time_str} – click again for Marker 2")

    def _on_marker_dragged(self):
        """Callback khi người dùng kéo dịch chuyển vạch đo thời gian."""
        new_markers = []
        for i, (_, line) in enumerate(self._markers):
            new_sample_pos = line.value()
            if line.label is not None:
                time_str = self._format_sample_duration(
                    new_sample_pos, precision=1)
                line.label.setText(f"M{i+1}\n{time_str}")
            new_markers.append((new_sample_pos, line))
        self._markers = new_markers
        self._panel.update_marker_panel(self._markers)

        if len(self._markers) == 2:
            dt  = abs(self._markers[1][0] - self._markers[0][0])
            dt_str = self._format_sample_duration(dt)
            mid = (self._markers[0][0] + self._markers[1][0]) / 2
            yr  = self.graphWidget.viewRange()[1]
            y_top = yr[1] - (yr[1] - yr[0]) * 0.05
            if self._marker_label:
                self._marker_label.setPos(mid, y_top)
                self._marker_label.setText(f"Δt = {dt_str}")
            m1_str = self._format_sample_duration(self._markers[0][0], precision=1)
            m2_str = self._format_sample_duration(self._markers[1][0], precision=1)
            self._status.showMessage(
                f"M1:{m1_str}  M2:{m2_str}  Δt={dt_str}")

    def _add_marker_at_center(self):
        """Add marker at the center of current view (triggered by + key or button)."""
        xr = self.graphWidget.viewRange()[0]
        ms = (xr[0] + xr[1]) / 2
        self._place_marker_at(ms)

    def _place_marker(self, scene_x):
        """Place marker at click position."""
        vb = self.graphWidget.getViewBox()
        ms = vb.mapSceneToView(QtCore.QPointF(scene_x, 0)).x()
        self._place_marker_at(ms)

    def _clear_markers(self):
        for _, line in self._markers:
            self.graphWidget.removeItem(line)
        self._markers.clear()
        if self._marker_label:
            self.graphWidget.removeItem(self._marker_label)
            self._marker_label = None
        self._panel.update_marker_panel([])
        self._status.showMessage("Markers cleared")

    # ══════════════════════════ MOUSE EVENTS ══════════════════════════════ #
    def _scene_mouse_press(self, ev):
        if ev.button() == QtCore.Qt.LeftButton:
            if self._range_mode:
                self._start_range_drag(ev.scenePos().x())
                pg.GraphicsScene.mousePressEvent(self.graphWidget.scene(), ev)
                return
            if self._marker_mode:
                self._place_marker(ev.scenePos().x())
                pg.GraphicsScene.mousePressEvent(self.graphWidget.scene(), ev)
                return
            
            # Check if clicked on a marker line or trigger line (InfiniteLine)
            items = self.graphWidget.scene().items(ev.scenePos())
            has_marker = any(isinstance(item, pg.InfiniteLine) for item in items)
            if has_marker:
                pg.GraphicsScene.mousePressEvent(self.graphWidget.scene(), ev)
                return

            self._drag_start_x    = ev.scenePos().x()
            self._drag_start_y    = ev.scenePos().y()
            r = self.graphWidget.viewRange()
            self._view_start_xrng = list(r[0])
            self._view_start_yrng = list(r[1])
        pg.GraphicsScene.mousePressEvent(self.graphWidget.scene(), ev)

    def _clear_hover_measurement(self):
        for item in self._hover_measure_items:
            self.graphWidget.removeItem(item)
        self._hover_measure_items.clear()

    def _draw_hover_span(self, x_start, x_end, y_pos, color, text):
        line_item = pg.PlotDataItem(
            x=np.array([
                x_start, x_end,
                x_start, x_start,
                x_end, x_end,
            ]),
            y=np.array([
                y_pos, y_pos,
                y_pos - 0.08, y_pos + 0.08,
                y_pos - 0.08, y_pos + 0.08,
            ]),
            connect='pairs',
            pen=pg.mkPen(color, width=1.5),
        )
        self.graphWidget.addItem(line_item)
        self._hover_measure_items.append(line_item)

        text_item = pg.TextItem(
            text=text, color='#ffffff',
            fill=pg.mkBrush(15, 25, 45, 230), anchor=(0.5, 0.5))
        text_item.setFont(QtGui.QFont("Segoe UI", 9, QtGui.QFont.Bold))
        text_item.setPos((x_start + x_end) / 2, y_pos)
        self.graphWidget.addItem(text_item)
        self._hover_measure_items.append(text_item)

    def _update_hover_measurement(self, ev):
        """Hiển thị timing cục bộ tại con trỏ, giới hạn khoảng 30 lần/giây."""
        if self._hover_timer.elapsed() < self._hover_interval_ms:
            return
        self._hover_timer.restart()
        self._clear_hover_measurement()

        scene_pos = ev.scenePos()
        vb = self.graphWidget.getViewBox()
        if not vb.sceneBoundingRect().contains(scene_pos):
            self._hover_line.setVisible(False)
            self._mouse_coord_lbl.setText("")
            return

        point = vb.mapSceneToView(scene_pos)
        sample_pos = point.x()
        self._hover_line.setValue(sample_pos)
        self._hover_line.setVisible(True)
        cursor_str = self._format_sample_duration(sample_pos, precision=1)
        details = ""

        # Waveform của mỗi kênh nằm trong dải y=[2*ch, 2*ch+0.8].
        ch_idx = int(np.floor(point.y() / 2.0))
        local_y = point.y() - ch_idx * 2.0
        on_channel = (
            0 <= ch_idx < self.n_channels
            and -0.2 <= local_y <= 1.0
            and self._data_len > 0
        )
        idx = int(sample_pos)
        if on_channel and 0 <= idx < self._data_len:
            signal = self.data[ch_idx]
            value = signal[idx]
            search_radius = max(1, int(self.sample_rate * 0.05))
            start_search = max(0, idx - search_radius)
            end_search = min(self._data_len, idx + search_radius)

            left_diff = np.flatnonzero(signal[start_search:idx] != value)
            right_diff = np.flatnonzero(signal[idx:end_search] != value)
            has_left_edge = left_diff.size > 0
            has_right_edge = right_diff.size > 0

            if has_left_edge and has_right_edge:
                left_edge = start_search + int(left_diff[-1]) + 1
                right_edge = idx + int(right_diff[0])
                width_samples = right_edge - left_edge
                width_str = self._format_sample_duration(width_samples, precision=1)
                details = f"  |  CH{ch_idx + 1}: {int(value)}  |  Pulse: {width_str}"

                left_px = vb.mapViewToScene(QtCore.QPointF(left_edge, 0)).x()
                right_px = vb.mapViewToScene(QtCore.QPointF(right_edge, 0)).x()
                if abs(right_px - left_px) >= 20.0:
                    self._draw_hover_span(
                        left_edge, right_edge, ch_idx * 2 + 0.75,
                        '#3a8eff', width_str)

                next_value = signal[right_edge]
                next_diff = np.flatnonzero(
                    signal[right_edge:end_search] != next_value)
                if next_diff.size > 0:
                    next_same_edge = right_edge + int(next_diff[0])
                    period_samples = next_same_edge - left_edge
                    if period_samples > 0:
                        period_str = self._format_sample_duration(
                            period_samples, precision=1)
                        frequency = self.sample_rate / period_samples
                        if frequency >= 1_000_000:
                            frequency_str = f"{frequency / 1_000_000:.2f} MHz"
                        elif frequency >= 1000:
                            frequency_str = f"{frequency / 1000:.2f} kHz"
                        else:
                            frequency_str = f"{frequency:.2f} Hz"
                        high_samples = (
                            width_samples if value == 1
                            else period_samples - width_samples)
                        duty = high_samples / period_samples * 100.0
                        details += (
                            f"  |  Period: {period_str}"
                            f"  |  Freq: {frequency_str}"
                            f"  |  Duty: {duty:.1f}%")

                        period_px = vb.mapViewToScene(
                            QtCore.QPointF(next_same_edge, 0)).x()
                        if abs(period_px - left_px) >= 20.0:
                            self._draw_hover_span(
                                left_edge, next_same_edge,
                                ch_idx * 2 + 0.25,
                                '#ff9d2a', period_str)
            else:
                limit_str = self._format_sample_duration(search_radius)
                details = (
                    f"  |  CH{ch_idx + 1}: {int(value)}"
                    f"  |  Pulse > {limit_str} (ngoài cửa sổ đo)")

        self._mouse_coord_lbl.setText(f"Cursor: {cursor_str}{details}")

    def _scene_mouse_move(self, ev):
        if self._range_mode and self._range_start is not None:
            self._update_range_drag(ev.scenePos().x())
            pg.GraphicsScene.mouseMoveEvent(self.graphWidget.scene(), ev)
            return
        if self._drag_start_x is not None and self._view_start_xrng is not None:
            dx = ev.scenePos().x() - self._drag_start_x
            dy = ev.scenePos().y() - self._drag_start_y
            vb = self.graphWidget.getViewBox()
            sr = vb.sceneBoundingRect()
            w, h = sr.width(), sr.height()
            xw = self._view_start_xrng[1] - self._view_start_xrng[0]
            yw = self._view_start_yrng[1] - self._view_start_yrng[0]

            if w > 0:
                x0 = max(0, self._view_start_xrng[0] - dx * (xw / w))
                x1 = x0 + xw
                max_x = self._data_len if self._data_len > 0 else self.view_samples
                if x1 > max_x:
                    x1 = max_x;  x0 = x1 - xw
                self.graphWidget.setXRange(x0, x1, padding=0)
                self._panel.set_view_info(x0, x1)

            if h > 0:
                y0 = self._view_start_yrng[0] + dy * (yw / h)
                y1 = y0 + yw
                yb, yt = -0.5, self._y_total() + 0.5
                if y0 < yb: y0, y1 = yb, yb + yw
                if y1 > yt: y1, y0 = yt, yt - yw
                self.graphWidget.setYRange(y0, y1, padding=0)

            pg.GraphicsScene.mouseMoveEvent(self.graphWidget.scene(), ev)
            return

        self._update_hover_measurement(ev)
        pg.GraphicsScene.mouseMoveEvent(self.graphWidget.scene(), ev)

    def _scene_mouse_release(self, ev):
        if self._range_mode and self._range_start is not None:
            self._finish_range_drag(ev.scenePos().x())
            pg.GraphicsScene.mouseReleaseEvent(self.graphWidget.scene(), ev)
            return
        self._drag_start_x = self._drag_start_y = None
        self._view_start_xrng = self._view_start_yrng = None
        pg.GraphicsScene.mouseReleaseEvent(self.graphWidget.scene(), ev)

    # ══════════════════════════ HELPERS ═══════════════════════════════════ #
    def _y_total(self):
        return self.n_channels * 2

    def _update_y_range(self, ymin=None):
        if ymin is None: ymin = -0.5
        self.graphWidget.setYRange(ymin, ymin + self._y_total() + 0.5, padding=0)

    def _setup_y_axis(self):
        ax = self.graphWidget.getAxis('left')
        ax.setStyle(tickFont=QtGui.QFont("Segoe UI", 9))
        ticks = [(i*2+0.5, self.channel_names[i]) for i in range(self.n_channels)]
        ax.setTicks([ticks])
        ax.setPen(pg.mkPen('#2a3050'));  ax.setTextPen(pg.mkPen('#8899bb'))
        bx = self.graphWidget.getAxis('bottom')
        bx.setPen(pg.mkPen('#2a3050'));  bx.setTextPen(pg.mkPen('#8899bb'))

    # ─────────────────────────────────────────────────────────────────────
    #  Protocol signal generators
    # ─────────────────────────────────────────────────────────────────────
    @staticmethod
    def _gen_uart(n, bits_per_frame=10, bit_w=20):
        """UART: idle HIGH, start-bit LOW, 8 data bits, stop-bit HIGH."""
        data_byte = 0b10100101          # 0xA5
        frame_bits = [0] + [(data_byte >> i) & 1 for i in range(8)] + [1]
        frame = np.repeat(frame_bits, bit_w)
        idle = np.ones(bit_w * 3, dtype=np.uint8)
        packet = np.concatenate([np.array(frame, dtype=np.uint8), idle])
        return np.tile(packet, n // len(packet) + 2)[:n]

    @staticmethod
    def _gen_spi_clk(n, clk_half=8):
        """SPI clock: xung vuông đều."""
        half = np.array([0]*clk_half + [1]*clk_half, dtype=np.uint8)
        return np.tile(half, n // (2*clk_half) + 1)[:n]

    @staticmethod
    def _gen_spi_mosi(n, clk_half=8):
        """SPI MOSI: byte 0b11001010 lặp lại."""
        byte_val = 0b11001010
        bits = [(byte_val >> (7-i)) & 1 for i in range(8)]
        bit_sig = np.repeat(bits, 2*clk_half).astype(np.uint8)
        return np.tile(bit_sig, n // len(bit_sig) + 1)[:n]

    @staticmethod
    def _gen_spi_cs(n, frame_len=200, idle_len=60):
        """SPI CS: active LOW trong frame, HIGH ngoài."""
        frame = np.array([1]*idle_len + [0]*frame_len + [1]*idle_len, dtype=np.uint8)
        return np.tile(frame, n // len(frame) + 1)[:n]

    @staticmethod
    def _gen_i2c_scl(n, bit_w=16, addr_bits=9, data_bits=8):
        """I2C SCL: HIGH khi idle, xung clock trong transaction."""
        total_bits = addr_bits + data_bits + 3
        clk_seq = []
        for _ in range(total_bits):
            clk_seq += [0]*bit_w + [1]*bit_w
        clk_arr = np.array(clk_seq, dtype=np.uint8)
        idle_gap = np.ones(bit_w * 8, dtype=np.uint8)
        packet = np.concatenate([np.ones(bit_w, dtype=np.uint8), clk_arr, idle_gap])
        return np.tile(packet, n // len(packet) + 1)[:n]

    @staticmethod
    def _gen_i2c_sda(n, bit_w=16):
        """I2C SDA: địa chỉ 0x27 (W) + data 0b10110100."""
        addr = 0x27
        data = 0b10110100
        addr_bits  = [(addr >> (6-i)) & 1 for i in range(7)] + [0]
        ack_addr   = [0]
        data_bits  = [(data >> (7-i)) & 1 for i in range(8)]
        ack_data   = [0]
        payload    = addr_bits + ack_addr + data_bits + ack_data
        sda_seq    = np.repeat(payload, bit_w).astype(np.uint8)
        idle_gap   = np.ones(bit_w * 8, dtype=np.uint8)
        start_cond = np.array([1]*bit_w + [0]*bit_w, dtype=np.uint8)
        packet     = np.concatenate([start_cond, sda_seq, idle_gap])
        return np.tile(packet, n // len(packet) + 1)[:n]

    @staticmethod
    def _gen_pwm(n, period=60, duty=0.33):
        """PWM: duty cycle ~33%."""
        hi = int(period * duty)
        lo = period - hi
        cycle = np.array([1]*hi + [0]*lo, dtype=np.uint8)
        return np.tile(cycle, n // period + 1)[:n]

    @staticmethod
    def _gen_clock(n, half=5):
        """Clock nhanh: tần số cơ sở."""
        cycle = np.array([0]*half + [1]*half, dtype=np.uint8)
        return np.tile(cycle, n // (2*half) + 1)[:n]

    def _generate_data(self):
        """Tạo tín hiệu mô phỏng thực tế cho từng kênh theo giao thức."""
        n = self.view_samples
        return [
            self._gen_uart(n),          # CH1  UART-TX
            self._gen_spi_clk(n),       # CH2  SPI CLK
            self._gen_spi_mosi(n),      # CH3  SPI MOSI
            self._gen_spi_cs(n),        # CH4  SPI CS
            self._gen_i2c_scl(n),       # CH5  I2C SCL
            self._gen_i2c_sda(n),       # CH6  I2C SDA
            self._gen_pwm(n),           # CH7  PWM 33%
            self._gen_clock(n),         # CH8  CLK nhanh
        ]

    def _plot_waveform(self):
        if not hasattr(self, '_curves'):
            self.graphWidget.clear()
            self._curves = []
            for i in range(self.n_channels):
                curve = self.graphWidget.plot(pen=pg.mkPen(color=self.COLORS[i % len(self.COLORS)], width=1.5))
                # Disable PyQtGraph downsampling to avoid stepMode and array mismatch crashes
                curve.setDownsampling(auto=False)
                curve.setClipToView(True)
                self._curves.append(curve)
                
            self.graphWidget.setLabel('bottom', 'Time (Samples)', **{'color': '#505878', 'font-size': '11pt'})
            self.graphWidget.setLabel('left', 'Channels', **{'color': '#505878', 'font-size': '11pt'})
            
        n_len = self._data_len if self._data_len > 0 else self.view_samples
        self.graphWidget.setLimits(xMin=0, xMax=self._capture_max)
        
        # Slices data to only the visible viewport range for extreme speed
        xr = self.graphWidget.viewRange()[0]
        start = max(0, int(xr[0]) - 50)
        end = min(n_len, int(xr[1]) + 50)
        
        for i, curve in enumerate(self._curves):
            if not self._ch_visible[i]:
                curve.hide()
                continue
            curve.show()
            
            y_offset = i * 2
            
            if n_len > 0 and start < end:
                y = self.data[i][start:end]
                x = np.arange(start, start + len(y), dtype=float)
                
                # Only generate step waveform when zoomed in close to avoid repeat copy overhead at wide zoom levels
                if (end - start) < 20000:
                    # Zoomed in: completely disable downsampling (ds=1, auto=False), use custom step wave
                    curve.setDownsampling(ds=1, auto=False)
                    x_step = np.repeat(x, 2)
                    x_step[1::2] += 1.0
                    y_step = np.repeat(y, 2)
                    curve.setData(x_step, y_step, stepMode=False)
                else:
                    # Zoomed out: enable peak downsampling for high speed, use raw signal
                    curve.setDownsampling(auto=True, method='peak', ds=100)
                    curve.setData(x, y, stepMode=False)
                
                tr = QtGui.QTransform()
                tr.translate(0, y_offset)
                tr.scale(1, 0.8)
                curve.setTransform(tr)
            else:
                curve.setData([], [])

    def _redraw_overlays(self):
        for it in self._analyzer_items:
            self.graphWidget.addItem(it)
        for _, line in self._markers:
            self.graphWidget.addItem(line)
        if self._marker_label:
            yr = self.graphWidget.viewRange()[1]
            self._marker_label.setY(yr[1] - (yr[1]-yr[0])*0.05)
            self.graphWidget.addItem(self._marker_label)
        for it in self._range_items:
            self.graphWidget.addItem(it)

    # ══════════════════════════ SERIAL / USB CDC ═══════════════════════════ #
    def _scan_ports(self):
        """Quét và điền danh sách cổng COM khả dụng vào combo box."""
        if not _HAS_SERIAL:
            return
        current = self._port_combo.currentText()
        self._port_combo.clear()
        ports = [p.device for p in serial.tools.list_ports.comports()]
        self._port_combo.addItems(ports if ports else ["(no ports)"])
        if current in ports:
            self._port_combo.setCurrentText(current)
        msg = f"Tìm thấy {len(ports)} cổng: {', '.join(ports)}" if ports else "Không tìm thấy cổng COM nào"
        self._status.showMessage(msg)

    def _toggle_connect(self):
        if self._serial_mode:
            self._disconnect_serial()
        else:
            self._connect_serial()

    def _connect_serial(self):
        port = self._port_combo.currentText()
        if not port or port in ("(no ports)", "pyserial n/a"):
            QtWidgets.QMessageBox.warning(
                self, "Không có cổng", "Chọn cổng COM hợp lệ rồi thử lại.")
            return
        # Clear old buffer on new connection
        self._capture_buf.clear()
        self._data_len = 0
        self._frozen = False
        self._btn_freeze.setText("⏸ Freeze")
        self._btn_freeze.setStyleSheet(self._BTN_NORMAL)
        self._data_scrollbar.setVisible(False)
        self._serial_worker = SerialWorker(port)
        self._serial_worker.data_received.connect(self._on_serial_data)
        self._serial_worker.error_occurred.connect(self._on_serial_error)
        self._serial_worker.start()
        self._serial_mode = True
        self._serial_timer.start()
        # Dừng demo nếu đang chạy
        if self._demo_running:
            self._toggle_demo()
        self._btn_connect.setText("⏹ Disconnect")
        self._btn_connect.setStyleSheet(self._BTN_ACTIVE)
        self._status.showMessage(
            f"Đã kết nối {port}  |  Capture buffer: tối đa {self._capture_max:,} mẫu (5s)")

    def _disconnect_serial(self):
        if self._serial_worker:
            self._serial_worker.stop()
            self._serial_worker = None
        self._serial_mode = False
        self._serial_timer.stop()
        # Reset freeze
        self._frozen = False
        self._btn_freeze.setText("⏸ Freeze")
        self._btn_freeze.setStyleSheet(self._BTN_NORMAL)
        self._btn_connect.setText("🔌 Connect")
        self._btn_connect.setStyleSheet(self._BTN_NORMAL)
        cap_size = len(self._capture_buf)
        self._status.showMessage(
            f"Đã ngắt kết nối  |  Buffer giữ lại: {cap_size:,} mẫu")

    def _on_serial_data(self, chunk: bytes):
        """Gọi từ SerialWorker thread – đẩy raw bytes vào capture buffer và unpack."""
        if self._frozen:
            return
            
        arr = np.frombuffer(chunk, dtype=np.uint8)
        new_len = len(arr)
        
        self._capture_buf.extend(chunk)
        
        if self._data_len + new_len <= self._capture_max:
            for ch in range(self.n_channels):
                self.data[ch][self._data_len : self._data_len + new_len] = (arr >> ch) & 1
            self._data_len += new_len
        else:
            excess = len(self._capture_buf) - self._capture_max
            del self._capture_buf[:excess]
            
            for ch in range(self.n_channels):
                self.data[ch][:-excess] = self.data[ch][excess:]
                
            write_start = self._capture_max - new_len
            for ch in range(self.n_channels):
                self.data[ch][write_start:] = (arr >> ch) & 1
            self._data_len = self._capture_max

        self._serial_new_data = True

    def _on_serial_error(self, msg: str):
        self._disconnect_serial()
        QtWidgets.QMessageBox.critical(self, "Lỗi Serial", msg)

    def _serial_refresh(self):
        """Timer ~30fps: Cập nhật hiển thị và thanh cuộn."""
        if not self._serial_new_data and not self._frozen:
            return
        self._serial_new_data = False
        if self._frozen:
            return

        total = self._data_len
        win = self.view_samples
        
        self.graphWidget.blockSignals(True)
        # ── Nếu có trigger, pan to trigger ──
        if self._trigger_info and self._serial_mode and total > 1:
            ch, edge = self._trigger_info
            buf_pos = self._find_trigger_in_buffer(ch, edge, last=True)
            if buf_pos is not None:
                window_width = self.graphWidget.viewRange()[0][1] - self.graphWidget.viewRange()[0][0]
                new_x0 = max(0, buf_pos - window_width / 2)
                new_x1 = new_x0 + window_width
                self.graphWidget.setXRange(new_x0, new_x1, padding=0)
        else:
            # Auto scroll to end
            window_width = self.graphWidget.viewRange()[0][1] - self.graphWidget.viewRange()[0][0]
            new_x1 = total
            new_x0 = max(0, new_x1 - window_width)
            self.graphWidget.setXRange(new_x0, new_x1, padding=0)
        self.graphWidget.blockSignals(False)

        xr = self.graphWidget.viewRange()[0]
        yr = self.graphWidget.viewRange()[1]
        
        self._plot_waveform()
        
        if self._realtime_decode_enabled:
            now_ms = QtCore.QDateTime.currentMSecsSinceEpoch()
            if now_ms - self._last_decode_time >= self._decode_interval_ms:
                self._last_decode_time = now_ms
                self._decode_realtime()
                
        self.graphWidget.setXRange(xr[0], xr[1], padding=0)
        self.graphWidget.setYRange(yr[0], yr[1], padding=0)
        
        # Update scrollbar
        if hasattr(self, '_data_scrollbar'):
            self._data_scrollbar.blockSignals(True)
            self._data_scrollbar.setMaximum(max(0, total - win))
            self._data_scrollbar.setValue(xr[0])
            self._data_scrollbar.setPageStep(win)
            self._data_scrollbar.blockSignals(False)
            
        # Update status
        cap_sec = total / self.sample_rate
        mode = "⏸ FROZEN" if self._frozen else "▶ LIVE"
        self._status.showMessage(
            f"{mode}  |  Buffer: {total:,} mẫu ({cap_sec:.2f}s)  |  "
            f"Hiển thị: {xr[1]-xr[0]:.0f} mẫu  |  Vị trí: {xr[0]:.0f}–{xr[1]:.0f}")
        self._redraw_overlays()

    def _toggle_freeze(self):
        """Bật/tắt chế độ Freeze (đóng băng dữ liệu)."""
        self._frozen = not self._frozen
        if self._frozen:
            self._btn_freeze.setText("▶ Resume")
            self._btn_freeze.setStyleSheet(self._BTN_ACTIVE)
            if hasattr(self, '_data_scrollbar'):
                self._data_scrollbar.setVisible(True)
        else:
            self._btn_freeze.setText("⏸ Freeze")
            self._btn_freeze.setStyleSheet(self._BTN_NORMAL)
            if hasattr(self, '_data_scrollbar'):
                self._data_scrollbar.setVisible(False)
            self._plot_waveform()
            self._redraw_overlays()

    # ── DATA TABLE (B4 & B5) ── #
    def _populate_data_table(self):
        self._data_table.setRowCount(0)
        
        has_results = False
        row_idx = 0
        for inst in self._analyzer_instances:
            if not inst.result or not inst.result.frames:
                continue
            has_results = True
            
            for frame in inst.result.frames:
                self._data_table.insertRow(row_idx)
                
                # Time
                time_ms = (frame.start_sample / self.sample_rate) * 1000
                
                # Extract Hex/ASCII
                data_hex = ""
                data_ascii = ""
                if 'bytes' in frame.fields:
                    byte_list = frame.fields['bytes']
                    data_hex = " ".join([f"0x{b:02X}" for b in byte_list])
                    data_ascii = "".join([chr(b) if 32 <= b <= 126 else '.' for b in byte_list])
                elif 'byte' in frame.fields:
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
                    if mosi is not None: data_hex += f"MOSI:0x{mosi:02X} "
                    if miso is not None: data_hex += f"MISO:0x{miso:02X} "
                
                channel = "?"
                cfg = inst.result.config
                proto = inst.protocol
                if proto == "UART":
                    channel = f"CH{cfg.get('channel', -1) + 1}"
                elif proto == "I2C":
                    channel = f"SCL:CH{cfg.get('scl_ch', -1) + 1}, SDA:CH{cfg.get('sda_ch', -1) + 1}"
                elif proto == "SPI":
                    channel = f"CS:CH{cfg.get('cs_ch', -1) + 1}, CLK:CH{cfg.get('sck_ch', -1) + 1}, MISO:CH{cfg.get('miso_ch', -1) + 1}, MOSI:CH{cfg.get('mosi_ch', -1) + 1}"
                elif proto == "I2S":
                    channel = f"WS:CH{cfg.get('ws_ch', -1) + 1}, SD:CH{cfg.get('sd_ch', -1) + 1}, SCK:CH{cfg.get('sck_ch', -1) + 1}"

                # Add items
                def _item(text):
                    it = QtWidgets.QTableWidgetItem(str(text))
                    it.setFlags(QtCore.Qt.ItemIsSelectable | QtCore.Qt.ItemIsEnabled)
                    return it
                    
                self._data_table.setItem(row_idx, 0, _item(f"{time_ms:.3f}"))
                self._data_table.setItem(row_idx, 1, _item(proto))
                self._data_table.setItem(row_idx, 2, _item(channel))
                self._data_table.setItem(row_idx, 3, _item(frame.summary))
                self._data_table.setItem(row_idx, 4, _item(data_hex.strip()))
                self._data_table.setItem(row_idx, 5, _item(data_ascii))
                self._data_table.setItem(row_idx, 6, _item(f"{frame.start_sample} - {frame.end_sample}"))
                
                # Store start_sample in the row's user data for navigation
                self._data_table.item(row_idx, 0).setData(QtCore.Qt.UserRole, frame.start_sample)
                row_idx += 1
                
        self._table_container.setVisible(has_results)
        
    def _filter_data_table(self, text):
        text = text.lower()
        for row in range(self._data_table.rowCount()):
            match = False
            for col in range(self._data_table.columnCount()):
                item = self._data_table.item(row, col)
                if item and text in item.text().lower():
                    match = True
                    break
            self._data_table.setRowHidden(row, not match)
            
    def _on_table_cell_clicked(self, row, col):
        item = self._data_table.item(row, 0)
        if not item: return
        
        start_sample = item.data(QtCore.Qt.UserRole)
        if start_sample is None: return
        
        # Pan the graph to this sample
        xr = self.graphWidget.viewRange()[0]
        win = xr[1] - xr[0]
        
        # Căn giữa frame
        new_x0 = max(0, start_sample - win/2)
        new_x1 = new_x0 + win
        
        yr = self.graphWidget.viewRange()[1]
        self.graphWidget.setXRange(new_x0, new_x1, padding=0)
        self.graphWidget.setYRange(yr[0], yr[1], padding=0)
        
        # Nếu đang live, toggle freeze
        if not self._frozen and self._serial_mode:
            self._toggle_freeze()
            
        self._status.showMessage(f"Nhảy đến Frame tại {start_sample:,} mẫu.")

    # ══════════════════════════ EXPORT ════════════════════════════════════ #
    def _export_decoded_data(self):
        """Export decoded data to CSV or JSON via file dialog."""
        if not self._analyzer_instances:
            QtWidgets.QMessageBox.information(
                self, "Export", "Chưa có Analyzer nào. Hãy chạy Auto-Detect hoặc thêm thủ công trước.")
            return

        # Ask format
        items = ["CSV (.csv)", "JSON (.json)"]
        fmt, ok = QtWidgets.QInputDialog.getItem(
            self, "Export Format", "Chọn định dạng:", items, 0, False)
        if not ok:
            return

        ext = "csv" if "CSV" in fmt else "json"
        protocols = "-".join(inst.protocol for inst in self._analyzer_instances)
        default_name = f"decode_{protocols}.{ext}"

        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Export Decoded Data",
            default_name,
            f"*.{ext} (*.{ext})")
        if not path:
            return

        try:
            from analyzer.exporter import ProtocolExporter
            exporter = ProtocolExporter(sample_rate=self.sample_rate)
            results = [inst.result for inst in self._analyzer_instances if inst.result]
            exporter.export(results, path, format=ext)
            self._status.showMessage(f"Đã export: {path}")
            QtWidgets.QMessageBox.information(
                self, "Export Thành Công",
                f"Đã lưu vào:\n{path}\n\n"
                f"Protocols: {protocols}\n"
                f"Annotations: {sum(len(r.annotations) for r in results)}")
        except Exception as e:
            import traceback
            traceback.print_exc()
            self._status.showMessage(f"Lỗi export: {e}")
            QtWidgets.QMessageBox.critical(self, "Export Lỗi", str(e))

    def _show_export_menu(self):
        """Hiển thị menu để người dùng chọn xuất decoded hay raw data."""
        menu = QtWidgets.QMenu(self)
        
        act_decoded = menu.addAction("Export Decoded Data (CSV/JSON)...")
        act_decoded.triggered.connect(self._export_decoded_data)
        
        act_raw_vcd = menu.addAction("Export Raw Waveform (VCD)...")
        act_raw_vcd.triggered.connect(lambda: self._export_raw_data("vcd"))
        
        act_raw_csv = menu.addAction("Export Raw Waveform (CSV)...")
        act_raw_csv.triggered.connect(lambda: self._export_raw_data("csv"))
        
        menu.exec_(QtGui.QCursor.pos())

    def _export_raw_data(self, fmt):
        """Xuất dữ liệu sóng thô sang VCD hoặc CSV."""
        if self._data_len == 0:
            QtWidgets.QMessageBox.warning(
                self, "Export Raw", "Không có dữ liệu sóng để xuất.")
            return
            
        default_name = f"waveform_raw.{fmt}"
        file_filter = "VCD Files (*.vcd)" if fmt == "vcd" else "CSV Files (*.csv)"
        path, _ = QtWidgets.QFileDialog.getSaveFileName(
            self, "Export Raw Waveform", default_name, file_filter)
            
        if not path:
            return
            
        self._status.showMessage(f"Đang xuất sóng thô sang {fmt.upper()}...")
        try:
            raw_bytes = self._raw_data_bytes()
            from analyzer.exporter import ProtocolExporter
            exporter = ProtocolExporter(sample_rate=self.sample_rate)
            if fmt == "vcd":
                exporter.export_raw_vcd(raw_bytes, self.channel_names, path)
            else:
                exporter.export_raw_csv(raw_bytes, self.channel_names, path)
                
            self._status.showMessage(f"Đã xuất sóng thô thành công: {path}")
            QtWidgets.QMessageBox.information(
                self, "Export Thành Công", f"Đã lưu file:\n{path}")
        except Exception as e:
            self._status.showMessage(f"Lỗi export raw: {e}")
            QtWidgets.QMessageBox.critical(self, "Export Lỗi", str(e))


# ═══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    # Kích hoạt tính năng tự động phóng to (High-DPI Scaling) cho màn hình nét
    if hasattr(QtCore.Qt, 'AA_EnableHighDpiScaling'):
        QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    if hasattr(QtCore.Qt, 'AA_UseHighDpiPixmaps'):
        QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")

    # ── Màn hình lựa chọn mode ────────────────────────────────────────
    dlg = ModeSelectDialog()
    if dlg.exec_() != QtWidgets.QDialog.Accepted:
        sys.exit(0)          # Người dùng đóng dialog → thoát

    mode = dlg.chosen_mode   # "demo" | "live"
    window = LogicAnalyzer(mode=mode)
    window.show()
    sys.exit(app.exec_())
