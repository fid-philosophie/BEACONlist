from pathlib import Path
import shutil
import json

# Keys to drop
TOP_LEVEL_DROP = {"beacon_description", "beacon_raw", "beacon_header"}
HEADER_FIELDS_DROP = {"CONTACT", "CREATOR"}

def anonymize_beaconlist(beaconlist_refined: dict) -> dict:
    # Remove top-level keys (if present)
    for key in TOP_LEVEL_DROP:
        beaconlist_refined.pop(key, None)

    # Remove keys inside beacon_header_fields (if present)
    header_fields = beaconlist_refined.get("beacon_header_fields")
    if isinstance(header_fields, dict):
        for key in HEADER_FIELDS_DROP:
            header_fields.pop(key, None)

    return beaconlist_refined


def main():
    # Determine project root based on your src/ structure
    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_DIR = BASE_DIR / "data"
    LATEST_DIR = BASE_DIR / "latest"
    Path.mkdir(LATEST_DIR, exist_ok=True)

    REFINED_DIR = DATA_DIR / "refined"

    # --- Helper: return newest file in a folder with a given pattern ---
    def newest_file(folder: Path, pattern: str) -> Path:
        files = sorted(folder.glob(pattern))
        if not files:
            raise FileNotFoundError(f"No files matching {pattern} in {folder}")
        return files[-1]   # newest based on timestamp in filename


    # --- 1) Copy newest refined to latest/BEACONlist_refined.json ---
    newest_refined = newest_file(REFINED_DIR, "BEACONlist_*_refined.json")
    refined_target = LATEST_DIR / "BEACONlist.json"

    # Read JSON (list of objects)
    with newest_refined.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # If the file is one object instead of a list, normalize to list
    if isinstance(data, dict):
        data = [data]

    anonymized = [anonymize_beaconlist(obj) for obj in data]

    # Write back
    with refined_target.open("w", encoding="utf-8") as f:
        json.dump(anonymized, f, ensure_ascii=False, indent=2)
    
    #shutil.copy2(newest_refined, refined_target)

    print("Copied refined & anonymized file:")
    print("  source:", newest_refined)
    print("  target:", refined_target)

if __name__ == "__main__":
    main()