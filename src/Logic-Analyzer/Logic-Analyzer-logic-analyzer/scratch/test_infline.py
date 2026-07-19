import sys
from PyQt5 import QtWidgets
import pyqtgraph as pg

app = QtWidgets.QApplication(sys.argv)

# Tạo một InfiniteLine thử nghiệm
line = pg.InfiniteLine(
    pos=100.0, angle=90, movable=True,
    label="M1\n100.0ms"
)

print("InfiniteLine created successfully.")
print("Is movable:", line.movable)
print("Has label:", hasattr(line, 'label') and line.label is not None)

# Thử cập nhật text của label
if hasattr(line, 'label') and line.label is not None:
    line.label.setText("M1\n105.0ms")
    print("Label text updated successfully:", line.label.toPlainText())
