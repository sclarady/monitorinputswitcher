#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
if ! command -v ddcutil >/dev/null || ! /usr/bin/python3 -c 'import PyQt6.QtWidgets'; then
    echo 'Install dependencies first: sudo apt install ddcutil python3-pyqt6' >&2
    exit 1
fi
data_dir=${XDG_DATA_HOME:-"$HOME/.local/share"}
install -Dm755 monitor-input-switcher.py "$data_dir/monitor-input-switcher/monitor-input-switcher.py"
install -Dm644 updates.py "$data_dir/monitor-input-switcher/updates.py"
install -Dm644 update_now.py "$data_dir/monitor-input-switcher/update_now.py"
mkdir -p "$data_dir/applications"
/usr/bin/python3 - "$data_dir" <<'PYTHON'
from pathlib import Path
import sys

data = Path(sys.argv[1]).resolve()
script = str(data / "monitor-input-switcher/monitor-input-switcher.py")
quote = chr(34)
backslash = chr(92)
argument = "".join(backslash + char if char in (quote, backslash, "$", chr(96))
                   else char for char in script).replace("%", "%%")
argument = argument.replace(backslash, backslash * 2)
launcher = data / "applications/monitor-input-switcher.desktop"
launcher.write_text(f"""[Desktop Entry]
Type=Application
Name=Monitor Input Switcher
Comment=Switch physical monitor inputs
Icon=video-display
Exec=/usr/bin/python3 {quote}{argument}{quote}
Terminal=false
Categories=Utility;
StartupNotify=true
""", encoding="utf-8")
PYTHON
echo 'Open Monitor Input Switcher from the KDE application launcher.'
