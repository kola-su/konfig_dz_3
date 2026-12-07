"""Command-line entry point for UTF-8 input and JSON output."""

import json
import sys

from .translator import ConfigError, translate


def main():
    """Write JSON on success or a diagnostic on stderr on failure."""
    try:
        source = sys.stdin.buffer.read().decode("utf-8-sig")
        result = json.dumps(translate(source), ensure_ascii=False, indent=2)
    except (ConfigError, UnicodeDecodeError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write((result + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
