import subprocess
import threading
from gi.repository import GLib

class Updater:
    def __init__(self, callback=None):
        self.callback = callback

    def run_update(self):
        thread = threading.Thread(target=self._run_freshclam)
        thread.daemon = True
        thread.start()

    def _run_freshclam(self):
        try:
            process = subprocess.Popen(
                ["flatpak-spawn", "--host", "pkexec", "freshclam"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )

            output_lines = []
            for line in process.stdout:
                output_lines.append(line)

            process.wait()
            result = "".join(output_lines)

            if self.callback:
                GLib.idle_add(self.callback, result)

        except Exception as e:
            if self.callback:
                GLib.idle_add(self.callback, f"Error during update: {e}")
