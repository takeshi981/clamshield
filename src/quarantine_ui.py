import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GObject", "2.0")

from gi.repository import Gtk, Adw, Gio, GdkPixbuf, GObject

import os
import datetime
from .quarantine import list_quarantined, restore_file, delete_file

class QuarantineItem(GObject.GObject):
    path = GObject.Property(type=str)
    filename = GObject.Property(type=str)
    virus = GObject.Property(type=str)
    timestamp = GObject.Property(type=float)
    metadata = GObject.Property(type=object)

    def __init__(self, path, filename, virus, timestamp, metadata):
        super().__init__()
        self.path = path
        self.filename = filename
        self.virus = virus
        self.timestamp = timestamp
        self.metadata = metadata


class QuarantineWindow(Adw.ApplicationWindow):
    def __init__(self, parent):
        super().__init__(transient_for=parent)

        self.set_default_size(800, 500)
        toolbar_view = Adw.ToolbarView()
        self.set_content(toolbar_view)



        header = Adw.HeaderBar()

        title = Gtk.Label(label="Quarantine")

        header.set_title_widget(title)
        toolbar_view.add_top_bar(header)
        # Modello dati
        self.store = Gio.ListStore.new(QuarantineItem)

        for quarantined_path, metadata in list_quarantined():
            item = QuarantineItem(
                path=quarantined_path,
                filename=metadata.get("filename", os.path.basename(quarantined_path)),
                virus=metadata.get("virus", "Unknown"),
                timestamp=metadata.get("timestamp", 0.0),
                metadata=metadata
            )

            self.store.append(item)



        # Factory per le celle
        factory = Gtk.SignalListItemFactory()

        # Scroll
        scroller = Gtk.ScrolledWindow()
        scroller.set_child(self._build_columnview())

        toolbar_view.set_content(scroller)

    def _build_columnview(self):
        columnview = Gtk.ColumnView(model=Gtk.NoSelection(model=self.store))

        # Colonna icona
        col_icon = Gtk.ColumnViewColumn(
            title="",
            factory=self._icon_factory(),
            resizable=False,
            fixed_width=40
        )
        columnview.append_column(col_icon)

        # Colonna nome file
        col_name = Gtk.ColumnViewColumn(
            title="File",
            factory=self._text_factory("filename"),
            resizable=True,
            fixed_width=300
        )
        columnview.append_column(col_name)

        # Colonna virus
        col_virus = Gtk.ColumnViewColumn(
            title="Virus",
            factory=self._text_factory("virus"),
            resizable=True,
            fixed_width=150
        )
        columnview.append_column(col_virus)

        # Colonna data
        col_date = Gtk.ColumnViewColumn(
            title="Data",
            factory=self._date_factory(),
            resizable=True
        )
        columnview.append_column(col_date)

        # Colonna azioni
        col_actions = Gtk.ColumnViewColumn(
            title="Actions",
            factory=self._actions_factory(),
            resizable=False
        )
        columnview.append_column(col_actions)

        return columnview









    # ------------------------------
    # FACTORY: Icona file
    # ------------------------------
    def _icon_factory(self):
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._setup_icon)
        factory.connect("bind", self._bind_icon)
        return factory

    def _setup_icon(self, factory, list_item):
        image = Gtk.Image()
        image.set_pixel_size(24)
        list_item.set_child(image)

    def _bind_icon(self, factory, list_item):
        item = list_item.get_item()
        image = list_item.get_child()
        image.set_from_file("/app/share/clamshield/icons/document.png")




    # ------------------------------
    # FACTORY: Testo generico
    # ------------------------------
    def _text_factory(self, key):
        factory = Gtk.SignalListItemFactory()

        def setup(factory, list_item):
            label = Gtk.Label(xalign=0)
            list_item.set_child(label)

        def bind(factory, list_item):
            label = list_item.get_child()
            if label is None:
                # fallback di sicurezza
                label = Gtk.Label(xalign=0)
                list_item.set_child(label)

            item = list_item.get_item()
            value = getattr(item, key, "") or ""
            label.set_text(str(value))




        factory.connect("setup", setup)
        factory.connect("bind", bind)
        return factory


    # ------------------------------
    # FACTORY: Data formattata
    # ------------------------------
    def _date_factory(self):
        factory = Gtk.SignalListItemFactory()


        def setup(factory, list_item):
            label = Gtk.Label(xalign=0)
        # opzionale: ellissi se la colonna è stretta
        # label.set_ellipsize(Pango.EllipsizeMode.END)
            list_item.set_child(label)

        def bind(factory, list_item):
            item = list_item.get_item()
            label = list_item.get_child()

            try:
                ts = float(item.timestamp or 0)
                dt = datetime.datetime.fromtimestamp(ts)
                label.set_text(dt.strftime("%d/%m/%Y %H:%M"))
            except Exception:
                label.set_text("")








        factory.connect("setup", setup)
        factory.connect("bind", bind)
        return factory

    def _bind_date(self, factory, list_item):
        item = list_item.get_item()
        label = list_item.get_child()
        ts = item.timestamp or 0
        dt = datetime.datetime.fromtimestamp(ts)
        label.set_text(dt.strftime("%d/%m/%Y %H:%M"))

    # ------------------------------
    # FACTORY: Pulsanti Restore/Delete
    # ------------------------------
    def _actions_factory(self):
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._setup_actions)
        factory.connect("bind", self._bind_actions)
        return factory

    def _setup_actions(self, factory, list_item):
        box = Gtk.Box(spacing=6)

        restore_btn = Gtk.Button(icon_name="view-refresh-symbolic")
        restore_btn.add_css_class("flat")
        restore_btn.set_size_request(24, 24)
        restore_btn.connect("clicked", self._on_restore)
        restore_btn.item = None
        delete_btn = Gtk.Button(icon_name="user-trash-symbolic")
        delete_btn.add_css_class("destructive-action")
        delete_btn.set_size_request(24, 24)
        delete_btn.connect("clicked", self._on_delete)
        delete_btn.item = None
        box.append(restore_btn)
        box.append(delete_btn)

        list_item.set_child(box)

    def _bind_actions(self, factory, list_item):
        item = list_item.get_item()
        box = list_item.get_child()

        restore_btn = box.get_first_child()
        delete_btn = restore_btn.get_next_sibling()

        restore_btn.item = item
        delete_btn.item = item

    def _on_restore(self, button):
        item = button.item
        dialog = Adw.MessageDialog(
            transient_for=self,
            modal=True,
            heading="Restore file?",
            body=f"Would you like to restore file :\n<b>{item.filename}</b>?",

        )

        dialog.set_body_use_markup(True)
        dialog.set_heading_use_markup(True)



        dialog.add_response("cancel", "Cancel")
        dialog.add_response("restore", "Restore")
        dialog.set_response_appearance("restore", Adw.ResponseAppearance.SUGGESTED)

        dialog.connect("response", lambda d, r: self._confirm_restore(r, button, item))
        dialog.present()

    def _confirm_restore(self, response, button, item):
        if response == "restore":
            restore_file(item.path, item.metadata)
            button.set_sensitive(False)


    def _on_delete(self, button):
        item = button.item
        dialog = Adw.MessageDialog(
            transient_for=self,
            modal=True,
            heading="Delete file?",
            body=f"File <b>{item.filename}</b> will be permanently deleted.\n"
                 "This action can't be canceled.",

        )
        dialog.set_body_use_markup(True)
        dialog.set_heading_use_markup(True)



        dialog.add_response("cancel", "Cancel")
        dialog.add_response("delete", "Delete")
        dialog.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)

        dialog.connect("response", lambda d, r: self._confirm_delete(r, button, item))
        dialog.present()

    def _confirm_delete(self, response, button, item):
        if response == "delete":
            delete_file(item.path)
            button.set_sensitive(False)

