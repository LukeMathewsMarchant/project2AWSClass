#!/usr/bin/env python3
"""Draw the as-built architecture diagram (docs/architecture.svg + .png)."""
from pathlib import Path
import cairosvg

OUT = Path(__file__).resolve().parent.parent / "docs"
W, H = 1600, 860
ORANGE, GREEN, PURPLE, BLUE, PINK, GRAY, INK = "#ED7100", "#7AA116", "#8C4FFF", "#3B48CC", "#E7157B", "#232F3E", "#1d2a24"

parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">',
 '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#232F3E"/></marker></defs>',
 f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
 f'<text x="{W/2}" y="46" text-anchor="middle" font-size="30" font-weight="700" fill="{INK}">Paradise Plant Company: As-Built Architecture (one request: /?store=kyoto)</text>']


def box(x, y, w, h, color, title, sub=None, sub2=None):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#fff" stroke="{color}" stroke-width="4"/>')
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="38" rx="12" fill="{color}"/><rect x="{x}" y="{y+22}" width="{w}" height="16" fill="{color}"/>')
    parts.append(f'<text x="{x+w/2}" y="{y+26}" text-anchor="middle" font-size="18" font-weight="700" fill="#fff">{title}</text>')
    for i, t in enumerate([s for s in (sub, sub2) if s]):
        parts.append(f'<text x="{x+w/2}" y="{y+68+i*22}" text-anchor="middle" font-size="15" fill="{INK}">{t}</text>')


def arrow(x1, y1, x2, y2, num, label, lx=None, ly=None, curve=None):
    d = f"M{x1} {y1} L{x2} {y2}" if curve is None else f"M{x1} {y1} Q{curve[0]} {curve[1]} {x2} {y2}"
    parts.append(f'<path d="{d}" stroke="{GRAY}" stroke-width="3" fill="none" marker-end="url(#a)"/>')
    cx, cy = (lx if lx is not None else (x1 + x2) / 2), (ly if ly is not None else (y1 + y2) / 2)
    parts.append(f'<circle cx="{cx}" cy="{cy-18}" r="15" fill="{PINK}"/><text x="{cx}" y="{cy-12}" text-anchor="middle" font-size="16" font-weight="700" fill="#fff">{num}</text>')
    for i, line in enumerate(label.split("|")):
        parts.append(f'<text x="{cx}" y="{cy+16+i*18}" text-anchor="middle" font-size="14" fill="{INK}">{line}</text>')


# Region + edge frames
parts.append(f'<rect x="330" y="300" width="1230" height="520" rx="16" fill="none" stroke="{GRAY}" stroke-width="2.5" stroke-dasharray="10 7"/>')
parts.append(f'<text x="350" y="326" font-size="17" font-weight="700" fill="{GRAY}">AWS Region (us-east-1)</text>')
parts.append(f'<rect x="330" y="80" width="1230" height="190" rx="16" fill="none" stroke="{PURPLE}" stroke-width="2.5" stroke-dasharray="10 7"/>')
parts.append(f'<text x="350" y="106" font-size="17" font-weight="700" fill="{PURPLE}">AWS global edge network</text>')

# Nodes
box(30, 290, 230, 130, GRAY, "User's browser", "index.html + JavaScript", "renders the plant cards")
box(420, 130, 300, 120, PURPLE, "Amazon CloudFront", "HTTPS, caching, compression", "Origin Access Control (OAC)")
box(850, 380, 300, 140, GREEN, "Amazon S3 (private)", "index.html, config.js,", "14 plant images (SVG)")
box(420, 560, 300, 120, PINK, "Amazon API Gateway", "HTTP API + CORS", "GET /items  ·  GET /stores")
box(850, 560, 300, 120, ORANGE, "AWS Lambda", "Python 3.12 (arm64)", "least-privilege IAM role")
box(1250, 560, 280, 120, BLUE, "Amazon DynamoDB", "on-demand, single table", "pk = STORE#id · sk = ITEM#id")
box(1250, 380, 280, 120, GRAY, "CloudWatch + SNS", "logs, error alarms,", "email notifications")

# Request path
arrow(260, 330, 420, 195, 1, "GET /?store=kyoto|+ images (HTTPS)", lx=150, ly=215)
arrow(720, 190, 850, 420, 2, "OAC-signed|GET from S3", lx=960, ly=215)
arrow(190, 420, 420, 590, 3, "fetch /items?store=kyoto|(page JavaScript)", lx=470, ly=455)
arrow(720, 620, 850, 620, 4, "invoke", lx=785, ly=585)
arrow(1150, 620, 1250, 620, 5, "Query", lx=1200, ly=585)
# response path (dashed) back to the browser
parts.append(f'<path d="M420 650 L110 420" stroke="{GRAY}" stroke-width="3" stroke-dasharray="9 6" fill="none" marker-end="url(#a)"/>')
parts.append(f'<circle cx="150" cy="568" r="15" fill="{PINK}"/><text x="150" y="574" text-anchor="middle" font-size="16" font-weight="700" fill="#fff">6</text>')
parts.append(f'<text x="150" y="602" text-anchor="middle" font-size="14" fill="{INK}">JSON response</text>')
parts.append(f'<text x="150" y="620" text-anchor="middle" font-size="14" fill="{INK}">(DynamoDB → Lambda →</text>')
parts.append(f'<text x="150" y="638" text-anchor="middle" font-size="14" fill="{INK}">API Gateway → browser)</text>')
# Lambda -> CloudWatch (logs)
parts.append(f'<path d="M1100 560 L1290 500" stroke="{GRAY}" stroke-width="2" stroke-dasharray="5 5" fill="none" marker-end="url(#a)"/>')
parts.append(f'<text x="1230" y="545" font-size="13" fill="{INK}">logs / metrics</text>')

# Legend
parts.append(f'<text x="30" y="700" font-size="15" font-weight="700" fill="{INK}">Request path</text>')
for i, t in enumerate(["1  Browser requests the page", "2  CloudFront fetches it from private S3", "3  Page calls the API", "4  API Gateway invokes Lambda", "5  Lambda runs a DynamoDB Query", "6  JSON flows back to the browser"]):
    parts.append(f'<text x="30" y="{726+i*20}" font-size="14" fill="{INK}">{t}</text>')
parts.append("</svg>")

OUT.mkdir(exist_ok=True)
svg = "\n".join(parts)
(OUT / "architecture.svg").write_text(svg)
cairosvg.svg2png(bytestring=svg.encode(), write_to=str(OUT / "architecture.png"), output_width=1800)
print("diagram written")
