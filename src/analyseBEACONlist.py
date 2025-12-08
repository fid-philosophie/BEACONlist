#!/usr/bin/env python3
import json
from pathlib import Path
from collections import Counter

def load_json_list(path: Path):
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError(f"Expected a list at top level in {path}")
    return data


def basic_stats(data, label):
    """
    Print basic stats for a BEACON list (works for both original and refined).
    """
    total = len(data)
    alive_true = 0
    alive_false = 0
    header_empty = 0
    header_non_empty = 0

    for obj in data:
        if not isinstance(obj, dict):
            continue

        # beacon_alive stats
        alive = obj.get("beacon_alive")
        if alive is True:
            alive_true += 1
        elif alive is False:
            alive_false += 1

        # beacon_header stats
        header = obj.get("beacon_header")
        if header == "":
            header_empty += 1
        elif isinstance(header, str):
            header_non_empty += 1

    print(f"## Basic statistics for {label} ===")
    print(f"Total objects: {total}")
    print(f'"beacon_alive": true  -> {alive_true}')
    print(f'"beacon_alive": false -> {alive_false}')
    print(f'"beacon_header" == "" -> {header_empty}')
    print(f'"beacon_header" != "" -> {header_non_empty}')
    print()


def refined_header_stats(data):
    """
    Compute stats for BEACONlist_refined.json regarding beacon_header_fields.
    """
    field_name_counter = Counter()

    # Only consider objects with non-empty beacon_header
    objects_with_header = [
        obj
        for obj in data
        if isinstance(obj, dict)
        and isinstance(obj.get("beacon_header"), list)
        and all(isinstance(h, str) for h in obj["beacon_header"])
        and obj["beacon_header"]  # non-empty list
    ]

    # stats_entries = list of (obj, num_fields, field_names_list)
    stats_entries = []

    for obj in objects_with_header:
        
        header_fields = obj.get("beacon_header_fields") or {}
        if not isinstance(header_fields, dict):
            continue

        keys = list(header_fields.keys())
        num_fields = len(keys)
        stats_entries.append((obj, num_fields, keys))
        field_name_counter.update(keys)

    print("## beacon_header_fields statistics (BEACONlist_refined.json)")
    print(f"### Objects with non-empty beacon_header: {len(objects_with_header)}")

    # Listing of all field names with number of occurrences
    print("\n### Field name occurrences:")
    for field_name, count in field_name_counter.most_common():
        print(f"  - {field_name}: {count}")

    if not stats_entries:
        print("\nNo objects with beacon_header_fields to analyse.")
        return

    # Number of fields per object (based on stats_entries)
    num_fields_per_obj = [entry[1] for entry in stats_entries]
    min_fields = min(num_fields_per_obj)
    max_fields = max(num_fields_per_obj)
    avg_fields = sum(num_fields_per_obj) / len(num_fields_per_obj)

    print("\n### Number of fields per object (for objects with non-empty beacon_header):")
    print(f"  - Number of objects used: {len(stats_entries)}")
    print(f"  - Minimum: {min_fields}")
    print(f"  - Maximum: {max_fields}")
    print(f"  - Average (mean): {avg_fields:.2f}")

    # 2) counts of objects with min and max number of fields
    count_min = sum(1 for _, n, _ in stats_entries if n == min_fields)
    count_max = sum(1 for _, n, _ in stats_entries if n == max_fields)
    print(f"  - Objects with minimum number of fields: {count_min}")
    print(f"  - Objects with maximum number of fields: {count_max}")

    # List of field names that occur in ALL objects (with non-empty beacon_header)
    common_fields = None
    for obj, _, keys in stats_entries:
        keys_set = set(keys)
        if common_fields is None:
            common_fields = keys_set
        else:
            common_fields &= keys_set

    if common_fields is None:
        common_fields = set()

    print("\n### Field names that occur in ALL objects with non-empty beacon_header:")
    if common_fields:
        for name in sorted(common_fields):
            print(f"  {name}")
    else:
        print("  (None)")

    # 3) List objects (by beacon_url + field names) with min and max number of fields
    print(f"\n### Objects with MINIMUM number of fields ({min_fields}):")
    for obj, n, keys in stats_entries:
        if n != min_fields:
            continue
        url = obj.get("beacon_url", "<no beacon_url>")
        print(f"  - {url}")
        print(f"    - field names: {', '.join(sorted(keys)) if keys else '(no fields)'}")

    print(f"\n### Objects with MAXIMUM number of fields ({max_fields}):")
    for obj, n, keys in stats_entries:
        if n != max_fields:
            continue
        url = obj.get("beacon_url", "<no beacon_url>")
        print(f"  - {url}")
        print(f"    - field names: {', '.join(sorted(keys)) if keys else '(no fields)'}")


def main():

    BASE_DIR = Path(__file__).resolve().parent.parent 
    DATA_DIR = BASE_DIR / "data"

    REFINED_DIR = DATA_DIR / "refined"
    # Get all refined files
    refined_files = sorted(REFINED_DIR.glob("BEACONlist_*_refined.json"))
    if not refined_files:
        raise FileNotFoundError(f"No refined files found in {REFINED_DIR}")
    REFINED_FILE = refined_files[-1]   # newest file

    SCRAPED_DIR = DATA_DIR / "scraped"
    # Get all scraped files
    scraped_files = sorted(SCRAPED_DIR.glob("BEACONlist_*_scraped.json"))
    if not scraped_files:
        raise FileNotFoundError(f"No refined files found in {SCRAPED_DIR}")
    SCRAPED_FILE = scraped_files[-1]   # newest file

    # use to pick "manually":
    #SCRAPED_FILE = DATA_DIR / "scraped" / "BEACONlist.json"
    #REFINED_FILE = DATA_DIR / "refined" / "BEACONlist_refined.json"

    print("SCRAPED_FILE:", SCRAPED_FILE)
    print("REFINED_FILE:", REFINED_FILE)

    # Load both files
    original_data = load_json_list(SCRAPED_FILE)
    refined_data = load_json_list(REFINED_FILE)

    # Basic stats for both
    basic_stats(original_data, "BEACONlist.json (original)")
    basic_stats(refined_data, "BEACONlist_refined.json")

    # Detailed stats for refined (beacon_header_fields)
    refined_header_stats(refined_data)

if __name__ == "__main__":
    main()
