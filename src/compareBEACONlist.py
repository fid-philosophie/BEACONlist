from pathlib import Path
import json
from typing import Dict, Any, List, Tuple
import pandas as pd
import argparse
import sys 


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


def print_url_changes(
    added_urls: set,
    removed_urls: set,
    max_items: int | None = None
) -> None:
    """
    Print added and removed beacon URLs.

    Args:
        added_urls: URLs present only in NEW
        removed_urls: URLs present only in OLD
        max_items: optionally limit how many URLs to print
    """

    def _print_list(title: str, items: set):
        print(f"\n{title} ({len(items)}):")
        sorted_items = sorted(items)

        if max_items is not None:
            sorted_items = sorted_items[:max_items]

        for url in sorted_items:
            print(f"  - {url}")

    _print_list("Added BEACONs", added_urls)
    _print_list("Removed BEACONs", removed_urls)


def pick_file(refined_files: List[Path], prompt: str) -> Path:
    """
    Let the user choose one file from a numbered list.
    """
    print(f"\n{prompt}")
    for i, path in enumerate(refined_files, start=1):
        print(f"{i:>3}: {path.name}")

    while True:
        choice = input("Enter number: ").strip()
        try:
            index = int(choice)
            if 1 <= index <= len(refined_files):
                return refined_files[index - 1]
        except ValueError:
            pass
        print("Invalid choice. Please enter a valid number.")


def resolve_file(refined_dir: Path, filename: str) -> Path:
    """
    Resolve a filename inside the fixed refined directory.
    """
    path = refined_dir / filename
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    return path


def get_selected_files(refined_files: List[Path], refined_dir: Path) -> Tuple[Path, Path]:
    """
    Get OLD_FILE and NEW_FILE either from CLI arguments or interactively.
    """
    parser = argparse.ArgumentParser(
        description="Compare two BEACON refined JSON files."
    )
    parser.add_argument(
        "--old",
        help="Old file name inside data/refined, e.g. BEACONlist_20251010-0000_refined.json"
    )
    parser.add_argument(
        "--new",
        help="New file name inside data/refined, e.g. BEACONlist_20260317-1022_refined.json"
    )

    args = parser.parse_args()

    if args.old:
        old_file = resolve_file(refined_dir, args.old)
    else:
        old_file = pick_file(refined_files, "Select OLD_FILE:")

    if args.new:
        new_file = resolve_file(refined_dir, args.new)
    else:
        new_file = pick_file(refined_files, "Select NEW_FILE:")

    if old_file == new_file:
        raise ValueError("OLD_FILE and NEW_FILE must be different files")

    return old_file, new_file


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

    
    # NEW_FILE = refined_files[-1]   # newest
    # OLD_FILE = refined_files[-2]   # second newest



    # ### Use to "manually" pick a file:
    # #OLD_FILE = BASE_DIR / "latest" / "BEACONlist_refined.json" # => compare with "latest" BEACONlist
    # OLD_FILE = BASE_DIR / "data" / "refined" / "BEACONlist_20251010-0000_refined.json" # => compare with very first BEACONlist

    OLD_FILE, NEW_FILE = get_selected_files(refined_files, REFINED_DIR)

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

    print_url_changes(added_urls, removed_urls)

if __name__ == "__main__":
    main()
