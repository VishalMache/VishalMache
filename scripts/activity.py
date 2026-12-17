"""Render Vishal's GitHub contribution calendar. Requires Python 3.10+ and gh."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import json
import subprocess
from xml.etree import ElementTree

DAY = timedelta(days=1)
OWNER = 'VishalMache'
QUERY = """
query($login:String!, $start:DateTime!, $end:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$start, to:$end) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


def github(query, **fields):
    args = ['gh', 'api', 'graphql', '-f', 'query=' + query, '-f', 'login=' + OWNER]
    for key, value in fields.items():
        args.extend(['-f', f'{key}={value}'])
    return json.loads(subprocess.check_output(args))['data']['user']


def fetch(today):
    profile = github("""query($login:String!) { user(login:$login) {
        createdAt repositories(privacy:PUBLIC, ownerAffiliations:OWNER) { totalCount }
    }}""")
    first = date.fromisoformat(profile['createdAt'][:10])
    days = {}
    for year in range(first.year, today.year + 1):
        end = min(today, date(year, 12, 31))
        user = github(QUERY, start=f'{year}-01-01T00:00:00Z', end=f'{end}T23:59:59Z')
        weeks = user['contributionsCollection']['contributionCalendar']['weeks']
        for week in weeks:
            for item in week['contributionDays']:
                days[date.fromisoformat(item['date'])] = item['contributionCount']
    # The API can omit the current IST day before UTC midnight.
    days.setdefault(today, 0)
    for i in range((today - first).days + 1):
        if today - i * DAY not in days:
            raise ValueError('Incomplete contribution history')
    return days, profile['repositories']['totalCount']


def streaks(days, today):
    """Return (length, last day) for current and longest runs, including year boundaries."""
    current = best = (0, None)
    for d in sorted(days):
        if d > today:
            break
        if days[d]:
            previous, last = current
            current = (previous + 1 if last == d - DAY else 1, d)
            if current[0] >= best[0]:
                best = current
        elif d < today:
            current = (0, None)
    return current, best


def span(run):
    length, end = run
    if not length:
        return 'No active days'
    start = end - (length - 1) * DAY
    if length == 1:
        return end.strftime('%d %b %Y')
    return start.strftime('%d %b %y' if start.year != end.year else '%d %b') + ' – ' + end.strftime('%d %b %Y')


def calendar(recent):
    """Overlay a moving ink trail that follows each week's busiest day."""
    cells, points = [], []
    weeks = {}
    start = next(iter(recent))
    sunday = start - ((start.weekday() + 1) % 7) * DAY
    for d, count in recent.items():
        col, row = divmod((d - sunday).days, 7)
        x, y = 46 + 19 * col, 288 + 19 * row
        if d.day == 1 and col <= 50:
            cells.append(f'<text x="{x-7}" y="263">{d:%b}</text>')
        shade = ['#ededed', '#bdbdbd', '#868686', '#505050', '#111'][sum(count >= n for n in (1, 3, 6, 10))]
        cells.append(f'<rect x="{x-8}" y="{y-8}" width="16" height="16" rx="3" fill="{shade}"/>')
        weeks.setdefault(x, []).append((count, y))
    y = 345
    for x, rows in weeks.items():
        _, y = max(rows, key=lambda p: (p[0], -abs(p[1] - y)))
        points.append((x, y))
    route = 'M-30 ' + str(points[0][1]) + ''.join(f'H{x}V{y}' for x, y in points) + 'H1120'
    cells.append(f'<defs><path id="route" d="{route}"/></defs><g class="snake" stroke="#fff" stroke-width="2" fill="#111">')
    for i in reversed(range(10)):
        cells.append(f'<g><animateMotion dur="21s" begin="-{12-i*.135:.3f}s" repeatCount="indefinite"><mpath xlink:href="#route"/></animateMotion>')
        if i:
            cells.append(f'<circle r="{10-i*.55:.1f}"/>')
        else:
            cells.append('<rect x="-13" y="-11" width="26" height="22" rx="9"/><path d="M-3 -3v6M5 -3v6" stroke-width="3" stroke-linecap="round"/>')
        cells.append('</g>')
    cells.append('</g>')
    return '\n'.join(cells)


def render(days, today, repos):
    current, longest = streaks(days, today)
    recent = {today - i * DAY: days.get(today - i * DAY, 0) for i in reversed(range(365))}
    peak = max(recent, key=recent.get)
    template = Path(__file__).with_name('activity.svg.in').read_text()
    values = dict(current=current[0], longest=longest[0], current_span=span(current),
                  current_unit="day" if current[0] == 1 else "days", longest_unit="day" if longest[0] == 1 else "days",
                  longest_span=span(longest), total=f'{sum(recent.values()):,}',
                  active=sum(n > 0 for n in recent.values()), repos=repos,
                  date=today.strftime('%d %b %Y'), peak=f'{recent[peak]} on {peak:%d %b}',
                  calendar=calendar(recent))
    for key, value in values.items():
        template = template.replace('@' + key + '@', str(value))
    ElementTree.fromstring(template)
    return template


if __name__ == '__main__':
    now = datetime.now(ZoneInfo('Asia/Kolkata')).date()
    history, public_repos = fetch(now)
    print('Current and longest:', streaks(history, now))
    Path('activity.svg').write_text(render(history, now, public_repos))
