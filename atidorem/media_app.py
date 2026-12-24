"""Atidorem Media helper: WebView2 (Edge) window for Bilibili and local video.

Qt WebEngine's bundled Chromium in PySide6 lacks H.264/AAC and cannot play
Bilibili videos.  Edge WebView2 uses the system codecs and supports WebAudio
capture of the playing <video>, so the helper runs under pywebview instead.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import webview

from .paths import AppPaths, package_asset

logger = logging.getLogger(__name__)


class MediaApi:
    def __init__(self, window: webview.Window, paths: AppPaths, config: dict) -> None:
        self.window = window
        self.paths = paths
        self.config = config
        self._fullscreen = False
        self._effects_enabled = True
        self._last_local_dir = str(paths.root)

    def _inject(self) -> None:
        try:
            script_path = package_asset("media_web_audio.js")
            audio_js = script_path.read_text(encoding="utf-8")
            self.window.evaluate_js(audio_js)
            payload = json.dumps(self.config, ensure_ascii=False, separators=(",", ":"))
            self.window.evaluate_js(
                "window.AtidoremAudio && window.AtidoremAudio.configure(" + payload + ");"
            )
            self.window.evaluate_js(
                "window.AtidoremAudio && window.AtidoremAudio.setEnabled("
                + ("true" if self._effects_enabled else "false")
                + ");"
            )
            self.window.evaluate_js(MEDIA_CONTROLS_JS)
            state = self.window.evaluate_js(
                "JSON.stringify(window.AtidoremAudio ? window.AtidoremAudio.describe() : null)"
            )
            logger.info("音频注入完成: %s", state)
        except Exception:
            logger.exception("音频注入失败")

    def on_loaded(self) -> None:
        self._inject()

    def open_local_video(self) -> bool:
        chosen = self.window.create_file_dialog(
            webview.FileDialog.OPEN,
            directory=self._last_local_dir,
            allow_multiple=False,
            file_types=(
                "视频 (*.mp4;*.webm;*.mkv;*.mov;*.m4v;*.avi)",
                "所有文件 (*.*)",
            ),
        )
        if not chosen:
            return False
        path = Path(chosen[0])
        self._last_local_dir = str(path.parent)
        self.window.load_url(path.resolve().as_uri())
        return True

    def open_bilibili(self) -> bool:
        self.window.load_url("https://www.bilibili.com/")
        return True

    def open_login(self) -> bool:
        self.window.load_url("https://passport.bilibili.com/login")
        return True

    def toggle_fullscreen(self) -> bool:
        self._fullscreen = not self._fullscreen
        self.window.toggle_fullscreen()
        return self._fullscreen

    def exit_fullscreen(self) -> bool:
        if self._fullscreen:
            self._fullscreen = False
            self.window.toggle_fullscreen()
        return False

    def toggle_effects(self) -> bool:
        self._effects_enabled = not self._effects_enabled
        self.window.evaluate_js(
            "window.AtidoremAudio && window.AtidoremAudio.setEnabled("
            + ("true" if self._effects_enabled else "false")
            + ");"
        )
        return self._effects_enabled

    def close_media(self) -> bool:
        self.window.destroy()
        return True


MEDIA_CONTROLS_JS = r"""
(() => {
  if (window.__atidoremControlsInstalled) return;
  window.__atidoremControlsInstalled = true;
  const install = () => {
    if (!document.documentElement || document.getElementById("atidorem-media-bar")) return;
    const style = document.createElement("style");
    style.textContent = `
      #atidorem-media-bar{position:fixed;left:10px;bottom:10px;z-index:2147483647;display:flex;gap:5px;padding:4px;border-radius:7px;background:rgba(15,34,54,.92);box-shadow:0 2px 8px rgba(0,0,0,.4);font:12px 'Microsoft YaHei UI',sans-serif}
      #atidorem-media-bar button{all:unset;cursor:pointer;color:#f4f8fc;padding:5px 8px;border-radius:5px;background:#2d5a7c}
      #atidorem-media-bar button:hover{background:#3a6baa}
      #atidorem-media-bar .brand{color:#a9c0da;padding:5px 3px;font-weight:600;letter-spacing:1px}
    `;
    document.documentElement.appendChild(style);
    const bar = document.createElement("div");
    bar.id = "atidorem-media-bar";
    bar.innerHTML = '<span class="brand">ATIDOREM</span>' +
      '<button data-a="local">本地视频</button>' +
      '<button data-a="bili">B站</button>' +
      '<button data-a="full">全屏 F11</button>' +
      '<button data-a="fx">音效: 开</button>' +
      '<button data-a="close">关闭</button>';
    document.documentElement.appendChild(bar);
    bar.addEventListener("click", (e) => {
      const button = e.target.closest("button[data-a]");
      if (!button || !window.pywebview || !window.pywebview.api) return;
      const action = button.getAttribute("data-a");
      const api = window.pywebview.api;
      if (action === "local") api.open_local_video();
      else if (action === "bili") api.open_bilibili();
      else if (action === "full") api.toggle_fullscreen();
      else if (action === "fx") {
        api.toggle_effects().then((on) => { button.textContent = "音效: " + (on ? "开" : "关"); });
      } else if (action === "close") api.close_media();
    });
  };
  document.addEventListener("keydown", (e) => {
    if (!window.pywebview || !window.pywebview.api) return;
    if (e.key === "F11") { e.preventDefault(); window.pywebview.api.toggle_fullscreen(); }
    else if (e.key === "Escape") window.pywebview.api.exit_fullscreen();
    else if (e.ctrlKey && e.key.toLowerCase() === "o") {
      e.preventDefault(); window.pywebview.api.open_local_video();
    }
  }, true);
  if (document.documentElement) install();
  else document.addEventListener("DOMContentLoaded", install, { once: true });
})();
"""


def _configure_logging(paths: AppPaths) -> None:
    paths.log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(paths.log_dir / "media.log"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="atidorem-media")
    parser.add_argument("--config", required=True)
    parser.add_argument("--url", default="")
    parser.add_argument("--local", default="")
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    paths = AppPaths()
    paths.ensure()
    _configure_logging(paths)
    try:
        config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    except Exception:
        logging.exception("无法读取媒体音效配置 %s", args.config)
        config = {"sampleRate": 48000, "target": None, "crossfeed": None, "reverb": None, "leftGain": 1.0, "rightGain": 1.0}
    if args.local:
        target_url = Path(args.local).expanduser().resolve().as_uri()
    else:
        target_url = args.url or "https://www.bilibili.com/"
    storage = str(paths.root / "browser_profile")
    window = webview.create_window(
        "Atidorem 媒体（F11 全屏 · Ctrl+O 本地视频）",
        target_url,
        width=1280,
        height=820,
        min_size=(900, 600),
    )
    api = MediaApi(window, paths, config)
    window.events.loaded += api.on_loaded
    logging.info("Atidorem Media 打开 %s；配置：%s", target_url, {
        "target": bool(config.get("target")), "crossfeed": bool(config.get("crossfeed")),
        "reverb": bool(config.get("reverb")),
    })
    webview.start(
        gui="edgechromium",
        debug=False,
        private_mode=False,
        storage_path=storage,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
