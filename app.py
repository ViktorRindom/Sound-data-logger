"""Windows desktop application for the RS-8852."""

import base64
import binascii
from io import BytesIO
from pathlib import Path

import webview
import pywintypes
import win32clipboard
from PIL import Image

from device import MeterConnection


def decode_png(data_url):
    prefix = "data:image/png;base64,"
    if not isinstance(data_url, str) or not data_url.startswith(prefix):
        raise ValueError("Invalid plot image.")
    data = base64.b64decode(data_url[len(prefix):], validate=True)
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid PNG image.")
    return data


class AppApi:
    def __init__(self):
        self._meter = MeterConnection()
        self._window = None

    def get_ports(self):
        return self._meter.get_ports()

    def connect(self, name):
        return self._meter.connect(name)

    def disconnect(self):
        return self._meter.disconnect()

    def get_updates(self):
        return self._meter.get_updates()

    def clear_pending(self):
        return self._meter.clear_pending()

    def download_recordings(self):
        return self._meter.request_recordings()

    def set_setting(self, name, value):
        return self._meter.set_setting(name, value)

    def power_off(self):
        return self._meter.power_off()

    def save_plot(self, data_url):
        try:
            data = decode_png(data_url)
            path = self._window.create_file_dialog(
                webview.FileDialog.SAVE,
                save_filename="sound-plot.png",
                file_types=("PNG image (*.png)",),
            )
            if not path:
                return {"cancelled": True}
            Path(path[0] if isinstance(path, (tuple, list)) else path).write_bytes(data)
            return {"ok": True}
        except (binascii.Error, OSError, ValueError) as error:
            return {"error": str(error)}

    def save_csv(self, text):
        if not isinstance(text, str) or not text.startswith("timestamp;sound_level_db"):
            return {"error": "Invalid CSV data."}
        try:
            path = self._window.create_file_dialog(
                webview.FileDialog.SAVE,
                save_filename="sound-data.csv",
                file_types=("CSV file (*.csv)",),
            )
            if not path:
                return {"cancelled": True}
            target = Path(path[0] if isinstance(path, (tuple, list)) else path)
            target.write_text(text, encoding="utf-8-sig", newline="")
            return {"ok": True}
        except (OSError, ValueError) as error:
            return {"error": str(error)}

    def copy_plot(self, data_url):
        try:
            data = decode_png(data_url)
            with Image.open(BytesIO(data), formats=["PNG"]) as image:
                output = BytesIO()
                image.convert("RGB").save(output, format="BMP")
            dib = output.getvalue()[14:]
            handle = self._window.native.Handle.ToInt64()
            win32clipboard.OpenClipboard(handle)
            try:
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardData(win32clipboard.CF_DIB, dib)
            finally:
                win32clipboard.CloseClipboard()
            return {"ok": True}
        except (binascii.Error, OSError, ValueError, pywintypes.error) as error:
            return {"error": str(error)}


def main():
    api = AppApi()
    html = Path(__file__).resolve().parent / "ui" / "index.html"
    api._window = webview.create_window(
        "Sound Data Logger", str(html), js_api=api,
        width=1380, height=800, min_size=(900, 600), background_color="#111111",
    )
    try:
        webview.start(gui="edgechromium")
    finally:
        api.disconnect()


if __name__ == "__main__":
    main()
