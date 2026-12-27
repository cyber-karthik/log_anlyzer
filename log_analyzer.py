"""Log Analyzer with AI Summary. Usage: python log_analyzer.py [logfile]"""
import json
import os
import re
import sys
import urllib.request
from collections import Counter

LEVELS = re.compile(r"\b(DEBUG|INFO|WARNING|WARN|ERROR|CRITICAL|FATAL)\b", re.I)

SAMPLE = """2026-12-27 10:00:01 INFO Server started on port 8080
2026-12-27 10:01:15 WARNING Disk usage at 85%
2026-12-27 10:02:30 ERROR Database connection failed: timeout after 30s
2026-12-27 10:02:45 ERROR Database connection failed: timeout after 30s
2026-12-27 10:03:10 INFO User 42 logged in
2026-12-27 10:05:00 CRITICAL Payment service unreachable
""".splitlines()


def analyze(lines):
    levels, problems = Counter(), Counter()
    for line in lines:
        match = LEVELS.search(line)
        if not match:
            continue
        level = match.group(1).upper().replace("WARNING", "WARN")
        levels[level] += 1
        if level in ("WARN", "ERROR", "CRITICAL", "FATAL"):
            message = line[match.end():].strip(" :-]")
            # Replace numbers so that similar errors are grouped together
            problems[f"{level}: {re.sub(r'[0-9]+', 'N', message)}"] += 1
    return {"total_lines": len(lines), "levels": dict(levels),
            "top_problems": problems.most_common(10)}


def ai_summary(stats):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return "Skipped: set ANTHROPIC_API_KEY to get an AI summary."
    prompt = ("Summarize these log statistics in simple English. Give the main "
              "problems, likely causes and next steps:\n" + json.dumps(stats))
    body = {"model": "claude-haiku-5-5", "max_tokens": 1000,
            "messages": [{"role": "user", "content": prompt}]}
    request = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(body).encode(),
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.load(response)
        return "".join(b.get("text", "") for b in data["content"])
    except Exception as error:
        return f"AI summary failed: {error}"


def main():
    if len(sys.argv) > 1:
        try:
            with open(sys.argv[1], encoding="utf-8", errors="replace") as file:
                lines = file.read().splitlines()
        except OSError as error:
            sys.exit(f"Cannot read file: {error}")
    else:
        print("No file given, using sample logs.\n")
        lines = SAMPLE

    stats = analyze(lines)
    print("=== LOG REPORT ===")
    print("Total lines:", stats["total_lines"])
    for level, count in stats["levels"].items():
        print(f"  {level}: {count}")
    print("\nTop problems:")
    for message, count in stats["top_problems"]:
        print(f"  {count}x {message}")
    print("\n=== AI SUMMARY ===")
    print(ai_summary(stats))


if __name__ == "__main__":
    main()
