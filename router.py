"""
router.py
=========
This module contains the routing engine for insurance claims.

WHY THIS FILE EXISTS:
After extracting and validating claim data, we need to decide WHERE to send
the claim for processing. Different claims need different handling:
  - Simple small claims → Fast-track (automated)
  - Incomplete claims → Manual Review (human needed)
  - Suspicious claims → Investigation Flag (fraud team)
  - Injury claims → Specialist Queue (medical experts)

This file implements the business rules that make those routing decisions.
"""


# ─────────────────────────────────────────────
# ROUTING CONSTANTS
# ─────────────────────────────────────────────

# The four possible routes a claim can be sent to
ROUTE_FAST_TRACK        = "Fast-track"
ROUTE_MANUAL_REVIEW     = "Manual Review"
ROUTE_INVESTIGATION     = "Investigation Flag"
ROUTE_SPECIALIST        = "Specialist Queue"

# Damage threshold below which a claim qualifies for fast-track
FAST_TRACK_THRESHOLD    = 25000.0

# Keywords that trigger an investigation flag
FRAUD_KEYWORDS          = ["fraud", "inconsistent", "staged"]

# Claim types that require the specialist queue
SPECIALIST_CLAIM_TYPES  = ["injury"]


# ─────────────────────────────────────────────
# MAIN ROUTING FUNCTION
# ─────────────────────────────────────────────

def route_claim(extracted_fields: dict, missing_fields: list) -> dict:
    """
    Applies routing rules (in priority order) to determine where a claim
    should be sent for processing.

    ROUTING PRIORITY ORDER:
        1. Investigation Flag  (highest — always check for fraud first)
        2. Manual Review       (can't process incomplete claims)
        3. Specialist Queue    (injury claims need experts)
        4. Fast-track          (small, complete, clean claims)
        5. Manual Review       (fallback for large or unclear claims)

    Args:
        extracted_fields (dict): Fields extracted from the FNOL document
        missing_fields   (list): List of missing mandatory field names

    Returns:
        dict: {
            "recommendedRoute": str,  — one of the four route constants
            "reasoning": str          — human-readable explanation
        }
    """

    # Grab values we'll need for routing decisions
    incident_description = extracted_fields.get("incident_description") or ""
    claim_type           = extracted_fields.get("claim_type") or ""
    estimated_damage     = extracted_fields.get("estimated_damage")      # float or None
    initial_estimate     = extracted_fields.get("initial_estimate")      # float or None

    # Use estimated_damage if available, fall back to initial_estimate
    damage_amount = estimated_damage if estimated_damage is not None else initial_estimate

    # ─────────────────────────────────────────
    # RULE 1: INVESTIGATION FLAG (Priority 1)
    # If the description contains fraud-related keywords
    # ─────────────────────────────────────────
    fraud_flag, fraud_reason = _check_fraud_keywords(incident_description)

    if fraud_flag:
        return {
            "recommendedRoute": ROUTE_INVESTIGATION,
            "reasoning": (
                f"RULE TRIGGERED: Investigation Flag. "
                f"The incident description contains suspicious keyword(s): {fraud_reason}. "
                f"This claim has been flagged for review by the fraud investigation team."
            )
        }

    # ─────────────────────────────────────────
    # RULE 2: MANUAL REVIEW (Priority 2)
    # If any mandatory field is missing
    # ─────────────────────────────────────────
    if missing_fields:
        # Format the missing fields list nicely for the reasoning message
        missing_formatted = ", ".join(missing_fields)
        return {
            "recommendedRoute": ROUTE_MANUAL_REVIEW,
            "reasoning": (
                f"RULE TRIGGERED: Manual Review. "
                f"The following mandatory fields are missing or empty: [{missing_formatted}]. "
                f"A human agent must collect the missing information before the claim can be processed."
            )
        }

    # ─────────────────────────────────────────
    # RULE 3: SPECIALIST QUEUE (Priority 3)
    # If the claim type is "injury"
    # ─────────────────────────────────────────
    if _is_injury_claim(claim_type):
        return {
            "recommendedRoute": ROUTE_SPECIALIST,
            "reasoning": (
                f"RULE TRIGGERED: Specialist Queue. "
                f"The claim type is '{claim_type}', which requires evaluation by a medical "
                f"specialist and legal team. This claim has been routed to the Specialist Queue."
            )
        }

    # ─────────────────────────────────────────
    # RULE 4: FAST-TRACK (Priority 4)
    # If damage amount is below the threshold
    # ─────────────────────────────────────────
    if damage_amount is not None and damage_amount < FAST_TRACK_THRESHOLD:
        return {
            "recommendedRoute": ROUTE_FAST_TRACK,
            "reasoning": (
                f"RULE TRIGGERED: Fast-track. "
                f"The estimated damage (${damage_amount:,.2f}) is below the fast-track "
                f"threshold of ${FAST_TRACK_THRESHOLD:,.0f}. "
                f"All mandatory fields are present and no fraud indicators were detected. "
                f"This claim qualifies for automated fast-track processing."
            )
        }

    # ─────────────────────────────────────────
    # FALLBACK: MANUAL REVIEW
    # If no other rule matched (e.g., large damage, no route determined)
    # ─────────────────────────────────────────
    return {
        "recommendedRoute": ROUTE_MANUAL_REVIEW,
        "reasoning": (
            f"FALLBACK: Manual Review. "
            f"No specific routing rule was triggered, but the claim does not qualify for "
            f"fast-track processing. "
            f"Damage amount: {'${:,.2f}'.format(damage_amount) if damage_amount else 'Unknown'}. "
            f"This claim requires manual assessment by a claims adjuster."
        )
    }


# ─────────────────────────────────────────────
# HELPER FUNCTIONS
# ─────────────────────────────────────────────

def _check_fraud_keywords(description: str) -> tuple:
    """
    Checks the incident description for any fraud-related keywords.

    Args:
        description (str): The incident description text

    Returns:
        tuple: (bool, str)
            - bool: True if fraud keywords were found
            - str: Comma-separated list of matched keywords (or empty string)
    """
    description_lower = description.lower()
    found_keywords = []

    for keyword in FRAUD_KEYWORDS:
        if keyword in description_lower:
            found_keywords.append(f"'{keyword}'")

    if found_keywords:
        return True, ", ".join(found_keywords)

    return False, ""


def _is_injury_claim(claim_type: str) -> bool:
    """
    Checks whether the claim type is an injury-related claim.

    Args:
        claim_type (str): The extracted claim type string

    Returns:
        bool: True if the claim type matches injury categories
    """
    claim_type_lower = claim_type.lower().strip()

    for specialist_type in SPECIALIST_CLAIM_TYPES:
        if specialist_type in claim_type_lower:
            return True

    return False


# ─────────────────────────────────────────────
# QUICK TEST (runs only when this file is run directly)
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("TESTING ROUTER")
    print("=" * 50)

    # Test Case 1: Fast-track (small damage, complete)
    print("\nTest 1: Small damage, complete claim")
    result = route_claim(
        extracted_fields={"claim_type": "Collision", "estimated_damage": 8500.0, "incident_description": "Rear-end collision"},
        missing_fields=[]
    )
    print(f"  Route: {result['recommendedRoute']}")
    print(f"  Reason: {result['reasoning']}")

    # Test Case 2: Manual Review (missing fields)
    print("\nTest 2: Missing fields")
    result = route_claim(
        extracted_fields={"claim_type": "Collision", "estimated_damage": None, "incident_description": "Damage in parking lot"},
        missing_fields=["incident_time", "contact_details", "estimated_damage"]
    )
    print(f"  Route: {result['recommendedRoute']}")

    # Test Case 3: Investigation Flag (fraud keyword)
    print("\nTest 3: Fraud keywords in description")
    result = route_claim(
        extracted_fields={"claim_type": "Theft", "estimated_damage": 32000.0, "incident_description": "The incident appears staged"},
        missing_fields=[]
    )
    print(f"  Route: {result['recommendedRoute']}")

    # Test Case 4: Specialist Queue (injury claim)
    print("\nTest 4: Injury claim")
    result = route_claim(
        extracted_fields={"claim_type": "Injury", "estimated_damage": 18000.0, "incident_description": "Slipped and fell"},
        missing_fields=[]
    )
    print(f"  Route: {result['recommendedRoute']}")
