#!/usr/bin/python3
"""Switch physical monitor inputs with ddcutil."""
import os
import re
import sys
from pathlib import Path

from PyQt6.QtCore import QProcess, QProcessEnvironment, QTimer, QUrl, Qt
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFormLayout, QFrame, QHBoxLayout, QInputDialog, QLabel,
    QPushButton, QVBoxLayout, QWidget,
)

import update_now
from updates import Updates

VERSION = "1.1.1"

INPUTS = {
    0x01: "VGA 1", 0x02: "VGA 2", 0x03: "DVI 1", 0x04: "DVI 2",
    0x0F: "DisplayPort 1", 0x10: "DisplayPort 2", 0x11: "HDMI 1",
    0x12: "HDMI 2", 0x1B: "USB-C",
}
FALLBACK = (0x0F, 0x10, 0x11, 0x12)


def monitors(output):
    found = {}
    for block in re.split(r"(?m)^Display \d+[^\n]*\n", output)[1:]:
        # The next block may be an unusable display, which has no numeric header.
        block = re.split(r"(?mi)^Invalid display\b", block, maxsplit=1)[0]
        bus = re.search(r"(?m)^\s*I2C bus:\s*/dev/i2c-(\d+)", block)
        model = re.search(r"(?m)^\s*Monitor:[ \t]*(.+)", block)
        if bus:
            fields = model[1].strip().split(":") if model else []
            name = fields[1].strip() if len(fields) >= 3 else ""
            found[int(bus[1])] = (name or "Monitor", model[1].strip() if model else "")
    return found


def source_codes(output):
    feature = re.search(
        r"(?ims)^[ \t]*Feature:[ \t]*(?:0x|x)?60\b([^\n]*\n.*?)"
        r"(?=^[ \t]*Feature:|\Z)", output,
    )
    if not feature:
        return {}
    return {
        int(code, 16): label.strip()
        for code, label in re.findall(
            r"(?m)^[ \t]*(?:0x|x)?([0-9a-fA-F]{2})[ \t]*:[ \t]*(.+)$",
            feature[1],
        )
    }


class Switcher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shawn's Monitor Input Switcher")
        self.resize(520, 240)
        self.detected = {}
        self.current = None

        self.monitor = QComboBox()
        self.source = QComboBox()
        self.switch = QPushButton("Switch input")
        self.refresh = QPushButton("Refresh monitors")
        self.custom = QPushButton("Enter input code…")
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        form = QFormLayout()
        form.addRow("&Monitor", self.monitor)
        form.addRow("&Input", self.source)
        buttons = QHBoxLayout()
        for button in (self.refresh, self.custom, self.switch):
            buttons.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addWidget(self.update_bar())
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.status)
        layout.addStretch()
        layout.addLayout(self.version_row())

        self.process = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("LC_ALL", "C")
        self.process.setProcessEnvironment(env)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.timer = QTimer(self, singleShot=True, interval=45000)
        self.timer.timeout.connect(self.timeout)
        self.refresh.clicked.connect(self.scan)
        self.monitor.activated.connect(self.inspect_monitor)
        self.source.currentIndexChanged.connect(self.update_controls)
        self.switch.clicked.connect(lambda: self.change_input(self.source.currentData()))
        self.custom.clicked.connect(self.custom_input)
        self.done = None
        QTimer.singleShot(0, self.scan)

    def update_bar(self):
        """Shown only when there is a newer version."""
        self.bar = QFrame()
        self.bar.setObjectName("bar")
        self.bar.setStyleSheet("#bar { background: #fff0c2; border-radius: 4px; } #bar QLabel { color: #222222; }")
        self.news = QLabel()
        download = QPushButton(update_now.label())
        download.clicked.connect(lambda: update_now.run(self, VERSION))
        skip = QPushButton("Skip this version")
        skip.clicked.connect(self.skip_update)
        row = QHBoxLayout(self.bar)
        row.addWidget(self.news, 1)
        row.addWidget(download)
        row.addWidget(skip)
        self.bar.hide()
        return self.bar

    def version_row(self):
        config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        self.updates = Updates(VERSION, config / "monitor-input-switcher/updates.json", self)
        self.updates.checked.connect(self.show_update)
        self.version = QLabel(f"Version {VERSION}")
        self.tell = QCheckBox("Tell me about new versions")
        self.tell.setChecked(self.updates.on)
        self.tell.toggled.connect(self.tell_updates)
        self.look = QPushButton("Check now")
        self.look.clicked.connect(self.look_now)
        row = QHBoxLayout()
        row.addWidget(self.version, 1)
        row.addWidget(self.tell)
        row.addWidget(self.look)
        return row

    def look_now(self):
        self.look.setEnabled(False)
        self.version.setText("Checking…")
        self.updates.look(True)

    def show_update(self, version, asked, worked):
        self.look.setEnabled(True)
        if version:
            self.newest = version
            self.news.setText(f"Version {version} is available.")
            self.bar.show()
        if asked and not worked:
            self.version.setText("Could not check. Are you online?")
        elif asked and not version:
            self.version.setText(f"You have the newest version, {VERSION}.")
        else:
            self.version.setText(f"Version {VERSION}")

    def skip_update(self):
        self.updates.skip(self.newest)
        self.bar.hide()

    def tell_updates(self, on):
        self.updates.set_on(on)
        if not on:
            self.bar.hide()

    def update_controls(self):
        idle = self.done is None
        selected = self.monitor.currentData() is not None
        self.monitor.setEnabled(idle and selected)
        self.refresh.setEnabled(idle)
        self.source.setEnabled(idle and self.source.count() > 0)
        self.custom.setEnabled(idle and selected)
        code = self.source.currentData()
        self.switch.setEnabled(idle and code is not None and code != self.current)

    def run(self, args, callback):
        self.done = callback
        self.timed_out = False
        self.update_controls()
        self.timer.start()
        self.process.start("ddcutil", args)

    def timeout(self):
        self.timed_out = True
        self.process.kill()

    def finished(self, code, exit_status):
        output = bytes(self.process.readAllStandardOutput()).decode(errors="replace").strip()
        success = code == 0 and exit_status == QProcess.ExitStatus.NormalExit
        self.complete(success, "ddcutil timed out." if self.timed_out else output)

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.complete(False, "Could not start ddcutil. Check that it is installed.")

    def complete(self, success, output):
        self.timer.stop()
        callback, self.done = self.done, None
        callback(success, output)
        self.update_controls()

    def scan(self):
        self.previous_bus = self.monitor.currentData()
        self.monitor.clear()
        self.source.clear()
        self.status.setText("Looking for monitors…")
        self.status.setToolTip("")
        self.run(["--brief", "detect"], self.show_monitors)

    def show_monitors(self, success, output):
        self.detected = monitors(output) if success else {}
        if not self.detected:
            self.status.setText("No controllable monitors found. Check DDC/CI and run ddcutil detect in Konsole for details.")
            self.status.setToolTip(output)
            return
        for bus, (name, _) in self.detected.items():
            self.monitor.addItem(f"{name}  (I²C {bus})", bus)
        index = self.monitor.findData(self.previous_bus)
        self.monitor.setCurrentIndex(max(index, 0))
        self.inspect_monitor()

    def inspect_monitor(self):
        self.current = None
        self.source.clear()
        self.status.setText("Reading monitor inputs…")
        self.status.setToolTip("")
        self.run(["--bus", str(self.monitor.currentData()), "capabilities"], self.read_current)

    def read_current(self, success, output):
        self.reported = source_codes(output) if success else {}
        self.run(["--bus", str(self.monitor.currentData()), "--terse", "getvcp", "60"], self.show_sources)

    def show_sources(self, success, output):
        match = re.search(r"(?mi)^\s*VCP 60 SNC (?:0x|x)?([0-9a-f]{2})\b", output)
        self.current = int(match[1], 16) if success and match else None
        options = self.reported or {code: INPUTS[code] for code in FALLBACK}
        if self.current is not None:
            options = {self.current: INPUTS.get(self.current, "Input"), **options}
        for code, name in options.items():
            suffix = " · current" if code == self.current else ""
            self.source.addItem(f"{name} (0x{code:02X}){suffix}", code)
        if self.current is None:
            self.status.setText("Could not read the current input. Select a connected source to try switching.")
            self.status.setToolTip(output)
        elif self.reported:
            self.status.setText("Select the input you want to switch to.")
        else:
            self.status.setText("The monitor did not list its inputs. Showing common HDMI and DisplayPort codes.")

    def custom_input(self):
        value, accepted = QInputDialog.getText(self, "Input code", "Hexadecimal input code (for example, 0x11)")
        if not accepted:
            return
        if not re.fullmatch(r"(?:0[xX])?[0-9a-fA-F]{1,2}", value.strip()):
            self.status.setText("Enter one or two hexadecimal digits, optionally prefixed with 0x.")
            return
        self.change_input(int(value, 16))

    def change_input(self, code):
        bus = self.monitor.currentData()
        expected = self.detected[bus]
        self.status.setText("Checking the selected monitor…")
        self.status.setToolTip("")

        def send(success, output):
            if not success or monitors(output).get(bus) != expected:
                self.status.setText("The selected monitor is no longer reachable. Refresh monitors and try again.")
                self.status.setToolTip(output)
                return
            self.status.setText(f"Sending input 0x{code:02X}…")
            self.run(["--bus", str(bus), "--noverify", "setvcp", "60", f"0x{code:02x}"], self.switch_result)

        self.run(["--brief", "detect"], send)

    def switch_result(self, success, output):
        self.current = None
        for index in range(self.source.count()):
            self.source.setItemText(index, self.source.itemText(index).removesuffix(" · current"))
        if success:
            self.status.setText("Switch command sent. Refresh monitors to read the active input.")
        else:
            self.status.setText("Could not confirm the command was sent. Check the monitor, then refresh.")
        self.status.setToolTip(output)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Switcher()
    window.show()
    window.updates.start()
    sys.exit(app.exec())
