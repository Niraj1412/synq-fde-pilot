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
    token_by_identity = {identity: secrets.token_urlsafe(32) for identity in PRINCIPALS}
    credentials = {
        token: {"identity": identity, **PRINCIPALS[identity]}
        for identity, token in token_by_identity.items()
    }
    token_file = Path("demo_tokens.json")
    if token_file.exists():
        raise SystemExit("demo_tokens.json already exists; refusing to rotate credentials implicitly")
    env = Path(".env")
    if env.exists():
        existing = env.read_text(encoding="utf-8")
        if any(line.startswith("CREDENTIALS_JSON=") for line in existing.splitlines()):
            raise SystemExit("CREDENTIALS_JSON already exists; refusing to rotate credentials implicitly")
        separator = "" if existing.endswith("\n") else "\n"
        updated = existing + separator + f"CREDENTIALS_JSON={json.dumps(credentials, separators=(',', ':'))}\n"
    else:
        updated = (
            "DATABASE_URL=postgresql://postgres:postgres@localhost:55432/synq_test\n"
            "MIGRATION_DATABASE_URL=postgresql://postgres:postgres@localhost:55432/synq_test\n"
            f"CREDENTIALS_JSON={json.dumps(credentials, separators=(',', ':'))}\n"
        )

    # Write the matching files only after all refusal checks have passed.
    token_file.write_text(json.dumps(token_by_identity, indent=2) + "\n", encoding="utf-8")
    env.write_text(updated, encoding="utf-8")
    print("Created demo credentials in gitignored files. No secret values were printed.")


if __name__ == "__main__":
    main()
