"""Generate light/dark stats SVGs from the GitHub GraphQL API (stdlib only)."""
import json, os, urllib.request
from collections import Counter

USER = os.environ.get("GH_USER", "gabrielvlima")
TOKEN = os.environ["STATS_TOKEN"]
QUERY = """
query($u:String!){ user(login:$u){
  followers{totalCount}
  contributionsCollection{ contributionCalendar{totalContributions} }
  repositories(ownerAffiliations:OWNER,isFork:false,first:100){
    totalCount nodes{ name isPrivate stargazerCount languages(first:5,orderBy:{field:SIZE,direction:DESC}){ edges{size node{name color}} } } }
}}"""

req = urllib.request.Request("https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
    headers={"Authorization": f"bearer {TOKEN}"})
resp = json.load(urllib.request.urlopen(req))
if "data" not in resp:
    raise SystemExit(resp)
u = resp["data"]["user"]

import re
EXCLUDE = re.compile(r"^(desafio-|deepcode-|omnistack|aulainter$)", re.I)
all_repos = u["repositories"]["nodes"]
repos = [r for r in all_repos if not EXCLUDE.match(r["name"])]
langs, colors = Counter(), {}
for r in repos:
    for e in r["languages"]["edges"]:
        langs[e["node"]["name"]] += e["size"]; colors[e["node"]["name"]] = e["node"]["color"] or "#888"
total = sum(langs.values()) or 1
top = langs.most_common(5)
metrics = [("Contributions (last year)", u["contributionsCollection"]["contributionCalendar"]["totalContributions"]),
           ("Repositories", len(all_repos)),
           ("Stars earned", sum(r["stargazerCount"] for r in repos)),
           ("Followers", u["followers"]["totalCount"])]

def render(fg, muted, bg, border):
    W = 720
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="190" viewBox="0 0 {W} 190" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
         f'<rect x=".5" y=".5" width="{W-1}" height="189" rx="8" fill="{bg}" stroke="{border}"/>']
    for i, (label, val) in enumerate(metrics):
        x = 24 + i * 170
        s.append(f'<text x="{x}" y="52" font-size="28" font-weight="600" fill="{fg}">{val:,}</text>')
        s.append(f'<text x="{x}" y="74" font-size="12" fill="{muted}">{label}</text>')
    s.append(f'<text x="24" y="112" font-size="12" fill="{muted}">Top languages</text>')
    x, bw = 24, W - 48
    for n, sz in top:
        w = bw * sz / sum(v for _, v in top)
        s.append(f'<rect x="{x:.1f}" y="122" width="{w:.1f}" height="8" fill="{colors[n]}"/>'); x += w
    x = 24
    for n, sz in top:
        s.append(f'<circle cx="{x+5}" cy="156" r="5" fill="{colors[n]}"/><text x="{x+16}" y="160" font-size="12" fill="{fg}">{n} {100*sz/total:.0f}%</text>')
        x += 24 + 8 * len(n) + 44
    s.append("</svg>")
    return "\n".join(s)

os.makedirs("assets", exist_ok=True)
open("assets/stats-light.svg", "w").write(render("#1f2328", "#59636e", "#ffffff", "#d1d9e0"))
open("assets/stats-dark.svg", "w").write(render("#f0f6fc", "#9198a1", "#0d1117", "#3d444d"))
