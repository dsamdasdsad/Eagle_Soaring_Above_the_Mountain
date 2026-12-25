"""Build the nine ALL overrides from a local copy of The Fire Rises."""
import argparse
import base64
import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    "common/bookmarks/TFR_the_fire_rises.txt",
    "history/states/1036-Seattle.txt", "history/states/1134-Des Moines.txt",
    "map/buildings.txt", "map/definition.csv", "map/provinces.bmp",
    "map/railways.txt", "map/strategicregions/198-Midwest.txt", "map/unitstacks.txt",
}


def discover():
    homes = [Path.home() / ".local/share/Steam", Path.home() / "Library/Application Support/Steam"]
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                homes.insert(0, Path(winreg.QueryValueEx(key, "SteamPath")[0]))
        except OSError:
            pass
        homes.append(Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam")
    for home in homes:
        vdf = home / "steamapps/libraryfolders.vdf"
        libraries = [home]
        if vdf.is_file():
            for path in re.findall(r'"path"\s+"([^"]+)"', vdf.read_text("utf-8"), re.I):
                libraries.append(Path(path.replace("\\\\", "\\")))
        for library in libraries:
            candidate = library / "steamapps/workshop/content/394360/3350890356"
            if (candidate / "map/provinces.bmp").is_file():
                return candidate
    raise ValueError("请在命令末尾指定已安装的 TFR 文件夹。")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def patch(data, spec, name):
    if digest(data) != spec["source"]:
        raise ValueError(f"TFR 版本或内容不符，未覆盖文件。请核对 {name}")
    cursor = 0
    result = bytearray()
    for start, size, content in spec["edits"]:
        if not (cursor <= start <= start + size <= len(data)):
            raise ValueError(f"改动位置错误 {name}")
        result.extend(memoryview(data)[cursor:start])
        if spec["encoding"] == "base64":
            result.extend(base64.b64decode(content, validate=True))
        else:
            result.extend(content.encode("utf-8"))
        cursor = start + size
    result.extend(memoryview(data)[cursor:])
    if digest(result) != spec["target"]:
        raise ValueError(f"生成结果校验失败 {name}")
    return result


def prepare(tfr, check):
    manifest = json.loads((ROOT / "tools/tfr-changes.json").read_text("utf-8"))
    if set(manifest) != FILES:
        raise ValueError("改动清单与应生成的文件不一致。")
    if tfr:
        tfr = tfr.resolve(strict=True)
        if ROOT == tfr or ROOT in tfr.parents or tfr in ROOT.parents:
            raise ValueError("请将 ALL 和 TFR 分别放在独立目录。")
    pending = {}
    for name, spec in manifest.items():
        dest = ROOT / name
        if dest.resolve() != dest or dest.is_symlink():
            raise ValueError(f"请检查符号链接 {name}")
        if dest.exists():
            if digest(dest.read_bytes()) != spec["target"]:
                raise ValueError(f"文件已有其他修改，请先单独备份并移开 {name}")
        elif check:
            raise ValueError(f"文件缺失，请先生成 {name}")
        else:
            pending[dest] = patch((tfr / name).read_bytes(), spec, name)
    for dest, data in pending.items():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as stream:
            stream.write(data)
        if digest(dest.read_bytes()) != manifest[dest.relative_to(ROOT).as_posix()]["target"]:
            raise OSError(f"写入后校验失败 {dest}")
    print(f"ALL 已校验 {len(FILES)} 个覆盖文件，本次生成 {len(pending)} 个。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tfr", nargs="?", type=Path, help="已安装的 TFR 根目录")
    parser.add_argument("--check", action="store_true", help="只校验本地生成结果")
    args = parser.parse_args()
    try:
        prepare(None if args.check else (args.tfr or discover()), args.check)
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"ALL  {error}\n")
