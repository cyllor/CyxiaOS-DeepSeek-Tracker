"""Compare a trusted CyxiaOS checkout and optional ARM64 artifacts with baseline.json."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def expect(actual, expected, name):
    if actual != expected:
        raise ValueError(f"{name}: expected {expected}, got {actual}")


def check_sources(root, baseline):
    for name, digest in baseline["files_sha256"].items():
        expect(sha256(root / name), digest, name)
    lock = json.loads((root / "ports/deepseek-harness/upstream.lock.json").read_bytes())
    for key, value in baseline["upstream"].items():
        expect(lock["upstream"][key], value, key)
    arm = lock["targets"]["aarch64"]
    expect(arm["patched_tree"], baseline["patched_tree"], "patched tree")
    expect(arm["patch_sha256"], baseline["files_sha256"]["ports/deepseek-harness/linux-arm64.patch"],
           "patch pin in upstream.lock.json")
    print(f"PASS {lock['upstream']['version']} | {len(baseline['files_sha256'])} tracked inputs")


def check_inventory(path, pinned):
    report = json.loads(path.read_bytes())
    items = report["inventory"]
    canonical = json.dumps(items, sort_keys=True, separators=(",", ":")).encode()
    expect(len(items), report["entries"], "actual inventory length")
    expect(hashlib.sha256(canonical).hexdigest(), report["inventory_sha256"], "inventory body")
    for key, value in pinned.items():
        expect(report[key], value, f"inventory {key}")
    names = {row["path"] for row in items}
    folded = {name.casefold() for name in names}
    print(f"PASS inventory | {len(names)} paths | {len(names) - len(folded)} case collisions")


def members(path, asar):
    # Both whole-file hashes are checked before parsing the two headers.
    with path.open("rb") as stream:
        length = struct.unpack("<IIII", stream.read(16))[-1]
        return dict(asar.leaves(json.loads(stream.read(length))))


def check_desktop(root, app, pinned):
    # Reuse CyxiaOS's checked Python builder. Never launch the packaged application.
    sys.path.insert(0, str(root))
    from tools import fusion_dsh_asar as asar

    expect(Path(asar.__file__).resolve(), root / "tools/fusion_dsh_asar.py", "ASAR builder")
    original = app.resolve(strict=True) / "resources/app.asar"
    with tempfile.TemporaryDirectory() as scratch:
        staged = asar.build(original, pinned["input_sha256"], Path(scratch) / "app.asar")
        expect(sha256(staged), pinned["output_sha256"], "staged ASAR")
        before, after = members(original, asar), members(staged, asar)
        expect(sorted(before.keys() - after.keys()), [], "removed members")
        expect(sorted(after.keys() - before.keys()), pinned["added"], "added members")
        changed = sorted(name for name in before
                         if before[name]["integrity"]["hash"] != after[name]["integrity"]["hash"])
        expect(changed, pinned["changed"], "modified members")
        repacked = sum(bool(entry.get("unpacked")) and not after[name].get("unpacked")
                       for name, entry in before.items())
        expect(repacked, pinned["repacked"], "repacked members")
        print(f"PASS Desktop Host | {len(changed)} modified | {len(pinned['added'])} added | {repacked} repacked")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cyxiaos", type=Path, help="trusted CyxiaOS source tree")
    parser.add_argument("--archive", type=Path, help="original linux-arm64.tar.gz")
    parser.add_argument("--inventory", type=Path, help="ARM64 payload-check JSON")
    parser.add_argument("--app", type=Path, help="linux-arm64-unpacked for Desktop Host staging only")
    args = parser.parse_args()
    baseline = json.loads(Path(__file__).with_name("baseline.json").read_bytes())
    root = args.cyxiaos.resolve(strict=True)
    check_sources(root, baseline)
    if args.archive:
        expect(sha256(args.archive), baseline["linux_arm64_archive_sha256"], "Linux ARM64 archive")
        print("PASS Linux ARM64 archive")
    if args.inventory:
        check_inventory(args.inventory, baseline["inventory"])
    if args.app:
        check_desktop(root, args.app, baseline["desktop_host"])
    skipped = [item for item in ("archive", "inventory", "app") if not getattr(args, item)]
    print("NOT RUN " + ", ".join(skipped + ["guest execution"]))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, struct.error, ImportError) as error:
        sys.exit(f"REVIEW REQUIRED: {error}")
