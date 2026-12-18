import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

class HostTests(unittest.TestCase):
    def test_opens_only_bundled_ui_in_edge_webview_with_bridge(self):
        import rem_app
        owner = Mock()
        api = Mock()
        window = MagicMock()
        owner.create_window.return_value = window
        with patch.object(rem_app, "Bridge", return_value=api):
            rem_app.run(owner, smoke=False)
        title, page = owner.create_window.call_args.args
        self.assertEqual(title, "Rem Downloader")
        self.assertEqual(Path(page).parent.name, "ui")
        self.assertEqual(Path(page).name, "index.html")
        self.assertIs(owner.create_window.call_args.kwargs["js_api"], api)
        self.assertEqual(owner.start.call_args.kwargs["gui"], "edgechromium")
        self.assertIs(api._window, window)

class BridgeDiagnosticsTests(unittest.TestCase):
    def test_redacts_cookie_headers_urls_and_paths(self):
        from rem_bridge import redacted_command
        command = ['C:/path with spaces/yt-dlp.exe', '--cookies', 'C:/secret.txt',
                   '--add-header', 'Authorization:Bearer AAA', '-f', '137+140',
                   '-P', 'D:/personal', '--', 'https://example.test/video?token=BBB']
        result = redacted_command(command)
        self.assertIn('137+140', result)
        self.assertNotIn('secret.txt', result)
        self.assertNotIn('AAA', result)
        self.assertNotIn('BBB', result)
        self.assertNotIn('personal', result)

    def test_background_roll_avoids_previous_launch(self):
        from tempfile import TemporaryDirectory
        from rem_bridge import Bridge
        with TemporaryDirectory() as state:
            last = None
            for _ in range(15):
                chosen = Bridge(state).next_background_variant(3)
                self.assertIn(chosen, range(3))
                self.assertNotEqual(chosen, last)
                last = chosen

if __name__ == "__main__":
    unittest.main()