import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw
import os


class InfectedSummaryWindow(Adw.ApplicationWindow):
    __gtype_name__ = "InfectedSummaryWindow"

    def __init__(self, application, infected_files, on_quarantine, on_delete, on_close_callback, parent_window):
        super().__init__(application=application)

        self.set_default_size(600, 400)
        self.parent_window = parent_window
        # Backend callbacks
        self.on_quarantine = on_quarantine
        self.on_delete = on_delete
        self.on_close_callback = on_close_callback

        # Internal state
        self.infected_files = list(dict.fromkeys(infected_files))

        # Header
        header = Adw.HeaderBar()
        header.set_title_widget(Gtk.Label(label="Infected Files Detected"))

        # Layout
        toolbar = Adw.ToolbarView()
        self.set_content(toolbar)
        toolbar.add_top_bar(header)

        vbox = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=12,
            margin_bottom=12,
            margin_start=12,
            margin_end=12
        )
        toolbar.set_content(vbox)

        self.listbox = Gtk.ListBox()
        vbox.append(self.listbox)

        actions = Gtk.Box(spacing=12)
        vbox.append(actions)

        btn_quar_all = Gtk.Button(label="Quarantine All")
        btn_quar_all.connect("clicked", self._quarantine_all)

        btn_del_all = Gtk.Button(label="Delete All")
        btn_del_all.connect("clicked", self._delete_all)

        actions.append(btn_quar_all)
        actions.append(btn_del_all)

        self.refresh()

    # ---------------------------------------------------------
    # UI REFRESH
    # ---------------------------------------------------------

    def refresh(self):
        if not self.infected_files:
            self.close()
            return


        child = self.listbox.get_first_child()
        while child is not None:
            next_child = child.get_next_sibling()
            self.listbox.remove(child)
            child = next_child

        for path, virus in self.infected_files:
            row = Adw.ActionRow(
                title=os.path.basename(path),
                subtitle=f"{virus}  {path}",
            )

            btn_quar = Gtk.Button(label="Quarantine")
            btn_quar.connect("clicked", self._ask_quarantine_wrapper, path, virus)

            btn_del = Gtk.Button(label="Delete")
            btn_del.connect("clicked", self._ask_delete_wrapper, path)

            box = Gtk.Box(spacing=6)
            box.append(btn_quar)
            box.append(btn_del)

            row.add_suffix(box)
            self.listbox.append(row)

        self.listbox.show()


    # ---------------------------------------------------------
    # CALLBACKS
    # ---------------------------------------------------------

    def _quarantine_single(self, button, path, virus):
        self.on_quarantine(path, virus)
        self._remove_from_list(path)
        self.refresh()

    def _delete_single(self, button, path):
        self.on_delete(path)
        self._remove_from_list(path)
        self.refresh()
    def _quarantine_all(self, button):
        for path, virus in list(self.infected_files):
            self.on_quarantine(path, virus)
        self.infected_files.clear()
        self.refresh()

    def _delete_all(self, button):
        for path, _ in list(self.infected_files):
            self.on_delete(path)
        self.infected_files.clear()
        self.refresh()
    def _ask_quarantine_wrapper(self, button, path, virus):
        self.parent_window.ask_quarantine(self, path, virus, self)

    def _ask_delete_wrapper(self, button, path):
        self.parent_window.ask_delete(self, path, self)
    # ---------------------------------------------------------
    # INTERNAL HELPERS
    # ---------------------------------------------------------

    def _remove_from_list(self, path):

        self.infected_files = [(p, v) for (p, v) in self.infected_files if p != path]
        self.refresh()

    def close(self):
        super().close()
        if self.on_close_callback:
            self.on_close_callback()
