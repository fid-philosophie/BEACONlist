import json
from pathlib import Path

def parse_beacon_header(header: str) -> dict:
    """
    Parse a beacon_header string into a dict of fields.

    Each line is expected to look like:
        #FIELDNAME: value

    Returns a dict like:
        {"FIELDNAME": "value", ...}

    If a field occurs multiple times, concatenate the values using '###'.
    """
    fields = {}

    if not header:
        return fields

    for line in header:
        line = line.strip()
        if not line:
            continue
        if not line.startswith("#"):
            continue

        without_hash = line[1:]

        if ":" not in without_hash:
            continue

        key, value = without_hash.split(":", 1)
        key = key.strip()
        value = value.strip()

        if key:
            if key in fields:
                # Append using delimiter for repeated fields
                fields[key] = f"{fields[key]}###{value}"
            else:
                fields[key] = value

    return fields


def main():

    # Input and output file paths (both in project folder)

    BASE_DIR = Path(__file__).resolve().parent.parent 

    DATA_DIR = BASE_DIR / "data"

    SCRAPED_DIR = DATA_DIR / "scraped"
    REFINED_DIR = DATA_DIR / "refined"

    # Get all scraped files
    scraped_files = sorted(SCRAPED_DIR.glob("BEACONlist_*_scraped.json"))

    if not scraped_files:
        raise FileNotFoundError(f"No scraped files found in {SCRAPED_DIR}")

    INPUT_FILE = scraped_files[-1]   # newest file

    print("Using newest scraped file:", INPUT_FILE)

    # Create the refined filename by replacing the suffix part
    refined_filename = INPUT_FILE.name.replace("_scraped", "_refined")

    # Construct full output path
    OUTPUT_FILE = REFINED_DIR / refined_filename

    print("New refined file:", OUTPUT_FILE)

    # use to pick "manually":
    #INPUT_FILE = DATA_DIR / "scraped" / "BEACONlist_20251203-1653_scraped.json"
    #OUTPUT_FILE = DATA_DIR / "refined" / "BEACONlist_20251203-1653_refined.json"

    # Load the original JSON list
    with INPUT_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # Ensure it's a list
    if not isinstance(data, list):
        raise ValueError("Expected BEACONlist.json to contain a JSON list at the top level.")

    # Process each object
    for obj in data:
        if not isinstance(obj, dict):
            # skip non-dict entries just in case
            continue

        header = obj.get("beacon_header")
        beacon_fields = parse_beacon_header(header)
        obj["beacon_header_fields"] = beacon_fields

    # Write updated list to a new file
    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
