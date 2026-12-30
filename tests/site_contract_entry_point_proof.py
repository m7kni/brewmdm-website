import re
import subprocess
import sys


def count_tests(*args: str) -> int:
    result = subprocess.run(
        [sys.executable, *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        timeout=180,
        check=False,
    )
    summary = re.search(r"^Ran (\d+) tests? in ", result.stdout, re.MULTILINE)
    if result.returncode or summary is None:
        raise SystemExit(result.stdout)
    return int(summary[1])


def main() -> None:
    direct = count_tests("tests/test_site_contract.py")
    discovery = count_tests(
        "-m", "unittest", "discover", "-s", "tests", "-p", "test_site_contract.py"
    )
    message = f"direct ran {direct} tests; discovery ran {discovery} tests"
    if direct != discovery or discovery == 0:
        raise SystemExit(message)
    print(message)


if __name__ == "__main__":
    main()
