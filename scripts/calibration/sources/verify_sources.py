"""Verify the bundled calibration sources without external dependencies.

Author: Ahmany Dan-Baibe Sébastien
Run from any working directory: paths are resolved relative to this script.
"""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json


def main():
    folder = Path(__file__).resolve().parent
    record = json.loads((folder / 'provenance.json').read_text())
    for name, expected in record['files'].items():
        path = folder / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected['sha256'] or path.stat().st_size != expected['bytes']:
            raise ValueError(f'Source integrity mismatch: {name}')
    with ZipFile(folder / 'original_sources.zip') as archive:
        expected_names = {row['document'] for row in record['archive_members']}
        if set(archive.namelist()) != expected_names:
            raise ValueError('Archive member inventory differs from the recorded snapshot.')
        for row in record['archive_members']:
            data = archive.read(row['document'])
            if len(data) != row['bytes'] or hashlib.sha256(data).hexdigest() != row['sha256']:
                raise ValueError(f'Archive integrity mismatch: {row["document"]}')
    print(f'Verified {len(record["files"])} source files and {len(expected_names)} archive members.')


if __name__ == '__main__':
    main()
