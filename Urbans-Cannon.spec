# Compatibility entry point. Keep both macOS build commands on the same spec.
from pathlib import Path
exec(Path("Urban's Cannon (macOS).spec").read_text(encoding="utf-8"))
