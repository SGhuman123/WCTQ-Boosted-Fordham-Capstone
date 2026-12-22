"""
Step 9: existing financial QA benchmarks (mainly for Can You Trust the Answer;
WCTQ reuses their grading ideas).

  FinanceBench  - questions on real 10-K/10-Q/8-K PDFs with page-level evidence
  FinQA         - numerical reasoning over earnings-report tables and text
  ConvFinQA     - multi-turn version of FinQA
  TAT-QA        - hybrid table + text questions from financial reports

Run:   python 09_benchmarks.py   (needs git on your machine)
Output: raw/public/benchmarks/<name>/
Check: each folder has a data/ or dataset/ folder with JSON files.
"""
import subprocess
from config import PUBLIC

OUT = PUBLIC / "benchmarks"
OUT.mkdir(parents=True, exist_ok=True)

REPOS = {
    "financebench": "https://github.com/patronus-ai/financebench.git",
    "finqa": "https://github.com/czyssrs/FinQA.git",
    "convfinqa": "https://github.com/czyssrs/ConvFinQA.git",
    "tatqa": "https://github.com/NExTplusplus/TAT-QA.git",
}


def main():
    for name, url in REPOS.items():
        target = OUT / name
        if target.exists():
            print(f"{name}: already downloaded")
            continue
        print(f"Cloning {name} ...")
        result = subprocess.run(["git", "clone", "--depth", "1", url, str(target)])
        if result.returncode != 0:
            print(f"!! {name} failed - open {url} in a browser and download the zip")


if __name__ == "__main__":
    main()
