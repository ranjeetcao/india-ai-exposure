"""Download the public source files into a folder and record their checksums.

Every file is downloaded before any is written, so a failed download leaves the folder as it was.

Usage: python -I src/fetch.py <sources_dir>
"""
import hashlib, json, os, sys, urllib.request
from datetime import datetime, timezone

HF = "https://huggingface.co/datasets/Anthropic/EconomicIndex/resolve/main/"
ELOUNDOU = "https://raw.githubusercontent.com/openai/GPTs-are-GPTs/main/data/"
SOURCES = {
    # Anthropic Economic Index: observed exposure per US occupation (SOC 2018)
    "job_exposure.csv": HF + "labor_market_impacts/job_exposure.csv",
    # Anthropic Economic Index, first release: SOC structure, BLS employment shares by major group
    "SOC_Structure.csv": HF + "release_2025_02_10/SOC_Structure.csv",
    "bls_employment_may_2023.csv": HF + "release_2025_02_10/bls_employment_may_2023.csv",
    # Eloundou et al. (2023): theoretical exposure per US occupation
    "occ_level.csv": ELOUNDOU + "occ_level.csv",
    # BLS Employment Projections 2022-32: US employment per occupation (SOC 2018), all workers
    # including the self-employed. This is the copy in the Eloundou et al. repository.
    "occupation_2023_final.xlsx": ELOUNDOU + "occupation_2023_final.xlsx",
    # ILOSTAT: India employment by ISCO-08 two-digit occupation group
    "ilo_ind_oc2.csv": "https://rplumber.ilo.org/data/indicator/?id=EMP_TEMP_SEX_OC2_NB_A&ref_area=IND&format=.csv",
    # ILOSTAT, ILO modelled estimates: India total employment, used to scale the survey's worker counts
    "ilo_ind_modelled_employment.csv":
        "https://rplumber.ilo.org/data/indicator/?id=EMP_2EMP_SEX_AGE_NB_A&ref_area=IND&format=.csv",
}
USER_AGENT = "india-ai-exposure/1.0"


def download(name, url):
    """Return the bytes at url, or raise ValueError if they do not look like a data file."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
    if len(body) < 500 or body.lstrip()[:1] == b"<":
        raise ValueError(f"{name}: download does not look like a data file ({len(body)} bytes) from {url}")
    return body


def main(data_dir):
    bodies = {}
    for name, url in SOURCES.items():
        try:
            bodies[name] = download(name, url)
        except (ValueError, OSError) as e:   # OSError covers network failures
            sys.exit(f"{name}: {e}. Nothing was written.")
        print(f"fetched {name}: {len(bodies[name]):,} bytes")
    os.makedirs(data_dir, exist_ok=True)
    manifest = {}
    for name, body in bodies.items():
        with open(os.path.join(data_dir, name), "wb") as f:
            f.write(body)
        manifest[name] = {"url": SOURCES[name], "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    manifest_out = {"fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "files": manifest}
    with open(os.path.join(data_dir, "manifest.json"), "w") as f:
        json.dump(manifest_out, f, indent=2)


if __name__ == "__main__":
    main(sys.argv[1])
