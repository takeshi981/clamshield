# whitelist.py
import json
import os
import re

WL_PATH = os.path.expanduser("~/.config/clamgui/whitelist.json")

def load_whitelist():
    if not os.path.exists(WL_PATH):
        return []
    with open(WL_PATH, "r", encoding="utf-8") as f:
        return json.load(f).get("paths", [])

def whitelist_to_args():
    args = []
    for path in load_whitelist():
        if os.path.isdir(path):
            dirname = os.path.basename(path.rstrip("/"))
            args.append(f"--exclude-dir={dirname}")
        else:
            filename = os.path.basename(path)
            args.append(f"--exclude={filename}")
    return args



def load_whitelist():
    if not os.path.exists(WL_PATH):
        return []
    with open(WL_PATH, "r", encoding="utf-8") as f:
        return json.load(f).get("paths", [])

def save_whitelist(paths):
    os.makedirs(os.path.dirname(WL_PATH), exist_ok=True)
    with open(WL_PATH, "w", encoding="utf-8") as f:
        json.dump({"paths": paths}, f, indent=2)

def add_to_whitelist(path):
    paths = load_whitelist()
    if path not in paths:
        paths.append(path)
        save_whitelist(paths)

def remove_from_whitelist(path):
    paths = load_whitelist()
    if path in paths:
        paths.remove(path)
        save_whitelist(paths)


