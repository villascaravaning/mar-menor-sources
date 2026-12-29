"""Offline preflight for manually supplied Zenodo v4 files, never downloads/extracts."""
import argparse
import hashlib
import json
import stat
import zipfile
from pathlib import Path, PurePosixPath

from scripts.validators.validate_sources import ValidationError, require

MAX_UNCOMPRESSED_BYTES = 500 * 1024 * 1024
MAX_MEMBERS = 10000
NETCDF_SIGNATURES = (b"CDF\x01", b"CDF\x02", b"CDF\x05", b"\x89HDF\r\n\x1a\n")


def file_digest(path, algorithm):
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_file(path, expected):
    require(path.is_file() and not path.is_symlink(), "not a regular local file")
    require(path.stat().st_size == expected["size"], "size mismatch")
    require(file_digest(path, "md5") == expected["md5"], "publisher MD5 mismatch")
    result = {"name": expected["name"], "size": expected["size"],
              "sha256": file_digest(path, "sha256"), "publisher_md5_match": True}
    if not path.name.lower().endswith(".zip"):
        return {**result, "status": "documentation_integrity_passed"}
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        require(0 < len(members) <= MAX_MEMBERS, "invalid archive member count")
        require(sum(m.file_size for m in members) <= MAX_UNCOMPRESSED_BYTES,
                "archive exceeds decompression safety budget")
        names, netcdf = set(), []
        for m in members:
            p = PurePosixPath(m.filename)
            require(not p.is_absolute() and ".." not in p.parts and "\\" not in m.filename
                    and ":" not in m.filename and not stat.S_ISLNK(m.external_attr >> 16),
                    "unsafe archive member")
            require(m.filename not in names, "duplicate archive member name")
            names.add(m.filename)
            require(not m.flag_bits & 1, "encrypted archive member")
            if not m.is_dir() and p.suffix.lower() in {".nc", ".nc4", ".cdf"}:
                with archive.open(m) as f:
                    header = f.read(8)
                require(any(header.startswith(sig) for sig in NETCDF_SIGNATURES),
                        f"unrecognized NetCDF/container signature: {m.filename}")
                netcdf.append(m.filename)
        require(netcdf, "no candidate NetCDF members")
        require(archive.testzip() is None, "ZIP CRC check failed")
    return {**result, "status": "archive_integrity_passed_schema_pending",
            "netcdf_candidates": netcdf, "member_count": len(members),
            "uncompressed_bytes": sum(m.file_size for m in members)}


def inspect_directory(directory, inventory):
    """Missing/failed files remain explicit; integrity alone never approves data."""
    results = []
    for expected in inventory:
        name = expected["name"]
        require(PurePosixPath(name).name == name and "\\" not in name, "unsafe inventory name")
        try:
            path = Path(directory) / name
            if not path.exists():
                results.append({"name": name, "status": "missing"})
            else:
                results.append(inspect_file(path, expected))
        except (ValidationError, OSError, zipfile.BadZipFile, RuntimeError,
                NotImplementedError, ValueError) as error:
            results.append({"name": name, "status": "failed", "error": str(error)})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory with original publisher filenames")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    register = json.loads((root / "data/kilderegister.json").read_text(encoding="utf-8"))
    source = next(s for s in register["sources"] if s["source_id"] == "historical-integrated-24086446")
    results = inspect_directory(args.directory, source["source_file_inventory"])
    print(json.dumps({"version_doi": source["version_doi"], "files": results,
                      "full_data_validation": False}, indent=2))
    return 1 if any(r["status"] in {"missing", "failed"} for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
