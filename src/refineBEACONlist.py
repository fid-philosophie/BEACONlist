import json
from pathlib import Path
import requests
from concurrent.futures import ThreadPoolExecutor
import os


TIMEOUT = int(os.environ.get("BEACON_TIMEOUT", 8))


def safe_decode(response):
    """
    Safely decode an HTTP response body without crashing on bad bytes.
    Attempts:
    1. response.apparent_encoding (chardet-style guess used by requests)
    2. response.encoding (if server provided one)
    3. fallback: decode as UTF-8 with replacement
    """
    # 1. If requests detected a likely encoding, try that
    if response.apparent_encoding:
        try:
            return response.content.decode(response.apparent_encoding, errors="replace")
        except Exception:
            pass

    # 2. If server sent an encoding header, try that
    if response.encoding:
        try:
            return response.content.decode(response.encoding, errors="replace")
        except Exception:
            pass

    # 3. Fallback: decode as UTF-8 but replace invalid bytes
    return response.content.decode("utf-8", errors="replace")

def check_url_alive(url, headers=None, timeout=TIMEOUT):
    try:
        r = requests.get(url, headers=headers, timeout=timeout, allow_redirects=False)
    except requests.RequestException as e:
        #print(f"Request failed: {e}")
        return False

    #print("Final URL:", r.url)
    #print("Status code:", r.status_code)
    #if r.history:
        #print("Redirect history:")
        #for h in r.history:
            #print(" ", h.status_code, "->", h.headers.get("Location"))

    # Basic heuristic:
    if 200 <= r.status_code < 400:
        #print("✅ Endpoint is reachable.")
        return True
    else:
        #print("❌ Endpoint returned error status.")
        return False
    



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


def split_beacon_link(line: str) -> dict:
    """
    Split a BEACON link line by '|' and return:
      - original line
      - parts (list of strings, empty allowed)
      - count (number of parts)
    """
    if not isinstance(line, str):
        return {"original": line, "parts": [], "count": 0, "valid": False}

    # If the line looks like HTML → mark as invalid
    if "<" in line and ">" in line:
        return {"original": line, "parts": [], "count": 0, "valid": False}

    parts = line.split("|")   # keeps empty parts
    return {
        "original": line,
        "parts": parts,
        "count": len(parts),
        "valid": True,
    }


def process_object(obj):
    """
    Process each object/beacon: Resolve & test example links.
    """
    if not isinstance(obj, dict):
        return obj

    header = obj.get("beacon_header")
    beacon_fields = parse_beacon_header(header)
    obj["beacon_header_fields"] = beacon_fields

    parsed = [split_beacon_link(line) for line in obj["beacon_link_examples"]]
    valid_examples = [p for p in parsed if p["valid"]]
    resolved_examples = []
    target = obj["beacon_header_fields"].get("TARGET")

    if not target:
        for item in valid_examples:
            match item["count"]:
                case 1:
                    parts = item["parts"]
                    resolved = parts[-1].strip() if parts else None
                    resolved_examples.append(resolved)
                case 2:
                    parts = item["parts"]
                    resolved = parts[0].strip() if parts else None
                    resolved_examples.append(resolved)
                case 3:
                    parts = item["parts"]
                    resolved = parts[-1].strip() if parts else None
                    resolved_examples.append(resolved)
                case _:
                    print("n-tuple with more than 3 parts found")
    else:
        for item in valid_examples:
            match item["count"]:
                case 1:
                    parts = item["parts"]
                    resolved = parts[-1].strip() if parts else None
                    resolved_examples.append(target.replace("{ID}", resolved))
                case 2:
                    parts = item["parts"]
                    resolved = parts[0].strip() if parts else None
                    resolved_examples.append(target.replace("{ID}", resolved))
                case 3:
                    parts = item["parts"]
                    resolved = parts[-1].strip() if parts else None
                    resolved_examples.append(target.replace("{ID}", resolved))
                case _:
                    print("n-tuple with more than 3 parts found")

    obj["beacon_resolved_examples"] = resolved_examples

    valid_resolved = [r for r in resolved_examples if r]
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(executor.map(check_url_alive, valid_resolved))
    obj["beacon_functional_examples"] = sum(results)

    print("just finished:", obj["beacon_url"])
    return obj


def main():

    # Input and output file paths (both in project folder)

    BASE_DIR = Path(__file__).resolve().parent.parent 

    DATA_DIR = BASE_DIR / "data"

    SCRAPED_DIR = DATA_DIR / "scraped"
    REFINED_DIR = DATA_DIR / "refined"

    Path.mkdir(DATA_DIR, exist_ok=True)
    Path.mkdir(SCRAPED_DIR, exist_ok=True)
    Path.mkdir(REFINED_DIR, exist_ok=True)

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

    # Load the original JSON list
    with INPUT_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # Ensure it's a list
    if not isinstance(data, list):
        raise ValueError("Expected BEACONlist.json to contain a JSON list at the top level.")

    with ThreadPoolExecutor(max_workers=20) as executor:
        data = list(executor.map(process_object, data))

    # Write updated list to a new file
    with OUTPUT_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
