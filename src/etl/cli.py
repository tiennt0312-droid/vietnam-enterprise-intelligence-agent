import argparse

from src.core.logging import configure_logging
from src.db.session import SessionLocal
from src.etl.pipeline import EnterpriseETLPipeline
from src.etl.seed import seed_demo


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["run", "seed"])
    parser.add_argument("queries", nargs="*", default=["Vinamilk", "FPT"])
    args = parser.parse_args()
    configure_logging()
    with SessionLocal() as db:
        if args.command == "seed":
            print(f"Seeded {seed_demo(db)} companies")
        else:
            run = EnterpriseETLPipeline(db).run(args.queries)
            print(f"ETL {run.status}: {run.records_processed} records")


if __name__ == "__main__":
    main()

