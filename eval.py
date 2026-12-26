"""
Evaluate the agent on 50 test queries.

Usage:
    python eval.py                (reads GROQ_API_KEY env var, or asks for it)

For every query we check:
  1. Tool accuracy  - did the agent call the expected tool (or no tool for chit-chat)?
  2. Answer check   - does the final answer contain the expected keyword (if any)?
Task completion = both checks pass.
"""
import csv
import getpass
import os
import time

from agent import run_agent

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
api_key = os.getenv("GROQ_API_KEY") or getpass.getpass("Groq API key: ")

total = tool_ok = kw_ok = done = 0
with open("test_queries.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        total += 1
        q, expected, kw = row["question"], row["expected_tool"], row["keyword"].lower()
        try:
            answer, used = run_agent([], q, api_key, MODEL)
        except Exception as e:
            print(f"ERROR {q} -> {e}")
            time.sleep(10)
            continue
        names = {n for n, _ in used}
        t_ok = (not names) if expected == "none" else (expected in names)
        k_ok = (kw in answer.lower()) if kw else True
        tool_ok += t_ok
        kw_ok += k_ok
        done += t_ok and k_ok
        print(("PASS " if t_ok and k_ok else "FAIL ") + f"{q} | tools={sorted(names)}")
        time.sleep(1.5)  # stay under free-tier rate limits

print(f"\nQueries: {total}")
print(f"Tool-selection accuracy : {tool_ok}/{total} = {tool_ok / total:.0%}")
print(f"Answer keyword accuracy : {kw_ok}/{total} = {kw_ok / total:.0%}")
print(f"Task completion rate    : {done}/{total} = {done / total:.0%}")
