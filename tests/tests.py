import requests


import sys
from pathlib import Path

# Add root/src to import path
sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))


from makeBEACONlist import fetch_beacon_header   # ← change this import

# Pick a few URLs you want to test:
TEST_URLS = [
    "https://geschichte.charite.de/aeik/beacon.txt",
    "https://www.historische-kommission-muenchen-editionen.de/beacond/bsb_personen.php?beacon",
    "http://www.andreas-praefcke.de/temp/BEACON-GND-WillkommenOe-Video.txt",
    "http://www.ixtheo.de/docs/ixtheo-beacon.txt",
    "https://web.judaicalink.org/datasets/beacon-persons/"
]

def test_fetch_beacon_header():
    session = requests.Session()

    for url in TEST_URLS:
        print("=" * 80)
        print(f"Testing URL: {url}")
        print("=" * 80)

        header_text, example_links = fetch_beacon_header(session, url)

        print("\n--- HEADER (first 500 chars) ---")
        if header_text:
            for field in header_text:
                print("  ", field)
        else:
            print("(No header found)")

        print("\n--- EXAMPLE LINKS ---")
        if example_links:
            for link in example_links:
                print("  ", link)
        else:
            print("(No example lines found)")

        print("\n\n")  # spacing between tests


if __name__ == "__main__":
    test_fetch_beacon_header()
