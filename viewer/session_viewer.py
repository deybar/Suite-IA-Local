"""
Visor Unificado de Sesiones (PyQt6 + QtMultimedia) para Suite IA Local.
Explora grabaciones (.wav / .flac / .opus), timelines sincronizados (.json) y actas (.md)
de AsistenteDeReunion y TraductorAudio con reproducción click-to-seek y búsqueda local.
"""

import os
import sys

if "--version" in sys.argv:
    print("VisorSesiones v2.0.1")
    sys.exit(0)

from typing import Any, Dict, List, Optional

VIEWER_DIR = os.path.dirname(os.path.abspath(__file__))
if VIEWER_DIR not in sys.path:
    sys.path.insert(0, VIEWER_DIR)

if "--check-imports" in sys.argv:
    try:
        from PyQt6 import QtWidgets, QtMultimedia  # noqa: F401
        import session_loader  # noqa: F401
        print("IMPORTS_OK", flush=True)
        sys.exit(0)
    except Exception as exc:
        print(f"IMPORT_CHECK_FAILED: {exc}", flush=True)
        sys.exit(1)

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QSlider,
    QSplitter,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

try:
    from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
    _MULTIMEDIA_AVAILABLE = True
except Exception:
    QAudioOutput = None
    QMediaPlayer = None
    _MULTIMEDIA_AVAILABLE = False

from session_loader import (
    _format_mm_ss,
    discover_default_session_dirs,
    filter_segments,
    find_active_segment_index,
    load_sessions_from_dirs,
    rename_speakers_in_session,
)

SOCKET_NAME = "SuiteSessionViewer_SingleInstance_2026"


def ensure_single_instance(app, on_activate_cb, on_quit_cb=None) -> bool:
    test_socket = QLocalSocket()
    test_socket.connectToServer(SOCKET_NAME)
    if test_socket.waitForConnected(600):
        test_socket.write(b"ACTIVATE")
        test_socket.waitForBytesWritten(300)
        test_socket.disconnectFromServer()
        return False

    QLocalServer.removeServer(SOCKET_NAME)
    server = QLocalServer()
    if server.listen(SOCKET_NAME):
        def _handle_conn():
            client = server.nextPendingConnection()
            if client:
                if client.bytesAvailable() > 0 or client.waitForReadyRead(300):
                    data = client.readAll().data().decode("utf-8", errors="ignore")
                    if "QUIT" in data:
                        if on_quit_cb:
                            on_quit_cb()
                        else:
                            app.quit()
                    elif "ACTIVATE" in data:
                        on_activate_cb()
                client.disconnectFromServer()

        server.newConnection.connect(_handle_conn)
        app._viewer_server = server
    return True


def _create_viewer_icon() -> QPixmap:
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#121214"))
    p.setPen(QColor("#6366f1"))
    p.drawRoundedRect(2, 2, 28, 28, 8, 8)
    p.setPen(QColor("#f4f4f5"))
    p.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
    p.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "▶")
    p.end()
    return pixmap


class _RenameSpeakersModal(QDialog):
    def __init__(self, speakers: List[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Renombrar Participantes")
        self.resize(400, min(460, max(200, 140 + 42 * len(speakers))))
        self._inputs: Dict[str, QLineEdit] = {}

        self.setStyleSheet("""
            QDialog { background-color: #121214; color: #f4f4f5; font-family: 'Segoe UI', sans-serif; }
            QLineEdit { background-color: #18181b; color: #f4f4f5; border: 1px solid #3f3f46; border-radius: 6px; padding: 5px 8px; }
            QPushButton { background-color: #27272a; color: #f4f4f5; border: 1px solid #3f3f46; border-radius: 6px; padding: 6px 12px; font-weight: 600; }
            QPushButton#btn_ok { background-color: #0284c7; border: none; color: #ffffff; }
        """)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        for spk in speakers:
            edit = QLineEdit(self)
            edit.setText(spk)
            self._inputs[spk] = edit
            form.addRow(QLabel(spk, self), edit)
        layout.addLayout(form)

        row = QHBoxLayout()
        row.addStretch()
        btn_cancel = QPushButton("Cancelar", self)
        btn_cancel.clicked.connect(self.reject)
        row.addWidget(btn_cancel)
        btn_ok = QPushButton("Aplicar", self)
        btn_ok.setObjectName("btn_ok")
        btn_ok.clicked.connect(self.accept)
        row.addWidget(btn_ok)
        layout.addLayout(row)

    def get_mapping(self) -> Dict[str, str]:
        return {
            old: ed.text().strip()
            for old, ed in self._inputs.items()
            if ed.text().strip() and ed.text().strip() != old
        }


class UnifiedSessionViewer(QMainWindow):
    """Frontend unificado para explorar sesiones de la Suite IA Local con click-to-seek."""

    def __init__(self, session_dirs: Optional[List[str]] = None):
        super().__init__()
        self.setWindowTitle("Visor Unificado de Sesiones — Suite IA Local")
        self.setWindowIcon(QIcon(_create_viewer_icon()))
        self.resize(1120, 720)
        self.setMinimumSize(860, 540)

        self.custom_dirs: List[str] = list(session_dirs) if session_dirs is not None else discover_default_session_dirs()
        self.all_sessions: List[Dict[str, Any]] = []
        self.filtered_sessions: List[Dict[str, Any]] = []
        self.current_session: Optional[Dict[str, Any]] = None
        self.visible_segments: List[Dict[str, Any]] = []
        self.last_seek_ms: int = 0
        self._slider_dragging: bool = False
        self._audio_duration_ms: int = 0

        self.player: Optional[Any] = None
        self.audio_output: Optional[Any] = None
        self._init_media_player()
        self._init_ui()
        self.refresh_sessions()

    def _init_media_player(self):
        if not _MULTIMEDIA_AVAILABLE or QMediaPlayer is None:
            return
        try:
            self.player = QMediaPlayer(self)
            self.audio_output = QAudioOutput(self)
            self.audio_output.setVolume(0.9)
            self.player.setAudioOutput(self.audio_output)
            self.player.positionChanged.connect(self._on_player_position_changed)
            self.player.durationChanged.connect(self._on_player_duration_changed)
            self.player.playbackStateChanged.connect(self._on_playback_state_changed)
        except Exception:
            self.player = None
            self.audio_output = None

    def _init_ui(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #09090b;
                color: #f4f4f5;
                font-family: 'Segoe UI', system-ui, sans-serif;
            }
            QFrame#panel_box {
                background-color: #121214;
                border: 1px solid #27272a;
                border-radius: 10px;
            }
            QLineEdit, QComboBox {
                background-color: #18181b;
                color: #f4f4f5;
                border: 1px solid #3f3f46;
                border-radius: 6px;
                padding: 5px 9px;
                font-size: 12px;
            }
            QPushButton {
                background-color: #18181b;
                color: #e4e4e7;
                border: 1px solid #3f3f46;
                border-radius: 6px;
                padding: 5px 11px;
                font-size: 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #27272a;
                border-color: #52525b;
            }
            QPushButton#btn_play {
                background-color: #0284c7;
                color: #ffffff;
                border: none;
            }
            QPushButton#btn_play:hover {
                background-color: #0369a1;
            }
            QListWidget {
                background-color: #121214;
                color: #f4f4f5;
                border: 1px solid #27272a;
                border-radius: 8px;
                outline: none;
            }
            QListWidget::item {
                border-bottom: 1px solid #1f1f23;
                padding: 8px 10px;
            }
            QListWidget::item:selected {
                background-color: rgba(56, 189, 248, 0.18);
                color: #ffffff;
                border-left: 3px solid #38bdf8;
            }
            QTabWidget::pane {
                border: 1px solid #27272a;
                border-radius: 8px;
                background-color: #121214;
            }
            QTabBar::tab {
                background-color: #18181b;
                color: #a1a1aa;
                padding: 7px 14px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background-color: #27272a;
                color: #38bdf8;
                font-weight: 700;
            }
            QTextBrowser {
                background-color: #121214;
                color: #f4f4f5;
                border: none;
                padding: 12px;
                font-size: 13px;
            }
        """)

        central = QWidget(self)
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(12, 12, 12, 12)

        splitter = QSplitter(Qt.Orientation.Horizontal, central)
        root_layout.addWidget(splitter)

        # --- PANEL IZQUIERDO: EXPLORADOR DE SESIONES ---
        left_frame = QFrame(splitter)
        left_frame.setObjectName("panel_box")
        left_layout = QVBoxLayout(left_frame)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(8)

        hdr = QLabel("📂 Sesiones Locales", left_frame)
        hdr.setStyleSheet("color: #38bdf8; font-size: 14px; font-weight: 700;")
        left_layout.addWidget(hdr)

        self.app_filter = QComboBox(left_frame)
        self.app_filter.addItem("Todas las aplicaciones", "all")
        self.app_filter.addItem("Asistente de Reunión", "asistente_reunion")
        self.app_filter.addItem("Traductor de Audio", "traductor_audio")
        self.app_filter.currentIndexChanged.connect(self._apply_session_filters)
        left_layout.addWidget(self.app_filter)

        self.search_session = QLineEdit(left_frame)
        self.search_session.setPlaceholderText("Buscar sesión por título o fecha...")
        self.search_session.textChanged.connect(self._apply_session_filters)
        left_layout.addWidget(self.search_session)

        dir_row = QHBoxLayout()
        self.btn_refresh = QPushButton("↻ Refrescar", left_frame)
        self.btn_refresh.clicked.connect(self.refresh_sessions)
        dir_row.addWidget(self.btn_refresh)

        self.btn_add_dir = QPushButton("+ Carpeta", left_frame)
        self.btn_add_dir.clicked.connect(self._choose_folder)
        dir_row.addWidget(self.btn_add_dir)
        left_layout.addLayout(dir_row)

        self.session_list = QListWidget(left_frame)
        self.session_list.currentRowChanged.connect(self._on_session_selected)
        left_layout.addWidget(self.session_list, 1)

        # --- PANEL DERECHO: REPRODUCTOR Y VISOR ---
        right_widget = QWidget(splitter)
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(6, 0, 0, 0)
        right_layout.setSpacing(10)

        # Cabecera de sesión
        info_frame = QFrame(right_widget)
        info_frame.setObjectName("panel_box")
        info_layout = QVBoxLayout(info_frame)
        info_layout.setContentsMargins(12, 10, 12, 10)
        info_layout.setSpacing(6)

        self.lbl_session_title = QLabel("Selecciona una sesión para explorar", info_frame)
        self.lbl_session_title.setStyleSheet("font-size: 15px; font-weight: 700; color: #f4f4f5;")
        info_layout.addWidget(self.lbl_session_title)

        self.lbl_session_meta = QLabel("Sin sesión activa", info_frame)
        self.lbl_session_meta.setStyleSheet("font-size: 11px; color: #a1a1aa;")
        info_layout.addWidget(self.lbl_session_meta)

        actions_row = QHBoxLayout()
        self.btn_open_md = QPushButton("📄 Abrir .md", info_frame)
        self.btn_open_md.clicked.connect(self._open_current_md)
        actions_row.addWidget(self.btn_open_md)

        self.btn_open_folder = QPushButton("📂 Carpeta", info_frame)
        self.btn_open_folder.clicked.connect(self._open_current_folder)
        actions_row.addWidget(self.btn_open_folder)

        self.btn_rename_spk = QPushButton("👥 Renombrar Hablantes", info_frame)
        self.btn_rename_spk.clicked.connect(self._rename_speakers_dialog)
        actions_row.addWidget(self.btn_rename_spk)

        self.btn_copy_txt = QPushButton("📋 Copiar Texto", info_frame)
        self.btn_copy_txt.clicked.connect(self._copy_session_text)
        actions_row.addWidget(self.btn_copy_txt)
        actions_row.addStretch()
        info_layout.addLayout(actions_row)
        right_layout.addWidget(info_frame)

        # Reproductor de audio sincronizado
        player_frame = QFrame(right_widget)
        player_frame.setObjectName("panel_box")
        player_layout = QHBoxLayout(player_frame)
        player_layout.setContentsMargins(12, 8, 12, 8)
        player_layout.setSpacing(8)

        self.btn_play = QPushButton("▶ Reproducir", player_frame)
        self.btn_play.setObjectName("btn_play")
        self.btn_play.clicked.connect(self.toggle_play_pause)
        player_layout.addWidget(self.btn_play)

        self.btn_back5 = QPushButton("-5s", player_frame)
        self.btn_back5.clicked.connect(lambda: self.seek_relative_ms(-5000))
        player_layout.addWidget(self.btn_back5)

        self.btn_fwd5 = QPushButton("+5s", player_frame)
        self.btn_fwd5.clicked.connect(lambda: self.seek_relative_ms(5000))
        player_layout.addWidget(self.btn_fwd5)

        self.seek_slider = QSlider(Qt.Orientation.Horizontal, player_frame)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.sliderPressed.connect(lambda: setattr(self, "_slider_dragging", True))
        self.seek_slider.sliderReleased.connect(self._on_slider_released)
        player_layout.addWidget(self.seek_slider, 1)

        self.lbl_time = QLabel("00:00 / 00:00", player_frame)
        self.lbl_time.setStyleSheet("font-family: monospace; font-size: 11px; color: #cbd5e1;")
        player_layout.addWidget(self.lbl_time)

        self.speed_combo = QComboBox(player_frame)
        for sp in ("0.75x", "1.0x", "1.25x", "1.5x", "2.0x"):
            self.speed_combo.addItem(sp)
        self.speed_combo.setCurrentText("1.0x")
        self.speed_combo.currentTextChanged.connect(self._on_speed_changed)
        player_layout.addWidget(self.speed_combo)

        self.vol_slider = QSlider(Qt.Orientation.Horizontal, player_frame)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(90)
        self.vol_slider.setFixedWidth(70)
        self.vol_slider.valueChanged.connect(self._on_volume_changed)
        player_layout.addWidget(self.vol_slider)

        right_layout.addWidget(player_frame)

        # Tabs: Timeline Click-to-Seek + Markdown/Minuta
        self.tabs = QTabWidget(right_widget)

        tab_timeline = QWidget(self.tabs)
        tl_layout = QVBoxLayout(tab_timeline)
        tl_layout.setContentsMargins(10, 10, 10, 10)
        tl_layout.setSpacing(8)

        seg_filter_row = QHBoxLayout()
        self.search_segment = QLineEdit(tab_timeline)
        self.search_segment.setPlaceholderText("Filtrar frases en la transcripción (ES / EN)...")
        self.search_segment.textChanged.connect(self._refresh_segments_list)
        seg_filter_row.addWidget(self.search_segment, 1)

        self.speaker_filter = QComboBox(tab_timeline)
        self.speaker_filter.addItem("Todos")
        self.speaker_filter.currentTextChanged.connect(self._refresh_segments_list)
        seg_filter_row.addWidget(self.speaker_filter)
        tl_layout.addLayout(seg_filter_row)

        self.segment_list = QListWidget(tab_timeline)
        self.segment_list.setWordWrap(True)
        self.segment_list.itemClicked.connect(self._on_segment_clicked)
        tl_layout.addWidget(self.segment_list, 1)

        self.tabs.addTab(tab_timeline, "🎧 Timeline Click-to-Seek")

        self.md_browser = QTextBrowser(self.tabs)
        self.md_browser.setOpenExternalLinks(False)
        self.tabs.addTab(self.md_browser, "📝 Markdown y Minuta")

        right_layout.addWidget(self.tabs, 1)
        splitter.setSizes([310, 790])

    def refresh_sessions(self):
        self.all_sessions = load_sessions_from_dirs(self.custom_dirs)
        self._apply_session_filters()

    def _choose_folder(self):
        chosen = QFileDialog.getExistingDirectory(self, "Agregar carpeta de sesiones")
        if chosen and os.path.isdir(chosen):
            abs_dir = os.path.abspath(chosen)
            if abs_dir not in self.custom_dirs:
                self.custom_dirs.append(abs_dir)
            self.refresh_sessions()

    def _apply_session_filters(self):
        app_code = self.app_filter.currentData()
        q = self.search_session.text().strip().lower()
        self.filtered_sessions = []
        self.session_list.clear()

        for sess in self.all_sessions:
            if app_code and app_code != "all" and sess.get("app") != app_code:
                continue
            if q:
                hay = f"{sess.get('title', '')} {sess.get('session_id', '')} {sess.get('date', '')}".lower()
                if q not in hay:
                    continue
            self.filtered_sessions.append(sess)
            badge = "💬 Audio" if sess.get("app") == "traductor_audio" else "🎙️ Reunión"
            audio_tag = "🔊" if sess.get("audio_path") else "📝"
            item = QListWidgetItem(
                f"{badge} {audio_tag}  {sess.get('session_id')}\n"
                f"{sess.get('date', '')}  ·  {sess.get('duration_formatted', '00:00')}  ·  {len(sess.get('segments', []))} seg"
            )
            self.session_list.addItem(item)

        if self.filtered_sessions:
            self.session_list.setCurrentRow(0)

    def _on_session_selected(self, row: int):
        if row < 0 or row >= len(self.filtered_sessions):
            self.current_session = None
            return
        self.current_session = self.filtered_sessions[row]
        self._load_current_session()

    def _load_current_session(self):
        sess = self.current_session
        if not sess:
            return
        self.lbl_session_title.setText(sess.get("title") or sess.get("session_id") or "Sesión")
        audio_path = sess.get("audio_path")
        audio_ext = os.path.splitext(audio_path)[1].upper() if audio_path else "SIN AUDIO"
        self.lbl_session_meta.setText(
            f"ID: {sess.get('session_id')}  ·  Fecha: {sess.get('date')}  ·  "
            f"Duración: {sess.get('duration_formatted')}  ·  Audio: {audio_ext}  ·  "
            f"Hablantes: {', '.join(sess.get('speakers') or ['N/D'])}"
        )

        # Actualizar filtro de hablantes
        self.speaker_filter.blockSignals(True)
        self.speaker_filter.clear()
        self.speaker_filter.addItem("Todos")
        for spk in sess.get("speakers", []):
            self.speaker_filter.addItem(spk)
        self.speaker_filter.blockSignals(False)

        self._refresh_segments_list()

        # Cargar Markdown / minuta
        md_path = sess.get("md_path")
        if md_path and os.path.isfile(md_path):
            with open(md_path, "r", encoding="utf-8", errors="replace") as fh:
                self.md_browser.setMarkdown(fh.read())
        else:
            lines = [f"# {sess.get('title', 'Sesión')}\n"]
            for s in sess.get("segments", []):
                lines.append(f"- **[{s['time_range']}] {s['speaker']}:** {s['text']}")
            self.md_browser.setMarkdown("\n".join(lines))

        # Cargar audio en QMediaPlayer
        self.last_seek_ms = 0
        self.seek_slider.setRange(0, int(float(sess.get("duration_seconds", 0.0) or 0.0) * 1000))
        self.seek_slider.setValue(0)
        self.lbl_time.setText(f"00:00 / {sess.get('duration_formatted', '00:00')}")

        if self.player is not None:
            self.player.stop()
            if audio_path and os.path.isfile(audio_path):
                self.player.setSource(QUrl.fromLocalFile(audio_path))
                self.btn_play.setEnabled(True)
            else:
                self.player.setSource(QUrl())
                self.btn_play.setEnabled(False)

    def _refresh_segments_list(self):
        self.segment_list.clear()
        if not self.current_session:
            self.visible_segments = []
            return
        self.visible_segments = filter_segments(
            self.current_session.get("segments", []),
            query=self.search_segment.text(),
            speaker=self.speaker_filter.currentText(),
        )
        for seg in self.visible_segments:
            if seg.get("text_en") and seg.get("text_es"):
                body = f"ES: {seg['text_es']}\nEN: {seg['text_en']}"
            else:
                body = seg.get("text", "")
            item = QListWidgetItem(f"[{seg['time_range']}]  {seg['speaker']}\n{body}")
            item.setData(Qt.ItemDataRole.UserRole, seg)
            self.segment_list.addItem(item)

    def seek_to_segment(self, seg: Dict[str, Any], auto_play: bool = True):
        if not seg:
            return
        pos_ms = int(max(0.0, float(seg.get("start_sec", 0.0) or 0.0)) * 1000)
        self.last_seek_ms = pos_ms
        if self.seek_slider.maximum() >= pos_ms:
            self.seek_slider.setValue(pos_ms)
        total_sec = (self._audio_duration_ms / 1000.0) if self._audio_duration_ms > 0 else float(
            (self.current_session or {}).get("duration_seconds", 0.0) or 0.0
        )
        self.lbl_time.setText(f"{_format_mm_ss(pos_ms / 1000.0)} / {_format_mm_ss(total_sec)}")
        if self.player is not None:
            self.player.setPosition(pos_ms)
            if auto_play and self.btn_play.isEnabled():
                self.player.play()

    def _on_segment_clicked(self, item: QListWidgetItem):
        seg = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(seg, dict):
            self.seek_to_segment(seg, auto_play=True)

    def toggle_play_pause(self):
        if self.player is None:
            return
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def seek_relative_ms(self, delta_ms: int):
        target = max(0, self.last_seek_ms + int(delta_ms))
        if self.player is not None:
            target = max(0, self.player.position() + int(delta_ms))
            self.player.setPosition(target)
        self.last_seek_ms = target

    def _on_slider_released(self):
        self._slider_dragging = False
        pos_ms = self.seek_slider.value()
        self.last_seek_ms = pos_ms
        if self.player is not None:
            self.player.setPosition(pos_ms)

    def _on_player_duration_changed(self, duration_ms: int):
        self._audio_duration_ms = max(0, int(duration_ms))
        if duration_ms > 0:
            self.seek_slider.setRange(0, duration_ms)

    def _on_player_position_changed(self, pos_ms: int):
        self.last_seek_ms = int(pos_ms)
        if not self._slider_dragging:
            self.seek_slider.setValue(int(pos_ms))
        total_sec = (self._audio_duration_ms / 1000.0) if self._audio_duration_ms > 0 else float(
            (self.current_session or {}).get("duration_seconds", 0.0) or 0.0
        )
        self.lbl_time.setText(f"{_format_mm_ss(pos_ms / 1000.0)} / {_format_mm_ss(total_sec)}")

        active_idx = find_active_segment_index(self.visible_segments, pos_ms / 1000.0)
        if active_idx >= 0 and active_idx < self.segment_list.count():
            self.segment_list.blockSignals(True)
            self.segment_list.setCurrentRow(active_idx)
            self.segment_list.blockSignals(False)

    def _on_playback_state_changed(self, state):
        if QMediaPlayer is not None and state == QMediaPlayer.PlaybackState.PlayingState:
            self.btn_play.setText("⏸ Pausar")
        else:
            self.btn_play.setText("▶ Reproducir")

    def _on_speed_changed(self, txt: str):
        if self.player is not None:
            try:
                rate = float(txt.replace("x", "").strip())
                self.player.setPlaybackRate(rate)
            except Exception:
                pass

    def _on_volume_changed(self, val: int):
        if self.audio_output is not None:
            self.audio_output.setVolume(max(0.0, min(1.0, val / 100.0)))

    def _open_current_md(self):
        if self.current_session and self.current_session.get("md_path"):
            p = self.current_session["md_path"]
            if os.path.isfile(p):
                os.startfile(p)

    def _open_current_folder(self):
        if self.current_session:
            ref = self.current_session.get("json_path") or self.current_session.get("md_path") or self.current_session.get("audio_path")
            if ref:
                os.startfile(os.path.dirname(ref))

    def _rename_speakers_dialog(self):
        if not self.current_session:
            return
        speakers = self.current_session.get("speakers") or []
        if not speakers:
            return
        dlg = _RenameSpeakersModal(speakers, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            mapping = dlg.get_mapping()
            if mapping:
                rename_speakers_in_session(self.current_session, mapping)
                self._load_current_session()

    def _copy_session_text(self):
        if not self.current_session:
            return
        lines = [
            f"[{s['time_range']}] {s['speaker']}: {s['text']}"
            for s in self.current_session.get("segments", [])
        ]
        cb = QApplication.clipboard()
        if cb:
            cb.setText("\n".join(lines))

    def release_media(self):
        """Libera el recurso multimedia abierto por QMediaPlayer para soltar locks de archivo en Windows."""
        if self.player is not None:
            try:
                self.player.stop()
                self.player.setSource(QUrl())
            except Exception:
                pass

    def closeEvent(self, event):
        self.release_media()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    viewer = UnifiedSessionViewer()

    def _activate():
        viewer.showNormal()
        viewer.raise_()
        viewer.activateWindow()

    if not ensure_single_instance(app, _activate, on_quit_cb=app.quit):
        sys.exit(0)

    viewer.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
