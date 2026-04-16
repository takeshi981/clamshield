# whitelist_ui.py
from gi.repository import Gtk, Adw, Gio
from .whitelist import load_whitelist, add_to_whitelist, remove_from_whitelist

def get_real_path(gfile: Gio.File):

    try:
        info = gfile.query_info(
            "metadata::xdg-document-portal.orig-path",
            Gio.FileQueryInfoFlags.NONE,
            None
        )
        orig_path = info.get_attribute_string("metadata::xdg-document-portal.orig-path")
        if orig_path:
            return orig_path
    except Exception:
        pass


    uri = gfile.get_uri()
    real_file = Gio.File.new_for_uri(uri)
    path = real_file.get_path()
    if path:
        return path


    return gfile.get_path()



class WhitelistWindow(Adw.Window):
    def __init__(self, parent=None):
        super().__init__(transient_for=parent, modal=False)
        self.set_title("Whitelist")
        self.set_default_size(450, 350)

        self._build_ui()
        self.refresh_list()

    def _build_ui(self):
        # ToolbarView
        toolbar_view = Adw.ToolbarView()
        self.set_content(toolbar_view)

        # HeaderBar
        header = Adw.HeaderBar()
        header.set_title_widget(Gtk.Label(label="Esclusioni"))

        self.add_button = Gtk.Button.new_from_icon_name("list-add-symbolic")
        self.remove_button = Gtk.Button.new_from_icon_name("list-remove-symbolic")

        header.pack_end(self.remove_button)
        header.pack_end(self.add_button)

        toolbar_view.add_top_bar(header)

        # ListBox inside ScrolledWindow
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        toolbar_view.set_content(scrolled)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        scrolled.set_child(self.listbox)

        # Signals
        self.add_button.connect("clicked", self.on_add_clicked)
        self.remove_button.connect("clicked", self.on_remove_clicked)

    def refresh_list(self):

        row = self.listbox.get_first_child()
        while row is not None:
            next_row = row.get_next_sibling()
            self.listbox.remove(row)
            row = next_row

        for path in load_whitelist():
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=path, xalign=0)
            row.set_child(label)
            self.listbox.append(row)

        self.listbox.show()

    def on_add_clicked(self, btn):
        dialog = Gtk.FileChooserDialog(
            title="Aggiungi alla whitelist",
            action=Gtk.FileChooserAction.SELECT_FOLDER,
            transient_for=self,
            modal=True
        )

        dialog.add_button("_Annulla", Gtk.ResponseType.CANCEL)
        dialog.add_button("_Seleziona", Gtk.ResponseType.ACCEPT)


        dialog.connect("response", self.on_add_response)
        dialog.show()

    def on_remove_clicked(self, btn):
        row = self.listbox.get_selected_row()
        if not row:
            return

        label = row.get_child()
        path = label.get_label()

        remove_from_whitelist(path)
        self.refresh_list()




    def on_add_response(self, dialog, response):
        if response == Gtk.ResponseType.ACCEPT:
            gfile = dialog.get_file()
            if gfile:
                path = get_real_path(gfile)
                add_to_whitelist(path)
                self.refresh_list()

        dialog.destroy()







