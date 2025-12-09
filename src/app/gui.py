from __future__ import annotations

from typing import List

from PyQt6 import QtCore, QtGui, QtWidgets

from .serial_manager import SerialManager, SerialConfig
from .presets import load_presets, save_presets, Preset


class LogTextEdit(QtWidgets.QPlainTextEdit):
    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        mono = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont)
        self.setFont(mono)

    def append_line(self, text: str) -> None:
        self.appendPlainText(text)
        self.verticalScrollBar().setValue(self.verticalScrollBar().maximum())


class PresetsWidget(QtWidgets.QWidget):
    def __init__(self, on_send: callable[[str], None]) -> None:
        super().__init__()
        self.on_send = on_send
        self.presets: List[Preset] = load_presets()

        self.layout = QtWidgets.QVBoxLayout(self)
        self.buttons_layout = QtWidgets.QGridLayout()
        self.layout.addLayout(self.buttons_layout)

        # Controls to add new preset
        form = QtWidgets.QHBoxLayout()
        self.new_label = QtWidgets.QLineEdit()
        self.new_label.setPlaceholderText("Etiqueta")
        self.new_msg = QtWidgets.QLineEdit()
        self.new_msg.setPlaceholderText("Mensaje")
        add_btn = QtWidgets.QPushButton("Agregar")
        add_btn.clicked.connect(self.add_preset)
        form.addWidget(self.new_label)
        form.addWidget(self.new_msg)
        form.addWidget(add_btn)
        self.layout.addLayout(form)

        self._render_buttons()

    def _render_buttons(self) -> None:
        # Clear
        while self.buttons_layout.count():
            item = self.buttons_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        # Rebuild
        for i, p in enumerate(self.presets):
            btn = QtWidgets.QPushButton(p.label)
            btn.clicked.connect(lambda _, m=p.message: self.on_send(m))
            del_btn = QtWidgets.QPushButton("✖")
            del_btn.setFixedWidth(30)
            del_btn.clicked.connect(lambda _, idx=i: self.delete_preset(idx))
            self.buttons_layout.addWidget(btn, i, 0)
            self.buttons_layout.addWidget(del_btn, i, 1)

    def add_preset(self) -> None:
        label = self.new_label.text().strip()
        msg = self.new_msg.text()
        if not label:
            return
        self.presets.append(Preset(label=label, message=msg))
        save_presets(self.presets)
        self.new_label.clear()
        self.new_msg.clear()
        self._render_buttons()

    def delete_preset(self, index: int) -> None:
        if 0 <= index < len(self.presets):
            self.presets.pop(index)
            save_presets(self.presets)
            self._render_buttons()


class MainWindow(QtWidgets.QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Monitor Serial Bluetooth (HC-06)")
        self.resize(800, 600)

        self.serial = SerialManager()
        self.serial.set_callbacks(self._on_serial_data, self._on_serial_error)

        # UI
        layout = QtWidgets.QVBoxLayout(self)

        top_bar = QtWidgets.QHBoxLayout()
        layout.addLayout(top_bar)

        self.port_combo = QtWidgets.QComboBox()
        self.refresh_ports()
        refresh_btn = QtWidgets.QPushButton("Actualizar Puertos")
        refresh_btn.clicked.connect(self.refresh_ports)

        self.baud_combo = QtWidgets.QComboBox()
        for b in [9600, 19200, 38400, 57600, 115200]:
            self.baud_combo.addItem(str(b), b)
        self.baud_combo.setCurrentText("9600")

        self.connect_btn = QtWidgets.QPushButton("Conectar")
        self.connect_btn.setCheckable(True)
        self.connect_btn.clicked.connect(self.toggle_connection)

        top_bar.addWidget(QtWidgets.QLabel("Puerto:"))
        top_bar.addWidget(self.port_combo)
        top_bar.addWidget(refresh_btn)
        top_bar.addWidget(QtWidgets.QLabel("Baudios:"))
        top_bar.addWidget(self.baud_combo)
        top_bar.addWidget(self.connect_btn)

        # Log
        self.log = LogTextEdit()
        layout.addWidget(self.log, 1)

        # Send bar
        send_bar = QtWidgets.QHBoxLayout()
        self.input_line = QtWidgets.QLineEdit()
        self.input_line.setPlaceholderText("Escribe un mensaje y presiona Enter o clic en Enviar")
        self.input_line.returnPressed.connect(self.send_current_text)
        send_btn = QtWidgets.QPushButton("Enviar")
        send_btn.clicked.connect(self.send_current_text)
        send_bar.addWidget(self.input_line, 1)
        send_bar.addWidget(send_btn)
        layout.addLayout(send_bar)

        # Presets
        self.presets = PresetsWidget(self._send_text)
        presets_group = QtWidgets.QGroupBox("Presets")
        presets_layout = QtWidgets.QVBoxLayout(presets_group)
        presets_layout.addWidget(self.presets)
        layout.addWidget(presets_group)

    def refresh_ports(self) -> None:
        self.port_combo.clear()
        for p in SerialManager.list_ports():
            self.port_combo.addItem(p)

    def toggle_connection(self, checked: bool) -> None:
        if checked:
            port = self.port_combo.currentText()
            if not port:
                self.connect_btn.setChecked(False)
                self._log("Seleccione un puerto")
                return
            baud = int(self.baud_combo.currentText())
            try:
                self.serial.connect(SerialConfig(port=port, baudrate=baud))
                self._log(f"Conectado a {port} @ {baud}")
                self.connect_btn.setText("Desconectar")
            except Exception as e:
                self._log(f"Error al conectar: {e}")
                self.connect_btn.setChecked(False)
        else:
            self.serial.disconnect()
            self._log("Desconectado")
            self.connect_btn.setText("Conectar")

    def send_current_text(self) -> None:
        text = self.input_line.text()
        self._send_text(text)

    def _send_text(self, text: str) -> None:
        if not text:
            return
        try:
            self.serial.send(text.encode("utf-8"))
            self._log(f"→ {text}")
            self.input_line.clear()
        except Exception as e:
            self._log(f"Error al enviar: {e}")

    # Callbacks desde hilo de lectura
    def _on_serial_data(self, data: bytes) -> None:
        text = self._safe_decode(data)
        QtCore.QMetaObject.invokeMethod(
            self, "append_log", QtCore.Qt.ConnectionType.QueuedConnection, QtCore.Q_ARG(str, f"← {text}")
        )

    def _on_serial_error(self, err: str) -> None:
        QtCore.QMetaObject.invokeMethod(
            self, "append_log", QtCore.Qt.ConnectionType.QueuedConnection, QtCore.Q_ARG(str, f"[Error] {err}")
        )

    @QtCore.pyqtSlot(str)
    def append_log(self, line: str) -> None:  # type: ignore[override]
        self._log(line)

    def _safe_decode(self, data: bytes) -> str:
        try:
            return data.decode("utf-8", errors="replace").rstrip("\r\n")
        except Exception:
            return repr(data)

    def _log(self, line: str) -> None:
        self.log.append_line(line)


def main() -> None:
    import sys

    app = QtWidgets.QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())
