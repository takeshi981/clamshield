import subprocess
import os
from gi.repository import Gio
from .whitelist import whitelist_to_args


def run_host(*args):
    return subprocess.run(
        ["flatpak-spawn", "--host", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )


def scan_path(path):
    settings = Gio.Settings.new("dev.takeshi.ClamShield")


    path = os.path.abspath(path)


    wl_args = whitelist_to_args()


    extra_args = []

    # Scan for PUAs / heuristic / dotfiles
    if settings.get_boolean("scan-puas"):
        extra_args.append("--detect-pua=yes")
    if settings.get_boolean("heuristic-scan"):
        extra_args.append("--heuristic-alerts=yes")
    if not settings.get_boolean("scan-dotfiles"):
        extra_args.append('--exclude-dir="^\\."')

    recursive = settings.get_boolean("recursive-scan")
    # ---------------------------------------------------------
    # 1. First try (Clamscan)
    # ---------------------------------------------------------
    if os.path.isfile(path):
        recursive_flag = False
    else:
        recursive_flag = settings.get_boolean("recursive-scan")

    cmd = build_clam_command(
        "clamscan",
        path,
        recursive_flag,
        extra_args,
        wl_args
    )



    clamscan = run_host(*cmd)


    if clamscan.returncode in (0, 1):
        return True, clamscan.stdout + clamscan.stderr

    # ---------------------------------------------------------
    # 2. Fallback: clamdscan
    # ---------------------------------------------------------
    cmd = build_clam_command(
        "clamdscan",
        path,
        recursive_flag,
        extra_args,
        wl_args
    )



    clamdscan = run_host(*cmd)



    if clamdscan.returncode in (0, 1):
        return True, clamdscan.stdout + clamdscan.stderr

def build_clam_command(base, path, recursive, extra_args, wl_args):
    cmd = [base]

    if recursive:
        cmd.append("-r")

    cmd.extend(extra_args)
    cmd.extend(wl_args)
    cmd.append(path)

    return cmd


