import sys
from PyQt5 import QtWidgets, QtCore
import pyqtgraph as pg

app = QtWidgets.QApplication(sys.argv)

# Tạo một GraphicsScene và InfiniteLine
scene = pg.GraphicsScene()
line = pg.InfiniteLine(pos=100.0, movable=True)
scene.addItem(line)

# Tìm các item tại vị trí 100.0, 50.0
items = scene.items(QtCore.QPointF(100.0, 50.0))
print("Items at (100, 50):", items)
print("Contains InfiniteLine:", any(isinstance(i, pg.InfiniteLine) for i in items))
