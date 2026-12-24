import sys

from .media_app import main as media_main


def _run() -> int:
    if "--media-viewer" in sys.argv:
        sys.argv.remove("--media-viewer")
        return media_main()
    from .app import main

    return main()

if __name__ == "__main__":
    raise SystemExit(_run())
