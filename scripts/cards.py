"""Builds every README card from the GitHub GraphQL API. Standard library only."""
import datetime as dt, html, json, os, pathlib, re, textwrap, urllib.request

USER = "Calius17"
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "profile"
BG, LINE, PINK, TEXT, DIM = "#14152e", "#2d2250", "#f4c6d7", "#d6cdea", "#9d93bf"

# Used when a pinned repo has no description on GitHub.
ABOUT = {
    "invoiceproof": "AI document intelligence for invoices and receipts: OCR, exact math checks, duplicate detection and human review.",
    "Dualkey": "Two-person payment approval demo against voice-clone fraud, with TOTP and a hash-chained audit log.",
    "Portfolio": "My portfolio at taturag.me: a Japanese sea shrine with a day and night cycle, built with Astro.",
    "Movie-Orbit": "Movie tracker with reviews, recommendations, viewing analytics and real-time watch parties.",
}
DEMOS = {"invoiceproof": "https://drive.google.com/file/d/11mVdCYch2aT3KEKl3cPb-43QYe-9C2nT/view"}

STACK = [
    ("Languages", ["TypeScript", "JavaScript", "Python", "C++", "Java", "Rust", "SQL", "HTML", "CSS"]),
    ("Frontend", ["React", "Next.js", "Vite", "Redux", "Tailwind CSS", "Material UI"]),
    ("Backend", ["FastAPI", "Node.js", "Express", "Flask", "SQLAlchemy", "Redis", "RQ", "Nginx"]),
    ("Data", ["PostgreSQL", "pgvector", "Supabase", "Prisma", "MongoDB", "SQLite"]),
    ("AI", ["Gemini API", "Claude API", "OpenAI API", "RAG", "Tesseract OCR", "OpenCV", "scikit-learn"]),
    ("Cloud & Tools", ["Docker", "AWS", "Oracle Cloud", "Linux", "Git", "GitHub Actions"]),
    ("Testing", ["pytest", "Playwright"]),
]

def gql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": "bearer " + os.environ["STATS_TOKEN"]},
    )
    with urllib.request.urlopen(req, timeout=60) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]

def fetch():
    user = gql("""query($u:String!){user(login:$u){createdAt
      pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{
        name url description stargazerCount primaryLanguage{name color}}}}}}""", u=USER)
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=6)).date()  # Dhaka
    days = {}
    for year in range(int(user["createdAt"][:4]), today.year + 1):
        cal = gql("""query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
          contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{
          contributionDays{date contributionCount}}}}}}""",
          u=USER, f=f"{year}-01-01T00:00:00Z", t=f"{year}-12-31T23:59:59Z")
        for week in cal["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                date = dt.date.fromisoformat(d["date"])
                if date <= today:
                    days[date] = d["contributionCount"]
    langs, cursor = {}, None
    while True:
        repos = gql("""query($u:String!,$c:String){user(login:$u){
          repositories(first:100,after:$c,ownerAffiliations:OWNER,isFork:false){
          pageInfo{hasNextPage endCursor} nodes{name
          languages(first:20){edges{size node{name color}}}}}}}""", u=USER, c=cursor)["repositories"]
        for repo in repos["nodes"]:
            if repo["name"] == USER:
                continue
            for e in repo["languages"]["edges"]:
                key = (e["node"]["name"], e["node"]["color"] or DIM)
                langs[key] = langs.get(key, 0) + e["size"]
        if not repos["pageInfo"]["hasNextPage"]:
            break
        cursor = repos["pageInfo"]["endCursor"]
    return user["pinnedItems"]["nodes"], days, langs

def esc(s):
    return html.escape(str(s))

def text(x, y, s, size=13, fill=TEXT, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{esc(s)}</text>'

def card(name, width, height, body):
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif">'
        f'<rect x=".5" y=".5" width="{width-1}" height="{height-1}" rx="14" fill="{BG}" stroke="{LINE}"/>{body}</svg>\n',
        encoding="utf-8")

def streaks(days):
    longest = run = 0
    for date in sorted(days):
        run = run + 1 if days[date] else 0
        longest = max(longest, run)
    date = max(days)
    if not days[date]:  # today is not over yet
        date -= dt.timedelta(1)
    current = 0
    while days.get(date):
        current, date = current + 1, date - dt.timedelta(1)
    return current, longest

def contributions(days):
    current, longest = streaks(days)
    today = max(days)
    year = sum(n for d, n in days.items() if d > today - dt.timedelta(365))
    body = ""
    for i, (value, label) in enumerate([(f"{sum(days.values()):,}", "total contributions"),
            (f"{year:,}", "in the last year"), (current, "current streak (days)"), (longest, "longest streak (days)")]):
        x = 106 + i * 213
        body += text(x, 52, value, 30, PINK, 700, "middle") + text(x, 76, label, 12, DIM, anchor="middle")
    weeks = [sum(days.get(today - dt.timedelta(w * 7 + i), 0) for i in range(7)) for w in range(51, -1, -1)]
    top = max(weeks) or 1
    pts = " ".join(f"{30 + i * 790 / 51:.1f},{220 - n / top * 100:.1f}" for i, n in enumerate(weeks))
    body += f'<polygon points="30,220 {pts} 820,220" fill="{PINK}" opacity=".14"/>'
    body += f'<polyline points="{pts}" fill="none" stroke="{PINK}" stroke-width="2" stroke-linejoin="round"/>'
    body += text(30, 108, "weekly contributions, last 52 weeks", 12, DIM)
    body += text(820, 108, f"peak {top}", 12, DIM, anchor="end")
    body += text(30, 240, f"{today - dt.timedelta(363):%b %Y}", 11, DIM)
    body += text(820, 240, f"updated {today:%d %b %Y}", 11, DIM, anchor="end")
    card("activity", 850, 254, body)

def languages(langs):
    total = sum(langs.values()) or 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1])
    palette = ["#f4c6d7", "#7aa2f7", "#e0af68", "#9ece6a", "#bb9af7", "#7dcfff", "#f7768e"]
    rows = [(n, palette[i], s) for i, ((n, _), s) in enumerate(ranked[:7])]
    rest = sum(s for _, s in ranked[7:])
    if rest:
        rows.append(("Other", DIM, rest))
    body = text(30, 32, "Languages by code size", 15, PINK, 600)
    body += '<clipPath id="bar"><rect x="30" y="48" width="790" height="14" rx="7"/></clipPath><g clip-path="url(#bar)">'
    x = 30.0
    for _, color, size in rows:
        w = size / total * 790
        body += f'<rect x="{x:.2f}" y="48" width="{w:.2f}" height="14" fill="{color}"/>'
        x += w
    body += "</g>"
    for i, (name, color, size) in enumerate(rows):
        lx, ly = 36 + i % 4 * 202, 92 + i // 4 * 26
        body += f'<circle cx="{lx}" cy="{ly-4}" r="5" fill="{color}"/>' + text(lx + 12, ly, f"{name} {size / total:.1%}", 12)
    card("languages", 850, 138, body)

def stack():
    body, y = "", 20
    for label, items in STACK:
        body += text(30, y + 18, label, 13, PINK, 600)
        x = 160
        for item in items:
            w = int(len(item) * 7.4) + 24
            if x + w > 825:
                x, y = 160, y + 36
            body += f'<rect x="{x}" y="{y}" width="{w}" height="27" rx="13.5" fill="{LINE}" stroke="#6b3f6e"/>'
            body += text(x + w / 2, y + 18, item, 12.5, TEXT, anchor="middle")
            x += w + 8
        y += 40
    card("stack", 850, y + 8, body)

def projects(pins):
    cells = []
    for i, repo in enumerate(pins, 1):
        name = repo["name"]
        title = {"invoiceproof": "InvoiceProof", "Portfolio": "Portfolio", "Dualkey": "DualKey"}.get(name, name)
        body = text(22, 34, title, 17, PINK, 700)
        about = repo["description"] or ABOUT.get(name, "")
        for row, line in enumerate(textwrap.wrap(about, 56, max_lines=3, placeholder=" …")):
            body += text(22, 60 + row * 18, line, 12.5)
        lang = repo["primaryLanguage"]
        if lang:
            body += f'<circle cx="27" cy="127" r="5" fill="{lang["color"] or DIM}"/>' + text(38, 131, lang["name"], 12, DIM)
        if repo["stargazerCount"]:
            body += text(398, 131, f'★ {repo["stargazerCount"]}', 12, DIM, anchor="end")
        card(f"project-{i}", 420, 150, body)
        cells.append(f'<a href="{repo["url"]}"><img width="49%" src="profile/project-{i}.svg" alt="{esc(title)}: {esc(about)}" /></a>')
    links = " · ".join(f'<a href="{DEMOS[r["name"]]}">{"InvoiceProof" if r["name"] == "invoiceproof" else r["name"]} demo video</a>'
                       for r in pins if r["name"] in DEMOS)
    block = '<div align="center">\n\n' + "\n".join(cells) + (f"\n\n<sub>▶ {links}</sub>" if links else "") + "\n\n</div>"
    readme = ROOT / "README.md"
    new, count = re.subn(r"(<!-- projects:start -->).*?(<!-- projects:end -->)",
                         lambda m: f"{m[1]}\n{block}\n{m[2]}", readme.read_text(encoding="utf-8"), flags=re.S)
    if not count:
        raise SystemExit("README.md is missing the projects markers")
    readme.write_text(new, encoding="utf-8")

def build(pins, days, langs):
    OUT.mkdir(exist_ok=True)
    contributions(days); languages(langs); stack(); projects(pins)

if __name__ == "__main__":
    build(*fetch())
