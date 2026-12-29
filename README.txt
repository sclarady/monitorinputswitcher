Monitor Input Switcher for KDE Neon

1. Enable DDC/CI in the monitor's own on-screen menu, if it has that setting.
   Plug in and turn on both sources for the first test.
2. In Konsole, install the dependencies:
       sudo apt update
       sudo apt install ddcutil python3-pyqt6
3. Extract the ZIP. Open the extracted Monitor-Input-Switcher folder in
   Dolphin and press F4 to open its terminal. Run:
       bash install.sh
4. Open Monitor Input Switcher from KDE's application launcher. Choose the
   physical monitor and the desired input, then click Switch input.

The app runs as your user and uses ddcutil over the monitor's I2C connection.
It works independently of KDE's Wayland/X11 session. It changes the physical
input on the monitor. Use a powered-on source for the first test.

Some monitors disappear from DDC/CI when you leave the KDE computer's input.
To switch back, use software on the other source if that source supports
DDC/CI, or use the monitor's button. The app reports that the switch command
was sent because the display can stop responding immediately after a switch.
If the monitor stays reachable, click Refresh monitors to see the active input.

If the monitor doesn't list its input codes, the app shows common HDMI and
DisplayPort codes. These are candidates. Check the monitor's port labels.
Enter input code lets you supply a hexadecimal code for a model-specific
input, such as USB-C, if you know its code.

If the app shows no monitors, try these read-only checks in Konsole:
       ddcutil detect
       ddcutil environment
If the diagnostic specifically says i2c-dev is missing, try:
       sudo modprobe i2c-dev
Then retry ddcutil detect as your normal user. If it reports permissions or
no usable DDC/CI display, check the diagnostics and try a direct HDMI or
DisplayPort cable. Some docks, KVMs, and adapters block DDC/CI.

Install files are stored under the XDG data directory, normally
~/.local/share. To remove the app, delete applications/monitor-input-switcher.desktop
and monitor-input-switcher/ from that directory using Dolphin.

The app asks GitHub at most once a day if there is a newer version, and
tells you if there is. Click Update now and it downloads the new version,
checks it and installs it, with no password needed. Nothing is installed until
you click it, and nothing about you is sent. Use Check now to look right away,
or untick Tell me about new versions to turn it off.

You can also upgrade by hand: download the new ZIP and run bash install.sh again.
