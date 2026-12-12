"""
Pruebas automatizadas para el Visor Unificado de Sesiones (Suite-IA-Local Issue #1):
- Descubrimiento y carga de sesiones de AsistenteDeReunion (.json+.md+.flac) y TraductorAudio (.json+.md+.wav)
- Respaldo de lectura para .md heredado sin .json
- filter_segments, find_active_segment_index y rename_speakers_in_session
- Instanciación headless de UnifiedSessionViewer y click-to-seek
"""

import json
import os
import sys
import tempfile
import unittest

VIEWER_DIR = os.path.dirname(os.path.abspath(__file__))
if VIEWER_DIR not in sys.path:
    sys.path.insert(0, VIEWER_DIR)

from PyQt6.QtWidgets import QApplication

from session_loader import (
    discover_default_session_dirs,
    filter_segments,
    find_active_segment_index,
    load_sessions_from_dirs,
    rename_speakers_in_session,
)
from session_viewer import UnifiedSessionViewer


class TestUnifiedSessionViewer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls._app = QApplication.instance() or QApplication([])

    def test_loader_discovery_filters_and_rename(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            old_local_app = os.environ.get("LOCALAPPDATA")
            os.environ["LOCALAPPDATA"] = tmpdir
            try:
                self._run_loader_discovery_case(tmpdir)
            finally:
                if old_local_app is None:
                    os.environ.pop("LOCALAPPDATA", None)
                else:
                    os.environ["LOCALAPPDATA"] = old_local_app

    def _run_loader_discovery_case(self, tmpdir):
        if True:
            reuniones_dir = os.path.join(tmpdir, "AsistenteDeReunion", "reuniones")
            trans_dir = os.path.join(tmpdir, "TraductorAudio", "transcripciones")
            os.makedirs(reuniones_dir, exist_ok=True)
            os.makedirs(trans_dir, exist_ok=True)

            discovered = discover_default_session_dirs(base_dir=tmpdir)
            self.assertEqual(len(discovered), 2)

            # 1. Sesión de AsistenteDeReunion con audio .wav/.flac
            import wave
            wav_demo = os.path.join(reuniones_dir, "reunion_20261210_100000.wav")
            with wave.open(wav_demo, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00\x00" * 16000)
            flac_demo = os.path.join(reuniones_dir, "reunion_20261210_100000.flac")
            with open(flac_demo, "wb") as f:
                f.write(b"fLaC" + b"\x00" * 32)
            with open(os.path.join(reuniones_dir, "reunion_20261210_100000.md"), "w", encoding="utf-8") as f:
                f.write("# Reunión\n\n> **[00:00 ➔ 00:05] 🔊 Participante 1:**  \n> Revisemos el build de producción.\n")
            with open(os.path.join(reuniones_dir, "reunion_20261210_100000.json"), "w", encoding="utf-8") as f:
                json.dump({
                    "session_id": "reunion_20261210_100000",
                    "title": "Revisión de Producción",
                    "date": "2026-12-10 10:00:00",
                    "audio_file": "reunion_20261210_100000.flac",
                    "markdown_file": "reunion_20261210_100000.md",
                    "duration_seconds": 12.0,
                    "duration_formatted": "00:00:12",
                    "speakers": ["Participante 1", "Tú"],
                    "segments": [
                        {"id": 1, "start_sec": 0.0, "end_sec": 5.0, "speaker": "Participante 1", "text": "Revisemos el build de producción."},
                        {"id": 2, "start_sec": 6.0, "end_sec": 11.5, "speaker": "Tú", "text": "Todo pasó en CI."},
                    ],
                }, f, ensure_ascii=False)

            # 2. Sesión de TraductorAudio con .wav y texto bilingüe
            with wave.open(os.path.join(trans_dir, "transcripcion_20261210_110000.wav"), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00\x00" * 16000)
            with open(os.path.join(trans_dir, "transcripcion_20261210_110000.json"), "w", encoding="utf-8") as f:
                json.dump({
                    "session_id": "transcripcion_20261210_110000",
                    "app": "traductor_audio",
                    "title": "Audio Translation Session",
                    "date": "2026-12-10 11:00:00",
                    "audio_file": "transcripcion_20261210_110000.wav",
                    "duration_seconds": 9.0,
                    "speakers": ["Hablante 1"],
                    "segments": [
                        {"id": 1, "start_sec": 1.0, "end_sec": 4.5, "speaker": "Hablante 1", "text_en": "Pipeline is green.", "text_es": "El pipeline está en verde.", "text": "El pipeline está en verde."},
                    ],
                }, f, ensure_ascii=False)

            # 3. Sesión heredada solo .md sin .json
            with open(os.path.join(reuniones_dir, "reunion_20261209_090000.md"), "w", encoding="utf-8") as f:
                f.write(
                    "---\n"
                    'date: "2026-12-09 09:00:00"\n'
                    "---\n\n"
                    "> **[00:02 ➔ 00:07] 🔊 Participante 1:**  \n"
                    "> Sesión heredada en Markdown.\n"
                )

            sessions = load_sessions_from_dirs(discovered)
            self.assertEqual(len(sessions), 3)
            self.assertEqual(sessions[0]["session_id"], "transcripcion_20261210_110000")
            self.assertEqual(sessions[0]["app"], "traductor_audio")
            self.assertEqual(sessions[1]["session_id"], "reunion_20261210_100000")
            self.assertTrue(sessions[1]["audio_path"].endswith(".flac"))
            self.assertEqual(sessions[2]["session_id"], "reunion_20261209_090000")
            self.assertEqual(len(sessions[2]["segments"]), 1)

            segs = sessions[1]["segments"]
            self.assertEqual(len(filter_segments(segs, query="producción")), 1)
            self.assertEqual(len(filter_segments(segs, speaker="Tú")), 1)
            self.assertEqual(find_active_segment_index(segs, 7.5), 1)
            self.assertEqual(find_active_segment_index(segs, 30.0), -1)

            changed = rename_speakers_in_session(sessions[1], {"Participante 1": "Marta"})
            self.assertEqual(changed, 1)
            self.assertEqual(sessions[1]["speakers"], ["Marta", "Tú"])
            with open(sessions[1]["md_path"], "r", encoding="utf-8") as mf:
                self.assertIn("Marta", mf.read())

            # Instanciación headless de UnifiedSessionViewer + click-to-seek
            viewer = UnifiedSessionViewer(session_dirs=discovered)
            try:
                self.assertEqual(viewer.session_list.count(), 3)
                viewer.session_list.setCurrentRow(1)
                self._app.processEvents()
                self.assertGreaterEqual(viewer.segment_list.count(), 2)
                item2 = viewer.segment_list.item(1)
                viewer._on_segment_clicked(item2)
                self.assertEqual(viewer.last_seek_ms, 6000)
            finally:
                viewer.release_media()
                viewer.close()
                self._app.processEvents()


if __name__ == "__main__":
    unittest.main()
