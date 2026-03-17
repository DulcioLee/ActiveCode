import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from app.collectors.greenhouse_collector import save_greenhouse_jobs
from app.collectors.lever_collector import save_lever_jobs
from app.collectors.remotive_collector import save_remotive_jobs
from app.collectors.usajobs_collector import save_usajobs_jobs


def load_job_sources() -> dict[str, list]:
    config_path = Path(PROJECT_ROOT) / "data" / "job_sources.json"

    if not config_path.exists():
        raise FileNotFoundError(f"Job sources config not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("job_sources.json must contain a JSON object at the top level.")

    greenhouse_companies = data.get("greenhouse", [])
    lever_companies = data.get("lever", [])
    remotive_categories = data.get("remotive", [])
    usajobs_searches = data.get("usajobs", [])

    if not isinstance(greenhouse_companies, list):
        raise ValueError("The 'greenhouse' value in job_sources.json must be a list.")

    if not isinstance(lever_companies, list):
        raise ValueError("The 'lever' value in job_sources.json must be a list.")

    if not isinstance(remotive_categories, list):
        raise ValueError("The 'remotive' value in job_sources.json must be a list.")

    if not isinstance(usajobs_searches, list):
        raise ValueError("The 'usajobs' value in job_sources.json must be a list.")

    return {
        "greenhouse": greenhouse_companies,
        "lever": lever_companies,
        "remotive": remotive_categories,
        "usajobs": usajobs_searches,
    }


def run_greenhouse_collectors(companies: list[str]) -> None:
    print("Running Greenhouse collectors...")
    for company in companies:
        try:
            inserted, skipped = save_greenhouse_jobs(company)
            print(f"greenhouse/{company}: inserted {inserted}, skipped {skipped}")
        except Exception as exc:
            print(f"greenhouse/{company}: failed - {exc}")


def run_lever_collectors(companies: list[str]) -> None:
    print("\nRunning Lever collectors...")
    for company in companies:
        try:
            inserted, skipped = save_lever_jobs(company)
            print(f"lever/{company}: inserted {inserted}, skipped {skipped}")
        except Exception as exc:
            print(f"lever/{company}: failed - {exc}")


def run_remotive_collectors(categories: list[str]) -> None:
    print("\nRunning Remotive collectors...")
    for category in categories:
        try:
            inserted, skipped = save_remotive_jobs(category)
            print(f"remotive/{category}: inserted {inserted}, skipped {skipped}")
        except Exception as exc:
            print(f"remotive/{category}: failed - {exc}")


def run_usajobs_collectors(searches: list[dict]) -> None:
    print("\nRunning USAJOBS collectors...")
    for search_config in searches:
        try:
            inserted, skipped = save_usajobs_jobs(search_config)
            print(f"usajobs/{search_config.get('keyword', 'no-keyword')}: inserted {inserted}, skipped {skipped}")
        except Exception as exc:
            print(f"usajobs/{search_config.get('keyword', 'no-keyword')}: failed - {exc}")


def main() -> None:
    sources = load_job_sources()

    greenhouse_companies = sources.get("greenhouse", [])
    lever_companies = sources.get("lever", [])
    remotive_categories = sources.get("remotive", [])
    usajobs_searches = sources.get("usajobs", [])

    run_greenhouse_collectors(greenhouse_companies)
    run_lever_collectors(lever_companies)
    run_remotive_collectors(remotive_categories)
    run_usajobs_collectors(usajobs_searches)


if __name__ == "__main__":
    main()
