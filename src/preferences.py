# preferences.py
#
# Copyright 2026 Unknown
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: GPL-3.0-or-later

import gi
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk, Gio

class PreferencesWindow(Adw.PreferencesWindow):
    def __init__(self, parent):
        super().__init__(transient_for=parent)
        self.set_title("Preferences")
        self.set_default_size(400, 300)

        # Load GSettings
        self.settings = Gio.Settings.new("dev.takeshi.ClamShield")

        # === GROUP: SCANNING OPTIONS ===
        scan_group = Adw.PreferencesGroup(title="Scanning Options")

        # Enable scanning logs
        self.enable_logs = Adw.SwitchRow(
            title="Enable scanning logs",
            subtitle="Save scan output to log files"
        )
        scan_group.add(self.enable_logs)

        # Scan for PUAs
        self.scan_puas = Adw.SwitchRow(
            title="Scan for PUAs",
            subtitle="Detect potentially unwanted applications"
        )
        scan_group.add(self.scan_puas)

        # Use heuristic scan
        self.heuristic_scan = Adw.SwitchRow(
            title="Use heuristic scan",
            subtitle="Enable heuristic analysis for suspicious patterns"
        )
        scan_group.add(self.heuristic_scan)

        # Scan dotfiles
        self.scan_dotfiles = Adw.SwitchRow(
            title="Scan files beginning with a dot (.*)",
            subtitle="Include hidden files in the scan"
        )
        scan_group.add(self.scan_dotfiles)

        # Recursive directory scan
        self.scan_recursive = Adw.SwitchRow(
            title="Scan directory recursively",
            subtitle="Scan all subdirectories automatically"
        )
        scan_group.add(self.scan_recursive)

        # === BINDINGS ===
        self.settings.bind("enable-logs", self.enable_logs, "active", Gio.SettingsBindFlags.DEFAULT)
        self.settings.bind("scan-puas", self.scan_puas, "active", Gio.SettingsBindFlags.DEFAULT)
        self.settings.bind("heuristic-scan", self.heuristic_scan, "active", Gio.SettingsBindFlags.DEFAULT)
        self.settings.bind("scan-dotfiles", self.scan_dotfiles, "active", Gio.SettingsBindFlags.DEFAULT)
        self.settings.bind("recursive-scan", self.scan_recursive, "active", Gio.SettingsBindFlags.DEFAULT)

        # === PAGE ===
        page = Adw.PreferencesPage()
        page.add(scan_group)
        self.add(page)
