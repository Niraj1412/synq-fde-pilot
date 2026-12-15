import argparse
import json
import secrets
from pathlib import Path


PRINCIPALS = {
    "alder_feed": {"company": "alder", "role": "feed"},
    "birch_feed": {"company": "birch", "role": "feed"},
    "alder_operations": {"company": "alder", "role": "operations"},
    "alder_finance": {"company": "alder", "role": "finance"},
    "birch_operations": {"company": "birch", "role": "operations"},
    "birch_finance": {"company": "birch", "role": "finance"},
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or rotate gitignored demo credentials")
    parser.add_argument(
        "--rotate",
        action="store_true",
        help="replace existing demo credentials while preserving other .env values",
    )
    args = parser.parse_args()

    token_by_identity = {identity: secrets.token_urlsafe(32) for identity in PRINCIPALS}
    credentials = {
        token: {"identity": identity, **PRINCIPALS[identity]}
        for identity, token in token_by_identity.items()
    }
    token_file = Path("demo_tokens.json")
    if token_file.exists() and not args.rotate:
        raise SystemExit("demo_tokens.json already exists; refusing to rotate credentials implicitly")
    env = Path(".env")
    if env.exists():
        existing = env.read_text(encoding="utf-8")
        has_credentials = any(
            line.startswith("CREDENTIALS_JSON=") for line in existing.splitlines()
        )
        if has_credentials and not args.rotate:
            raise SystemExit("CREDENTIALS_JSON already exists; refusing to rotate credentials implicitly")
        credential_line = f"CREDENTIALS_JSON={json.dumps(credentials, separators=(',', ':'))}"
        if has_credentials:
            lines = [
                credential_line if line.startswith("CREDENTIALS_JSON=") else line
                for line in existing.splitlines()
            ]
            updated = "\n".join(lines) + "\n"
        else:
            separator = "" if existing.endswith("\n") else "\n"
            updated = existing + separator + credential_line + "\n"
    else:
        updated = (
            "DATABASE_URL=postgresql://postgres:postgres@localhost:55432/synq_test\n"
            "MIGRATION_DATABASE_URL=postgresql://postgres:postgres@localhost:55432/synq_test\n"
            f"CREDENTIALS_JSON={json.dumps(credentials, separators=(',', ':'))}\n"
        )

    # Write the matching files only after all refusal checks have passed.
    token_file.write_text(json.dumps(token_by_identity, indent=2) + "\n", encoding="utf-8")
    env.write_text(updated, encoding="utf-8")
    action = "Rotated" if args.rotate else "Created"
    print(f"{action} demo credentials in gitignored files. No secret values were printed.")


if __name__ == "__main__":
    main()
