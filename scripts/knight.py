"""Draws the GitHub contribution grid as a long chessboard with a knight hopping
across it, capturing contribution days. Writes dist/knight-board.svg."""
import json, os, sys, urllib.request

USER = os.environ.get("GH_USER", "suraj-nis")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist/knight-board.svg"

CELL, GAP, PAD = 15, 0, 6
STEP = 0.55  # seconds per knight move


def fetch_weeks():
    if os.environ.get("FAKE"):
        import random
        random.seed(4)
        return [[random.choice([0, 0, 0, 0, 1, 2, 5]) for _ in range(7)] for _ in range(53)]
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
          weeks{contributionDays{contributionCount weekday}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    grid = []
    for w in weeks:
        col = [None] * 7
        for d in w["contributionDays"]:
            col[d["weekday"]] = d["contributionCount"]
        grid.append(col)
    return grid


def level(n):
    if not n:
        return 0
    return 1 if n < 3 else 2 if n < 6 else 3 if n < 10 else 4


def knight_path(grid):
    cols = len(grid)
    pos, path = (0, 3), [(0, 3)]
    moves = [(2, 1), (2, -1), (1, 2), (1, -2)]
    while True:
        opts = []
        for dx, dy in moves:
            x, y = pos[0] + dx, pos[1] + dy
            if x < cols and 0 <= y < 7 and grid[x][y] is not None:
                score = (grid[x][y] or 0) * 10 + (1 if dx == 2 else 0)
                opts.append((score, (x, y)))
        if not opts:
            break
        pos = max(opts)[1]
        path.append(pos)
    return path


def knight_sprite(scale):
    rows = ["....kk......", "...kwwk.....", "..kwwwwk....", ".kwwkwwwkk..",
            ".kwwwwwwwwk.", "kwwwwwwwwwk.", "kwwkkwwwwk..", ".kk.kwwwwk..",
            "...kwwwwk...", "..kwwwwwwk..", ".kwwwwwwwwk.", ".kkkkkkkkkk."]
    col = {"k": "#111827", "w": "#FFF7ED"}
    out = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch == ".":
                x += 1
                continue
            s = x
            while x < len(row) and row[x] == ch:
                x += 1
            out.append(f'<rect x="{s*scale:.2f}" y="{y*scale:.2f}" width="{(x-s)*scale:.2f}" height="{scale:.2f}" fill="{col[ch]}"/>')
    return "".join(out)


def build(grid):
    cols = len(grid)
    W, H = cols * CELL + PAD * 2, 7 * CELL + PAD * 2
    path = knight_path(grid)
    n = len(path)
    total = n * STEP + 1.5  # pause at the end before looping
    pct = lambda t: f"{min(t / total * 100, 100):.3f}%"

    heat = ["", "#FDBA74", "#FB923C", "#F97316", "#EA580C"]
    squares, caps, styles = [], [], []
    for x, col in enumerate(grid):
        for y, v in enumerate(col):
            if v is None:
                continue
            px, py = PAD + x * CELL, PAD + y * CELL
            base = "#7C3AED" if (x + y) % 2 else "#F97316"
            op = 0.28 if (x + y) % 2 else 0.14
            squares.append(f'<rect x="{px}" y="{py}" width="{CELL}" height="{CELL}" fill="{base}" fill-opacity="{op}"/>')
            if level(v):
                squares.append(f'<rect x="{px+2}" y="{py+2}" width="{CELL-4}" height="{CELL-4}" rx="2" fill="{heat[level(v)]}"/>')

    # captured squares flash white when the knight lands, then fade to purple
    for i, (x, y) in enumerate(path[1:], start=1):
        if not level(grid[x][y]):
            continue
        t = i * STEP
        cid = f"c{i}"
        styles.append(
            f"#{cid}{{animation:{cid} {total:.2f}s linear infinite}}"
            f"@keyframes {cid}{{0%,{pct(t-0.01)}{{opacity:0}}{pct(t)}{{opacity:1;fill:#FFF7ED}}"
            f"{pct(t+0.4)},99%{{opacity:1;fill:#A855F7}}100%{{opacity:0}}}}"
        )
        px, py = PAD + x * CELL, PAD + y * CELL
        caps.append(f'<rect id="{cid}" x="{px+2}" y="{py+2}" width="{CELL-4}" height="{CELL-4}" rx="2" fill="#A855F7" opacity="0"/>')

    # knight movement keyframes: hold on a square, then hop to the next
    kf = []
    for i, (x, y) in enumerate(path):
        tx, ty = PAD + x * CELL, PAD + y * CELL
        t = i * STEP
        kf.append(f"{pct(t)},{pct(t + STEP*0.55)}{{transform:translate({tx}px,{ty}px)}}")
        if i + 1 < n:
            nx, ny = path[i + 1]
            mx, my = PAD + (x + nx) * CELL / 2, PAD + (y + ny) * CELL / 2 - 9
            kf.append(f"{pct(t + STEP*0.78)}{{transform:translate({mx:.1f}px,{my:.1f}px)}}")
    lx, ly = PAD + path[-1][0] * CELL, PAD + path[-1][1] * CELL
    kf.append(f"99.9%{{transform:translate({lx}px,{ly}px)}}100%{{transform:translate({PAD}px,{PAD+3*CELL}px)}}")

    css = (f".n{{animation:hop {total:.2f}s ease-in-out infinite}}@keyframes hop{{{''.join(kf)}}}"
           + "".join(styles))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" shape-rendering="crispEdges">'
            f"<style>{css}</style>"
            f'<rect width="{W}" height="{H}" rx="8" fill="#0d1117"/>'
            f"{''.join(squares)}{''.join(caps)}"
            f'<g class="n">{knight_sprite(CELL/12)}</g></svg>')


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    svg = build(fetch_weeks())
    open(OUT, "w").write(svg)
    print("wrote", OUT, len(svg), "bytes")
