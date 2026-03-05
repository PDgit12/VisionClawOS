"""
dashboard.py — Jarvis HQ Command Center (V2)

Full desktop dashboard with:
  - Left sidebar: chat session list
  - Center panel: scrollable chat transcript
  - Top bar: mic on/off toggle
  - COO persona routing (CTO / CMO)
  - SQLite-backed persistent chat history
  - Voice: wake word → STT → COO router → TTS
"""

import logging
import os
import re
import sys
import threading
from pathlib import Path
from typing import Optional

import numpy as np
import scipy.io.wavfile as wavfile
import sounddevice as sd
from faster_whisper import WhisperModel
from openwakeword.model import Model as WakeWordModel
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QScrollArea, QVBoxLayout, QWidget, QSplitter,
    QFrame, QSizePolicy,
)

import db
import router
import requests

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

AUDIO_SAMPLE_RATE: int = 16_000
AUDIO_CHUNK_SIZE: int = 1_280
SILENCE_THRESHOLD: int = 800
SILENCE_CHUNKS_REQUIRED: int = 25
MIN_SPEECH_CHUNKS: int = 10
MAX_RECORDING_CHUNKS: int = 1_200
TTS_HIDE_DELAY_MS: int = 6_000
TEMP_AUDIO_PATH: Path = Path("/tmp/jarvis_audio.wav")
WAKE_WORD_MODEL_NAME: str = "hey_jarvis"
WAKE_WORD_SCORE_THRESHOLD: float = 0.5
WAKE_WORD_SCORE_WINDOW: int = 5

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(Path.home() / "Desktop" / "Jarvis_HQ" / "jarvis.log"),
    ],
)
logger = logging.getLogger("jarvis.dashboard")


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------

class JarvisSignals(QObject):
    wake_detected = pyqtSignal()
    status_update = pyqtSignal(str)
    chat_message = pyqtSignal(str, str, str)  # role, persona, content
    speak = pyqtSignal(str)


# ---------------------------------------------------------------------------
# Audio helpers
# ---------------------------------------------------------------------------

def _record_until_silence() -> Optional[np.ndarray]:
    chunks: list[np.ndarray] = []
    silence_count: int = 0
    total: int = 0
    with sd.InputStream(samplerate=AUDIO_SAMPLE_RATE, channels=1, dtype="int16") as stream:
        while True:
            chunk, _ = stream.read(AUDIO_CHUNK_SIZE)
            audio = np.frombuffer(chunk, dtype=np.int16)
            chunks.append(audio)
            total += 1
            rms = int(np.sqrt(np.mean(audio.astype(np.float32) ** 2)))
            if rms < SILENCE_THRESHOLD:
                silence_count += 1
            else:
                silence_count = 0
            if total >= MAX_RECORDING_CHUNKS:
                break
            if silence_count >= SILENCE_CHUNKS_REQUIRED and total >= MIN_SPEECH_CHUNKS:
                break
    all_audio = np.concatenate(chunks)
    return all_audio if len(all_audio) >= MIN_SPEECH_CHUNKS * AUDIO_CHUNK_SIZE else None


def _sanitise_for_tts(text: str) -> str:
    return re.sub(r"[\"\'\\`$;|&<>()]", "", text)[:500]


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

class Orchestrator:
    def __init__(self, signals: JarvisSignals) -> None:
        self.signals = signals
        self._mic_active = False
        self._is_processing = False
        self._ww_thread: Optional[threading.Thread] = None

        logger.info("Loading wake-word model…")
        self._ww_model = WakeWordModel(
            wakeword_models=[WAKE_WORD_MODEL_NAME],
            inference_framework="onnx",
        )
        logger.info("Loading Whisper STT model (small.en, int8, CPU)…")
        self._stt_model = WhisperModel("small.en", device="cpu", compute_type="int8")
        
        logger.info("Pre-warming Ollama RAM cache for instant latency…")
        threading.Thread(target=self._pre_warm_ollama, daemon=True).start()
        
        logger.info("Orchestrator ready.")

    def _pre_warm_ollama(self) -> None:
        try:
            # Keep model in RAM indefinitely while dashboard runs
            requests.post(
                "http://127.0.0.1:11434/api/generate",
                json={"model": "llama3.2", "keep_alive": -1},
                timeout=5
            )
        except Exception as e:
            logger.warning("Could not pre-warm Ollama: %s", e)

    def set_mic(self, active: bool) -> None:
        if active and not self._mic_active:
            self._mic_active = True
            self._ww_thread = threading.Thread(target=self._wake_word_loop, daemon=True, name="ww")
            self._ww_thread.start()
            logger.info("Mic ON — listening for wake word.")
        elif not active:
            self._mic_active = False
            logger.info("Mic OFF.")

    def _wake_word_loop(self) -> None:
        with sd.InputStream(samplerate=AUDIO_SAMPLE_RATE, blocksize=AUDIO_CHUNK_SIZE, channels=1, dtype="int16") as stream:
            while self._mic_active:
                chunk, overflowed = stream.read(AUDIO_CHUNK_SIZE)
                if overflowed or self._is_processing:
                    # Clear buffer if processing so when we resume we don't trigger instantly
                    if self._is_processing:
                        self._ww_model.prediction_buffer[WAKE_WORD_MODEL_NAME] = []
                    continue
                audio = np.frombuffer(chunk, dtype=np.int16)
                self._ww_model.predict(audio)
                buf = self._ww_model.prediction_buffer.get(WAKE_WORD_MODEL_NAME, [])
                recent = list(buf)[-WAKE_WORD_SCORE_WINDOW:]
                if any(s > WAKE_WORD_SCORE_THRESHOLD for s in recent):
                    # Pause wake word loop immediately
                    self._is_processing = True
                    self.signals.wake_detected.emit()
                    self._handle_voice_command()

    def _handle_voice_command(self) -> None:
        self.signals.status_update.emit("🎙 Listening…")
        os.system("afplay /System/Library/Sounds/Glass.aiff &")

        audio = _record_until_silence()
        if audio is None:
            self.signals.status_update.emit("Didn't catch that — try again.")
            self._is_processing = False
            return

        self.signals.status_update.emit("⏳ Transcribing…")
        wavfile.write(str(TEMP_AUDIO_PATH), AUDIO_SAMPLE_RATE, audio)
        segments, _ = self._stt_model.transcribe(str(TEMP_AUDIO_PATH), beam_size=5)
        transcript = " ".join(seg.text for seg in segments).strip()

        if not transcript:
            self.signals.status_update.emit("Didn't catch that — try again.")
            self._is_processing = False
            return

        logger.info("Transcribed: %s", transcript)
        # Emit signal to UI; the UI will save it to DB, then trigger process_message(text, session_id)
        self.signals.chat_message.emit("user", "", transcript)

    def process_message(self, text: str, session_id: Optional[int] = None) -> None:
        """Route through COO and get a response."""
        self.signals.status_update.emit("🧠 COO routing…")

        def _run() -> None:
            history = db.get_messages(session_id) if session_id else []
            persona, response = router.route_and_respond(text, history)
            logger.info("[%s] %s", persona, response[:100])
            self.signals.chat_message.emit("assistant", persona, response)
            self.signals.speak.emit(response)
            self.signals.status_update.emit(f"✅ Answered by {persona}")

        threading.Thread(target=_run, daemon=True).start()


# ---------------------------------------------------------------------------
# Chat Bubble Widget
# ---------------------------------------------------------------------------

class ChatBubble(QFrame):
    def __init__(self, role: str, persona: str, content: str, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)

        is_user = role == "user"
        bg = "#1e293b" if is_user else "#0f172a"
        border_color = "#334155" if is_user else "#1e3a5f"
        text_color = "#e2e8f0"

        self.setStyleSheet(f"""
            ChatBubble {{
                background-color: {bg};
                border: 1px solid {border_color};
                border-radius: 12px;
                padding: 12px 16px;
                margin: 4px {'48px 4px 8px' if is_user else '8px 4px 48px'};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)

        # Header
        header_text = "You" if is_user else f"🤖 {persona}"
        header = QLabel(header_text)
        header.setStyleSheet(f"color: {'#94a3b8' if is_user else '#38bdf8'}; font-size: 11px; font-weight: bold; border: none;")
        layout.addWidget(header)

        # Content
        body = QLabel(content)
        body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        body.setStyleSheet(f"color: {text_color}; font-size: 14px; line-height: 1.5; border: none;")
        layout.addWidget(body)


# ---------------------------------------------------------------------------
# Dashboard Window
# ---------------------------------------------------------------------------

class JarvisDashboard(QWidget):
    def __init__(self) -> None:
        super().__init__()
        db.init_db()
        self._signals = JarvisSignals()
        self._orchestrator = Orchestrator(self._signals)
        self._current_session_id: Optional[int] = None
        self._mic_on = False

        self._build_ui()
        self._connect_signals()
        self._load_sessions()

        # Auto-select most recent session or create one
        sessions = db.list_sessions()
        if sessions:
            self._switch_session(sessions[0]["id"])
        else:
            self._new_session()

    def _build_ui(self) -> None:
        self.setWindowTitle("Jarvis HQ — Command Center")
        self.setMinimumSize(960, 640)
        self.resize(1100, 720)

        self.setStyleSheet("""
            QWidget { background-color: #0f172a; color: #e2e8f0; font-family: -apple-system, "Segoe UI", sans-serif; }
            QListWidget { background-color: #1e293b; border: none; padding: 8px; font-size: 13px; }
            QListWidget::item { padding: 10px 12px; border-radius: 8px; margin: 2px 0; }
            QListWidget::item:selected { background-color: #334155; }
            QListWidget::item:hover { background-color: #293548; }
            QPushButton { border-radius: 8px; padding: 8px 16px; font-weight: 600; font-size: 13px; }
            QScrollArea { border: none; background-color: #0f172a; }
        """)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Left Sidebar ──────────────────────────────────────────────
        sidebar = QWidget()
        sidebar.setFixedWidth(260)
        sidebar.setStyleSheet("background-color: #1e293b; border-right: 1px solid #334155;")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 12, 12, 12)
        sidebar_layout.setSpacing(8)

        # Logo
        logo = QLabel("🧠 Jarvis HQ")
        logo.setStyleSheet("font-size: 18px; font-weight: bold; color: #38bdf8; padding: 8px 0;")
        sidebar_layout.addWidget(logo)

        # New chat button
        btn_new = QPushButton("＋  New Chat")
        btn_new.setStyleSheet("""
            QPushButton { background-color: #0ea5e9; color: white; }
            QPushButton:hover { background-color: #0284c7; }
        """)
        btn_new.clicked.connect(self._new_session)
        sidebar_layout.addWidget(btn_new)

        # Session list
        self._session_list = QListWidget()
        self._session_list.currentRowChanged.connect(self._on_session_selected)
        sidebar_layout.addWidget(self._session_list)

        main_layout.addWidget(sidebar)

        # ── Center Panel ──────────────────────────────────────────────
        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)

        # Top bar
        topbar = QWidget()
        topbar.setFixedHeight(56)
        topbar.setStyleSheet("background-color: #1e293b; border-bottom: 1px solid #334155;")
        topbar_layout = QHBoxLayout(topbar)
        topbar_layout.setContentsMargins(16, 0, 16, 0)

        self._session_title = QLabel("Jarvis HQ")
        self._session_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #f1f5f9;")
        topbar_layout.addWidget(self._session_title)

        topbar_layout.addStretch()

        self._status_label = QLabel("🔇 Mic off")
        self._status_label.setStyleSheet("font-size: 12px; color: #94a3b8; padding-right: 12px;")
        topbar_layout.addWidget(self._status_label)

        self._delete_btn = QPushButton("🗑  Delete Chat")
        self._delete_btn.setStyleSheet("""
            QPushButton { background-color: #7f1d1d; color: #fecaca; }
            QPushButton:hover { background-color: #991b1b; }
        """)
        self._delete_btn.setFixedWidth(130)
        self._delete_btn.clicked.connect(self._delete_current_session)
        topbar_layout.addWidget(self._delete_btn)

        self._mic_btn = QPushButton("🎙  Mic ON")
        self._mic_btn.setStyleSheet("""
            QPushButton { background-color: #334155; color: #94a3b8; }
            QPushButton:hover { background-color: #475569; }
        """)
        self._mic_btn.setFixedWidth(120)
        self._mic_btn.clicked.connect(self._toggle_mic)
        topbar_layout.addWidget(self._mic_btn)

        center_layout.addWidget(topbar)

        # Chat scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._chat_container = QWidget()
        self._chat_layout = QVBoxLayout(self._chat_container)
        self._chat_layout.setContentsMargins(24, 16, 24, 16)
        self._chat_layout.setSpacing(8)
        self._chat_layout.addStretch()

        scroll.setWidget(self._chat_container)
        self._scroll = scroll
        center_layout.addWidget(scroll)

        main_layout.addWidget(center)

    def _connect_signals(self) -> None:
        self._signals.wake_detected.connect(lambda: None)
        self._signals.status_update.connect(self._update_status)
        self._signals.chat_message.connect(self._on_chat_message)
        self._signals.speak.connect(self._play_tts)

    # ── Session management ────────────────────────────────────────

    def _load_sessions(self) -> None:
        self._session_list.clear()
        for s in db.list_sessions():
            item = QListWidgetItem(f"💬  {s['title']}")
            item.setData(Qt.ItemDataRole.UserRole, s["id"])
            self._session_list.addItem(item)

    def _new_session(self) -> None:
        sid = db.create_session("New Chat")
        self._load_sessions()
        self._switch_session(sid)
        self._session_list.setCurrentRow(0)

    def _on_session_selected(self, row: int) -> None:
        if row < 0:
            return
        item = self._session_list.item(row)
        if item:
            sid = item.data(Qt.ItemDataRole.UserRole)
            self._switch_session(sid)

    def _delete_current_session(self) -> None:
        if self._current_session_id is not None:
            # Delete from SQLite database
            db.delete_session(self._current_session_id)
            self._current_session_id = None
            self._load_sessions()
            
            # Switch to first available session or create new
            if self._session_list.count() > 0:
                self._session_list.setCurrentRow(0)
            else:
                self._new_session()

    def _switch_session(self, session_id: int) -> None:
        self._current_session_id = session_id
        # Clear chat
        while self._chat_layout.count() > 1:
            child = self._chat_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        # Load messages
        messages = db.get_messages(session_id)
        for msg in messages:
            self._add_bubble(msg["role"], msg.get("persona", ""), msg["content"])

        # Update title
        sessions = db.list_sessions()
        for s in sessions:
            if s["id"] == session_id:
                self._session_title.setText(s["title"])
                break

        self._scroll_to_bottom()

    # ── Chat display ──────────────────────────────────────────────

    def _add_bubble(self, role: str, persona: str, content: str) -> None:
        bubble = ChatBubble(role, persona, content)
        # Insert before the stretch
        self._chat_layout.insertWidget(self._chat_layout.count() - 1, bubble)

    def _scroll_to_bottom(self) -> None:
        QTimer.singleShot(100, lambda: self._scroll.verticalScrollBar().setValue(
            self._scroll.verticalScrollBar().maximum()
        ))

    def _on_chat_message(self, role: str, persona: str, content: str) -> None:
        if self._current_session_id is None:
            self._new_session()

        db.add_message(self._current_session_id, role, content, persona or None)
        self._add_bubble(role, persona, content)
        self._scroll_to_bottom()

        # Auto-title the session from the first user message
        if role == "user":
            sessions = db.list_sessions()
            for s in sessions:
                if s["id"] == self._current_session_id and s["title"] == "New Chat":
                    title = content[:40] + ("…" if len(content) > 40 else "")
                    db.rename_session(self._current_session_id, title)
                    self._session_title.setText(title)
                    self._load_sessions()
                    break
                    
            # After user message is saved, trigger processing WITH the session history
            self._orchestrator.process_message(content, self._current_session_id)

    # ── Mic toggle ────────────────────────────────────────────────

    def _toggle_mic(self) -> None:
        self._mic_on = not self._mic_on
        self._orchestrator.set_mic(self._mic_on)
        if self._mic_on:
            self._mic_btn.setText("🔴  Mic OFF")
            self._mic_btn.setStyleSheet("""
                QPushButton { background-color: #7f1d1d; color: #fecaca; }
                QPushButton:hover { background-color: #991b1b; }
            """)
            self._status_label.setText("🎙 Listening for 'Hey Jarvis'…")
        else:
            self._mic_btn.setText("🎙  Mic ON")
            self._mic_btn.setStyleSheet("""
                QPushButton { background-color: #334155; color: #94a3b8; }
                QPushButton:hover { background-color: #475569; }
            """)
            self._status_label.setText("🔇 Mic off")

    # ── Status & TTS ──────────────────────────────────────────────

    def _update_status(self, text: str) -> None:
        self._status_label.setText(text)

    def _play_tts(self, text: str) -> None:
        safe = _sanitise_for_tts(text)
        
        def _tts_worker() -> None:
            # Run synchronously so we know when it ends
            os.system(f"say '{safe}'")
            # Resume wake word detection
            self._orchestrator._is_processing = False
            self.signals.status_update.emit("🎙 Listening for 'Hey Jarvis'…")
            
        threading.Thread(target=_tts_worker, daemon=True).start()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    dashboard = JarvisDashboard()
    dashboard.show()
    logger.info("Dashboard V2 launched. Click 'Mic ON' to start listening.")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
