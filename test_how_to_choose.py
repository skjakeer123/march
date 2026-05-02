import asyncio
import sys
sys.path.insert(0, '.')

from backend.general_qa import GeneralQAHandler

async def test():
    handler = GeneralQAHandler()

    # Clear cache first
    from backend.cache import cache
    cache.clear()
    print("Cache cleared.\n")

    # Test the specific question
    question = "how to choose a right policy"
    print(f"Testing question: '{question}'")
    print("=" * 80)

    result = await handler.answer_general_question(question)

    print("RESPONSE:")
    print(result.get('response'))
    print("\nFOLLOW-UP:")
    print(result.get('follow_up_question'))
    print("=" * 80)

asyncio.run(test())
