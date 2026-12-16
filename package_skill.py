"""Generate the data manifest and identical five-file downloads for each catalogue release."""

from io import BytesIO
import json
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from bioskills import FILES, hashes, requirements, snapshot


def sync_downloads(root, write=False):
    files = {name: (root / name).read_bytes().decode() for name in FILES}
    snapshot(files)
    manifest = json.dumps({"version": 1, "sha256": hashes(files)}, indent=2) + "\n"
    if write:
        (root / "manifest.json").write_bytes(manifest.encode())
    requirements((root / "manifest.json").read_bytes() == manifest.encode(),
                 "outdated manifest; run sync-readme")
    names = ["SKILL.md", "bioskills.py", *FILES]
    if write:
        buffer = BytesIO()
        with ZipFile(buffer, "w") as archive:
            for name in names:
                item = ZipInfo("bioskills/" + name)
                item.external_attr = 0o100644 << 16
                archive.writestr(item, (root / name).read_bytes(), compress_type=ZIP_DEFLATED)
        for suffix in ("zip", "skill"):
            (root / ("bioskills." + suffix)).write_bytes(buffer.getvalue())
    raw = (root / "bioskills.zip").read_bytes()
    requirements(raw == (root / "bioskills.skill").read_bytes(), "downloads differ")
    with ZipFile(BytesIO(raw)) as archive:
        requirements(archive.namelist() == ["bioskills/" + name for name in names],
                     "unexpected package contents")
        for name in names:
            requirements(archive.read("bioskills/" + name) == (root / name).read_bytes(),
                         "outdated package; run sync-readme")
