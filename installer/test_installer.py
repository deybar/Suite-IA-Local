"""
Pruebas automatizadas del instalador modular Suite IA Local (sin modificar el sistema real):
- parse_sha256sums y verify_sha256 (válido y rechazo ante alteración)
- Ciclo completo install_app -> manifest -> get_app_status -> uninstall_app en sandbox temporal
- Instanciación headless de SuiteInstallerWindow (QT_QPA_PLATFORM=offscreen)
"""

import json
import os
import sys
import tempfile
import unittest
import zipfile

INSTALLER_DIR = os.path.dirname(os.path.abspath(__file__))
if INSTALLER_DIR not in sys.path:
    sys.path.insert(0, INSTALLER_DIR)

from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QGuiApplication, QMouseEvent
from PyQt6.QtWidgets import QApplication

from installer_assets import (
    make_brand_icon,
    make_duotone_app_icon,
    make_ui_icon,
    render_brand_logo_pixmap,
)
from installer_core import (
    SUITE_CATALOG,
    SuiteInstallerEngine,
    compute_sha256,
    parse_sha256sums,
    verify_sha256,
)
from suite_installer import SuiteInstallerWindow


class TestSuiteInstaller(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls._app = QApplication.instance() or QApplication([])

    def test_sha256_parsing_and_verification(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sample = os.path.join(tmpdir, "pkg.zip")
            with open(sample, "wb") as fh:
                fh.write(b"suite-ia-local-test-payload")
            digest = compute_sha256(sample)
            parsed = parse_sha256sums(f"{digest}  pkg.zip\n")
            self.assertEqual(parsed.get("pkg.zip"), digest)
            self.assertTrue(verify_sha256(sample, digest))
            self.assertFalse(verify_sha256(sample, "0" * 64))

    def test_install_verify_and_uninstall_in_sandbox(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dist_dir = os.path.join(tmpdir, "local_dist")
            install_root = os.path.join(tmpdir, "install_root")
            os.makedirs(dist_dir, exist_ok=True)

            # Crear paquete sintético para widget_lanzador + SHA256SUMS.txt
            zip_path = os.path.join(dist_dir, "WidgetLanzadorAppsIA-win64-portable.zip")
            with zipfile.ZipFile(zip_path, "w") as zf:
                zf.writestr("WidgetLanzadorAppsIA.exe", b"MZ-SYNTHETIC-TEST")
                zf.writestr("apps.json", "[]")
            digest = compute_sha256(zip_path)
            with open(os.path.join(dist_dir, "SHA256SUMS.txt"), "w", encoding="utf-8") as sf:
                sf.write(f"{digest}  WidgetLanzadorAppsIA-win64-portable.zip\n")

            engine = SuiteInstallerEngine(install_root=install_root, local_dist_dir=dist_dir)
            st_before = engine.get_app_status("widget_lanzador")
            self.assertFalse(st_before["installed"])

            res = engine.install_app(
                "widget_lanzador",
                create_shortcuts=False,
                register_in_windows=False,
            )
            self.assertTrue(res["installed"])
            self.assertTrue(os.path.isfile(res["exe_path"]))

            with open(engine.manifest_path, "r", encoding="utf-8") as mf:
                manifest = json.load(mf)
            self.assertIn("widget_lanzador", manifest["apps"])

            # Si el checksum falla, debe rechazar la instalación
            with open(os.path.join(dist_dir, "SHA256SUMS.txt"), "w", encoding="utf-8") as sf:
                sf.write(f"{'a' * 64}  WidgetLanzadorAppsIA-win64-portable.zip\n")
            with self.assertRaises(ValueError):
                engine.install_app(
                    "widget_lanzador",
                    create_shortcuts=False,
                    register_in_windows=False,
                )

            ok_uninst = engine.uninstall_app(
                "widget_lanzador",
                remove_shortcuts=False,
                update_windows_registry=False,
            )
            self.assertTrue(ok_uninst)
            self.assertFalse(engine.get_app_status("widget_lanzador")["installed"])

    def test_brand_assets_and_ico_header(self):
        pm = render_brand_logo_pixmap(44)
        self.assertFalse(pm.isNull())
        self.assertGreater(pm.width(), 0)
        icon = make_brand_icon()
        self.assertFalse(icon.isNull())
        self.assertFalse(make_ui_icon("shield_check").isNull())
        self.assertFalse(make_ui_icon("chevron_left").isNull())
        self.assertFalse(make_duotone_app_icon("meeting", "#0F766E", "#5EEAD4", 24).isNull())
        ico_path = os.path.join(INSTALLER_DIR, "suite_ia_installer.ico")
        self.assertTrue(os.path.isfile(ico_path))
        with open(ico_path, "rb") as fh:
            self.assertEqual(fh.read(4), b"\x00\x00\x01\x00")

    def test_catalog_banner_metadata_and_window_fit(self):
        for spec in SUITE_CATALOG:
            self.assertTrue(spec.get("category"))
            self.assertTrue(spec.get("tagline"))
            self.assertGreaterEqual(len(spec.get("highlights") or []), 3)
            self.assertEqual(len(spec.get("wc_colors") or []), 3)

        with tempfile.TemporaryDirectory() as fake_local_app:
            old_local_app = os.environ.get("LOCALAPPDATA")
            os.environ["LOCALAPPDATA"] = fake_local_app
            win = SuiteInstallerWindow()
            try:
                screen = QGuiApplication.primaryScreen()
                if screen is not None:
                    avail = screen.availableGeometry()
                    self.assertLessEqual(win.width(), avail.width())
                    self.assertLessEqual(win.height(), avail.height())

                # Sin pill redundante "Disponible" y barra de progreso contextual oculta en reposo
                self.assertTrue(win.progress_bar.isHidden())
                self.assertTrue(win._cards["widget_lanzador"].status_badge.isHidden())

                card = win._cards["asistente_reunion"]
                evt = QMouseEvent(
                    QMouseEvent.Type.MouseButtonPress,
                    QPointF(10.0, 10.0),
                    QPointF(10.0, 10.0),
                    Qt.MouseButton.LeftButton,
                    Qt.MouseButton.LeftButton,
                    Qt.KeyboardModifier.NoModifier,
                )
                card.mousePressEvent(evt)
                self.assertEqual(win.showcase_banner.current_app_id, "asistente_reunion")
                self.assertEqual(win.showcase_banner.lbl_title.text(), "Asistente de Reunión")

                win._set_busy(True)
                self.assertFalse(win.progress_bar.isHidden())
                win._on_installing_app("traductor_audio")
                self.assertEqual(win.showcase_banner.current_app_id, "traductor_audio")
                self.assertFalse(win.showcase_banner.lbl_mode.isHidden())
                self.assertIn("Instalando", win.showcase_banner.lbl_mode.text())
                win._set_busy(False)
                self.assertTrue(win.progress_bar.isHidden())

                # Verificar que en 740x520 todas las tarjetas quepan en el viewport sin quedar ocultas
                win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
                win.show()
                win.resize(740, 520)
                self._app.processEvents()
                vp_h = win.scroll_area.viewport().height()
                for c_item in win._cards.values():
                    bottom_y = c_item.mapTo(win.scroll_area.viewport(), QPoint(0, c_item.height())).y()
                    self.assertLessEqual(bottom_y, vp_h + 12)
            finally:
                win.close()
                if old_local_app is None:
                    os.environ.pop("LOCALAPPDATA", None)
                else:
                    os.environ["LOCALAPPDATA"] = old_local_app

    def test_installer_window_headless(self):
        win = SuiteInstallerWindow()
        try:
            self.assertEqual(len(win._checkboxes), len(SUITE_CATALOG))
            self.assertTrue(win.chk_prepare_models.isChecked())
            self.assertFalse(win.advanced_panel.isVisible())
            self.assertNotIn("⚡", win.windowTitle())
            self.assertNotIn("⬇", win.btn_install.text())
            win._select_preset("essential")
            self.assertTrue(win._checkboxes["widget_lanzador"].isChecked())
            self.assertTrue(win._checkboxes["asistente_reunion"].isChecked())
            self.assertFalse(win._checkboxes["traductor_local"].isChecked())
            win._select_preset("all")
            self.assertTrue(all(cb.isChecked() for cb in win._checkboxes.values()))
        finally:
            win.close()


if __name__ == "__main__":
    unittest.main()
