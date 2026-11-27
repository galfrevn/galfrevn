#!/usr/bin/env python3
"""fetch public github stats for the data card -> json.

usage: python3 fetch_stats.py <login> out.json
needs: the gh cli, authenticated (locally) or GH_TOKEN set (in actions)
"""
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone

LOGIN, OUT = sys.argv[1], sys.argv[2]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name isArchived stargazerCount pushedAt
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}
"""

raw = subprocess.run(
    ["gh", "api", "graphql", "-f", f"query={QUERY}", "-F", f"login={LOGIN}"],
    check=True, capture_output=True, text=True).stdout
user = json.loads(raw)["data"]["user"]

cal = user["contributionsCollection"]["contributionCalendar"]
days = [d for w in cal["weeks"] for d in w["contributionDays"]]
weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]

# current streak: consecutive days with contributions, ending today (or yesterday)
streak = 0
for i, d in enumerate(reversed(days)):
    if d["contributionCount"] > 0:
        streak += 1
    elif i == 0:
        continue          # today may simply not have started yet
    else:
        break

repos = [r for r in user["repositories"]["nodes"] if not r["isArchived"] and r["name"].lower() != LOGIN.lower()]
langs = Counter()
for r in repos:
    for e in r["languages"]["edges"]:
        langs[e["node"]["name"]] += e["size"]
total_bytes = sum(langs.values()) or 1

stats = {
    "contributions": cal["totalContributions"],
    "weeks": weeks,
    "streak": streak,
    "stars": sum(r["stargazerCount"] for r in repos),
    "repos": len(repos),
    "last_push": {"repo": repos[0]["name"], "at": repos[0]["pushedAt"]} if repos else None,
    "languages": [[name, round(100 * size / total_bytes)] for name, size in langs.most_common(3)],
    "synced": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
}
with open(OUT, "w") as fh:
    json.dump(stats, fh, indent=2)
print(json.dumps({k: v for k, v in stats.items() if k != "weeks"}, indent=2))
