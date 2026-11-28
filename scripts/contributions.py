"""Render the public GitHub contribution calendar as a monochrome SVG."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ACCOUNT = "divyanshverma6610"


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.dates = {}
        self.counts = {}
        self.tip = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "id" in attrs:
            self.dates[attrs["id"]] = date.fromisoformat(attrs["data-date"])
        elif tag == "tool-tip":
            self.tip = attrs.get("for")
            self.text = []

    def handle_data(self, data):
        if self.tip:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.tip:
            match = re.match(r"(No|[\d,]+) contributions?\b", "".join(self.text).strip())
            if match:
                count = match[1]
                self.counts[self.tip] = 0 if count == "No" else int(count.replace(",", ""))
            self.tip = None


def public_activity():
    parser = Calendar()
    request = Request(f"https://github.com/users/{ACCOUNT}/contributions",
                      headers={"Accept-Language": "en-US", "User-Agent": "profile-calendar"})
    with urlopen(request, timeout=30) as response:
        parser.feed(response.read().decode())
    parser.close()
    days = {day: parser.counts[key] for key, day in parser.dates.items()}
    if not 360 <= len(days) <= 373 or (max(days) - min(days)).days + 1 != len(days):
        raise ValueError("GitHub returned an incomplete contribution calendar")
    return days


def render(days):
    first, last = min(days), max(days)
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    last_week = (last - sunday).days // 7
    step = 848 / (last_week + 1)
    peak = max(days.values())
    longest = streak = 0
    blocks, ticks = [], []
    month = None
    for day, count in sorted(days.items()):
        streak = streak + 1 if count else 0
        longest = max(longest, streak)
        week, row = divmod((day - sunday).days, 7)
        x, y = 106 + step * week - 8.8 * row, 136 + week * 1.65 + row * 6.9
        if day.day <= 7 and day.month != month:
            ticks.append(f'<text x="{x+8.8*row:.1f}" y="{y-6.9*row+81:.1f}">{day:%b}</text>')
            month = day.month
        group = f'<g transform="translate({x:.1f} {y:.1f})"><title>{day.isoformat()} · {count}</title>'
        top = '0,0 14.7,1.5 7,7.5 -7.7,6'
        group += f'<polygon points="{top}" fill="#222"/>'
        if count:
            height = 5 + 88 * count / peak
            shade = 156 + round(89 * count / peak)
            group += f'''<g class="tower" style="--delay:{week*.034:.3f}s">
<path fill="#555" d="M-7.7 6 l0 {-height:.1f} 14.7 1.5 v{height:.1f}z"/>
<path fill="#888" d="M7 7.5 v{-height:.1f} l7.7 -6 v{height:.1f}z"/>
<polygon transform="translate(0 {-height:.1f})" points="{top}" fill="rgb({shade},{shade},{shade})"/></g>'''
        blocks.append(group+'</g>')
    total = sum(days.values())
    metrics = [(35, total, "CONTRIBUTIONS"), (285, sum(x > 0 for x in days.values()), "ACTIVE DAYS"),
               (535, peak, "MOST IN ONE DAY"), (785, longest, "LONGEST STREAK / DAYS")]
    stats = ''.join(f'<text class="number" x="{x}" y="377">{v:,}</text><text class="label" x="{x}" y="402">{label}</text>' for x,v,label in metrics)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="426" viewBox="0 0 1000 426" role="img" aria-labelledby="title desc">
<title id="title">Contribution skyline</title><desc id="desc">{total} contributions from {first} through {last}. One tower per active day. Higher towers show more contributions.</desc>
<style>
text{{font-family:monospace;fill:#eee}}.heading,.number{{font-family:Georgia,serif}}.heading{{font-size:43px;font-style:italic}}.number{{font-size:40px}}.label{{font-size:13px;letter-spacing:1px;fill:#bbb}}.month{{font-size:14px;fill:#aaa}}
.tower{{animation:rise 9s ease-in-out infinite;animation-delay:var(--delay)}}
@keyframes rise{{0%,100%{{transform:scaleY(.08)}}16%,84%{{transform:scaleY(1)}}}}
@media(prefers-reduced-motion:reduce){{.tower{{animation:none}}}}
</style>
<rect width="1000" height="426" fill="#080808"/>
<text class="heading" x="34" y="59">Contribution skyline</text>
<text class="label" x="966" y="53" text-anchor="end">{first:%d %b %Y} — {last:%d %b %Y}</text>
<g>{''.join(blocks)}</g><g class="month" text-anchor="middle">{''.join(ticks)}</g>
<path d="M35 328H965" stroke="#484848"/>{stats}</svg>
'''


if __name__ == "__main__":
    (ROOT / "assets/contributions.svg").write_text(render(public_activity()), encoding="utf-8")
