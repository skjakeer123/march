import asyncio
import sys
sys.path.insert(0, '.')

from backend.general_qa import GeneralQAHandler

async def test():
    handler = GeneralQAHandler()
    result = await handler.answer_general_question("Hi")
    
    print("=" * 80)
    print("RESPONSE DATA:")
    print("=" * 80)
    print(f"Response: {result.get('response')}")
    print(f"\nContains [ACTION:: {('[ACTION:' in result.get('response', ''))}")
    print(f"Contains quotes: {('\"' in result.get('response', ''))}")
    print(f"\nFollow-up question: {result.get('follow_up_question')}")
    print(f"\nFull result keys: {result.keys()}")

asyncio.run(test())
