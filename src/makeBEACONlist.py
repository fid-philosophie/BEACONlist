from pathlib import Path
import requests
import time
import json
from copy import deepcopy
import concurrent.futures as futures
import gzip, io
from urllib.parse import urlparse
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from datetime import datetime
from bs4 import BeautifulSoup, Tag
from urllib.parse import urljoin
import os


BASE_DIR = Path(__file__).resolve().parent.parent 
DATA_DIR = BASE_DIR / "data"
OUTPUT_PATH = DATA_DIR / "scraped"

Path.mkdir(DATA_DIR, exist_ok=True)
Path.mkdir(OUTPUT_PATH, exist_ok=True)

BASE_URL = "https://de.wikipedia.org"

# Config
TIMEOUT = int(os.environ.get("BEACON_TIMEOUT", 8))
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ColabBeaconChecker/2.0; +https://example.com)"}
MAX_WORKERS = int(os.environ.get("BEACON_MAX_WORKERS", 12))  # tune for politeness; 8–16 is reasonable
RETRIES = 2       # light retry for transient failures


def nearest_preceding_heading(node: Tag, root: Tag) -> str:
    """
    Find the nearest preceding heading (h2..h6) before `node`.
    We walk backwards through siblings; if none found, climb to the parent and repeat.
    Falls back to empty string if nothing is found.
    """
    HEADINGS = {"h2", "h3", "h4", "h5", "h6"}
    cur = node

    # Limit search within the given root
    while cur and cur is not root:
        # Search backward among siblings at the same level
        sib = cur.previous_sibling
        while sib:
            if isinstance(sib, Tag):
                if sib.name in HEADINGS:
                    return sib.get_text(" ", strip=True)
                # If sib isn't a heading but contains one as last meaningful element, keep scanning backwards
            sib = sib.previous_sibling

        # Move up one level and try again
        cur = cur.parent

    # If no heading found via siblings climb, do a conservative backwards scan in document order
    for prev in node.previous_elements:
        if isinstance(prev, Tag) and prev.name in HEADINGS:
            return prev.get_text(" ", strip=True)

    return ""  # graceful fallback

def first_anchor(li_tag: Tag):
    a = li_tag.find("a", href=True)
    if not a:
        return None, None
    href = a.get("href", "").strip()
    text = a.get_text(" ", strip=True)
    # Make absolute if relative
    href = urljoin(BASE_URL, href)
    return href, text

def build_session() -> requests.Session:
    """Session with retries and default headers."""
    s = requests.Session()
    retry = Retry(
        total=RETRIES,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"]
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=MAX_WORKERS, pool_maxsize=MAX_WORKERS)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    s.headers.update(HEADERS)
    return s

def extract_header_from_text(txt: str, max_lines: int = 30) -> str:
    """
    Return consecutive leading lines that start with '#', allowing blank lines
    inside the header. Stops at the first non-empty, non-# line.
    """
    header_lines = []
    started = False

    for i, line in enumerate(txt.splitlines()):
        if i >= max_lines:
            break

        stripped = line.strip()

        if stripped.startswith("#"):
            # header line
            header_lines.append(line.rstrip("\r\n"))
            started = True

        elif stripped == "":
            # empty line
            if started:
                # keep empty lines inside header
                header_lines.append("")
                continue
            else:
                # ignore empty lines before header starts
                continue

        else:
            # a non-empty, non-# line → header ends
            if started:
                break
            else:
                # header hasn't begun yet, so this means: no header
                break

    return "\n".join(header_lines)

def _decode_bytes_best_effort(data: bytes) -> str:
    """
    Versucht, Bytes robust in Text zu dekodieren:
    - bevorzugt UTF-8 mit BOM-Unterstützung
    - fallback auf häufige westliche Encodings
    - am Ende notfalls 'replace'
    """
    if not data:
        return ""

    # 1) UTF-8 mit BOM-Entfernung
    for enc in ("utf-8-sig", "utf-8"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass

    # 2) Häufige Fallbacks
    for enc in ("cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass

    # 3) Brutaler Fallback
    return data.decode("utf-8", errors="replace")


import gzip
import io
import requests

def fetch_beacon_header(session: requests.Session, url: str) -> tuple[list[str], list[str]]:
    """
    Returns:
        header_lines (list[str]) - header lines including blank lines
        example_links (list[str]) - first few non-empty data lines after header
    """
    MAX_LINES = 300
    EXAMPLES_AFTER_HEADER = 10
    BYTES_BUDGET = 256 * 1024

    def _decode_bytes_best_effort(data: bytes) -> str:
        """
        Robust text decoding with BOM handling.
        """
        if not data:
            return ""

        # 1) Prefer UTF-8 (with BOM support)
        for enc in ("utf-8-sig", "utf-8"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                pass

        # 2) Common western encodings
        for enc in ("cp1252", "latin-1"):
            try:
                return data.decode(enc)
            except UnicodeDecodeError:
                pass

        # 3) Last resort
        return data.decode("utf-8", errors="replace")

    try:
        # --- 1) Stream ein paar Zeilen als rohe Bytes ein ---
        r = session.get(url, allow_redirects=True, timeout=TIMEOUT, stream=True)

        raw_lines: list[bytes] = []
        total = 0

        # WICHTIG: decode_unicode=False -> wir kontrollieren das Decoding selbst
        for i, line in enumerate(r.iter_lines(decode_unicode=False)):
            if line is None:
                line = b""

            if not isinstance(line, (bytes, bytearray)):
                # sehr selten, aber zur Sicherheit
                line = bytes(str(line), "utf-8", errors="replace")

            total += len(line) + 1  # +1 für das spätere "\n"
            if total > BYTES_BUDGET or i >= MAX_LINES:
                break

            raw_lines.append(line)

        # Alles bisher Gelesene zu einem Byte-Block zusammenfügen
        prefix_bytes = b"\n".join(raw_lines)
        prefix_text = _decode_bytes_best_effort(prefix_bytes)

        # --- 2) Header extrahieren ---
        header_text = extract_header_from_text(prefix_text, max_lines=MAX_LINES)
        header_lines = header_text.splitlines()

        # Alle Zeilen (für Beispiele nach Header)
        all_lines = prefix_text.splitlines()
        header_line_count = len(header_lines)

        # --- 3) Beispiel-Datenzeilen nach dem Header sammeln ---
        example_links = [
            line for line in all_lines[header_line_count:] if line.strip()
        ][:EXAMPLES_AFTER_HEADER]

        # --- 4) Gzip-Fallback (Header fehlend) ---
        # Nur wenn wir offensichtlich keinen Header erkannt haben und es nach .gz aussieht
        is_gz_url = url.lower().endswith(".gz")
        is_gz_type = "gzip" in r.headers.get("Content-Type", "").lower()

        if not header_lines and (is_gz_url or is_gz_type):
            r2 = session.get(url, allow_redirects=True, timeout=TIMEOUT)
            content = r2.content

            # versuchen zu dekomprimieren – sowohl als "raw .gz file" als auch "HTTP gzip"
            text = ""
            try:
                # Fall 1: eigentliche .gz-Datei (application/gzip)
                text = _decode_bytes_best_effort(gzip.decompress(content))
            except Exception:
                try:
                    # Fall 2: defensiv über GzipFile
                    with gzip.GzipFile(fileobj=io.BytesIO(content)) as gz:
                        text = _decode_bytes_best_effort(gz.read())
                except Exception:
                    # Fall 3: evtl. war es gar kein gültiges gzip -> direkt dekodieren
                    text = _decode_bytes_best_effort(content)

            header_text = extract_header_from_text(text, max_lines=200)
            header_lines = header_text.splitlines()

            all_lines = text.splitlines()
            header_line_count = len(header_lines)

            example_links = [
                l for l in all_lines[header_line_count:] if l.strip()
            ][:EXAMPLES_AFTER_HEADER]

        return header_lines, example_links

    except Exception:
        # Im Fehlerfall lieber leer zurückgeben, statt hart zu crashen
        return [], []

def check_one(index: int, item: dict):
    """Worker: returns (index, updated_item)."""
    url = (item.get("beacon_url") or "").strip()
    alive = False
    header_text = []
    example_links = []

    if not url:
        item["beacon_alive"] = False
        item["beacon_header"] = []
        item["beacon_link_examples"] = []
        return index, item

    session = build_session()
    try:
        # HEAD first (fast, but some block it)
#        try:
#            r = session.head(url, allow_redirects=True, timeout=TIMEOUT)
#            alive = (200 <= r.status_code < 400)
#        except Exception:
#            alive = False
#
#        if not alive:
#            # Fallback GET
#            try:
#                r = session.get(url, allow_redirects=True, timeout=TIMEOUT, stream=True)
#                alive = (200 <= r.status_code < 400)
#            except Exception:
#                alive = False

        try:
            r = session.get(url, allow_redirects=True, timeout=TIMEOUT, stream=True)
            alive = (200 <= r.status_code < 400)
        except Exception:
            alive = False

        if alive:
            header_text, example_links = fetch_beacon_header(session, url)
    finally:
        session.close()

    item["beacon_alive"] = alive
    item["beacon_header"] = header_text
    item["beacon_link_examples"] = example_links
    return index, item




def main():


    # URL to crawl
    url = "https://de.wikipedia.org/wiki/Wikipedia:BEACON"

    # Get HTML source

    headers = {"User-Agent": "FIDBEACONAggregator/0.1 (https://github.com/fid-philosophie/BEACONlist_PRIVATE; nils.geissler@uni-koeln.de) Python-Requests"}
    response = requests.get(url, headers=headers)
    time.sleep(1)  # polite delay

    # Check status
    if response.status_code == 200:
        html_source = response.text
        print("Page loaded successfully!")
    else:
        print(f"Error: {response.status_code}")

    # Optional: print a snippet
    #print(html_source[:1000])  # first 1000 chars



    soup = BeautifulSoup(html_source, "html.parser")

    # Example: extract all links on the page
    links = [a["href"] for a in soup.find_all("a", href=True)]
    print(f"Found {len(links)} links")


    listitems = [li for li in soup.find_all("li")]
    print(f"Found {len(listitems)} items")

    counter = 0
    for li in soup.find_all("li"):
        counter = counter + 1
        if(counter < 10):
            print(li)
        if(counter > 480):
            print(li)

    # Step 3: Find start and end markers
    start_div = soup.find("h2", id="Datenquellen_zu_Personen")
    end_div = soup.find("h2", id="Mögliche_künftige_Datenquellen")

    # Step 4: Extract the part in between
    sub_elements = []
    for el in start_div.parent.next_siblings:
        if isinstance(el, Tag) and el.name == "div" and el.find("h2", id="Mögliche_künftige_Datenquellen"):
            break  # stop at the end section
        sub_elements.append(el)

    # Step 5: Build a new BeautifulSoup object containing only that section
    sub_html = "".join(str(e) for e in sub_elements if e)
    sub_soup = BeautifulSoup(sub_html, "html.parser")

    print("Extracted subsection successfully!")
    print(f"Preview:\n{sub_soup.get_text(strip=True)[:500]}...")

    listitems = [li for li in sub_soup.find_all("li")]
    print(f"Found {len(listitems)} items")

    counter = 0
    for li in sub_soup.find_all("li"):
        counter = counter + 1
        if(counter < 10):
            print(li)
        if(counter > 480):
            print(li)

    # --- Assumes you already have: sub_soup = BeautifulSoup(...), containing your sliced section ---



    beacon_items = []

    # Iterate all ordered lists in the subsection
    for ol in sub_soup.find_all("ol"):
        provider = nearest_preceding_heading(ol, sub_soup)

        # Only take top-level <li> directly under this <ol> (not nested lists)
        for li in ol.find_all("li", recursive=False):
            beacon_url, beacon_name = first_anchor(li)

            item = {
                "provider_type": provider or "",
                "beacon_url": beacon_url or "",
                "beacon_name": beacon_name or "",
                "beacon_description": li.get_text(" ", strip=True),
                "beacon_raw": str(li)
            }
            beacon_items.append(item)

    # JSON outputs
    beacon_json = json.dumps(beacon_items, ensure_ascii=False, indent=2)

    # Preview and optional save
    print(f"Parsed {len(beacon_items)} items.")
    print(beacon_json[:1000] + ("..." if len(beacon_json) > 1000 else ""))

    # Optional: write to file for later download
    #out_path = "/content/beacon_items.json"
    #with open(out_path, "w", encoding="utf-8") as f:
    #    f.write(beacon_json)
    #print(f"\nSaved JSON to: {out_path}")


    data_list = beacon_items  # fallback if variable already exists

    beacon_json_checked = deepcopy(data_list)

    print(f"Parallel checking {len(beacon_json_checked)} URLs with {MAX_WORKERS} workers...")

    # Submit jobs
    with futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futs = [ex.submit(check_one, i, item) for i, item in enumerate(beacon_json_checked)]
        results = []
        for j, f in enumerate(futures.as_completed(futs), 1):
            idx, updated = f.result()
            results.append((idx, updated))
            if j % 10 == 0 or j == len(futs):
                print(f"Done {j}/{len(futs)}")

    # Restore original order
    results.sort(key=lambda x: x[0])
    beacon_json_checked = [u for _, u in results]


    # Create timestamp string: YYYYMMDD_HHMM
    timestamp = datetime.now().strftime("%Y%m%d-%H%M")

    # Build filename
    output_filename = f"BEACONlist_{timestamp}_scraped.json"

    # Save pretty JSON
    beacon_json_checked_str = json.dumps(beacon_json_checked, ensure_ascii=False, indent=2)
    with open(OUTPUT_PATH / output_filename, "w", encoding="utf-8") as f:
        f.write(beacon_json_checked_str)

    print("✅ Completed. See: " + output_filename)



if __name__ == "__main__":
    main()