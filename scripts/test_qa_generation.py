"""
Test Q&A generation with 3 sample policies
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.generate_policy_qa import PolicyQAGenerator


async def main():
    """Test with 3 policies"""
    generator = PolicyQAGenerator()

    print("\n" + "="*80)
    print("TESTING Q&A GENERATION WITH 3 SAMPLE POLICIES")
    print("="*80)
    print("\nThis will generate 40 Q&A pairs for 3 policies (~2 minutes)")
    print("If successful, you can run the full generation for all 54 policies.")
    print()

    # Generate for 3 policies only
    await generator.generate_all_policies_qa(limit=3)

    print("\n" + "="*80)
    print("TEST COMPLETE!")
    print("="*80)
    print("\nPlease review the generated files in:")
    print(f"  JSON: {generator.json_dir}")
    print(f"  Excel: {generator.excel_dir}")
    print("\nIf the output looks good, run:")
    print("  python scripts/generate_policy_qa.py")
    print("to generate Q&A for all 54 policies.")
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
