import sys


if __name__ == "__main__":
    if "--media-viewer" in sys.argv:
        sys.argv.remove("--media-viewer")
        from atidorem.media_app import main

        raise SystemExit(main())
    from atidorem.app import main

    raise SystemExit(main())
