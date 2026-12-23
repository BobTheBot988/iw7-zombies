#!/usr/bin/env python3
"""Audit or install missing Infinite Warfare assets from Steam depots."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def safe_path(root, relative):
    if not re.fullmatch(r'(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+[.](?:ff|sabs|sabl)', relative):
        raise ValueError(f'Invalid asset path: {relative!r}')
    target = root / relative
    if not target.resolve().is_relative_to(root):
        raise ValueError(f'Path escapes directory: {relative}')
    return target


def valid(path, asset):
    return path.is_file() and path.stat().st_size == asset['size'] and digest(path) == asset['sha256'].lower()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game_dir', type=Path, help='Directory containing iw7_ship.exe')
    parser.add_argument('--install', action='store_true', help='Fetch missing files from Steam')
    parser.add_argument('--downloader', default='DepotDownloader')
    parser.add_argument('--fastfiles-only', action='store_true', help='Skip audio banks')
    args = parser.parse_args()
    try:
        root = args.game_dir.resolve(strict=True)
        if not root.is_dir() or not (root / 'iw7_ship.exe').is_file():
            raise ValueError('GAME_DIR must contain iw7_ship.exe')
        assets = json.loads((Path(__file__).resolve().parent / 'assets.json').read_text(encoding='utf-8'))
        if not isinstance(assets, list) or not assets:
            raise ValueError('assets.json must contain a list')
        seen = set()
        selected = []
        for a in assets:
            if not (
                isinstance(a, dict)
                and isinstance(a.get('path'), str)
                and type(a.get('depot')) is int
                and a['depot'] in (394621, 537473)
                and type(a.get('size')) is int and a['size'] > 0
                and isinstance(a.get('sha256'), str)
                and re.fullmatch('[a-fA-F0-9]{64}', a['sha256'])
            ):
                raise ValueError('Invalid asset entry')
            safe_path(root, a['path'])
            if a['path'].casefold() in seen:
                raise ValueError(f"Duplicate path: {a['path']}")
            seen.add(a['path'].casefold())
            if not args.fastfiles_only or a['path'].lower().endswith('.ff'):
                selected.append(a)
        missing, conflicts = [], []
        for a in selected:
            p = safe_path(root, a['path'])
            if not p.exists() and not p.is_symlink():
                missing.append(a)
                print('Missing:', a['path'])
            elif not valid(p, a):
                conflicts.append(a)
                print('Conflict:', a['path'])
        if conflicts:
            print('Conflicts must be resolved manually.', file=sys.stderr)
            return 2
        if not missing:
            print('All selected assets are complete.')
            return 0
        total = sum(a['size'] for a in missing)
        print(f'{len(missing)} missing files, {total / 2**20:.1f} MiB on disk.')
        if not args.install:
            return 1
        with tempfile.TemporaryDirectory(prefix='iw7-assets-') as temp:
            stage = Path(temp).resolve() / 'stage'
            stage.mkdir()
            filelist = Path(temp).resolve() / 'filelist.txt'
            filelist.write_text(''.join(a['path'] + '\n' for a in missing), encoding='utf-8')
            depots = sorted({a['depot'] for a in missing})
            cmd = [
                args.downloader, '-app', '292730', '-depot', *map(str, depots),
                '-filelist', str(filelist), '-dir', str(stage), '-qr',
            ]
            subprocess.run(cmd, check=True)
            for a in missing:
                p = safe_path(stage, a['path'])
                if not valid(p, a):
                    raise ValueError(f"Downloaded asset failed verification: {a['path']}")
            for a in missing:
                dest = safe_path(root, a['path'])
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest = safe_path(root, a['path'])
                with safe_path(stage, a['path']).open('rb') as source:
                    target = dest.open('xb')
                    try:
                        with target:
                            shutil.copyfileobj(source, target, 1024 * 1024)
                        if not valid(dest, a):
                            raise ValueError(f'Copy verification failed: {dest}')
                    except BaseException:
                        dest.unlink(missing_ok=True)
                        raise
                print('Installed:', a['path'])
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f'Error: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
