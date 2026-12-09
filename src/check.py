"""Report whether any source file has changed since the last refresh. Changes nothing.

Downloads each source, compares its checksum with the one recorded in
<output_dir>/status.json, and prints one line per source. Exits 0 when every source
was checked (changed or not) and 1 when one could not be checked.

Usage: python -I src/check.py <output_dir>
"""
import hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch  # noqa: E402


def main(output_dir):
    with open(os.path.join(output_dir, "status.json")) as f:
        status = json.load(f)
    recorded = {name: source["sha256"] for name, source in status["sources"].items()}

    changed, failed = [], []
    for name, url in fetch.SOURCES.items():
        try:
            digest = hashlib.sha256(fetch.download(name, url)).hexdigest()
        except Exception as e:  # network errors and non-data responses: report and carry on
            failed.append(name)
            print(f"NOT CHECKED  {name}: {e}")
            continue
        if digest == recorded.get(name):
            print(f"unchanged    {name}")
        else:
            changed.append(name)
            print(f"CHANGED      {name}")

    print(f"\nLast refresh: {status['last_checked']}")
    if changed:
        print(f"RESULT: {len(changed)} source(s) changed: {', '.join(changed)}. Run ./run.sh to refresh.")
    elif not failed:
        print("RESULT: no source has changed. A refresh would produce the same numbers.")
    if failed:
        print(f"RESULT: {len(failed)} source(s) could not be checked: {', '.join(failed)}.")
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1])
