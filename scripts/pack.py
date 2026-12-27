"""Packs a plugin into the zip that Claude Code installs, so nobody needs Git to get it.

    python3 scripts/pack.py             update every checksum in the marketplace
    python3 scripts/pack.py <folder>    also write the zips there

A zip only depends on what is in it: no dates, no compression, no order of files on this machine. So the
checksum in the marketplace can be checked against the source, and a release can't differ from it.
"""

import hashlib
import io
import json
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).parent.parent
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
RELEASES = "https://github.com/workingdevshero/plugins/releases/download"


def plugins():
    """The plugins whose code is in this repository."""
    return sorted(folder.name for folder in (ROOT / "plugins").iterdir() if folder.is_dir())


def tag(name):
    manifest = ROOT / "plugins" / name / ".claude-plugin" / "plugin.json"
    return f"{name}-v{json.loads(manifest.read_text(encoding='utf-8'))['version']}"


def pack(name):
    folder = ROOT / "plugins" / name
    files = [path for path in folder.rglob("*") if path.is_file()]
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w", zipfile.ZIP_STORED) as archive:
        for path in sorted(files, key=lambda path: path.relative_to(folder).as_posix()):
            relative = path.relative_to(folder)
            if relative.parts[0] == "tests" or "__pycache__" in relative.parts or path.name == ".DS_Store":
                continue
            entry = zipfile.ZipInfo(relative.as_posix(), (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            # Every file is packed 0644, so the checksum is the same on a Windows checkout, which has no exec bit.
            # A plugin script therefore installs non-executable: start it through its interpreter (python3 x.py), never ./x.
            entry.external_attr = 0o100644 << 16
            data = path.read_bytes()
            # A checkout on Windows can have other line endings. A NUL byte means a binary file, which is left as it is.
            if b"\0" not in data:
                data = data.replace(b"\r\n", b"\n")
            archive.writestr(entry, data)
    return packed.getvalue()


def source(name):
    """Where the marketplace says to get a plugin."""
    return {
        "source": "archive",
        "url": f"{RELEASES}/{tag(name)}/{name}.zip",
        "sha256": hashlib.sha256(pack(name)).hexdigest(),
    }


def marketplace_text():
    """The marketplace as this script writes it. The release stops when the file differs from this."""
    marketplace = json.loads(MARKETPLACE.read_text(encoding="utf-8"))
    entries = {entry["name"]: entry for entry in marketplace["plugins"]}
    for name in plugins():
        entries[name]["source"] = source(name)
    return json.dumps(marketplace, indent="\t", ensure_ascii=False) + "\n"


def main(folder=None):
    text = marketplace_text()
    if folder:
        for name in plugins():
            target = pathlib.Path(folder) / tag(name)
            target.mkdir(parents=True, exist_ok=True)
            (target / f"{name}.zip").write_bytes(pack(name))
    # newline="\n", so a run on Windows does not rewrite the whole file with CRLF.
    MARKETPLACE.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
