"""In-window Bilibili / local-video page for Atidorem 0.2."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..paths import AppPaths, package_asset
from .webview2 import WebView2View

logger = logging.getLogger(__name__)

HOME_URL = "https://www.bilibili.com/"
LOGIN_URL = "https://passport.bilibili.com/login"


class MediaBrowserPage(QWidget):
    def __init__(
        self,
        paths: AppPaths,
        config_provider=None,
        fullscreen_callback=None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.paths = paths
        self._config_provider = config_provider
        self._fullscreen_callback = fullscreen_callback
        self._config: dict = {}
        self._audio_js = ""
        self._document_script_id = ""
        self._pending_url = HOME_URL
        self._audio_script_installed = False
        self._last_status = "等待视频"
        self._active = False
        self._fullscreen_chrome = False
        try:
            self._audio_js = package_asset("media_web_audio.js").read_text(encoding="utf-8")
        except Exception:
            logger.exception("无法读取 media_web_audio.js")

        self.setObjectName("MediaPage")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        toolbar = QFrame()
        toolbar.setObjectName("MediaToolbar")
        self.toolbar = toolbar
        row = QHBoxLayout(toolbar)
        row.setContentsMargins(16, 10, 16, 10)
        row.setSpacing(8)

        self.back_button = QPushButton("←")
        self.back_button.setObjectName("MediaToolButton")
        self.back_button.setToolTip("后退")
        self.back_button.clicked.connect(lambda: self.web.go_back())
        row.addWidget(self.back_button)
        self.forward_button = QPushButton("→")
        self.forward_button.setObjectName("MediaToolButton")
        self.forward_button.setToolTip("前进")
        self.forward_button.clicked.connect(lambda: self.web.go_forward())
        row.addWidget(self.forward_button)
        self.reload_button = QPushButton("↻")
        self.reload_button.setObjectName("MediaToolButton")
        self.reload_button.setToolTip("刷新")
        self.reload_button.clicked.connect(lambda: self.web.reload())
        row.addWidget(self.reload_button)

        self.address = QLineEdit()
        self.address.setObjectName("MediaAddress")
        self.address.setPlaceholderText("搜索 B 站，或输入视频网址")
        self.address.returnPressed.connect(self._navigate_address)
        row.addWidget(self.address, 1)

        self.home_button = QPushButton("B站")
        self.home_button.setObjectName("MediaChip")
        self.home_button.clicked.connect(self.open_bilibili)
        row.addWidget(self.home_button)
        self.login_button = QPushButton("登录")
        self.login_button.setObjectName("MediaChip")
        self.login_button.clicked.connect(self.open_bilibili_login)
        row.addWidget(self.login_button)
        self.local_button = QPushButton("本地视频")
        self.local_button.setObjectName("MediaChip")
        self.local_button.clicked.connect(self.open_local_video)
        row.addWidget(self.local_button)
        self.effect_box = QCheckBox("音效")
        self.effect_box.setChecked(True)
        self.effect_box.setObjectName("MediaEffectCheck")
        self.effect_box.toggled.connect(self._on_effect_toggled)
        row.addWidget(self.effect_box)
        self.status_label = QLabel("音效：等待视频")
        self.status_label.setObjectName("MediaStatus")
        row.addWidget(self.status_label)
        self.fullscreen_button = QPushButton("全屏")
        self.fullscreen_button.setObjectName("MediaChip")
        self.fullscreen_button.clicked.connect(self._toggle_fullscreen)
        row.addWidget(self.fullscreen_button)
        root.addWidget(toolbar)

        self.web = WebView2View(paths.root / "browser_profile", HOME_URL)
        self.web.setObjectName("MediaWebView")
        self.web.ready.connect(self._on_web_ready)
        self.web.url_changed.connect(self._on_url_changed)
        self.web.title_changed.connect(self._on_title_changed)
        self.web.page_fullscreen_changed.connect(self._on_page_fullscreen)
        root.addWidget(self.web, 1)

        self._status_timer = QTimer(self)
        self._status_timer.setInterval(1100)
        self._status_timer.timeout.connect(self._poll_status)
        self._status_timer.start()

    # ---------- lifecycle ----------
    def _on_web_ready(self) -> None:
        # Install the audio script before the first real navigation so every
        # document, including SPA-created pages and local video pages, gets it.
        self.refresh_audio_config(navigate_after=True)

    def set_active(self, active: bool) -> None:
        self._active = active
        self.web.setVisible(active)
        if active and not self._audio_script_installed:
            self._on_web_ready()

    def refresh_audio_config(self, *, navigate_after: bool = False) -> None:
        if self._config_provider is None:
            self._config = {}
        else:
            try:
                self._config = self._config_provider()
            except Exception:
                logger.exception("构建媒体 WebAudio 配置失败")
                self._config = {}
        if not self.web.ready_now:
            return
        payload = json.dumps(self._config, ensure_ascii=False, separators=(",", ":"))
        enabled = "true" if self.effect_box.isChecked() else "false"
        full_script = (
            self._audio_js
            + "\nwindow.AtidoremAudio && window.AtidoremAudio.configure("
            + payload
            + ");\nwindow.AtidoremAudio && window.AtidoremAudio.setEnabled("
            + enabled
            + ");"
        )
        if self._document_script_id:
            self.web.remove_document_script(self._document_script_id)
            self._document_script_id = ""
        self.web.add_document_script(
            full_script,
            lambda result, after=navigate_after: self._script_installed(result, after),
        )
        # Apply immediately to the already-open page too.
        self.web.run_script(
            "window.AtidoremAudio && window.AtidoremAudio.configure("
            + payload
            + ");\nwindow.AtidoremAudio && window.AtidoremAudio.setEnabled("
            + enabled
            + ");"
        )

    def _script_installed(self, result, navigate_after: bool) -> None:
        try:
            self._document_script_id = json.loads(result) if isinstance(result, str) else str(result or "")
        except Exception:
            self._document_script_id = str(result or "")
        self._audio_script_installed = True
        if navigate_after and self._pending_url:
            url = self._pending_url
            self._pending_url = ""
            self.web.navigate(url)

    def _navigate_address(self) -> None:
        text = self.address.text().strip()
        if not text:
            return
        if "://" not in text:
            text = "https://" + text
        self.navigate(url=text)

    def navigate(self, url: str) -> None:
        if not self.web.ready_now or not self._audio_script_installed:
            self._pending_url = url
            return
        self.web.navigate(url)

    def open_bilibili(self) -> None:
        self.navigate(HOME_URL)

    def open_bilibili_login(self) -> None:
        self.navigate(LOGIN_URL)

    def open_local_video(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(
            self,
            "打开本地视频",
            str(self.paths.root),
            "视频 (*.mp4 *.mkv *.mov *.webm *.m4v *.avi);;所有文件 (*)",
        )
        if chosen:
            self.navigate(Path(chosen).resolve().as_uri())

    def _on_url_changed(self, url: str) -> None:
        if url and not self.address.hasFocus():
            self.address.setText(url)
        if url.startswith("file:") and self.window() is not None:
            self.window().setWindowTitle("Atidorem · 本地视频")

    def _on_title_changed(self, title: str) -> None:
        parent = self.window()
        if parent is not None and title:
            parent.setWindowTitle(f"Atidorem · {title}")

    def _on_effect_toggled(self, checked: bool) -> None:
        self.web.run_script(
            "window.AtidoremAudio && window.AtidoremAudio.setEnabled("
            + ("true" if checked else "false")
            + ");"
        )

    def pause_video(self) -> None:
        self.web.run_script(
            "document.querySelectorAll('video').forEach(v => { try { v.pause(); } catch (e) {} });"
        )

    def _toggle_fullscreen(self) -> None:
        if self._fullscreen_callback is not None:
            self._fullscreen_callback()

    def set_fullscreen_chrome(self, on: bool) -> None:
        self._fullscreen_chrome = on
        self.toolbar.setVisible(not on)
        self.fullscreen_button.setText("退出全屏" if on else "全屏")
        if on and self.isVisible():
            self.web.setFocus(Qt.OtherFocusReason)
        self.web._update_bounds()

    def _on_page_fullscreen(self, on: bool) -> None:
        if self._fullscreen_callback is not None:
            self._fullscreen_callback(on)

    # ---------- audio status ----------
    def _poll_status(self) -> None:
        if not self.isVisible() or not self.web.ready_now:
            return
        self.web.run_script(
            "window.AtidoremAudio ? JSON.stringify(window.AtidoremAudio.describe()) : ''",
            self._show_status,
        )

    def _show_status(self, result) -> None:
        if isinstance(result, str) and result:
            try:
                info = json.loads(result)
            except Exception:
                info = None
            if isinstance(info, str) and info:
                # CoreWebView2.ExecuteScriptAsync returns a JSON-encoded
                # string; our script already called JSON.stringify once.
                try:
                    info = json.loads(info)
                except Exception:
                    info = None
        else:
            info = None
        if isinstance(info, dict):
            status = str(info.get("status") or "等待视频")
            state = str(info.get("context") or "")
            self._last_status = status
            self.status_label.setText(f"音效：{status}" + (f" · {state}" if state else ""))
        else:
            self.status_label.setText("音效：等待视频")

    def shutdown(self) -> None:
        self._status_timer.stop()
        self.web.close_webview()
