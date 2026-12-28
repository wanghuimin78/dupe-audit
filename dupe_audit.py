"""Read-only duplicate candidate report."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def signature(s):
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns


def digest(path, before):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for phase in ('before', 'after'):
            if signature(os.fstat(stream.fileno())) != signature(before):
                raise OSError('file changed ' + phase + ' hashing')
            if phase == 'before':
                while block := stream.read(1024 * 1024):
                    h.update(block)
    return h.hexdigest()


def audit(root, *, inputs_only=False):
    report = dict(root=str(root), groups=[], errors=[], skipped=[], hardlinks=[])
    if inputs_only:
        report['input_paths'] = 0
    sizes = defaultdict(list)
    seen = {}
    pending = [root]

    def error(path, exc):
        report['errors'].append(dict(path=str(path), reason=str(exc)))

    while pending:
        path = pending.pop()
        try:
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 1024:
                report['skipped'].append(dict(path=str(path), reason='link/reparse'))
                continue
            if stat.S_ISDIR(info.st_mode):
                pending.extend(sorted(path.iterdir(), reverse=True))
            elif path == root:
                raise NotADirectoryError(str(path))
            elif not stat.S_ISREG(info.st_mode):
                report['skipped'].append(dict(path=str(path), reason='special'))
            else:
                if inputs_only:
                    if path.suffix != '.in':
                        continue
                    report['input_paths'] += 1
                identity = info.st_dev, info.st_ino
                if not info.st_ino:
                    raise OSError('file identity unavailable')
                if identity in seen:
                    report['hardlinks'].append(dict(alias=str(path), first=seen[identity]))
                    continue
                seen[identity] = str(path)
                sizes[info.st_size].append((path, info))
        except OSError as exc:
            error(path, exc)

    for size, entries in sorted(sizes.items()):
        if len(entries) < 2:
            continue
        hashes = defaultdict(list)
        for path, info in entries:
            try:
                hashes[digest(path, info)].append(str(path))
            except OSError as exc:
                error(path, exc)
        for sha, files in hashes.items():
            if len(files) > 1:
                report['groups'].append(dict(bytes=size, sha256=sha, files=files))
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('--inputs-only', action='store_true',
                        help='only compare OI input files with a lowercase .in extension')
    parser.add_argument('--fail-on-duplicates', action='store_true',
                        help='exit with code 3 if duplicate groups are found')
    args = parser.parse_args()
    report = audit(args.directory, inputs_only=args.inputs_only)
    print(json.dumps(report, indent=2))
    if report['errors']:
        return 1
    if args.fail_on_duplicates and report['groups']:
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
