"""
Database seeder — run with: python -m app.seed.run_seed

Seeds:
  - One QualityPolicy per use case (5 total)
  - Idempotent: skips existing policies for the same use_case
"""

import uuid
import sys
import os

# Ensure the backend directory is in the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from app.database import SessionLocal
from app.models.quality import QualityPolicy
from app.seed.seed_data import USE_CASE_POLICIES


def seed_policies(db) -> None:
    seeded = 0
    skipped = 0
    for use_case, policy_json in USE_CASE_POLICIES.items():
        existing = (
            db.query(QualityPolicy)
            .filter(QualityPolicy.use_case == use_case, QualityPolicy.is_active == True)
            .first()
        )
        if existing:
            print(f"  [skip] Policy for '{use_case}' already exists (id={existing.id})")
            skipped += 1
            continue

        policy = QualityPolicy(
            id=uuid.uuid4(),
            use_case=use_case,
            policy_json=policy_json,
            version=1,
            is_active=True,
        )
        db.add(policy)
        print(f"  [seed] Created policy for '{use_case}'")
        seeded += 1

    db.commit()
    print(f"\nSeeding complete: {seeded} created, {skipped} skipped.")


def main():
    print("=== QualityOps DB Seeder ===\n")
    db = SessionLocal()
    try:
        seed_policies(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
