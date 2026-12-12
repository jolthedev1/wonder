"""Development loop for Wonder HQ and the storefront theme (Claude Code + owner, side by side).

  .venv/bin/python -m wonder.dev            HQ at http://127.0.0.1:8777 in development mode

- Interface files (viewer/, shopify/theme/) change -> open pages reload themselves (server-sent event).
- Python files (wonder/) change -> the server restarts within a second; pages reconnect and reload.
Creative sessions run in their own processes and are not interrupted by restarts. Add WONDER_HOST/WONDER_ACCESS_CODE to try it on the phone."""
import os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _py_mtime():
    return max(p.stat().st_mtime for p in (ROOT / "wonder").rglob("*.py"))


def main():
    env = {**os.environ, "WONDER_DEV": "1"}
    while True:
        proc = subprocess.Popen([sys.executable, "-m", "wonder.server"], cwd=str(ROOT), env=env)
        t0 = _py_mtime()
        try:
            while proc.poll() is None:
                time.sleep(0.7)
                if _py_mtime() != t0:
                    print("code changed: restarting HQ", flush=True); proc.terminate(); proc.wait(5); break
            else:
                print("HQ stopped; restarting in 2s", flush=True); time.sleep(2)
        except KeyboardInterrupt:
            proc.terminate(); return


if __name__ == "__main__":
    main()
