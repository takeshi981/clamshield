# window.py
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
import sys
import gi
import os
import threading

from gi.repository import Adw, Gtk, Gio, GLib
from .preferences import PreferencesWindow
from .scanner import scan_path
from .logs import save_log
from .update import Updater
from .whitelist_ui import WhitelistWindow
from .quarantine import quarantine_file, list_quarantined, restore_file, delete_file
from .quarantine_ui import QuarantineWindow
from .check_logs import LogsWindow
from .infected_summary import InfectedSummaryWindow


ICON_DIR = "/app/share/clamshield/icons"


class ClamShieldWindow(Adw.ApplicationWindow):
    __gtype_name__ = 'ClamguiWindow'

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.set_title("ClamShield Scanner")
        self.set_default_size(900, 650)
        self.toast_overlay = Adw.ToastOverlay()
        self.infected_files = []
        # ToolbarView for Header Bar
        toolbar_view = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar_view)
        self.set_content(self.toast_overlay)
        self.settings = Gio.Settings.new("dev.takeshi.ClamShield")
        # Header bar
        header = Adw.HeaderBar()
        toolbar_view.add_top_bar(header)

        # Preferences button
        preferences_btn = Gtk.Button.new_from_icon_name("emblem-system-symbolic")
        preferences_btn.set_tooltip_text("Preferences")
        preferences_btn.connect("clicked", self.on_preferences_clicked)
        header.pack_start(preferences_btn)

        # About button
        about_btn = Gtk.Button.new_from_icon_name("open-menu-symbolic")
        about_btn.set_tooltip_text("About")
        about_btn.connect("clicked", self.on_about_clicked)
        header.pack_end(about_btn)

        # Main content
        main_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=20,
            halign=Gtk.Align.CENTER,
            valign=Gtk.Align.CENTER
        )
        toolbar_view.set_content(main_box)

        self.set_content(self.toast_overlay)


        # Shield

        shield_path = os.path.join(ICON_DIR, "shield.png")
        self.shield = Gtk.Image.new_from_file(shield_path)
        self.shield.set_pixel_size(200)
        main_box.append(self.shield)

        # Icon grid
        grid = Gtk.Grid(
            column_spacing=30,
            row_spacing=20,
            halign=Gtk.Align.CENTER
        )
        main_box.append(grid)
        #Progress Bar
        self.progress = Gtk.ProgressBar()
        self.progress.set_visible(False)
        self.progress.set_pulse_step(0.1)
        main_box.append(self.progress)
        # Helper
        def action_button(icon_name, label):
            btn = Gtk.Button()
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            btn.set_child(box)

            icon_path = os.path.join(ICON_DIR, icon_name)
            img = Gtk.Image.new_from_file(icon_path)
            img.set_pixel_size(48)

            box.append(img)
            box.append(Gtk.Label(label=label))

            return btn

        # Buttons
        self.scan_btn = action_button("scan_directory.png", "Scan")
        self.scan_file_btn = action_button("scan_file.png", "Scan File")
        self.logs_btn = action_button("analysis.png", "Check Logs")
        self.quarantine_btn = action_button("quarantine.png", "Quarantine")
        self.update_btn = action_button("update.png", "Update")
        self.whitelist_btn = action_button("whitelist.png", "Whitelist")

        # Grid
        grid.attach(self.scan_btn,       0, 0, 1, 1)
        grid.attach(self.scan_file_btn,  1, 0, 1, 1)
        grid.attach(self.logs_btn,   2, 0, 1, 1)
        grid.attach(self.quarantine_btn, 0, 1, 1, 1)
        grid.attach(self.update_btn,     1, 1, 1, 1)
        grid.attach(self.whitelist_btn,  2, 1, 1, 1)


        self.scan_btn.connect("clicked", self.on_scan_clicked)
        self.scan_file_btn.connect("clicked", self.on_scan_file_clicked)
        self.update_btn.connect("clicked", self.on_update_clicked)
        self.whitelist_btn.connect("clicked", self.on_whitelist_clicked)
        self.quarantine_btn.connect("clicked", self.on_quarantine_clicked)
        self.logs_btn.connect("clicked", self.on_logs_clicked)
    # ---------------------------------------------------------
    # CALLBACK: ABOUT
    # ---------------------------------------------------------
    def on_about_clicked(self, btn):
        about = Adw.AboutWindow(
            transient_for=self,
            application=self.get_application(),
            developer_name="Takeshi",
            version="0.1.0",
            application_name="ClamShield Scanner",
            issue_url="https://github.com/issues",
            support_url="https://github.com/support",
            website="https://github.com/takeshi981/",
            copyright="© 2026 Takeshi",
            developers=["Takeshi"],
        )
        about.present()

    # ---------------------------------------------------------
    # CALLBACK: PREFERENCES
    # ---------------------------------------------------------
    def on_preferences_clicked(self, btn):
        win = PreferencesWindow(self)
        win.present()

    # ---------------------------------------------------------
    # CALLBACK: SCAN
    # ---------------------------------------------------------
    def on_scan_clicked(self, btn):
        self.set_shield_green()
        dialog = Gtk.FileChooserDialog(
            title="Select folder to scan",
            transient_for=self,
            modal=True,
            action=Gtk.FileChooserAction.SELECT_FOLDER
        )

        dialog.add_buttons(
            "_Cancel", Gtk.ResponseType.CANCEL,
            "_Scan", Gtk.ResponseType.OK
        )

        dialog.connect("response", self.on_scan_response)
        dialog.present()

    def on_scan_response(self, dialog, response):
        if response == Gtk.ResponseType.OK:
            gfile = dialog.get_file()
            if gfile:
                path = gfile.get_path()
                if path:

                    self.show_scanning_dialog()

                    self.progress.set_visible(True)
                    self.progress.set_text("Scanning...")
                    self.progress.set_fraction(0.0)

                    self.pulse_id = GLib.timeout_add(100, self._pulse_progress)

                    threading.Thread(
                        target=self._run_scan_thread,
                        args=(path,),
                        daemon=True
                    ).start()

        dialog.destroy()

    def _pulse_progress(self):
        self.progress.pulse()
        return True  # continua a pulsare



    # ---------------------------------------------------------
    # CALLBACK: SCAN FILE
    # ---------------------------------------------------------
    def on_scan_file_clicked(self, btn):
        self.set_shield_green()
        dialog = Gtk.FileChooserDialog(
            title="Select file to scan",
            transient_for=self,
            modal=True,
            action=Gtk.FileChooserAction.OPEN
        )

        dialog.add_buttons(
            "_Cancel", Gtk.ResponseType.CANCEL,
            "_Scan", Gtk.ResponseType.OK
        )

        dialog.connect("response", self.on_scan_file_response)
        dialog.present()

    def on_scan_file_response(self, dialog, response):
        if response == Gtk.ResponseType.OK:
            gfile = dialog.get_file()
            if gfile:
                path = gfile.get_path()
                if path:

                    self.show_scanning_dialog()

                    self.progress.set_visible(True)
                    self.progress.set_text("Scanning...")
                    self.progress.set_fraction(0.0)

                    self.pulse_id = GLib.timeout_add(100, self._pulse_progress)

                    threading.Thread(
                        target=self._run_scan_file_thread,
                        args=(path,),
                        daemon=True
                    ).start()

        dialog.destroy()

    # ---------------------------------------------------------
    # SHOW RESULTS
    # ---------------------------------------------------------
    def show_output(self, text):
        # Parsing
        clean = text.strip()

        if clean.endswith("FOUND"):
            try:
                file_part, virus_part = clean.split(":", 1)
                virus_name = virus_part.replace("FOUND", "").strip()
                infected_file = file_part.strip()
                self.on_infected_file_detected(infected_file, virus_name)
            except Exception as e:
                print("Error parsing infection:", e)



    def _run_scan_thread(self, path):
        success, output = scan_path(path)
        self.infected_files = []

        for line in output.splitlines():
            GLib.idle_add(self.show_output, line)
            if "FOUND" in line:

                GLib.idle_add(self.set_shield_red)
    # Log save
        settings = Gio.Settings.new("dev.takeshi.ClamShield")
        if settings.get_boolean("enable-logs"):

            log_path = save_log(output)
        else:
            log_path = None


    # Final message
        #GLib.idle_add(self.show_scan_summary, log_path)

    # Stop progress bar
        GLib.idle_add(self._stop_progress)
        GLib.idle_add(self._close_scanning_dialog)
        GLib.idle_add(self.on_scan_finished)
    def _run_scan_file_thread(self, path):
        success, output = scan_path(path)
        self.infected_files = []
        for line in output.splitlines():
            GLib.idle_add(self.show_output, line)
            if "FOUND" in line:

                GLib.idle_add(self.set_shield_red)

        for line in output.splitlines():
            GLib.idle_add(self.show_output, line)

    # Log save
        settings = Gio.Settings.new("dev.takeshi.ClamShield")
        if settings.get_boolean("enable-logs"):

            log_path = save_log(output)
        else:
            log_path = None

    # Final message
        #GLib.idle_add(self.show_scan_summary, log_path)

        GLib.idle_add(self._stop_progress)
        GLib.idle_add(self._close_scanning_dialog)
        GLib.idle_add(self.on_scan_finished)

    def on_scan_finished(self):
        if self.infected_files:
            win = InfectedSummaryWindow(
                application=self.get_application(),
                infected_files=self.infected_files,
                on_quarantine=self._quarantine_single,
                on_delete=self._delete_single,
                on_close_callback=lambda: self.infected_files.clear(),
                parent_window=self
                )
            win.present()





    def _close_scanning_dialog(self):
        if hasattr(self, "scan_dialog") and self.scan_dialog is not None:
            self.scan_dialog.close()
            self.scan_dialog = None
        return False


    def on_update_clicked(self, btn):
        btn.set_sensitive(False)

        updater = Updater(callback=self.on_update_finished)
        updater.run_update()

        self._updater = updater
        self.progress.set_visible(True)
        self.progress.set_text("Updating...")
        self.progress.set_fraction(0.0)


        self.pulse_id = GLib.timeout_add(100, self._pulse_progress)

    def on_update_finished(self, output):
        self.update_btn.set_sensitive(True)
        self.show_result(output)
        self._stop_progress()
    def show_scanning_dialog(self):
        self.scan_dialog = Adw.MessageDialog(
            transient_for=self,
            heading="Scanning...",
            body="\nPlease wait while the scan completes."
        )
        self.scan_dialog.set_close_response("close")
        self.scan_dialog.present()


    def show_result(self, text):
        dialog = Adw.MessageDialog(
            transient_for=self,
            heading="Result:",
            body=f"\n{text}"
        )
        dialog.add_response("close", "Close")
        dialog.present()

    def on_whitelist_clicked(self, btn):

        if not hasattr(self, "_whitelist_window") or self._whitelist_window is None:
            self._whitelist_window = WhitelistWindow(parent=self)


            self._whitelist_window.connect("close-request", self.on_whitelist_closed)

        self._whitelist_window.present()


    def on_whitelist_closed(self, window):
        self._whitelist_window = None
        return False

    def _stop_progress(self):
        if hasattr(self, "pulse_id"):
            GLib.source_remove(self.pulse_id)
            self.pulse_id = None
        self.progress.set_visible(False)
        self.progress.set_text("Completed")
        self.progress.set_fraction(1.0)
        return False
    def _pulse_progress(self):
        self.progress.pulse()
        return True

    def on_infected_file_detected(self, path, virus):

        self.infected_files.append((path, virus))



    def ask_quarantine(self, window, path, virus, summary_window):
        dialog = Adw.MessageDialog(
            transient_for=window,
            heading="Quarantine file?",
            body=f"Would you like to move file :\n{path}\nto quarantine?",
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("quarantine", "Move")
        dialog.set_response_appearance("quarantine", Adw.ResponseAppearance.DESTRUCTIVE)

        dialog.connect("response", lambda d, r: self.handle_quarantine_response(r, path, virus, summary_window))
        dialog.present()

    def handle_quarantine_response(self, response, path, virus, summary_window):
        if response == "quarantine":
            quarantined_path, meta_path = quarantine_file(path, virus)
            summary_window._remove_from_list(path)
            toast = Adw.Toast(title="File moved to quarantine")
            self.toast_overlay.add_toast(toast)


    def show_quarantine_success(self, new_path):
        toast = Adw.Toast(
            title="File moved to quarantine",
            body=str(new_path),
        )
        self.toast_overlay.add_toast(toast)

    def show_scan_summary(self, log_path):
        dialog = Adw.MessageDialog(
            transient_for=self,
            heading="Scan complete",
            body=f"Log saved in:\n{log_path}"
        )
        dialog.add_response("close", "Close")
        dialog.present()

    def on_quarantine_clicked(self, button):
        win = QuarantineWindow(self)
        win.present()

    def on_logs_clicked(self, button):
        win = LogsWindow(self)
        win.present()

    def set_shield_red(self):
        red_path = os.path.join(ICON_DIR, "shield-red.png")
        self.shield.set_from_file(red_path)



    def set_shield_green(self):
        green_path = os.path.join(ICON_DIR, "shield.png")
        self.shield.set_from_file(green_path)

    def _quarantine_single(self, path, virus):
        self.ask_quarantine(self, path, virus, self)

    def _delete_single(self, path):
        self.ask_delete(self, path, self)

    def _quarantine_all(self, button):
        for path, virus in self.infected_files:
            self.on_quarantine(path, virus)

    def _delete_all(self, button):
        for path, _ in self.infected_files:
            self.on_delete(path)

    def ask_delete(self,window, path, summary_window):

        dialog = Adw.MessageDialog(
            transient_for=window,
            heading="Delete file?",
            body=f"Would you like to delete file :\n{path}",
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("delete", "Delete")
        dialog.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)

        dialog.connect("response", lambda d, r: self.handle_delete_response(r, path, summary_window))
        dialog.present()

    def handle_delete_response(self, response, path, summary_window):
        if response == "delete":

            try:
                os.remove(path)
                self.show_result(f"Deleted: {path}")
                summary_window._remove_from_list(path)
                toast = Adw.Toast(title="File deleted")
                self.toast_overlay.add_toast(toast)
            except Exception as e:
                self.show_result(f"Error deleting {path}: {e}")


