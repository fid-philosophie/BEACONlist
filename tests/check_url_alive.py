import requests


import sys
from pathlib import Path

# Add root/src to import path
sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))


from refineBEACONlist import check_url_alive   # ← change this import


beacon_resolved_examples = [
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1011439999",
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1012287262",
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1014956676",
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1015325521;188443290",
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1015858961",
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1019359919",
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1019668903",
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1019726938",
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1020091762",
    "http://www.historische-kommission-muenchen-editionen.de/beacond/khm.php?pnd=1020126493"
    ]

def test_fetch_beacon_header():
    session = requests.Session()

    for url in beacon_resolved_examples:
        print("=" * 80)
        print(f"Testing URL: {url}")
        print("=" * 80)

        result = check_url_alive(url)

        print("\n--- HEADER (first 500 chars) ---")
        if result:
            print(result)
        else:
            print("(No result found)")


        print("\n\n")  # spacing between tests


if __name__ == "__main__":
    test_fetch_beacon_header()
