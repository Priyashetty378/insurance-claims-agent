"""
extractor.py
============
This module handles two tasks:
  1. Reading text from TXT and PDF files
  2. Extracting structured fields from that text using regex patterns

WHY THIS FILE EXISTS:
Before we can analyze a claim, we need to read the document and pull out
specific pieces of information like policy number, incident date, damage amount, etc.
This file does exactly that — reliably and in a beginner-friendly way.
"""

import re          # Built-in Python library for pattern matching
import json        # Built-in Python library for JSON output
import os          # Built-in Python library for file path operations

# Try to import pdfplumber for PDF reading
# If not installed, we'll show a helpful error message
try:
    import pdfplumber
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("WARNING: pdfplumber not installed. PDF support disabled.")
    print("Run: pip install pdfplumber")


# ─────────────────────────────────────────────
# STEP 1: READ THE DOCUMENT (TXT or PDF)
# ─────────────────────────────────────────────

def read_document(file_path: str) -> str:
    """
    Reads a document from disk and returns its text content as a string.

    Supports:
      - .txt files (plain text)
      - .pdf files (using pdfplumber)

    Args:
        file_path (str): Full or relative path to the document

    Returns:
        str: The full text content of the document
    """

    # Check if the file actually exists
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    # Get the file extension (e.g., ".txt" or ".pdf")
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()  # Normalize to lowercase so ".PDF" and ".pdf" both work

    # Handle TXT files
    if ext == ".txt":
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
        return text

    # Handle PDF files
    elif ext == ".pdf":
        if not PDF_SUPPORT:
            raise ImportError("pdfplumber is required to read PDF files. Run: pip install pdfplumber")

        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:  # Some pages may be blank
                    text += page_text + "\n"
        return text

    # Unsupported file type
    else:
        raise ValueError(f"Unsupported file type: '{ext}'. Only .txt and .pdf are supported.")


# ─────────────────────────────────────────────
# STEP 2: EXTRACT FIELDS USING REGEX
# ─────────────────────────────────────────────

def extract_fields(text: str) -> dict:
    """
    Extracts all required FNOL fields from raw document text using regex.

    WHAT IS REGEX?
    Regex (Regular Expressions) are patterns used to search for specific
    text inside a string. For example:
        r"Policy Number:\s*(.+)"
    This pattern looks for "Policy Number:" followed by any text,
    and captures that text as a group.

    Args:
        text (str): The raw text content of the FNOL document

    Returns:
        dict: A dictionary of extracted field names and their values.
              If a field is not found, its value will be None.
    """

    # Helper function to run a regex and return the first match, or None
    def find(pattern, text, flags=re.IGNORECASE):
        # Searches for a pattern in text.
        # Returns the first captured group if found, otherwise returns None.
        # Strips leading/trailing whitespace from the result.
        match = re.search(pattern, text, flags)
        if match:
            value = match.group(1).strip()
            # Return None if value is empty, "N/A", or "Unknown"
            if value.lower() in ("", "n/a", "unknown", "none"):
                return None
            return value
        return None

    # ── POLICY INFORMATION ──────────────────────────────────────────────
    policy_number       = find(r"Policy Number[:\s]+([A-Z0-9\-]+)", text)
    policyholder_name   = find(r"Policyholder Name[:\s]+(.+)", text)
    effective_dates     = find(r"Effective Date[s]?[:\s]+(.+)", text)

    # ── INCIDENT INFORMATION ─────────────────────────────────────────────
    incident_date       = find(r"Incident Date[:\s]+(.+)", text)
    incident_time       = find(r"Incident Time[:\s]+(.+)", text)
    incident_location   = find(r"Incident Location[:\s]+(.+)", text)
    incident_description = find(r"Incident Description[:\s]+(.+?)(?=\n[A-Z]|\Z)", text, re.IGNORECASE | re.DOTALL)

    # Clean up multi-line description (collapse newlines into spaces)
    if incident_description:
        incident_description = " ".join(incident_description.split())

    # ── INVOLVED PARTIES ─────────────────────────────────────────────────
    claimant            = find(r"Claimant[:\s]+([^\n]+)", text)
    third_party         = find(r"Third Party[:\s]+([^\n]+)", text)
    contact_details     = find(r"Contact Details[:\s]+(.+)", text)

    # ── ASSET DETAILS ────────────────────────────────────────────────────
    asset_type          = find(r"Asset Type[:\s]+(.+)", text)
    asset_id            = find(r"Asset ID[:\s]+(.+)", text)

    # For estimated damage, we also try to extract just the numeric/dollar value
    estimated_damage_raw = find(r"Estimated Damage[:\s]+(.+)", text)
    estimated_damage_value = _parse_currency(estimated_damage_raw)

    # ── CLAIM DETAILS ────────────────────────────────────────────────────
    claim_type          = find(r"Claim Type[:\s]+(.+)", text)
    attachments         = find(r"Attachments[:\s]+(.+)", text)
    initial_estimate_raw = find(r"Initial Estimate[:\s]+(.+)", text)
    initial_estimate_value = _parse_currency(initial_estimate_raw)

    # ── ASSEMBLE ALL FIELDS INTO A DICTIONARY ────────────────────────────
    extracted = {
        # Policy Information
        "policy_number":        policy_number,
        "policyholder_name":    policyholder_name,
        "effective_dates":      effective_dates,

        # Incident Information
        "incident_date":        incident_date,
        "incident_time":        incident_time,
        "incident_location":    incident_location,
        "incident_description": incident_description,

        # Involved Parties
        "claimant":             claimant,
        "third_party":          third_party,
        "contact_details":      contact_details,

        # Asset Details
        "asset_type":           asset_type,
        "asset_id":             asset_id,
        "estimated_damage":     estimated_damage_value,

        # Claim Details
        "claim_type":           claim_type,
        "attachments":          attachments,
        "initial_estimate":     initial_estimate_value,
    }

    return extracted


# ─────────────────────────────────────────────
# STEP 3: DETECT MISSING FIELDS
# ─────────────────────────────────────────────

# These are all the fields that MUST be present for a complete claim
MANDATORY_FIELDS = [
    "policy_number",
    "policyholder_name",
    "effective_dates",
    "incident_date",
    "incident_time",
    "incident_location",
    "incident_description",
    "claimant",
    "contact_details",
    "asset_type",
    "asset_id",
    "estimated_damage",
    "claim_type",
    "initial_estimate",
]

def find_missing_fields(extracted: dict) -> list:
    """
    Checks the extracted fields dictionary and returns a list of
    field names that are missing (i.e., their value is None).

    Args:
        extracted (dict): The dictionary returned by extract_fields()

    Returns:
        list: A list of field name strings that are missing or empty
    """
    missing = []

    for field in MANDATORY_FIELDS:
        value = extracted.get(field)
        # A field is "missing" if it's None, empty string, or not present
        if not value:
            missing.append(field)

    return missing


# ─────────────────────────────────────────────
# HELPER FUNCTION: PARSE CURRENCY
# ─────────────────────────────────────────────

def _parse_currency(value_str: str):
    """
    Converts a currency string like "$8,500" into a float like 8500.0.
    Returns None if the string is empty or not parseable.

    Args:
        value_str (str): Raw string like "$8,500" or "8500"

    Returns:
        float or None
    """
    if not value_str:
        return None

    # Remove dollar sign and commas, then convert to float
    cleaned = value_str.replace("$", "").replace(",", "").strip()

    try:
        return float(cleaned)
    except ValueError:
        return None


# ─────────────────────────────────────────────
# QUICK TEST (runs only when this file is run directly)
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # Test with sample1.txt
    print("=" * 50)
    print("TESTING EXTRACTOR WITH sample1.txt")
    print("=" * 50)

    text = read_document("data/sample1.txt")
    fields = extract_fields(text)
    missing = find_missing_fields(fields)

    print("\nExtracted Fields:")
    for k, v in fields.items():
        print(f"  {k}: {v}")

    print(f"\nMissing Fields: {missing}")
