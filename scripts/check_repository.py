"""Conservative tracked-file secret and repository hygiene check."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROHIBITED = {".env", ".env.local", "id_rsa", "credentials.json", "service-account.json"}
PATTERNS = [re.compile(x, re.I) for x in (
    r"-----BEGIN (?:RSA|EC|OPENSSH|PRIVATE) PRIVATE KEY-----",
    r"AIza[0-9A-Za-z_\-]{30,}",
    r"ghp_[A-Za-z0-9]{36}",
)]


def main():
    listing = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    errors = []
    for relative in listing:
        p = Path(relative)
        if p.name in PROHIBITED or relative.endswith(".pdf"):
            errors.append(f"Forbidden tracked file: {relative}")
            continue
        file = ROOT / relative
        if not file.exists() or file.stat().st_size > 2_000_000:
            continue
        try:
            source = file.read_text()
        except UnicodeDecodeError:
            continue
        for pattern in PATTERNS:
            if pattern.search(source):
                # This script contains patterns describing secrets, not actual secrets.
                if relative != "scripts/check_repository.py":
                    errors.append(f"Possible secret in tracked file: {relative}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        raise SystemExit(1)
    print(f"Repository check passed: {len(listing)} tracked files, no obvious secrets")


if __name__ == "__main__":
    main()
