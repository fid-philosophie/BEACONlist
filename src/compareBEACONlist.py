from pathlib import Path
import json
from typing import Dict, Any, List, Tuple
import pandas as pd
 


# --------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------
def load_beacon_map(path: Path) -> Dict[str, dict]:
    """
    Load a BEACONlist_refined.json-style file and return a dict
    mapping beacon_url -> object.
    """
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError(f"{path} does not contain a top-level JSON list")

    result = {}
    for obj in data:
        if not isinstance(obj, dict):
            continue
        url = obj.get("beacon_url")
        if not isinstance(url, str):
            # skip objects without usable beacon_url
            continue
        if url in result:
            # if this happens, your "unique" assumption is violated
            # you could raise instead if you want strict behaviour
            # raise ValueError(f"Duplicate beacon_url {url} in {path}")
            pass
        result[url] = obj

    return result


def diff_objects(old_obj: dict, new_obj: dict) -> List[Tuple[str, Any, Any]]:
    """
    Compare two objects (dicts) field-by-field.
    Returns a list of (field_name, old_value, new_value) for fields that differ.
    """
    changes = []
    all_keys = set(old_obj.keys()) | set(new_obj.keys())
    for key in sorted(all_keys):
        old_val = old_obj.get(key, "<MISSING>")
        new_val = new_obj.get(key, "<MISSING>")
        if old_val != new_val:
            changes.append((key, old_val, new_val))
    return changes

def main():

    # --------------------------------------------------------------------
    # Configure paths to your two BEACONlist_refined JSON files
    # --------------------------------------------------------------------

    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_DIR = BASE_DIR / "data"
    REFINED_DIR = DATA_DIR / "refined"




    # Get all refined files sorted chronologically by name
    refined_files = sorted(REFINED_DIR.glob("BEACONlist_*_refined.json"))

    if len(refined_files) < 2:
        raise FileNotFoundError(
            f"Need at least two refined files in {REFINED_DIR} to select OLD_FILE"
        )

    NEW_FILE = refined_files[-1]   # newest
    OLD_FILE = refined_files[-2]   # second newest



    ### Use to "manually" pick a file:
    #OLD_FILE = BASE_DIR / "latest" / "BEACONlist_refined.json" # => compare with "latest" BEACONlist
    OLD_FILE = BASE_DIR / "data" / "refined" / "BEACONlist_20251010-0000_refined.json" # => compare with very first BEACONlist

    print("OLD_FILE:", OLD_FILE)
    print("NEW_FILE:", NEW_FILE)

    # --------------------------------------------------------------------
    # Load both versions and compute differences
    # --------------------------------------------------------------------

    old_map = load_beacon_map(OLD_FILE)
    new_map = load_beacon_map(NEW_FILE)

    old_urls = set(old_map.keys())
    new_urls = set(new_map.keys())

    added_urls = new_urls - old_urls       # present only in NEW
    removed_urls = old_urls - new_urls     # present only in OLD
    common_urls = old_urls & new_urls      # present in both

    modified = []  # will hold (url, changes_list)

    for url in sorted(common_urls):
        old_obj = old_map[url]
        new_obj = new_map[url]
        changes = diff_objects(old_obj, new_obj)
        if changes:
            modified.append((url, changes))

    print(f"Total in OLD: {len(old_urls)}")
    print(f"Total in NEW: {len(new_urls)}")
    print(f"Added:        {len(added_urls)}")
    print(f"Removed:      {len(removed_urls)}")
    print(f"Modified:     {len(modified)}")

if __name__ == "__main__":
    main()
