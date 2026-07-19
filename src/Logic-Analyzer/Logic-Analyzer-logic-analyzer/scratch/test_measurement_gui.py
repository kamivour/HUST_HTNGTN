import sys
import os
from PyQt5 import QtWidgets, QtCore

# Thêm TKN-main vào path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Mock QApplication
app = QtWidgets.QApplication(sys.argv)

from main import LogicAnalyzer

try:
    print("Instantiating LogicAnalyzer...")
    # Khởi tạo chế độ demo để có sẵn sóng
    window = LogicAnalyzer(mode="demo")
    
    print("\nCalling _on_add_measurement(0, 'Frequency')...")
    window._on_add_measurement(0, "Frequency")
    
    print("Checking measurement count in _measurements:", len(window._measurements))
    print("Checking row count in _panel._meas_list:", window._panel._meas_list.rowCount())
    
    # In ra giá trị của các ô trong dòng vừa thêm
    print("Row 0 Col 0:", window._panel._meas_list.item(0, 0).text())
    print("Row 0 Col 1:", window._panel._meas_list.item(0, 1).text())
    print("Row 0 Col 2:", window._panel._meas_list.item(0, 2).text())
    
except Exception as e:
    import traceback
    traceback.print_exc()
