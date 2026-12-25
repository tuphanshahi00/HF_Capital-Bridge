"""Create a local SECRET_KEY in .env without displaying or overwriting a real one."""
from __future__ import annotations

import secrets
import sys
from pathlib import Path


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    env_path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else repo_root / ".env"

    if not env_path.exists():
        example = repo_root / ".env.example"
        if not example.exists():
            print("ERROR: .env.example was not found.", file=sys.stderr)
            return 1
        env_path.write_text(example.read_text(encoding="utf-8-sig"), encoding="utf-8")

    content = env_path.read_text(encoding="utf-8-sig")
    lines = content.splitlines()
    found_key = False
    changed = False
    new_key = secrets.token_urlsafe(64)

    for index, line in enumerate(lines):
        if line.lstrip().startswith("SECRET_KEY="):
            found_key = True
            current_value = line.split("=", 1)[1].strip().strip('"').strip("'")
            if not current_value or current_value.startswith("replace-this"):
                lines[index] = f"SECRET_KEY={new_key}"
                changed = True
            break

    if not found_key:
        lines.append(f"SECRET_KEY={new_key}")
        changed = True

    if changed:
        env_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        print("Created a fresh local SECRET_KEY in the repository-root .env file.")
    else:
        print("Existing SECRET_KEY found; it was preserved.")
    print("The secret value was not displayed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
