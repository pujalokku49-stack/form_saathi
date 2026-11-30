import os
from pathlib import Path


env_file = Path(__file__).resolve().parents[2] / ".env"
if env_file.is_file():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        value = line.strip()
        if value and not value.startswith("#") and "=" in value:
            key, setting = value.split("=", 1)
            os.environ.setdefault(key.strip(), setting.strip().strip("\"'"))