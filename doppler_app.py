import sys
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QVBoxLayout,
    QHBoxLayout, QGroupBox, QPushButton
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QLinearGradient

C = 299_792_458  # m/s

# Преобразование длины волны в RGB (приближенно для видимого спектра)
def wavelength_to_rgb(wavelength):
    if 380 <= wavelength < 440:
        R = -(wavelength - 440) / (440 - 380)
        G = 0
        B = 1
    elif 440 <= wavelength < 490:
        R = 0
        G = (wavelength - 440) / (490 - 440)
        B = 1
    elif 490 <= wavelength < 510:
        R = 0
        G = 1
        B = -(wavelength - 510) / (510 - 490)
    elif 510 <= wavelength < 580:
        R = (wavelength - 510) / (580 - 510)
        G = 1
        B = 0
    elif 580 <= wavelength < 645:
        R = 1
        G = -(wavelength - 645) / (645 - 580)
        B = 0
    elif 645 <= wavelength <= 700:
        R = 1
        G = 0
        B = 0
    else:
        R = G = B = 0
    return int(R*255), int(G*255), int(B*255)

# Расчёт доплеровской скорости
def doppler_velocity(l0, l1):
    ratio = (l1 / l0) ** 2
    return C * (1 - ratio) / (1 + ratio)

def fmt_int(v):
    return f"{int(v):,}".replace(",", " ")

class SpectrumStrip(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(24)
        self._wavelength = 700  # default
        self.parent_selector = None

    def paintEvent(self, _):
        painter = QPainter(self)
        grad = QLinearGradient(0, 0, self.width(), 0)

        # ключевые цвета спектра
        spectrum = [
            (380, QColor(*wavelength_to_rgb(380))),
            (450, QColor(*wavelength_to_rgb(450))),
            (495, QColor(*wavelength_to_rgb(495))),
            (570, QColor(*wavelength_to_rgb(570))),
            (590, QColor(*wavelength_to_rgb(590))),
            (620, QColor(*wavelength_to_rgb(620))),
            (700, QColor(*wavelength_to_rgb(700))),
        ]
        for wl, color in spectrum:
            pos = (wl - 380) / (700 - 380)
            grad.setColorAt(pos, color)

        painter.fillRect(self.rect(), grad)

        # рисуем маркер
        x = int((self._wavelength - 380) / (700 - 380) * self.width())
        painter.setPen(Qt.black)
        painter.drawLine(x, 0, x, self.height())

    def mousePressEvent(self, e):
        self.set_wavelength_from_pos(e.position().x())

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            self.set_wavelength_from_pos(e.position().x())

    def set_wavelength_from_pos(self, x):
        wl = 380 + (x / self.width()) * (700 - 380)
        self._wavelength = max(380, min(700, int(wl)))
        if self.parent_selector:
            self.parent_selector.set_wavelength(self._wavelength)
        self.update()

class ColorSelector(QGroupBox):
    def __init__(self, title):
        super().__init__(title)
        self.setStyleSheet("""
            QGroupBox {
                border: 1px solid #555;
                margin-top: 24px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 8px;
            }
        """)

        self.strip = SpectrumStrip()
        self.strip.parent_selector = self

        self.preview = QLabel()
        self.preview.setFixedSize(64, 64)

        self.r = QLineEdit()
        self.g = QLineEdit()
        self.b = QLineEdit()
        self.hex = QLineEdit()
        self.wavelength_edit = QLineEdit()
        self.wavelength_edit.setReadOnly(True)
        self.wavelength_edit.setFixedWidth(60)

        for f in (self.r, self.g, self.b):
            f.setFixedWidth(40)
            f.editingFinished.connect(self.on_rgb)
        self.hex.setFixedWidth(80)
        self.hex.editingFinished.connect(self.on_hex)

        self.layout_ui()
        self._wavelength = 700
        self.set_wavelength(self._wavelength)

    def layout_ui(self):
        main = QVBoxLayout()
        main.setContentsMargins(10, 20, 10, 10)
        main.addWidget(self.strip)
        main.addWidget(self.preview)

        rgb = QHBoxLayout()
        rgb.addWidget(QLabel("R"))
        rgb.addWidget(self.r)
        rgb.addWidget(QLabel("G"))
        rgb.addWidget(self.g)
        rgb.addWidget(QLabel("B"))
        rgb.addWidget(self.b)

        hex_layout = QHBoxLayout()
        hex_layout.addWidget(QLabel("HEX"))
        hex_layout.addWidget(self.hex)

        wave_layout = QHBoxLayout()
        wave_layout.addWidget(QLabel("λ (nm)"))
        wave_layout.addWidget(self.wavelength_edit)

        main.addLayout(rgb)
        main.addLayout(hex_layout)
        main.addLayout(wave_layout)
        self.setLayout(main)

    def set_wavelength(self, wl):
        self._wavelength = wl
        r, g, b = wavelength_to_rgb(wl)
        c = QColor(r, g, b)
        self.preview.setStyleSheet(f"background:{c.name()}")
        self.r.setText(str(r))
        self.g.setText(str(g))
        self.b.setText(str(b))
        self.hex.setText(c.name().upper())
        self.wavelength_edit.setText(str(wl))
        self.strip._wavelength = wl
        self.strip.update()

    def on_rgb(self):
        try:
            r, g, b = int(self.r.text()), int(self.g.text()), int(self.b.text())
            closest = min(range(380, 701),
                          key=lambda wl: sum((wavelength_to_rgb(wl)[i]-[r,g,b][i])**2 for i in range(3)))
            self.set_wavelength(closest)
        except:
            pass

    def on_hex(self):
        c = QColor(self.hex.text())
        if c.isValid():
            r, g, b = c.red(), c.green(), c.blue()
            closest = min(range(380, 701),
                          key=lambda wl: sum((wavelength_to_rgb(wl)[i]-[r,g,b][i])**2 for i in range(3)))
            self.set_wavelength(closest)

    def wavelength(self):
        return self._wavelength

class DopplerApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Relativistic Doppler Color Calculator")
        self.setFixedSize(850, 520)
        self.setStyleSheet("""
            QWidget { background:#2b2b2b; color:#e0e0e0; font-size:11pt; }
        """)

        self.input = ColorSelector("Input color")
        self.output = ColorSelector("Output color")

        self.calc = QPushButton("Calculate Doppler shift")
        self.calc.clicked.connect(self.calculate)

        self.result = QLabel()
        self.result.setWordWrap(True)

        top = QHBoxLayout()
        top.addWidget(self.input)
        top.addWidget(self.output)

        layout = QVBoxLayout()
        layout.addLayout(top)
        layout.addWidget(self.calc)
        layout.addWidget(self.result)
        self.setLayout(layout)

    def calculate(self):
        l0 = self.input.wavelength()
        l1 = self.output.wavelength()

        v = doppler_velocity(l0, l1)
        kmh = v * 3.6
        pc = v / C * 100

        direction = (
            "Object must move toward observer"
            if v > 0 else
            "Object must move away from observer"
        )

        self.result.setText(
            f"Velocity: {fmt_int(v)} m/s\n"
            f"Velocity: {fmt_int(kmh)} km/h\n"
            f"% of c: {pc:.4f}%\n\n"
            f"{direction}"
        )

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = DopplerApp()
    w.show()
    sys.exit(app.exec())
