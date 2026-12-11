"""Refresh one provider's extract: python -I src/refresh_provider.py anthropic|openai|google|onet.

Raw downloads live in ignored data/providers/<provider>; the validated extract and its
provenance live in output/providers/<provider>. A provider is one module in providers/:

  URL             where the source file is downloaded from
  MEMBER          file to read inside a ZIP source, or None
  REQUIRED        columns the source must have
  KEYS            columns that identify a row; must be filled in and unique
  METADATA        what the manifest says about the dataset: units, period, licence, limits
  COUNTRY_COLUMN  optional: keep only rows where this column is COUNTRY_VALUE (default 'IN')
  ROWS            optional: keep only rows matching one of these {column: [allowed values]} rules
  VALUE           optional: numeric column that must lie between 0 and MAX_VALUE
  SEPARATOR       optional: column separator, default ','
  OUTPUT          optional: name of the extract, default 'india_usage.csv'

No combined provider score is computed here or anywhere else.
"""
import argparse
import gzip
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import Request, urlopen
import zipfile

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # so `providers` imports under python -I
ROOT = Path(__file__).resolve().parent.parent
CHUNK_ROWS = 200_000   # the largest source is over two million rows; read it in pieces


def wanted(table, provider):
    """The rows of one piece of the source that belong in the extract."""
    country_column = getattr(provider, 'COUNTRY_COLUMN', None)
    if country_column:
        table = table[table[country_column] == getattr(provider, 'COUNTRY_VALUE', 'IN')]
    rules = getattr(provider, 'ROWS', None)
    if rules:
        keep = pd.Series(False, index=table.index)
        for rule in rules:
            match = pd.Series(True, index=table.index)
            for column, allowed in rule.items():
                match &= table[column].isin(allowed)
            keep |= match
        table = table[keep]
    return table


def parse(body, provider):
    if body.startswith(b'\x1f\x8b'):
        body = gzip.decompress(body)
    if provider.MEMBER:
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            body = archive.read(provider.MEMBER)
    # keep_default_na=False: a cell that says NA, None or null is data, not a missing value.
    options = {'dtype': str, 'keep_default_na': False, 'sep': getattr(provider, 'SEPARATOR', ',')}
    columns = pd.read_csv(io.BytesIO(body), nrows=0, **options).columns
    missing = provider.REQUIRED - set(columns)
    if missing:
        raise ValueError(f'Missing source columns: {sorted(missing)}')
    pieces = [wanted(piece, provider) for piece in pd.read_csv(io.BytesIO(body), chunksize=CHUNK_ROWS, **options)]
    rows = pd.concat(pieces) if pieces else pd.DataFrame(columns=columns)
    if rows.empty:
        raise ValueError('Source contains no matching rows')
    if (rows[provider.KEYS] == '').any().any() or rows.duplicated(provider.KEYS).any():
        raise ValueError('Missing or duplicate keys')
    value = getattr(provider, 'VALUE', None)
    if value:
        values = pd.to_numeric(rows[value], errors='raise')
        if not values.between(0, provider.MAX_VALUE).all():
            raise ValueError(f'{value} outside 0 to {provider.MAX_VALUE}')
    return rows.sort_values(provider.KEYS).reset_index(drop=True)


def atomic_write(files):
    """Stage writes and roll back replacements if publication raises.

    Each rename is atomic, but the group is not crash-atomic. Keep backups until
    all replacements succeed; retain them for manual recovery if rollback fails.
    """
    staged = []
    backups = {}
    replaced = []
    recovery = []
    try:
        for path, body in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                staged.append((Path(f.name), path))
                f.write(body)
            os.chmod(f.name, 0o644)   # temporary files are private by default; published files are not
            backups[path] = None
            if path.exists():
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as backup:
                    backups[path] = Path(backup.name)
                shutil.copy2(path, backups[path])
        for temporary, path in staged:
            temporary.replace(path)
            replaced.append(path)
    except BaseException:
        for path in reversed(replaced):
            backup = backups[path]
            try:
                if backup is None:
                    path.unlink()
                else:
                    backup.replace(path)
            except OSError:
                recovery.append(f'{path} (backup: {backup})')
        if recovery:
            raise OSError('Write failed and rollback was incomplete; recover: ' + '; '.join(recovery))
        raise
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)
        if not recovery:
            for backup in backups.values():
                if backup is not None:
                    backup.unlink(missing_ok=True)


def load(name):
    if not re.fullmatch('[a-z][a-z0-9_]*', name):
        raise ValueError('Invalid provider name')
    try:
        return importlib.import_module(f'providers.{name}')
    except ModuleNotFoundError:
        here = Path(__file__).resolve().parent / 'providers'
        known = sorted(p.stem for p in here.glob('*.py') if p.stem != '__init__')
        raise ValueError(f'Unknown provider {name!r}. Available: {", ".join(known)}') from None


def refresh(name, root=ROOT, source_file=None):
    provider = load(name)
    if source_file:
        body = Path(source_file).read_bytes()
    else:
        with urlopen(Request(provider.URL, headers={'User-Agent': 'india-ai-exposure/1.0'}), timeout=300) as r:
            body = r.read()
    rows = parse(body, provider)  # Validate before modifying any published output.
    csv = rows.to_csv(index=False).encode()
    output = getattr(provider, 'OUTPUT', 'india_usage.csv')
    now = datetime.now(timezone.utc).isoformat()
    metadata = dict(provider.METADATA, provider=name)
    if getattr(provider, 'COUNTRY_COLUMN', None):
        metadata['country'] = getattr(provider, 'COUNTRY_VALUE', 'IN')
    # A local file was downloaded at some earlier time this script cannot know, so it records
    # when the extract was rebuilt, and source_url is where the file is expected to come from.
    metadata.update({'rebuilt_at' if source_file else 'retrieved_at': now,
                     'source_url': provider.URL, 'archive_member': provider.MEMBER,
                     'source_sha256': hashlib.sha256(body).hexdigest(),
                     'output_file': output, 'output_sha256': hashlib.sha256(csv).hexdigest(),
                     'rows': len(rows), 'input_mode': 'local-file' if source_file else 'download'})

    out = root / 'output' / 'providers' / name
    manifest = out / 'manifest.json'
    if manifest.exists() and json.loads(manifest.read_text()).get('source_sha256') != metadata['source_sha256']:
        print(f'{name}: the source file has changed since the last refresh. Check that the dataset name, '
              f'version and period in src/providers/{name}.py still describe it.', file=sys.stderr)
    atomic_write({out / output: csv, manifest: (json.dumps(metadata, indent=2) + '\n').encode(),
                  root / 'data' / 'providers' / name / 'source.bin': body})
    print(f'{name}: {len(rows)} rows -> {out}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('provider')
    parser.add_argument('--source-file', help='Use a previously downloaded official source file')
    args = parser.parse_args()
    try:
        refresh(args.provider, source_file=args.source_file)
    except (ValueError, KeyError, OSError, URLError, zipfile.BadZipFile) as error:
        sys.exit(f'{args.provider}: {error}')
