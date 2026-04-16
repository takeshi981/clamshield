import os
import shutil
import json
import time

QUARANTINE_DIR = os.path.expanduser("~/.local/share/clamshield/quarantine")


def ensure_quarantine_dir():
    os.makedirs(QUARANTINE_DIR, exist_ok=True)


def quarantine_file(path, virus):

    ensure_quarantine_dir()

    filename = os.path.basename(path)
    quarantined_path = os.path.join(QUARANTINE_DIR, filename + ".quar")
    shutil.move(path, quarantined_path)

    metadata = {
        "original_path": path,
        "virus": virus,
        "timestamp": time.time()
    }

    meta_path = quarantined_path + ".json"
    with open(meta_path, "w") as f:
        json.dump(metadata, f)

    return quarantined_path, meta_path


def list_quarantined():

    ensure_quarantine_dir()

    items = []
    for file in os.listdir(QUARANTINE_DIR):
        if file.endswith(".quar"):
            quarantined_path = os.path.join(QUARANTINE_DIR, file)
            meta_path = quarantined_path + ".json"

            if os.path.exists(meta_path):
                with open(meta_path) as f:
                    metadata = json.load(f)
            else:
                metadata = {}

            items.append((quarantined_path, metadata))

    return items


def restore_file(quarantined_path, metadata):

    original = metadata.get("original_path")
    if not original:
        raise ValueError("Missing metadata: original_path")

    shutil.move(quarantined_path, original)

    meta_path = quarantined_path + ".json"
    if os.path.exists(meta_path):
        os.remove(meta_path)


def delete_file(quarantined_path):

    os.remove(quarantined_path)

    meta_path = quarantined_path + ".json"
    if os.path.exists(meta_path):
        os.remove(meta_path)

