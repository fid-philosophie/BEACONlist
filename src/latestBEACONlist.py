from pathlib import Path
import shutil

def main():
    # Determine project root based on your src/ structure
    BASE_DIR = Path(__file__).resolve().parent.parent
    DATA_DIR = BASE_DIR / "data"
    LATEST_DIR = BASE_DIR / "latest"

    REFINED_DIR = DATA_DIR / "refined"

    # --- Helper: return newest file in a folder with a given pattern ---
    def newest_file(folder: Path, pattern: str) -> Path:
        files = sorted(folder.glob(pattern))
        if not files:
            raise FileNotFoundError(f"No files matching {pattern} in {folder}")
        return files[-1]   # newest based on timestamp in filename


    # --- 1) Copy newest refined to latest/BEACONlist_refined.json ---
    newest_refined = newest_file(REFINED_DIR, "BEACONlist_*_refined.json")
    refined_target = LATEST_DIR / "BEACONlist_refined.json"
    shutil.copy2(newest_refined, refined_target)

    print("Copied refined file:")
    print("  source:", newest_refined)
    print("  target:", refined_target)

if __name__ == "__main__":
    main()