"""Clicks through the new-version notice with a made-up ddcutil. Uses throwaway settings and no internet."""
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

work = Path(tempfile.mkdtemp())
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["XDG_CONFIG_HOME"] = str(work)
fake = work / "ddcutil"
fake.write_text("""#!/bin/sh
case "$*" in
*detect*) printf 'Display 1\\n   I2C bus:  /dev/i2c-4\\n   Monitor:  EXA:Example 27:1\\n';;
*capabilities*) printf '   Feature: 60 (Input Source)\\n      Values:\\n         0f: DisplayPort-1\\n         11: HDMI-1\\n';;
*getvcp*) echo 'VCP 60 SNC x0f';;
esac
""")
fake.chmod(0o755)
os.environ["PATH"] = f"{work}:{os.environ['PATH']}"
APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QPushButton

import updates

latest, opened = ["99.0"], []


def fetch():
    if not latest[0]:
        raise OSError("offline")
    return latest[0]


updates.fetch_latest = fetch
import update_now
update_now.open_page = lambda: opened.append(update_now.PAGE)      # run from here, not the installed copy
spec = importlib.util.spec_from_file_location("switcher", APP / "monitor-input-switcher.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
app = QApplication([])
w = module.Switcher()
w.show()
QTest.qWait(800)
assert "Example 27" in w.monitor.currentText() and w.source.count() == 2, w.status.text()
assert w.bar.isHidden()
if len(sys.argv) > 1:
    w.source.setCurrentIndex(1)
    w.grab().save(sys.argv[1] + "/m1.png")
w.updates.look()
QTest.qWait(200)
assert not w.bar.isHidden() and "99.0" in w.news.text()
if len(sys.argv) > 1:
    w.grab().save(sys.argv[1] + "/m2.png")
buttons = {b.text(): b for b in w.bar.findChildren(QPushButton)}
buttons["Download"].click()
assert opened == [updates.PAGE]
buttons["Skip this version"].click()
w.updates.look()
QTest.qWait(100)
assert w.bar.isHidden()                 # skipped
for answer, words, shown in ((module.VERSION, "newest version", False), ("", "Could not check", False), ("99.1", "Version", True)):
    latest[0] = answer
    w.look.click()
    QTest.qWait(200)
    assert words in w.version.text() and w.bar.isHidden() != shown and w.look.isEnabled(), w.version.text()
w.tell.click()
assert w.bar.isHidden() and not module.Switcher().updates.on
print("OK: the notice works")
