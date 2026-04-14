#!/usr/bin/env python3
"""
One-shot bootstrap for a real end-to-end demo.

Reads target repo config from environment variables (typically loaded from .env),
registers a service in the SQLite DB, and records an active golden branch.

Required env vars:
    DEMO_REPO_URL          Git URL of the repo to analyze (https://.../*.git)
    DEMO_MAIN_BRANCH       Branch the pipeline will snapshot as the "current" state
    DEMO_GOLDEN_BRANCH     Branch to use as the clean baseline (must already exist)

Optional env vars (with defaults):
    DEMO_SERVICE_ID        default: "demo_service"
    DEMO_SERVICE_NAME      default: "Demo Service"
    DEMO_ENVIRONMENT       default: "prod"

Run directly:
    python scripts/bootstrap_demo.py

Or via the Docker entrypoint (handled automatically on container start).
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass

from shared.db import init_db, add_service, get_service_by_id
from shared.golden_branch_tracker import add_golden_branch


REQUIRED_VARS = ("DEMO_REPO_URL", "DEMO_MAIN_BRANCH", "DEMO_GOLDEN_BRANCH")


def main():
    missing = [v for v in REQUIRED_VARS if not os.getenv(v)]
    if missing:
        print("❌ Missing required environment variables:")
        for v in missing:
            print(f"   - {v}")
        print("\nSet them in .env (see .env.example for a template) and re-run.")
        sys.exit(1)

    service_id    = os.getenv("DEMO_SERVICE_ID", "demo_service")
    service_name  = os.getenv("DEMO_SERVICE_NAME", "Demo Service")
    repo_url      = os.getenv("DEMO_REPO_URL")
    main_branch   = os.getenv("DEMO_MAIN_BRANCH")
    golden_branch = os.getenv("DEMO_GOLDEN_BRANCH")
    environment   = os.getenv("DEMO_ENVIRONMENT", "prod")

    init_db()

    if get_service_by_id(service_id):
        print(f"ℹ️  Service '{service_id}' already exists — skipping add_service()")
    else:
        add_service(
            service_id=service_id,
            service_name=service_name,
            repo_url=repo_url,
            main_branch=main_branch,
            environments=[environment],
            config_paths=None,
            vsat=None,
            vsat_url=None,
            description="Bootstrapped demo service",
        )
        print(f"✅ Added service: {service_id}")

    add_golden_branch(
        service_name=service_id,
        environment=environment,
        branch_name=golden_branch,
        metadata={"source": "bootstrap_demo"},
    )
    print(f"✅ Registered golden branch '{golden_branch}' for {service_id}/{environment}")

    print()
    print(f"Service '{service_id}' is ready.")
    print(f"  Repo:          {repo_url}")
    print(f"  Main branch:   {main_branch}")
    print(f"  Golden branch: {golden_branch}")
    print(f"  Environment:   {environment}")


if __name__ == "__main__":
    main()
