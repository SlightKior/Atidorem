"""Embedded Microsoft Edge WebView2 control for the Atidorem main window.

The Qt widget owns a native child HWND; CoreWebView2Controller draws directly
into that HWND. No pywebview window or secondary application window is used.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

logger = logging.getLogger(__name__)


class WebView2View(QWidget):
    ready = Signal()
    url_changed = Signal(str)
    title_changed = Signal(str)
    page_fullscreen_changed = Signal(bool)
    web_message = Signal(str)

    def __init__(self, user_data_dir: Path, initial_url: str = "https://www.bilibili.com/", parent=None) -> None:
        super().__init__(parent)
        self._user_data_dir = Path(user_data_dir)
        self._initial_url = initial_url
        self._initial_url_sent = False
        self._controller = None
        self._core = None
        self._environment = None
        self._controller_task = None
        self._script_task = None
        self._pending_tasks: list[tuple[object, object]] = []
        self._title = ""
        self._url = ""
        self._page_fullscreen = False
        self._is_ready = False
        self._closed = False
        self._unsupported = False
        self._fallback = QLabel("正在启动内嵌 WebView2…")
        self._fallback.setWordWrap(True)
        self._fallback.setAlignment(Qt.AlignCenter)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._fallback)
        self.setAttribute(Qt.WA_NativeWindow, True)
        self._task_timer = QTimer(self)
        self._task_timer.setInterval(25)
        self._task_timer.timeout.connect(self._poll_tasks)
        self._task_timer.start()
        self._house_timer = QTimer(self)
        self._house_timer.setInterval(350)
        self._house_timer.timeout.connect(self._housekeeping)
        self._house_timer.start()
        # CoreWebView2 needs a real Windows HWND; skip it in offscreen tests.
        if os.environ.get("QT_QPA_PLATFORM", "").lower() in {"offscreen", "minimal"} or not os.name == "nt":
            self._unsupported = True
            self._fallback.setText("WebView2 在离屏模式下不可用")
            return
        QTimer.singleShot(0, self._start_environment)

    # ---------- native lifecycle ----------
    def _start_environment(self) -> None:
        if self._closed or self._unsupported:
            return
        try:
            # Importing pywebview's Edge backend loads the WebView2 .NET SDK
            # assemblies and adds WebView2Loader.dll to PATH. We do not create
            # a pywebview window or run its event loop.
            import webview.platforms.edgechromium as _edge  # noqa: F401
            from Microsoft.Web.WebView2.Core import CoreWebView2Environment
            from System import IntPtr

            self._user_data_dir.mkdir(parents=True, exist_ok=True)
            self._environment = CoreWebView2Environment.CreateAsync(
                None, str(self._user_data_dir), None
            ).GetAwaiter().GetResult()
            self._fallback.setText("正在连接 WebView2 窗口…")
            self._controller_task = self._environment.CreateCoreWebView2ControllerAsync(
                IntPtr(int(self.winId()))
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("WebView2 环境启动失败")
            self._unsupported = True
            self._fallback.setText(f"内嵌 WebView2 启动失败：{exc}")

    def _poll_tasks(self) -> None:
        if self._closed:
            return
        if self._controller_task is not None and self._controller_task.IsCompleted:
            task = self._controller_task
            self._controller_task = None
            try:
                self._controller = task.GetAwaiter().GetResult()
                self._core = self._controller.CoreWebView2
                try:
                    self._core.WebMessageReceived += self._on_web_message
                except Exception:
                    logger.exception("WebView2 WebMessageReceived subscription failed")
                self._controller.IsVisible = True
                self._update_bounds()
                self._is_ready = True
                self._fallback.hide()
                logger.info("内嵌 WebView2 已就绪：%s", self._environment.BrowserVersionString)
                self.ready.emit()
            except Exception as exc:  # noqa: BLE001
                logger.exception("WebView2 controller 创建失败")
                self._unsupported = True
                self._fallback.setText(f"内嵌 WebView2 启动失败：{exc}")
        if self._script_task is not None and self._script_task.IsCompleted:
            task = self._script_task
            self._script_task = None
            try:
                task.GetAwaiter().GetResult()
            except Exception:
                logger.exception("WebView2 document script 注册失败")
        pending = self._pending_tasks
        self._pending_tasks = []
        for task, callback in pending:
            if not task.IsCompleted:
                self._pending_tasks.append((task, callback))
                continue
            try:
                value = task.GetAwaiter().GetResult()
                if callback is not None:
                    callback(value)
            except Exception:
                logger.exception("WebView2 JavaScript 执行失败")

    def _on_web_message(self, _sender, args) -> None:
        try:
            self.web_message.emit(str(args.TryGetWebMessageAsString() or ""))
        except Exception:
            pass

    def _housekeeping(self) -> None:
        if not self._is_ready or self._core is None or self._closed:
            return
        try:
            title = str(self._core.DocumentTitle or "")
            url = str(self._core.Source or "")
            if title != self._title:
                self._title = title
                self.title_changed.emit(title)
            if url != self._url:
                self._url = url
                self.url_changed.emit(url)
            if hasattr(self._core, "ContainsFullScreenElement"):
                fullscreen = bool(self._core.ContainsFullScreenElement)
                if fullscreen != self._page_fullscreen:
                    self._page_fullscreen = fullscreen
                    self.page_fullscreen_changed.emit(fullscreen)
        except Exception:
            logger.exception("WebView2 housekeeping failed")

    def _update_bounds(self) -> None:
        if self._controller is None or self._closed:
            return
        try:
            from System.Drawing import Rectangle

            # CoreWebView2Controller works in physical pixels. Qt reports widget
            # geometry in logical pixels, so scale at 125%/150%/200% DPI.
            scale = float(self.devicePixelRatioF() or 1.0)
            self._controller.Bounds = Rectangle(
                0,
                0,
                max(1, int(round(self.width() * scale))),
                max(1, int(round(self.height() * scale))),
            )
        except Exception:
            logger.exception("WebView2 bounds update failed")

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_bounds()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._controller is not None:
            try:
                self._controller.IsVisible = True
            except Exception:
                pass
        self._update_bounds()

    def hideEvent(self, event) -> None:
        # A parent container hiding is sufficient for a child HWND; this also
        # prevents a WebView from painting over another stacked page.
        if self._controller is not None:
            try:
                self._controller.IsVisible = False
            except Exception:
                pass
        super().hideEvent(event)

    def close_webview(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._task_timer.stop()
        self._house_timer.stop()
        try:
            if self._controller is not None:
                self._controller.Close()
        except Exception:
            pass
        self._controller = None
        self._core = None

    # ---------- API ----------
    @property
    def ready_now(self) -> bool:
        return self._is_ready

    @property
    def current_url(self) -> str:
        return self._url

    @property
    def current_title(self) -> str:
        return self._title

    def navigate(self, url: str) -> None:
        if not url:
            return
        if self._core is None:
            self._initial_url = url
            self._initial_url_sent = False
            return
        self._initial_url_sent = True
        self._core.Navigate(url)

    def navigate_home(self) -> None:
        self.navigate(self._initial_url)

    def go_back(self) -> None:
        try:
            if self._core is not None and self._core.CanGoBack:
                self._core.GoBack()
        except Exception:
            pass

    def go_forward(self) -> None:
        try:
            if self._core is not None and self._core.CanGoForward:
                self._core.GoForward()
        except Exception:
            pass

    def reload(self) -> None:
        try:
            if self._core is not None:
                self._core.Reload()
        except Exception:
            pass

    def run_script(self, script: str, callback=None) -> None:
        if self._core is None or self._closed:
            return
        try:
            task = self._core.ExecuteScriptAsync(script)
            self._pending_tasks.append((task, callback))
        except Exception:
            logger.exception("WebView2 ExecuteScriptAsync failed")

    def add_document_script(self, script: str, callback=None) -> None:
        if self._core is None or self._closed:
            return
        try:
            task = self._core.AddScriptToExecuteOnDocumentCreatedAsync(script)
            if callback is None:
                self._script_task = task
            else:
                self._pending_tasks.append((task, callback))
        except Exception:
            logger.exception("WebView2 document script registration failed")

    def remove_document_script(self, script_id: str) -> None:
        if self._core is None or not script_id:
            return
        try:
            self._core.RemoveScriptToExecuteOnDocumentCreated(script_id)
        except Exception:
            pass
