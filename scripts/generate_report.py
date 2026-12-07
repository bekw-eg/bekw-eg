"""Generate report.svg: an editorial "activity report" for a GitHub profile README.

Usage: python generate_report.py <login> [output.svg]
Needs the GitHub CLI (`gh`) logged in, or GH_TOKEN set (gh reads it).
"""
import json
import subprocess
import sys
import textwrap
from datetime import date, datetime, timedelta, timezone
from xml.sax.saxutils import escape

LOGIN = sys.argv[1] if len(sys.argv) > 1 else "bekw-eg"
OUT = sys.argv[2] if len(sys.argv) > 2 else "report.svg"

QUERY = """
query($login: String!, $yearStart: DateTime!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
    y: contributionsCollection(from: $yearStart) {
      contributionCalendar { totalContributions }
    }
    c: contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

now = datetime.now(timezone.utc)
raw = subprocess.run(
    ["gh", "api", "graphql", "-f", f"query={QUERY}", "-F", f"login={LOGIN}",
     "-f", f"yearStart={now.year}-01-01T00:00:00Z"],
    capture_output=True, text=True, check=True, encoding="utf-8",
).stdout
user = json.loads(raw)["data"]["user"]

repos = user["repositories"]["nodes"]
stars = sum(r["stargazerCount"] for r in repos)
public_repos = user["repositories"]["totalCount"]
followers = user["followers"]["totalCount"]
year_contribs = user["y"]["contributionCalendar"]["totalContributions"]

days = {}
for w in user["c"]["contributionCalendar"]["weeks"]:
    for d in w["contributionDays"]:
        days[date.fromisoformat(d["date"])] = d["contributionCount"]
today = max(days)  # last calendar day = "today" in the user's own timezone

cur = 0
d = today if days.get(today, 0) > 0 else today - timedelta(days=1)
while days.get(d, 0) > 0:
    cur += 1
    d -= timedelta(days=1)
longest = run = 0
for dt in sorted(k for k in days if k.year == today.year):
    run = run + 1 if days[dt] > 0 else 0
    longest = max(longest, run)

lang = {}
for r in repos:
    for e in r["languages"]["edges"]:
        lang[e["node"]["name"]] = lang.get(e["node"]["name"], 0) + e["size"]
total = sum(lang.values()) or 1
top = sorted(lang.items(), key=lambda kv: -kv[1])[:5]

# ---- style ----
PAPER, INK, MUTED, TILE, GRAY = "#f5f4ef", "#1a1a1a", "#8a8a84", "#e9e7df", "#7c7c78"
SERIF = "Georgia, 'Times New Roman', Times, serif"
SANS = "'Helvetica Neue', Helvetica, Arial, sans-serif"
W, X0, X1 = 840, 24, 816

o = []
a = o.append
y = 0


def label(x, yy, text, anchor="start", fill=INK, size=11):
    a(f'<text x="{x}" y="{yy}" font-family="{SANS}" font-size="{size}" letter-spacing="1.2" '
      f'text-anchor="{anchor}" fill="{fill}">{escape(text.upper())}</text>')


def rule(yy, weight=1.0, x0=X0, x1=X1, color=INK):
    a(f'<line x1="{x0}" y1="{yy}" x2="{x1}" y2="{yy}" stroke="{color}" stroke-width="{weight}"/>')


def sparkle(cx, cy, r, fill=INK):
    k1, k2 = 0.12 * r, 0.35 * r
    a(f'<path fill="{fill}" d="M{cx},{cy-r} C{cx+k1},{cy-k2} {cx+k2},{cy-k1} {cx+r},{cy} '
      f'C{cx+k2},{cy+k1} {cx+k1},{cy+k2} {cx},{cy+r} C{cx-k1},{cy+k2} {cx-k2},{cy+k1} {cx-r},{cy} '
      f'C{cx-k2},{cy-k1} {cx-k1},{cy-k2} {cx},{cy-r}Z"/>')


# masthead
label(X0, 30, "berdibeeeq®")
label(X1, 30, f"vol. 01 — {today.year}", "end")
rule(46, 1.5)

# title
a(f'<text x="20" y="146" font-family="{SERIF}" font-size="104" letter-spacing="-4" fill="{INK}">full-stack</text>')
a(f'<text x="20" y="240" font-family="{SERIF}" font-size="104" font-style="italic" letter-spacing="-4" fill="{INK}">developer.</text>')
sparkle(716, 150, 74)
sparkle(790, 88, 20)
rule(272, 1.5)

# about
label(X0, 304, "01 / about")
a(f'<text x="{X0}" y="348" font-family="{SERIF}" font-size="28" fill="{INK}">17 y.o. developer from Astana, Kazakhstan.</text>')
para = ("Building SaaS platforms, AI-powered applications and digital products. Interested in "
        "software engineering, system architecture and product development.")
yy = 382
for line in textwrap.wrap(para, 84):
    a(f'<text x="{X0}" y="{yy}" font-family="{SERIF}" font-size="17" fill="#3a3a37">{escape(line)}</text>')
    yy += 25
yy += 8
for item in ("studying at Astana IT College", "building solutions for real-world problems",
              "constantly learning and experimenting"):
    label(X0, yy, "— " + item, fill="#55554f", size=10.5)
    yy += 19
y = yy + 14
rule(y, 1.5)

# big numbers
top_y = y
a(f'<line x1="420" y1="{top_y+18}" x2="420" y2="{top_y+196}" stroke="{INK}" stroke-width="1"/>')
a(f'<text x="18" y="{top_y+126}" font-family="{SERIF}" font-size="164" letter-spacing="-8" fill="{INK}">{year_contribs}</text>')
label(X0, top_y + 194, f"01 / contributions in {today.year}", size=10.5)
a(f'<text x="440" y="{top_y+126}" font-family="{SERIF}" font-size="164" letter-spacing="-8" fill="{INK}">{public_repos}</text>')
label(440, top_y + 194, f"02 / repositories — {stars} stars · {followers} followers", size=10.5)
y = top_y + 218
rule(y, 1.0)

# fig 01 calendar
label(X0, y + 26, "fig. 01 — recent activity", size=10.5)
label(X1, y + 26, "21 days", "end", size=10.5)
sunday = today - timedelta(days=(today.weekday() + 1) % 7)
start = sunday - timedelta(days=14)
mx = max([days.get(start + timedelta(days=n), 0) for n in range(21)] + [1])
cal_y = y + 44
CW, CH, SX, SY = 106, 40, 114, 48
a('<defs><pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
  f'<rect width="5" height="5" fill="{TILE}"/><line x1="0" y1="0" x2="0" y2="5" stroke="#55554f" stroke-width="1.3"/>'
  '</pattern></defs>')
for n in range(21):
    dt = start + timedelta(days=n)
    cx, cy = X0 + (n % 7) * SX, cal_y + (n // 7) * SY
    if dt > today:
        a(f'<rect x="{cx}" y="{cy}" width="{CW}" height="{CH}" fill="none" stroke="#9a9a94" '
          f'stroke-width="1" stroke-dasharray="4 3"/>')
        continue
    c = days.get(dt, 0)
    ratio = c / mx
    if c == 0:
        fill, txt = TILE, INK
    elif ratio <= 0.34:
        fill, txt = "url(#hatch)", INK
    elif ratio <= 0.67:
        fill, txt = GRAY, "#ffffff"
    else:
        fill, txt = INK, "#ffffff"
    a(f'<rect x="{cx}" y="{cy}" width="{CW}" height="{CH}" fill="{fill}" stroke="{INK}" stroke-width="1"/>')
    a(f'<text x="{cx+CW/2}" y="{cy+26}" font-family="{SERIF}" font-size="19" text-anchor="middle" fill="{txt}">{dt.day}</text>')
y = cal_y + 3 * SY + 10

# streak record (full bleed black block)
blk = y
a(f'<rect x="0" y="{blk}" width="{W}" height="164" fill="{INK}"/>')
label(X0, blk + 34, "03 / streak record", fill="#d9d8d0", size=10.5)
sparkle(X1 - 6, blk + 30, 7, "#f5f4ef")
for x, val, cap in ((X0, cur, "current streak"), (444, longest, "longest streak")):
    word = "day" if val == 1 else "days"
    a(f'<text x="{x-2}" y="{blk+120}" font-family="{SERIF}" font-size="100" letter-spacing="-3" fill="{PAPER}">'
      f'{val:02d}<tspan font-size="46" font-style="italic" letter-spacing="0" dx="16">{word}</tspan></text>')
    label(x, blk + 148, cap, fill="#a9a8a0", size=10)
y = blk + 164

# fig 02 languages
label(X0, y + 36, "fig. 02 — languages of choice", size=10.5)
yy = y + 70
for i, (name, size) in enumerate(top):
    pct = 100 * size / total
    label(X0, yy, f"{i+1:02d}", fill=MUTED, size=10.5)
    a(f'<text x="{X0+36}" y="{yy}" font-family="{SANS}" font-size="14.5" fill="{INK}">{escape(name)}</text>')
    a(f'<rect x="230" y="{yy-8}" width="510" height="5" fill="#dcdad2"/>')
    a(f'<rect x="230" y="{yy-8}" width="{510*size/top[0][1]:.1f}" height="5" fill="{INK}"/>')
    label(X1, yy, f"{pct:.1f}%", "end", fill="#55554f", size=11)
    yy += 34
y = yy - 6
rule(y, 1.0)

# fig 03 stack
label(X0, y + 30, "fig. 03 — stack", size=10.5)
rows = [("languages", "TypeScript, JavaScript, Python, C#"), ("frontend", "React"),
        ("interests", "SaaS, AI, software architecture"), ("tools", "Git, GitHub, VS Code")]
yy = y + 72
for key, val in rows:
    rule(yy - 24, 0.6, color="#b9b8b0")
    label(X0, yy, key, fill="#55554f", size=10.5)
    a(f'<text x="230" y="{yy+1}" font-family="{SERIF}" font-size="18" fill="{INK}">{escape(val)}</text>')
    yy += 40
y = yy - 24
rule(y, 1.5)

# footer
sparkle(222, y + 52, 13)
a(f'<text x="246" y="{y+64}" font-family="{SERIF}" font-size="34" font-style="italic" fill="{INK}">always building something.</text>')
H = y + 100

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<title>activity report of {escape(LOGIN)}</title>'
       f'<rect width="{W}" height="{H}" fill="{PAPER}"/>' + "\n".join(o) + "</svg>")
with open(OUT, "w", encoding="utf-8") as f:
    f.write(svg)
print(f"wrote {OUT} ({W}x{H}): contribs={year_contribs} repos={public_repos} streak={cur}/{longest} "
      f"langs={[(n, round(100*s/total,1)) for n, s in top]}")
