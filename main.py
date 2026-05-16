"""
main.py
=======
This is the MAIN entry point of the Insurance Claims Processing Agent.

WHAT THIS FILE DOES:
  1. Accepts a file path (TXT or PDF) as input
  2. Reads the document
  3. Extracts all FNOL fields using extractor.py
  4. Detects missing/incomplete fields
  5. Routes the claim using router.py
  6. Outputs the final result as a JSON file (output.json)
  7. Also prints the result to the terminal

HOW TO RUN:
  python main.py data/sample1.txt
  python main.py data/sample2.pdf
  python main.py            (processes all files in data/ folder)
"""

import json    # For generating JSON output
import sys     # For reading command-line arguments
import os      # For file and folder operations
import datetime  # For adding a timestamp to the output

# Import our custom modules
from extractor import read_document, extract_fields, find_missing_fields
from router import route_claim


# ─────────────────────────────────────────────
# CORE PROCESSING FUNCTION
# ─────────────────────────────────────────────

def process_claim(file_path: str) -> dict:
    """
    Full pipeline: reads a document → extracts fields → detects gaps → routes.

    Args:
        file_path (str): Path to the FNOL document (.txt or .pdf)

    Returns:
        dict: Final output in the required JSON structure:
            {
                "extractedFields": {},
                "missingFields": [],
                "recommendedRoute": "",
                "reasoning": ""
            }
    """

    print(f"\n{'='*60}")
    print(f" Processing: {file_path}")
    print(f"{'='*60}")

    # ── STEP 1: Read the document ──────────────────────────────────
    print("\n[1/4] Reading document...")
    try:
        raw_text = read_document(file_path)
        print(f"      ✓ Successfully read {len(raw_text)} characters")
    except (FileNotFoundError, ValueError, ImportError) as e:
        print(f"      ✗ ERROR: {e}")
        return _error_output(str(e), file_path)

    # ── STEP 2: Extract fields ─────────────────────────────────────
    print("\n[2/4] Extracting fields...")
    extracted_fields = extract_fields(raw_text)
    extracted_count = sum(1 for v in extracted_fields.values() if v is not None)
    print(f"      ✓ Extracted {extracted_count}/{len(extracted_fields)} fields")

    # ── STEP 3: Detect missing fields ──────────────────────────────
    print("\n[3/4] Checking for missing fields...")
    missing_fields = find_missing_fields(extracted_fields)
    if missing_fields:
        print(f"      ⚠ Missing fields: {missing_fields}")
    else:
        print("      ✓ All mandatory fields are present")

    # ── STEP 4: Route the claim ────────────────────────────────────
    print("\n[4/4] Routing claim...")
    routing_result = route_claim(extracted_fields, missing_fields)
    print(f"      ✓ Route determined: {routing_result['recommendedRoute']}")

    # ── ASSEMBLE FINAL OUTPUT ──────────────────────────────────────
    output = {
        "file_processed":    file_path,
        "processed_at":      datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "extractedFields":   extracted_fields,
        "missingFields":     missing_fields,
        "recommendedRoute":  routing_result["recommendedRoute"],
        "reasoning":         routing_result["reasoning"]
    }

    return output


# ─────────────────────────────────────────────
# SAVE OUTPUT TO JSON FILE
# ─────────────────────────────────────────────

def save_output(results: list, output_path: str = "output.json"):
    """
    Saves the processing results to a JSON file.

    Args:
        results    (list): List of result dictionaries (one per document)
        output_path (str): Where to save the JSON file
    """
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=4, default=str)  # default=str handles non-serializable types

    print(f"\n{'='*60}")
    print(f" Output saved to: {output_path}")
    print(f"{'='*60}")


# ─────────────────────────────────────────────
# PRINT SUMMARY TO TERMINAL
# ─────────────────────────────────────────────

def print_summary(result: dict):
    """
    Prints a clean, human-readable summary of one claim's result.

    Args:
        result (dict): The output dictionary from process_claim()
    """
    print(f"\n{'─'*60}")
    print("  CLAIM PROCESSING SUMMARY")
    print(f"{'─'*60}")
    print(f"  File:            {result.get('file_processed', 'N/A')}")
    print(f"  Processed At:    {result.get('processed_at', 'N/A')}")
    print(f"\n  EXTRACTED FIELDS:")

    fields = result.get("extractedFields", {})
    for field_name, field_value in fields.items():
        # Format currency fields nicely
        if field_name in ("estimated_damage", "initial_estimate") and isinstance(field_value, float):
            display_value = f"${field_value:,.2f}"
        else:
            display_value = field_value if field_value else "—"
        print(f"    {field_name:<25} {display_value}")

    print(f"\n  MISSING FIELDS:  {result.get('missingFields', []) or 'None'}")
    print(f"\n  ► RECOMMENDED ROUTE: {result.get('recommendedRoute', 'Unknown')}")
    print(f"\n  REASONING:")
    # Word-wrap the reasoning for readability
    reasoning = result.get("reasoning", "")
    words = reasoning.split()
    line = "    "
    for word in words:
        if len(line) + len(word) > 70:
            print(line)
            line = "    " + word + " "
        else:
            line += word + " "
    print(line)
    print(f"{'─'*60}")


# ─────────────────────────────────────────────
# ERROR OUTPUT HELPER
# ─────────────────────────────────────────────

def _error_output(error_message: str, file_path: str) -> dict:
    """
    Returns a structured error output when a document cannot be processed.
    """
    return {
        "file_processed":   file_path,
        "processed_at":     datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "extractedFields":  {},
        "missingFields":    ["ALL_FIELDS"],
        "recommendedRoute": "Manual Review",
        "reasoning":        f"ERROR: Could not process document. Reason: {error_message}"
    }


# ─────────────────────────────────────────────
# MAIN EXECUTION
# ─────────────────────────────────────────────

def main():
    """
    Entry point. Determines which file(s) to process based on command-line args.

    Usage:
        python main.py data/sample1.txt      → process one file
        python main.py                       → process all files in data/ folder
    """

    all_results = []  # Will hold results from all processed files

    # ── Check if a specific file was passed as an argument ──────────
    if len(sys.argv) > 1:
        # User provided a file path: e.g., python main.py data/sample1.txt
        file_path = sys.argv[1]
        result = process_claim(file_path)
        print_summary(result)
        all_results.append(result)

    else:
        # No argument provided → process all supported files in the data/ folder
        print("\nNo file specified. Processing all documents in the 'data/' folder...\n")

        data_folder = "data"

        # Check if data folder exists
        if not os.path.exists(data_folder):
            print(f"ERROR: 'data/' folder not found. Please create it and add FNOL documents.")
            sys.exit(1)

        # Find all .txt and .pdf files in the data folder
        supported_files = [
            os.path.join(data_folder, f)
            for f in sorted(os.listdir(data_folder))  # sorted for consistent ordering
            if f.lower().endswith((".txt", ".pdf"))
        ]

        if not supported_files:
            print("No .txt or .pdf files found in the 'data/' folder.")
            sys.exit(1)

        print(f"Found {len(supported_files)} document(s) to process: {supported_files}")

        # Process each file
        for file_path in supported_files:
            result = process_claim(file_path)
            print_summary(result)
            all_results.append(result)

    # ── Save all results to output.json ─────────────────────────────
    save_output(all_results)

    # ── Print final JSON to terminal for quick verification ──────────
    print("\n FINAL JSON OUTPUT:")
    print(json.dumps(all_results, indent=4, default=str))


# This ensures main() only runs when the file is executed directly
# (not when it's imported by another file)
if __name__ == "__main__":
    main()
