import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, GObject, GLib

import os
import glob


LOG_DIR = os.path.expanduser("~/.local/share/clamshield/logs")

class LogItem(GObject.GObject):
    path = GObject.Property(type=str)

    def __init__(self, path):
        super().__init__()
        self.path = path

class LogsWindow(Adw.ApplicationWindow):
    def __init__(self, parent):
        super().__init__(transient_for=parent)
        self.set_default_size(900, 550)
        self.set_title("Scan Logs")

        toolbar_view = Adw.ToolbarView()
        self.set_content(toolbar_view)
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)
        self.toast_overlay.set_child(toolbar_view)

        # HeaderBar
        header = Adw.HeaderBar()

        title = Gtk.Label(label="Scan Logs")
        title.add_css_class("title-1")
        header.set_title_widget(title)



        toolbar_view.add_top_bar(header)

        paned = Gtk.Paned.new(Gtk.Orientation.HORIZONTAL)
        toolbar_view.set_content(paned)
        # -------------------------------
        # STATUS BAR (BOTTOM)
        # -------------------------------
        status_box = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=12,
            margin_start=12,
            margin_end=12,
            margin_bottom=12
        )

        self.delete_btn = Gtk.Button(label="Delete All Logs")
        self.delete_btn.connect("clicked", self._confirm_delete_logs)

        status_box.append(Gtk.Label(label="Logs loaded"))
        status_box.append(self.delete_btn)

        toolbar_view.add_bottom_bar(status_box)

        # -------------------------------
        # LOG LIST (LEFT)
        # -------------------------------
        self.store = Gio.ListStore.new(LogItem)


        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._setup_row)
        factory.connect("bind", self._bind_row)

        self.selection = Gtk.SingleSelection(model=self.store)
        self.selection.connect("selection-changed", self._on_log_selected)

        listview = Gtk.ListView(model=self.selection, factory=factory)
        list_scroller = Gtk.ScrolledWindow()
        list_scroller.set_child(listview)

        paned.set_start_child(list_scroller)

        # -------------------------------
        # TEXTVIEW (RIGHT)
        # -------------------------------
        self.textview = Gtk.TextView(editable=False, monospace=True)
        text_scroller = Gtk.ScrolledWindow()
        text_scroller.set_child(self.textview)

        paned.set_end_child(text_scroller)
        self._load_log_list()
    # ----------------------------------------------------
    # LOAD LOGS
    # ----------------------------------------------------
    def _load_log_list(self):
        self.store.remove_all()

        if not os.path.exists(LOG_DIR):
            return

        log_files = sorted(
            glob.glob(os.path.join(LOG_DIR, "*.log")),
            key=os.path.getmtime,
            reverse=True
        )

        for path in log_files:
            self.store.append(LogItem(path))

        if len(log_files) == 1:
            self.selection.set_selected(0)
            self._load_log_content(log_files[0])

    def _setup_row(self, factory, list_item):
        label = Gtk.Label(xalign=0)
        list_item.set_child(label)

    def _bind_row(self, factory, list_item):
        item = list_item.get_item()
        filename = os.path.basename(item.path)
        list_item.get_child().set_label(filename)

    def _on_log_selected(self, selection, *args):
        index = selection.get_selected()
        if index < 0:
            return

        item = self.store.get_item(index)
        self._load_log_content(item.path)

    def _load_log_content(self, path):
        buffer = self.textview.get_buffer()

        try:
            with open(path, "r") as f:
                content = f.read()
        except Exception as e:
            buffer.set_text(f"Errore durante la lettura del log:\n" + str(e))
            return

        buffer.set_text(content)


        GLib.idle_add(self._highlight_log_lines, buffer)



    def _highlight_log_lines(self, buffer):
        tag_table = buffer.get_tag_table()


        def ensure_tag(name, color):
            tag = tag_table.lookup(name)
            if not tag:
                tag = Gtk.TextTag.new(name)
                tag.set_property("foreground", color)
                tag_table.add(tag)
            return tag

        tag_found   = ensure_tag("found",   "red")
        tag_error   = ensure_tag("error",   "orange")
        tag_warning = ensure_tag("warning", "goldenrod")
        tag_clean   = ensure_tag("clean",   "green")

        patterns = [
            ("FOUND",   tag_found),
            ("ERROR",   tag_error),
            ("WARNING", tag_warning),
            ("CLEAN",   tag_clean),
            ("OK",      tag_clean),
        ]

        start_iter = buffer.get_start_iter()


        while True:
            line_start = start_iter.copy()
            if not line_start.forward_to_line_end():
                break

            line_end = line_start.copy()
            line_start.set_line_offset(0)

            line_text = buffer.get_text(line_start, line_end, False)

            for keyword, tag in patterns:
                if keyword in line_text:
                    buffer.apply_tag(tag, line_start, line_end)
                    break

            start_iter.forward_line()

        return False

    def _delete_all_logs(self, button):
        if not os.path.exists(LOG_DIR):
            return

        for path in glob.glob(os.path.join(LOG_DIR, "*.log")):
            try:
                os.remove(path)
            except Exception as e:
                print("Error deleting...", path, e)

        self._load_log_list()

        buffer = self.textview.get_buffer()
        buffer.set_text("")

        toast = Adw.Toast(title="All logs deleted")
        self.toast_overlay.add_toast(toast)

    def _confirm_delete_logs(self, button):
        dialog = Adw.MessageDialog(
            transient_for=self,
            heading="Delete all logs?",
            body="This will permanently remove all scan logs.\nThis action cannot be undone."
        )

        dialog.add_response("cancel", "Cancel")
        dialog.add_response("delete", "Delete")
        dialog.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)

        dialog.connect("response", self._on_delete_logs_response)
        dialog.present()

    def _on_delete_logs_response(self, dialog, response):
        if response == "delete":
            self._delete_all_logs(None)
