"""
PDF path resolution for insurance policy documents.
Maps database provider/plan names to filesystem folder structure.
"""

import os
import re
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

# Base path for policy documents (relative to project root)
PDF_BASE_PATH = Path(__file__).parent.parent / "Policy Documents"

# Map database provider names to filesystem folder names
# Database names are often formal/legal names, folder names are shorter
PROVIDER_FOLDER_MAPPING = {
    # Aditya Birla variations
    'aditya birla': 'AdityaBirla Capital',
    'aditya birla health insurance': 'AdityaBirla Capital',

    # Bajaj
    'bajaj allianz': 'Bajaj General',
    'bajaj': 'Bajaj General',

    # Care
    'care health': 'Care',
    'care': 'Care',

    # Digit
    'go digit': 'Digit',
    'digit': 'Digit',

    # HDFC ERGO
    'hdfc ergo': 'HDFC ERGO',
    'hdfc': 'HDFC ERGO',

    # ICICI Lombard
    'icici lombard': 'ICICI Lombard',
    'icici': 'ICICI Lombard',

    # Niva Bupa
    'niva bupa': 'Niva',
    'niva': 'Niva',
    'max bupa': 'Niva',

    # Reliance
    'reliance general': 'Reliance General Insurance',
    'reliance': 'Reliance General Insurance',

    # Star Health
    'star health': 'Star',
    'star': 'Star',

    # TATA AIG
    'tata aig': 'TATA AGI insurance WITH YOU ALWAYS',
    'tata': 'TATA AGI insurance WITH YOU ALWAYS',
}

# Plan name mappings for better fuzzy matching
# Maps normalized plan names to folder names
PLAN_NAME_HINTS = {
    # Care plans
    'joy': 'Joy Tomorrow',
    'care freedom': 'Care Freedom',
    'care plus': 'Care Plus',
    'care supreme': 'Care Supreme',
    'ultimate care': 'Ultimate Care',

    # Star plans
    'comprehensive': 'Comprehensive',
    'diabetes safe': 'Diabetes Safe',
    'smart health pro': 'Smart Health Pro',
    'super star': 'Super Star',

    # HDFC plans
    'optima secure': 'Optima Secure',
    'optima select': 'Optima Select',

    # ICICI plans
    'elevate': 'Elevate',
    'health advantedge': 'Health AdvantEdge',
    'maxprotect': 'Max Protect Classic',
    'max protect': 'Max Protect Classic',

    # Niva plans
    'reassure': 'ReAssure',
    'health companion': 'Health Companion',
    'health premia': 'Health Premia',
    'aspire': 'Aspire Gold+',
    'rise': 'Rise',
    'goactive': 'Go Active',
    'go active': 'Go Active',

    # Reliance plans
    'health gain': 'Health Gain',
    'health infinity': 'Health Infinity',

    # TATA plans
    'medicare plus': 'Medicare Plus',
    'medicare premier': 'Medicare Premier',
    'medicare select': 'Medicare Select',

    # Aditya Birla plans
    'activ fit': 'Activ Fit Plus',
    'activ health platinum': 'Activ Health Platinum',
    'activ one max': 'Activ One Max',
    'activ one nxt': 'Activ One NXT',

    # Bajaj plans
    'my health care': 'My HealthCare',

    # Digit plans
    'bharat': 'Bharat X',
    'digit health': 'Bharat X',
}

# Keywords to identify policy wording documents (prefer these over brochures)
POLICY_WORDING_KEYWORDS = [
    'policy_wording',
    'policy wording',
    'policy wordings',
    't&c',
    'terms',
    'wording'
]

# Keywords to deprioritize (brochures, network lists, etc.)
DEPRIORITIZE_KEYWORDS = [
    'brochure',
    'prospectus',
    'network',
    'daycare',
    'customer_information',
    'customer information',
    'hospital',
    'claim_form',
    'claim form',
    'proposal_form',
    'proposal form',
    'care_health.updated',  # This is typically a hospital network list
]


def _normalize_string(s: str) -> str:
    """Normalize string for comparison - lowercase, remove special chars."""
    if not s:
        return ''
    # Remove special characters, keep alphanumeric and spaces
    normalized = re.sub(r'[^\w\s]', ' ', s.lower())
    # Collapse multiple spaces
    normalized = re.sub(r'\s+', ' ', normalized).strip()
    return normalized


def _fuzzy_match(text1: str, text2: str) -> float:
    """
    Simple fuzzy match score between two strings.
    Returns a score between 0 and 1 (1 = exact match).
    """
    norm1 = _normalize_string(text1)
    norm2 = _normalize_string(text2)

    if not norm1 or not norm2:
        return 0.0

    # Exact match
    if norm1 == norm2:
        return 1.0

    # One contains the other
    if norm1 in norm2 or norm2 in norm1:
        return 0.8

    # Word overlap
    words1 = set(norm1.split())
    words2 = set(norm2.split())

    if not words1 or not words2:
        return 0.0

    overlap = words1 & words2
    if overlap:
        # Jaccard-like similarity
        return len(overlap) / len(words1 | words2)

    return 0.0


def _find_provider_folder(provider_name: str) -> Optional[Path]:
    """Find the provider folder that matches the database provider name."""
    if not provider_name:
        return None

    norm_provider = _normalize_string(provider_name)

    # Try direct mapping
    for db_pattern, folder_name in PROVIDER_FOLDER_MAPPING.items():
        if db_pattern in norm_provider:
            folder_path = PDF_BASE_PATH / folder_name
            if folder_path.exists():
                return folder_path

    # If no mapping found, try to match folder names directly
    if PDF_BASE_PATH.exists():
        for folder in PDF_BASE_PATH.iterdir():
            if folder.is_dir() and not folder.name.startswith('.'):
                score = _fuzzy_match(provider_name, folder.name)
                if score >= 0.5:
                    return folder

    return None


def _find_plan_folder(provider_folder: Path, plan_name: str) -> Optional[Path]:
    """Find the plan folder within a provider folder."""
    if not provider_folder or not plan_name:
        return None

    norm_plan = _normalize_string(plan_name)

    # Check plan name hints first
    for hint_key, folder_name in PLAN_NAME_HINTS.items():
        if hint_key in norm_plan:
            folder_path = provider_folder / folder_name
            if folder_path.exists():
                return folder_path

    # Try to find matching folder
    best_match = None
    best_score = 0.0

    for folder in provider_folder.iterdir():
        if folder.is_dir() and not folder.name.startswith('.'):
            score = _fuzzy_match(plan_name, folder.name)
            if score > best_score:
                best_score = score
                best_match = folder

    # Require at least 0.3 match score
    if best_score >= 0.3 and best_match:
        return best_match

    return None


def _find_best_pdf(plan_folder: Path) -> Optional[Path]:
    """
    Find the best PDF in a plan folder.
    Prefers policy wording documents over brochures.
    """
    if not plan_folder or not plan_folder.exists():
        return None

    pdfs = list(plan_folder.glob('*.pdf'))
    if not pdfs:
        return None

    # Score each PDF
    scored_pdfs = []
    for pdf in pdfs:
        pdf_name_lower = pdf.name.lower()
        score = 0

        # Prefer policy wording documents
        for keyword in POLICY_WORDING_KEYWORDS:
            if keyword in pdf_name_lower:
                score += 10
                break

        # Deprioritize brochures and network lists
        for keyword in DEPRIORITIZE_KEYWORDS:
            if keyword in pdf_name_lower:
                score -= 5
                break

        # Prefer larger files (more detailed documents)
        try:
            file_size = pdf.stat().st_size
            if file_size > 1_000_000:  # > 1MB
                score += 2
            elif file_size > 500_000:  # > 500KB
                score += 1
        except OSError:
            pass

        scored_pdfs.append((pdf, score))

    # Sort by score descending
    scored_pdfs.sort(key=lambda x: x[1], reverse=True)

    return scored_pdfs[0][0] if scored_pdfs else None


def find_pdf_for_policy(policy: Dict[str, Any]) -> Optional[str]:
    """
    Find the PDF document path for a given policy.

    Args:
        policy: Policy record from database (dict with provider_name, plan_name, etc.)

    Returns:
        Absolute path to the PDF file, or None if not found
    """
    provider_name = policy.get('provider_name', '')
    plan_name = policy.get('plan_name', '')

    if not provider_name or not plan_name:
        logger.warning(f"Missing provider_name or plan_name in policy")
        return None

    logger.info(f"Looking for PDF: provider='{provider_name}', plan='{plan_name}'")

    # Step 1: Find provider folder
    provider_folder = _find_provider_folder(provider_name)
    if not provider_folder:
        logger.warning(f"No provider folder found for: {provider_name}")
        return None

    logger.debug(f"Found provider folder: {provider_folder}")

    # Step 2: Find plan folder
    plan_folder = _find_plan_folder(provider_folder, plan_name)
    if not plan_folder:
        logger.warning(f"No plan folder found for: {plan_name} under {provider_folder.name}")
        return None

    logger.debug(f"Found plan folder: {plan_folder}")

    # Step 3: Find best PDF in plan folder
    pdf_path = _find_best_pdf(plan_folder)
    if not pdf_path:
        logger.warning(f"No PDF files found in: {plan_folder}")
        return None

    logger.info(f"Found PDF: {pdf_path}")
    return str(pdf_path.absolute())


def find_pdf_for_policy_id(policy_id: str) -> Optional[str]:
    """
    Find PDF for a policy by its ID.
    Requires database lookup.

    Args:
        policy_id: The policy ID to look up

    Returns:
        Absolute path to PDF file, or None if not found
    """
    fromdatabase import PolicyDatabaseV2

    db = PolicyDatabaseV2()
    policy = db.get_policy_by_id(policy_id)

    if not policy:
        logger.warning(f"Policy not found: {policy_id}")
        return None

    return find_pdf_for_policy(policy)


def get_all_available_pdfs() -> List[Dict[str, str]]:
    """
    Get a list of all available PDFs with their provider/plan info.
    Useful for debugging and validation.

    Returns:
        List of dicts with provider, plan, and pdf_path
    """
    results = []

    if not PDF_BASE_PATH.exists():
        return results

    for provider_folder in PDF_BASE_PATH.iterdir():
        if not provider_folder.is_dir() or provider_folder.name.startswith('.'):
            continue

        for plan_folder in provider_folder.iterdir():
            if not plan_folder.is_dir() or plan_folder.name.startswith('.'):
                continue

            pdf = _find_best_pdf(plan_folder)
            if pdf:
                results.append({
                    'provider': provider_folder.name,
                    'plan': plan_folder.name,
                    'pdf_path': str(pdf),
                    'pdf_name': pdf.name
                })

    return results


def validate_pdf_coverage() -> Dict[str, Any]:
    """
    Validate PDF coverage against database policies.
    Returns statistics about how many policies have matching PDFs.
    """
    fromdatabase import PolicyDatabaseV2

    db = PolicyDatabaseV2()
    policies = db.get_all_policies()

    results = {
        'total_policies': len(policies),
        'with_pdf': 0,
        'without_pdf': 0,
        'missing': []
    }

    for policy in policies:
        pdf_path = find_pdf_for_policy(policy)
        if pdf_path:
            results['with_pdf'] += 1
        else:
            results['without_pdf'] += 1
            results['missing'].append({
                'policy_id': policy.get('policy_id'),
                'provider': policy.get('provider_name'),
                'plan': policy.get('plan_name')
            })

    results['coverage_percent'] = (
        results['with_pdf'] / results['total_policies'] * 100
        if results['total_policies'] > 0 else 0
    )

    return results


# For testing
if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG)

    print("=== Available PDFs ===")
    pdfs = get_all_available_pdfs()
    for pdf in pdfs:
        print(f"  {pdf['provider']:<30} | {pdf['plan']:<30} | {pdf['pdf_name']}")

    print(f"\nTotal PDFs available: {len(pdfs)}")

    print("\n=== PDF Coverage Validation ===")
    coverage = validate_pdf_coverage()
    print(f"Total policies: {coverage['total_policies']}")
    print(f"With PDF: {coverage['with_pdf']}")
    print(f"Without PDF: {coverage['without_pdf']}")
    print(f"Coverage: {coverage['coverage_percent']:.1f}%")

    if coverage['missing']:
        print("\nMissing PDFs:")
        for m in coverage['missing'][:10]:
            print(f"  - {m['provider']} | {m['plan']}")
