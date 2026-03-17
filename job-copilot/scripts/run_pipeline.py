import sys
import traceback
from datetime import datetime

from app.collectors.greenhouse_collector import run_greenhouse_collector
from app.collectors.lever_collector import run_lever_collector
from app.collectors.remotive_collector import run_remotive_collector
from app.collectors.usajobs_collector import run_usajobs_collector
from app.scoring.scorer import run_scoring
from scripts.generate_radar_report import generate_radar_report

def print_summary(results):
    print("\n=== Pipeline Summary ===")
    for source, result in results.items():
        print(f"\nSource: {source}")
        print(f"  Status: {result.get('status')}")
        print(f"  Jobs fetched: {result.get('jobs_fetched')}")
        print(f"  Jobs inserted: {result.get('jobs_inserted')}")
        print(f"  Jobs skipped: {result.get('jobs_skipped')}")
        if result.get('error_message'):
            print(f"  Error: {result.get('error_message')}")
    print("\nRadar report generated.")
    print("=======================")

def run_pipeline():
    results = {}
    collectors = [
        ('greenhouse', run_greenhouse_collector),
        ('lever', run_lever_collector),
        ('remotive', run_remotive_collector),
        ('usajobs', run_usajobs_collector),
    ]
    for source, collector_func in collectors:
        try:
            print(f"\nRunning collector: {source}")
            result = collector_func()
            results[source] = result
        except Exception as e:
            tb = traceback.format_exc()
            results[source] = {
                'status': 'failed',
                'jobs_fetched': 0,
                'jobs_inserted': 0,
                'jobs_skipped': 0,
                'error_message': str(e) + '\n' + tb
            }
            print(f"Collector {source} failed: {e}")

    try:
        print("\nRunning scoring...")
        run_scoring()
    except Exception as e:
        print(f"Scoring failed: {e}")

    try:
        print("\nGenerating radar report...")
        generate_radar_report()
    except Exception as e:
        print(f"Radar report generation failed: {e}")

    print_summary(results)

if __name__ == "__main__":
    run_pipeline()
