import sys
from PyQt5 import QtWidgets, QtCore
import pyqtgraph as pg

app = QtWidgets.QApplication(sys.argv)

# Mock a GraphicsScene event
scene = pg.GraphicsScene()
line = pg.InfiniteLine(pos=100.0, movable=True)
scene.addItem(line)

# Create a mock QGraphicsSceneMouseEvent
event = QtWidgets.QGraphicsSceneMouseEvent(QtCore.QEvent.GraphicsSceneMousePress)
event.setButton(QtCore.Qt.LeftButton)
# Set scene position close to the line (default line bounds are very narrow, let's just make it click the line)
event.setPos(QtCore.QPointF(100.0, 0.0))
event.setScenePos(QtCore.QPointF(100.0, 0.0))

print("Initial event accepted status:", event.isAccepted())

# Send event to scene
scene.sendEvent(line, event)
print("After sendEvent status:", event.isAccepted())
