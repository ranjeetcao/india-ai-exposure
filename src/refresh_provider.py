"""Refresh one provider: python src/refresh_provider.py openai|google.

Raw downloads live in ignored data/providers/<provider>; validated India rows and
provenance live in output/providers/<provider>. New providers need only a module
in providers/ following the existing definitions. No combined provider score.
"""
import argparse
import gzip
import hashlib
import importlib
import io
import json
from pathlib import Path
import re
import tempfile
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import zipfile

import pandas as pd


def parse(body, provider):
    if body.startswith(b'\x1f\x8b'):
        body = gzip.decompress(body)
    if provider.MEMBER:
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            body = archive.read(provider.MEMBER)
    table = pd.read_csv(io.BytesIO(body), dtype=str)
    missing = provider.REQUIRED - set(table.columns)
    if missing:
        raise ValueError(f'Missing source columns: {sorted(missing)}')
    india = table[table[provider.COUNTRY_COLUMN] == 'IN'].copy()
    if india.empty:
        raise ValueError('Source contains no India rows')
    if india[provider.KEYS].isna().any().any() or india.duplicated(provider.KEYS).any():
        raise ValueError('Missing or duplicate India keys')
    values = pd.to_numeric(india[provider.VALUE], errors='raise')
    if not values.between(0, provider.MAX_VALUE).all():
        raise ValueError('Invalid usage shares')
    return india.sort_values(provider.KEYS).reset_index(drop=True)


def atomic_write(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
        f.write(body)
    temporary.replace(path)


def refresh(name, root=Path('.'), source_file=None):
    if not re.fullmatch('[a-z][a-z0-9_]*', name):
        raise ValueError('Invalid provider name')
    provider = importlib.import_module(f'providers.{name}')
    if source_file:
        body = Path(source_file).read_bytes()
    else:
        with urlopen(Request(provider.URL, headers={'User-Agent': 'india-ai-exposure/1.0'}), timeout=60) as r:
            body = r.read()
    india = parse(body, provider)  # Validate before modifying any published output.
    csv = india.to_csv(index=False).encode()
    metadata = dict(provider.METADATA, provider=name, country='IN',
                    retrieved_at=datetime.now(timezone.utc).isoformat(),
                    source_url=provider.URL, archive_member=provider.MEMBER,
                    source_sha256=hashlib.sha256(body).hexdigest(),
                    output_sha256=hashlib.sha256(csv).hexdigest(), rows=len(india),
                    input_mode='local-file' if source_file else 'download')
    atomic_write(root / 'data' / 'providers' / name / 'source.bin', body)
    out = root / 'output' / 'providers' / name
    atomic_write(out / 'india_usage.csv', csv)
    atomic_write(out / 'manifest.json', (json.dumps(metadata, indent=2) + '\n').encode())
    print(f'{name}: {len(india)} India rows -> {out}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('provider')
    parser.add_argument('--source-file', help='Use a previously downloaded official source file')
    args = parser.parse_args()
    refresh(args.provider, source_file=args.source_file)
