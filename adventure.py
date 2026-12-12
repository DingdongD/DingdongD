"""Redraw Adventure Index using only DingdongD's anonymous public calendar."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.totals = {}
        self.tip = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and 'data-date' in a and 'data-level' in a:
            self.days[a['id']] = date.fromisoformat(a['data-date']), int(a['data-level'])
        if tag == 'tool-tip':
            self.tip = a.get('for')

    def handle_data(self, data):
        if self.tip in self.days:
            match = re.match(r'\s*(No|[\d,]+) contributions? on ', data)
            if match:
                n = match[1].replace(',', '')
                self.totals[self.tip] = 0 if n == 'No' else int(n)

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.tip = None


def parse(html):
    calendar = Calendar()
    calendar.feed(html)
    rows = sorted((day, level, calendar.totals[key]) for key, (day, level) in calendar.days.items())
    total = re.search(r'([\d,]+)\s+contributions?\s+in the last year', html)
    if not (365 <= len(rows) <= 371) or any(
        d != rows[0][0] + timedelta(days=i) or not 0 <= level <= 4
        for i, (d, level, _) in enumerate(rows)
    ):
        raise ValueError('Invalid public calendar. Keeping the last verified map.')
    if total and sum(r[2] for r in rows) != int(total[1].replace(',', '')):
        raise ValueError('Contribution count mismatch.')
    return rows


def draw(rows):
    xp = sum(r[2] for r in rows)
    days = sum(r[2] > 0 for r in rows)
    level, progress = divmod(xp, 100)
    end = rows[-1][0]
    colors = ['#294c58', '#42969a', '#53d5a0', '#baed65', '#ffd85a']
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1020" height="300" viewBox="0 0 1020 300" role="img">',
         f'<title>Adventure Index — {xp:,} XP over {days} active days, through {end}</title>',
         '<rect width="1020" height="300" rx="16" fill="#102b38"/>',
         '<rect x="5" y="5" width="1010" height="290" rx="12" fill="none" stroke="#467078" stroke-width="2"/>',
         '<g font-family="Times New Roman, Liberation Serif, serif" fill="#fffbea">',
         '<path fill="#ffca44" d="M38 22h9v9h10v7h8v8h-9v16h-8v-6H37v6h-8V46h-9v-8h8v-7h10z"/>',
         '<path fill="#fff2a2" d="M38 24h6v14H30v-5h8z"/>',
         '<text x="79" y="54" font-size="37" font-weight="bold">Adventure Index</text>',
         f'<text x="561" y="52" font-size="26" text-anchor="end" fill="#b9e2dd">{days} active days</text>',
         f'<text x="599" y="51" font-size="24" fill="#94e9ba" font-weight="bold">Lv. {level+1:02}</text>',
         '<rect x="685" y="34" width="135" height="16" fill="#345963" rx="3"/>',
         f'<rect x="685" y="34" width="{progress*1.35:.1f}" height="16" fill="#ffcd46" rx="3"/>',
         f'<text x="991" y="54" font-size="33" font-weight="bold" fill="#ffdb6b" text-anchor="end">{xp:,} XP</text>',
         '<g fill="#b9d6d7" font-size="18">']
    offset = (rows[0][0].weekday()+1) % 7
    step = 921 / ((len(rows)+offset+6)//7)
    for i, (d, _, _) in enumerate(rows):
        if d.day == 1 and (x:=72+int((i+offset)//7*step)) < 965:
            s.append(f'<text x="{x}" y="99">{d:%b}</text>')
    for i,label in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
        s.append(f'<text x="24" y="{124+18*i}">{label}</text>')
    s.append('</g><g shape-rendering="crispEdges">')
    for i, (day, grade, n) in enumerate(rows):
        col,row = divmod(i+offset,7)
        x=72+int(col*step)
        y=110+row*18
        s.append(f'<g transform="translate({x} {y})"><title>{day} · {n} XP</title><rect width="15" height="15" rx="2" fill="{colors[grade]}"/>')
        if grade:
            s.append('<path fill="#ffffff" opacity=".35" d="M2 1h11v2H2z"/>')
        if grade == 4:
            s.append('<path fill="#aa551c" d="M6 2h3v4h4v3H9v4H6V9H2V6h4z"/>')
        elif grade > 1:
            s.append('<path fill="#19665b" d="M3 6h3v2h2V6h2V4h2v5h-2v2H8v2H6v-3H3z"/>')
        s.append('</g>')
    s += ['</g>', f'<text x="27" y="273" font-size="20" fill="#bddedc">Public calendar · {end:%d %b %Y} · 1 contribution = 1 XP</text>',
          '<text x="726" y="273" font-size="20">Less</text>']
    for j,color in enumerate(colors):
        s.append(f'<rect x="{779+j*30}" y="256" width="21" height="19" rx="3" fill="{color}"/>')
    s.append('<text x="935" y="273" font-size="20">More</text></g></svg>')
    return '\n'.join(s)+'\n'


if __name__ == '__main__':
    if len(sys.argv) == 2:
        html = Path(sys.argv[1]).read_text(encoding='utf8')
    else:
        request = Request('https://github.com/users/DingdongD/contributions',
                          headers={'Accept-Language':'en-US', 'User-Agent':'DingdongD-profile-calendar'})
        with urlopen(request, timeout=30) as response:
            html = response.read().decode('utf8')
    svg = draw(parse(html))
    Path(__file__).with_name('adventure.svg').write_bytes(svg.encode())
    print(svg.splitlines()[1])
