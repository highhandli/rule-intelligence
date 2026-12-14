
"""Example: use the deterministic conversation engine directly."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rule_core import ConversationSession

session = ConversationSession()
# A declaration can write memory while still returning a non-answer outcome:
# it is not itself a question. The following delayed query demonstrates that
# the written fact remains retrievable by source turn.
for text in [
    "请登记：甲井的长度读数是7厘米",
    "请报告甲井的长度",
    "甲标杆长8米，乙标杆长3米，两者差距有多大？",
]:
    response = session.process(text)
    print(text)
    print("outcome:", response.outcome.value)
    print("message:", response.message)
    print()
