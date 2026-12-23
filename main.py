"""Sandbox entrypoint: copy the bind receipt to the output directory.

The live bot runs outside the sandbox (python/main.py). This program is
offline, reads no secrets, and only republishes PREDICTED.json so the
grader can verify the bind and read the race window from predicted.gg.
"""

import os
import shutil
import sys


def main() -> int:
    bot_dir = os.environ.get("MAKEFUN_BOT_DIR", "/bot")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)
    src = os.path.join(bot_dir, "PREDICTED.json")
    dst = os.path.join(output_dir, "PREDICTED.json")
    try:
        shutil.copyfile(src, dst)
    except OSError as exc:
        print(f"cannot copy PREDICTED.json from {bot_dir}: {exc}", file=sys.stderr)
        return 1
    print("PREDICTED.json copied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
