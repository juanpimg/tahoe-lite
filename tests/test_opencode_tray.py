import importlib.machinery
import importlib.util
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QMouseEvent

SCRIPT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "src", "tray", "opencode-tray")
)
loader = importlib.machinery.SourceFileLoader("opencode_tray", SCRIPT)
spec = importlib.util.spec_from_loader("opencode_tray", loader)
tray = importlib.util.module_from_spec(spec)
loader.exec_module(tray)

NOW = datetime(2026, 12, 29, 17, 0, 0, tzinfo=timezone.utc)

SAMPLE = {
    "version": 3,
    "exportedAt": 1798560463,
    "fromCache": True,
    "providers": {
        "anthropic": {
            "status": "ok",
            "entries": [
                {
                    "id": "anthropic.five_hour",
                    "name": "Anthropic 5h",
                    "resultType": "percent",
                    "renderType": "percent",
                    "percentRemaining": 100,
                    "window": "5h",
                    "resetAt": 1798576800,
                },
                {
                    "id": "anthropic.weekly",
                    "name": "Anthropic Weekly",
                    "resultType": "percent",
                    "renderType": "percent",
                    "percentRemaining": 72.5,
                    "window": "Weekly",
                    "resetAt": 1798585200,
                },
            ],
        },
        "opencode-go": {
            "status": "ok",
            "entries": [
                {
                    "id": "opencode-go.five_hour",
                    "name": "OpenCode Go 5h",
                    "resultType": "percent",
                    "renderType": "percent",
                    "percentRemaining": 88,
                    "window": "5h",
                    "resetAt": 1798578462,
                },
                {
                    "id": "opencode-go.weekly",
                    "name": "OpenCode Go Weekly",
                    "resultType": "percent",
                    "renderType": "percent",
                    "percentRemaining": 66,
                    "window": "Weekly",
                    "resetAt": 1799020800,
                },
                {
                    "id": "opencode-go.monthly",
                    "name": "OpenCode Go Monthly",
                    "resultType": "percent",
                    "renderType": "percent",
                    "percentRemaining": 75,
                    "window": "Monthly",
                    "resetAt": 1800801036,
                },
            ],
        },
        "quota-providers": {
            "status": "ok",
            "entries": [
                {
                    "id": "quota-providers.custom.openkodo.5_hours",
                    "name": "Custom providers (OpenKodo) 5h",
                    "account": "OpenKodo",
                    "resultType": "percent",
                    "renderType": "percent",
                    "percentRemaining": 79.28,
                    "window": "5h",
                    "resetAt": 1798560765,
                },
                {
                    "id": "quota-providers.custom.openkodo.7_days",
                    "name": "Custom providers (OpenKodo) 7d",
                    "account": "OpenKodo",
                    "resultType": "percent",
                    "renderType": "percent",
                    "percentRemaining": 55.57,
                    "window": "Weekly",
                    "resetAt": 1798816365,
                },
                {
                    "id": "quota-providers.custom.openkodo.Plan",
                    "name": "Custom providers (OpenKodo) Plan",
                    "account": "OpenKodo",
                    "resultType": "percent",
                    "renderType": "percent",
                    "percentRemaining": 67.19,
                    "window": "Monthly",
                    "resetAt": 1800285165,
                },
            ],
        },
        "openai": {"status": "unavailable"},
    },
}


class FakeScreen:
    def __init__(self, geometry, available):
        self._geometry = tray.QRectF(*geometry)
        self._available = tray.QRectF(*available)

    def geometry(self):
        return self._geometry

    def availableGeometry(self):
        return self._available


class ParseExportTest(unittest.TestCase):
    def test_orders_providers_and_titles(self):
        providers = tray.parse_quota_export(SAMPLE)
        self.assertEqual(
            [p["title"] for p in providers],
            ["OpenCode Go", "Claude Pro", "OpenKodo"],
        )

    def test_converts_remaining_to_used_and_translates_labels(self):
        providers = tray.parse_quota_export(SAMPLE)
        go = providers[0]
        self.assertEqual([r["label"] for r in go["rows"]], ["5h", "Semanal", "Mes"])
        self.assertEqual([round(r["used"]) for r in go["rows"]], [12, 34, 25])

        claude = providers[1]
        self.assertEqual([r["label"] for r in claude["rows"]], ["5h", "Semanal"])
        self.assertEqual([round(r["used"], 1) for r in claude["rows"]], [0.0, 27.5])

        kodo = providers[2]
        self.assertEqual([r["label"] for r in kodo["rows"]], ["5h", "7d", "Plan"])
        self.assertAlmostEqual(kodo["rows"][0]["used"], 20.72, places=2)
        self.assertAlmostEqual(kodo["rows"][1]["used"], 44.43, places=2)
        self.assertAlmostEqual(kodo["rows"][2]["used"], 32.81, places=2)

    def test_reset_at_is_utc_datetime(self):
        providers = tray.parse_quota_export(SAMPLE)
        self.assertEqual(
            providers[0]["rows"][0]["reset_at"],
            datetime.fromtimestamp(1798578462, tz=timezone.utc),
        )
        self.assertIsNone(providers[0]["rows"][0].get("bad"))

    def test_error_provider_is_kept_and_unavailable_is_skipped(self):
        data = {
            "providers": {
                "anthropic": {"status": "error", "error": "Sign in again"},
                "openai": {"status": "unavailable"},
            }
        }
        providers = tray.parse_quota_export(data)
        self.assertEqual(len(providers), 1)
        self.assertEqual(providers[0]["title"], "Claude Pro")
        self.assertEqual(providers[0]["status"], "error")
        self.assertEqual(providers[0]["error"], "Sign in again")
        self.assertEqual(providers[0]["rows"], [])

    def test_tolerates_missing_or_invalid_data(self):
        for data in (None, {}, {"providers": None}, {"providers": []}):
            self.assertEqual(tray.parse_quota_export(data), [])
        providers = tray.parse_quota_export(
            {
                "providers": {
                    "opencode-go": {
                        "status": "ok",
                        "entries": [
                            None,
                            {"renderType": "percent", "percentRemaining": "x"},
                            {"renderType": "value", "value": "Enabled"},
                        ],
                    }
                }
            }
        )
        self.assertEqual(providers, [])


class CountdownTest(unittest.TestCase):
    def test_formats_countdown(self):
        cases = [
            (timedelta(minutes=42), "42m"),
            (timedelta(hours=2, minutes=14), "2h 14m"),
            (timedelta(hours=2), "2h"),
            (timedelta(days=2, hours=3), "2d 3h"),
            (timedelta(days=20), "20d"),
            (timedelta(seconds=30), "<1m"),
            (timedelta(seconds=-5), "ahora"),
        ]
        for delta, expected in cases:
            with self.subTest(delta=delta):
                self.assertEqual(tray.format_countdown(NOW + delta, NOW), expected)
        self.assertEqual(tray.format_countdown(None, NOW), "")


class LevelTest(unittest.TestCase):
    def test_thresholds_follow_remaining_quota(self):
        self.assertEqual(tray.quota_level(0), "low")
        self.assertEqual(tray.quota_level(10), "low")
        self.assertEqual(tray.quota_level(11), "warning")
        self.assertEqual(tray.quota_level(30), "warning")
        self.assertEqual(tray.quota_level(31), "good")
        self.assertEqual(tray.quota_level(100), "good")


class PopupPlacementTest(unittest.TestCase):
    def test_centers_under_icon_below_top_panel_and_clamps(self):
        screen = FakeScreen((0, 0, 1536, 864), (0, 30, 1536, 834))
        x, y = tray.place_popup(372, 331, screen, anchor_x=1105)
        self.assertEqual(x, 1105 - 186)
        self.assertEqual(y, 38)

    def test_clamps_when_icon_is_near_screen_edge(self):
        screen = FakeScreen((0, 0, 1536, 864), (0, 30, 1536, 834))
        x, y = tray.place_popup(372, 331, screen, anchor_x=1530)
        self.assertEqual(x, 1536 - 372 - 8)
        self.assertEqual(y, 38)

    def test_falls_back_to_right_side_without_anchor(self):
        screen = FakeScreen((0, 0, 1536, 864), (0, 30, 1536, 834))
        x, y = tray.place_popup(372, 331, screen)
        self.assertEqual(x, 1536 - 372 - 8)
        self.assertEqual(y, 38)

    def test_places_above_bottom_panel(self):
        screen = FakeScreen((0, 0, 1920, 1080), (0, 0, 1920, 1036))
        x, y = tray.place_popup(360, 400, screen)
        self.assertEqual(y, 1036 - 400 - 8)
        self.assertEqual(x, 1920 - 360 - 8)


class IconPositionTest(unittest.TestCase):
    def test_load_and_save_icon_x(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "icon.json")
            old = tray.ICON_POS_FILE
            tray.ICON_POS_FILE = path
            try:
                self.assertIsNone(tray.OpenCodeTray._load_icon_x())
                tray.OpenCodeTray._save_icon_x(1105)
                self.assertEqual(tray.OpenCodeTray._load_icon_x(), 1105)
            finally:
                tray.ICON_POS_FILE = old


class WindowBehaviorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = tray.QApplication.instance() or tray.QApplication([])

    def test_card_is_a_frameless_popup(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        self.assertEqual(card.windowTitle(), "Cuotas")
        self.assertTrue(bool(card.windowFlags() & tray.Qt.WindowType.Popup))
        self.assertTrue(
            bool(card.windowFlags() & tray.Qt.WindowType.FramelessWindowHint)
        )

    def test_escape_closes_card_with_animation(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        card.animate_show(tray.QPoint(100, 50))
        self.assertTrue(card.isVisible())
        tray.QTest.keyClick(card, tray.Qt.Key.Key_Escape)
        self.assertTrue(card._closing)
        tray.QTest.qWait(220)
        self.assertFalse(card.isVisible())
        card.deleteLater()

    @staticmethod
    def _press(global_pos):
        local = QPointF(global_pos) - QPointF(100, 50)
        return QMouseEvent(
            QEvent.Type.MouseButtonPress,
            local,
            QPointF(global_pos),
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )

    def test_click_outside_card_closes_it(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        card.animate_show(QPoint(100, 50))
        tray.QTest.qWait(220)
        self.assertTrue(card.isVisible())
        card.mousePressEvent(self._press(QPoint(10, 600)))
        self.assertTrue(card._closing)
        tray.QTest.qWait(220)
        self.assertFalse(card.isVisible())
        card.deleteLater()

    def test_click_inside_card_keeps_it_open(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        card.animate_show(QPoint(100, 50))
        tray.QTest.qWait(220)
        card.mousePressEvent(self._press(QPoint(120, 70)))
        self.assertFalse(card._closing)
        self.assertTrue(card.isVisible())
        card.close_card()
        tray.QTest.qWait(220)
        card.deleteLater()

    def test_x11_poll_closes_on_outside_button_press(self):
        owner = tray.OpenCodeTray.__new__(tray.OpenCodeTray)
        card = tray.QuotaCard(on_refresh=lambda: None)
        card.animate_show(QPoint(100, 50))
        tray.QTest.qWait(220)
        owner.card = card
        owner.icon_x = 1105
        screen = FakeScreen((0, 0, 1536, 864), (0, 30, 1536, 834))
        old = tray.QApplication.screenAt
        old_dpr = getattr(screen, "devicePixelRatio", None)
        screen.devicePixelRatio = lambda: 1.0
        samples = [(10, 600, 256), (120, 70, 256), (10, 600, 0)]
        owner.outside = type("Watcher", (), {"poll": lambda self: samples.pop(0)})()
        tray.QApplication.screenAt = staticmethod(lambda _p: screen)
        try:
            owner._poll_outside_click()  # fuera con botón -> cierra
            self.assertTrue(card._closing)
        finally:
            tray.QApplication.screenAt = old
            if old_dpr is None:
                del screen.devicePixelRatio
        tray.QTest.qWait(220)
        self.assertFalse(card.isVisible())
        card.deleteLater()

    def test_app_event_filter_closes_on_outside_press(self):
        owner = tray.OpenCodeTray.__new__(tray.OpenCodeTray)
        card = tray.QuotaCard(on_refresh=lambda: None)
        card.animate_show(QPoint(100, 50))
        tray.QTest.qWait(220)
        owner.card = card
        owner.icon_x = 1105
        screen = FakeScreen((0, 0, 1536, 864), (0, 30, 1536, 834))
        old = tray.QApplication.screenAt
        tray.QApplication.screenAt = staticmethod(lambda _p: screen)
        try:
            owner.eventFilter(card, self._press(QPoint(10, 600)))
            self.assertTrue(card._closing)
        finally:
            tray.QApplication.screenAt = old
        tray.QTest.qWait(220)
        self.assertFalse(card.isVisible())
        card.deleteLater()


class LoadExportTest(unittest.TestCase):
    def test_missing_file_returns_empty(self):
        providers, exported_at = tray.load_quota_export("/nonexistent/quota-export.json")
        self.assertEqual(providers, [])
        self.assertIsNone(exported_at)

    def test_reads_valid_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(SAMPLE, fh)
            path = fh.name
        try:
            providers, exported_at = tray.load_quota_export(path)
            self.assertEqual(len(providers), 3)
            self.assertEqual(
                exported_at,
                datetime.fromtimestamp(SAMPLE["exportedAt"], tz=timezone.utc),
            )
        finally:
            os.unlink(path)

    def test_corrupt_file_returns_empty(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            fh.write("{not json")
            path = fh.name
        try:
            self.assertEqual(tray.load_quota_export(path), ([], None))
        finally:
            os.unlink(path)

    def test_export_path_honors_xdg_cache_home(self):
        old = os.environ.get("XDG_CACHE_HOME")
        os.environ["XDG_CACHE_HOME"] = "/tmp/custom-cache"
        try:
            self.assertEqual(
                tray.quota_export_path(),
                "/tmp/custom-cache/opencode/quota-export.json",
            )
        finally:
            if old is None:
                os.environ.pop("XDG_CACHE_HOME", None)
            else:
                os.environ["XDG_CACHE_HOME"] = old


class QuotaCardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = tray.QApplication.instance() or tray.QApplication([])

    def test_renders_provider_titles_countdown_and_remaining_bars(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        providers = tray.parse_quota_export(SAMPLE)
        card.set_quotas(
            providers,
            datetime.fromtimestamp(SAMPLE["exportedAt"], tz=timezone.utc),
        )
        labels = [w.text() for w in card.findChildren(tray.QLabel)]
        for expected in ("OpenCode Go", "Claude Pro", "OpenKodo"):
            self.assertIn(expected, labels)
        self.assertIn("88%", labels)
        self.assertIn("56%", labels)
        bars = card.findChildren(tray.BatteryBar)
        self.assertEqual(
            [round(b.value()) for b in bars], [88, 66, 75, 100, 72, 79, 56, 67]
        )
        card.show()
        self.assertFalse(card.grab().isNull())
        card.close()
        card.deleteLater()

    def test_shows_server_and_watchdog_status(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        card.set_status(True, False)
        labels = [w.text() for w in card.findChildren(tray.QLabel)]
        self.assertIn("Servidor en ejecución", labels)
        self.assertIn("Watchdog parado", labels)
        card.set_status(False, True)
        labels = [w.text() for w in card.findChildren(tray.QLabel)]
        self.assertIn("Servidor detenido", labels)
        self.assertIn("Watchdog activo", labels)
        card.deleteLater()

    def test_matches_header_layout(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        card.set_quotas(tray.parse_quota_export(SAMPLE), NOW)
        card.set_status(True, False)
        labels = [w.text() for w in card.findChildren(tray.QLabel)]
        self.assertEqual(labels[0], "")
        self.assertEqual(labels[1], "Servidor en ejecución")
        self.assertEqual(labels[2], "Watchdog parado")
        self.assertNotIn("Cuotas", labels)
        self.assertEqual(card.findChildren(tray.QPushButton), [])
        card.deleteLater()

    def test_battery_bar_paints_remaining_pill(self):
        bar = tray.BatteryBar(75)
        image = bar.grab().toImage()
        y = bar.height() - 1
        fill = image.pixelColor(20, y)
        track = image.pixelColor(bar.width() - 10, y)
        green = tray.QColor(tray.THEME_GOOD)
        self.assertEqual(
            (fill.red(), fill.green(), fill.blue()),
            (green.red(), green.green(), green.blue()),
        )
        self.assertGreater(track.red(), 200)
        self.assertNotEqual(
            (track.red(), track.green(), track.blue()),
            (fill.red(), fill.green(), fill.blue()),
        )
        self.assertEqual(image.pixelColor(int(bar.width() * 0.6), y).red(), green.red())
        self.assertNotEqual(image.pixelColor(int(bar.width() * 0.9), y).red(), green.red())

    def test_paints_tahoe_glass_surface(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        card.set_quotas(
            tray.parse_quota_export(SAMPLE),
            datetime.fromtimestamp(SAMPLE["exportedAt"], tz=timezone.utc),
        )
        card.show()
        image = card.grab().toImage()
        self.assertEqual(image.pixelColor(0, 0).alpha(), 0)
        fill = image.pixelColor(card.width() // 2, tray.SHADOW_MARGIN + 4)
        self.assertAlmostEqual(fill.alpha(), tray.GLASS_FILL[3], delta=3)
        self.assertEqual(
            (fill.red(), fill.green(), fill.blue()), tray.GLASS_FILL[:3]
        )
        card.close()
        card.deleteLater()

    def test_animation_finishes_at_target_position(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        target = tray.QPoint(123, 45)
        card.animate_show(target)
        self.assertAlmostEqual(card.windowOpacity(), 0.0, places=2)
        tray.QTest.qWait(220)
        self.assertAlmostEqual(card.windowOpacity(), 1.0, places=2)
        self.assertEqual(card.pos(), target)
        card.close_card()
        tray.QTest.qWait(220)
        self.assertFalse(card.isVisible())
        card.deleteLater()

    def test_empty_state_and_error_state(self):
        card = tray.QuotaCard(on_refresh=lambda: None)
        card.set_quotas([], None)
        labels = [w.text() for w in card.findChildren(tray.QLabel)]
        self.assertTrue(any("Sin datos de cuotas" in text for text in labels))
        card.set_quotas(
            [
                {
                    "id": "anthropic",
                    "title": "Claude Pro",
                    "status": "error",
                    "error": "Sign in again",
                    "rows": [],
                }
            ],
            None,
        )
        labels = [w.text() for w in card.findChildren(tray.QLabel)]
        self.assertIn("Sign in again", labels)
        card.deleteLater()


if __name__ == "__main__":
    unittest.main()
