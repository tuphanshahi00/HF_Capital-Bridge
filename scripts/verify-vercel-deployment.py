#!/usr/bin/env python3
"""Static preflight checks for Capital Bridge's two-project Vercel setup."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []
checks: list[str] = []


def require(condition: bool, message: str) -> None:
    if condition:
        checks.append(message)
    else:
        errors.append(message)


require(not (ROOT / "vercel.json").exists(), "No conflicting repository-root Vercel config")
require((ROOT / "backend" / "manage.py").is_file(), "Django manage.py exists under backend project root")
require((ROOT / "backend" / "requirements.txt").is_file(), "Backend requirements manifest exists")
require((ROOT / "backend" / ".python-version").read_text(encoding="utf-8").strip() == "3.12", "Backend Python version is pinned to 3.12")
require((ROOT / "backend" / "config" / "wsgi.py").is_file(), "Django WSGI entrypoint exists")
require((ROOT / "backend" / "config" / "asgi.py").is_file(), "Django ASGI entrypoint exists")

frontend_package = json.loads((ROOT / "frontend" / "package.json").read_text(encoding="utf-8"))
frontend_lock = json.loads((ROOT / "frontend" / "package-lock.json").read_text(encoding="utf-8"))
frontend_vercel = json.loads((ROOT / "frontend" / "vercel.json").read_text(encoding="utf-8"))
require("typescript" in frontend_package.get("devDependencies", {}), "TypeScript is declared in frontend devDependencies")
require("node_modules/typescript" in frontend_lock.get("packages", {}), "TypeScript is present in frontend lockfile")
require(frontend_package.get("scripts", {}).get("build", "").startswith("tsc --noEmit"), "Frontend build runs TypeScript validation")
require(any(rule.get("destination") == "/index.html" for rule in frontend_vercel.get("rewrites", [])), "Frontend Vercel config has SPA fallback")
require("VITE_API_BASE_URL" in (ROOT / "frontend" / ".env.example").read_text(encoding="utf-8"), "Frontend API origin is documented in env example")
require((ROOT / "docs" / "VERCEL_DEPLOYMENT.md").is_file(), "Split deployment runbook exists")

for item in checks:
    print(f"PASS: {item}")
for item in errors:
    print(f"FAIL: {item}")
print(f"\n{len(checks)} passed; {len(errors)} failed")
sys.exit(1 if errors else 0)
