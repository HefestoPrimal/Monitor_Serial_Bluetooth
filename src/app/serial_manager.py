from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

import serial
import serial.tools.list_ports


@dataclass
class SerialConfig:
    port: str
    baudrate: int = 9600
    timeout: float = 0.1  # non-blocking read


class SerialManager:
    def __init__(self) -> None:
        self._ser: Optional[serial.Serial] = None
        self._rx_thread: Optional[threading.Thread] = None
        self._running = False
        self._on_message: Optional[Callable[[bytes], None]] = None
        self._on_error: Optional[Callable[[str], None]] = None

    @staticmethod
    def list_ports() -> list[str]:
        return [p.device for p in serial.tools.list_ports.comports()]

    def set_callbacks(self, on_message: Callable[[bytes], None], on_error: Callable[[str], None]) -> None:
        self._on_message = on_message
        self._on_error = on_error

    def connect(self, cfg: SerialConfig) -> None:
        if self._ser and self._ser.is_open:
            raise RuntimeError("Serial already open")
        try:
            self._ser = serial.Serial(port=cfg.port, baudrate=cfg.baudrate, timeout=cfg.timeout)
            self._running = True
            self._rx_thread = threading.Thread(target=self._reader, daemon=True)
            self._rx_thread.start()
        except Exception as e:
            self._ser = None
            self._running = False
            raise e

    def disconnect(self) -> None:
        self._running = False
        if self._rx_thread and self._rx_thread.is_alive():
            self._rx_thread.join(timeout=1.0)
        if self._ser:
            try:
                self._ser.close()
            finally:
                self._ser = None

    def is_connected(self) -> bool:
        return self._ser is not None and self._ser.is_open

    def send(self, data: bytes) -> None:
        if not self._ser or not self._ser.is_open:
            raise RuntimeError("Serial not connected")
        self._ser.write(data)

    def _reader(self) -> None:
        assert self._ser
        while self._running and self._ser and self._ser.is_open:
            try:
                data = self._ser.read(1024)
                if data and self._on_message:
                    self._on_message(data)
                time.sleep(0.01)
            except Exception as e:
                if self._on_error:
                    self._on_error(str(e))
                break
