import base64
from io import BytesIO
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from PIL import Image
import pywintypes
import win32clipboard

from app import AppApi


class AppApiTests(unittest.TestCase):
    def png_url(self):
        output = BytesIO()
        Image.new("RGB", (2, 1), (12, 34, 56)).save(output, "PNG")
        return "data:image/png;base64," + base64.b64encode(output.getvalue()).decode()

    def test_save_plot_writes_selected_png(self):
        image = b"\x89PNG\r\n\x1a\nexample"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "plot.png"
            api = AppApi()
            api._window = Mock()
            api._window.create_file_dialog.return_value = str(path)
            result = api.save_plot("data:image/png;base64," + base64.b64encode(image).decode())
            self.assertEqual(result, {"ok": True})
            self.assertEqual(path.read_bytes(), image)

    def test_save_plot_rejects_bad_image_and_handles_cancel(self):
        api = AppApi()
        api._window = Mock()
        self.assertIn("error", api.save_plot("data:image/png;base64,invalid!"))
        self.assertIn("error", api.save_plot("data:image/png;base64,YQ=="))
        api._window.create_file_dialog.return_value = None
        image = base64.b64encode(b"\x89PNG\r\n\x1a\n").decode()
        self.assertEqual(api.save_plot("data:image/png;base64," + image), {"cancelled": True})

    def test_save_csv_writes_selected_file(self):
        csv = "timestamp;sound_level_db\r\n2026-12-09 07:40:00,000;48,7\r\n"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "data.csv"
            api = AppApi()
            api._window = Mock()
            api._window.create_file_dialog.return_value = str(path)
            self.assertEqual(api.save_csv(csv), {"ok": True})
            self.assertEqual(path.read_bytes(), csv.encode("utf-8-sig"))

    def test_save_csv_rejects_bad_input_and_handles_cancel(self):
        api = AppApi()
        api._window = Mock()
        self.assertIn("error", api.save_csv(123))
        self.assertIn("error", api.save_csv("not;a;header\r\n"))
        api._window.create_file_dialog.return_value = None
        self.assertEqual(api.save_csv("timestamp;sound_level_db\r\n"), {"cancelled": True})

    def test_copy_plot_places_a_dib_on_the_clipboard(self):
        api = AppApi()
        api._window = Mock()
        api._window.native.Handle.ToInt64.return_value = 123
        with patch("app.win32clipboard.OpenClipboard") as opened, \
             patch("app.win32clipboard.EmptyClipboard") as emptied, \
             patch("app.win32clipboard.SetClipboardData") as copied, \
             patch("app.win32clipboard.CloseClipboard") as closed:
            self.assertEqual(api.copy_plot(self.png_url()), {"ok": True})
        opened.assert_called_once_with(123)
        emptied.assert_called_once()
        closed.assert_called_once()
        kind, dib = copied.call_args.args
        self.assertEqual(kind, win32clipboard.CF_DIB)
        header = struct.pack("<2sIHHI", b"BM", len(dib) + 14, 0, 0, 54)
        with Image.open(BytesIO(header + dib)) as image:
            self.assertEqual(image.size, (2, 1))
            self.assertEqual(image.getpixel((0, 0)), (12, 34, 56))

    def test_copy_plot_reports_clipboard_failure_and_closes(self):
        api = AppApi()
        api._window = Mock()
        api._window.native.Handle.ToInt64.return_value = 123
        with patch("app.win32clipboard.OpenClipboard"), \
             patch("app.win32clipboard.EmptyClipboard"), \
             patch("app.win32clipboard.SetClipboardData", side_effect=pywintypes.error(5, "SetClipboardData", "denied")), \
             patch("app.win32clipboard.CloseClipboard") as closed:
            self.assertIn("denied", api.copy_plot(self.png_url())["error"])
        closed.assert_called_once()

    def test_copy_plot_rejects_invalid_image_before_opening_clipboard(self):
        api = AppApi()
        with patch("app.win32clipboard.OpenClipboard") as opened:
            self.assertIn("error", api.copy_plot("data:image/png;base64,invalid!"))
            self.assertIn("error", api.copy_plot("data:image/png;base64,iVBORw0KGgo="))
        opened.assert_not_called()


if __name__ == "__main__":
    unittest.main()
