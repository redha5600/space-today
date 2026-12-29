"""The data file of the page: asks the public sources once and leaves. It sends nothing but these requests.

    python tools/space_fetch.py site

It writes space-data.js beside the page, which a page opened from the disk can read. What each source gives (a source that
fails keeps its last answer):
  NASA Science (science.nasa.gov/apod)  the Astronomy Picture of the Day, its credit and the beginning of its words
  NASA NeoWs (api.nasa.gov)             the asteroids passing today
  Spaceflight News API, news_site=NASA  NASA's own latest headlines
  CNSA's English site (cnsa.gov.cn)     the China National Space Administration's latest news
  The Space Devs, Launch Library 2      the launches coming, and who is in space now
  CelesTrak                             the orbits of the two stations
  Wikipedia (Arabic, then English)      what happened in space on this date
Only the fields the cards use are kept; a link is kept only if it is http or https."""
import datetime as dt
import html as entities
import json
import os
import re
import sys
import time
import urllib.request

AGENT = 'space-today/1.0'
TIMEOUT = 20
CNSA = 'https://www.cnsa.gov.cn/english/'
CHINA_WORDS = re.compile(r"china|chinese|tiangong|shenzhou|tianzhou|mengzhou|chang.?e|tianwen|long march", re.I)


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read()


def get_json(url):
    return json.loads(get(url).decode('utf-8'))


def link(u):
    return u if isinstance(u, str) and u.lower().startswith(('https://', 'http://')) else None


def neo(today):
    raw = get_json('https://api.nasa.gov/neo/rest/v1/feed?start_date=%s&end_date=%s&api_key=DEMO_KEY' % (today, today))
    out = []
    for day in raw.get('near_earth_objects', {}).values():
        for o in day:
            c = (o.get('close_approach_data') or [{}])[0]
            out.append({'name': str(o.get('name', ''))[:40], 'lunar': float(c['miss_distance']['lunar']), 'kms': float(c['relative_velocity']['kilometers_per_second']),
                        'm': float(o['estimated_diameter']['meters']['estimated_diameter_max']), 'hazard': bool(o.get('is_potentially_hazardous_asteroid'))})
    out.sort(key=lambda a: a['lunar'])
    return {'date': today, 'items': out[:5], 'count': len(out)}


def nasa_news():
    raw = get_json('https://api.spaceflightnewsapi.net/v4/articles/?news_site=NASA&limit=10&ordering=-published_at')
    return [{'title': a['title'][:150], 'url': link(a.get('url')), 'date': a.get('published_at', '')[:10], 'image': link(a.get('image_url')),
             'summary': str(a.get('summary', ''))[:420]} for a in raw.get('results', []) if link(a.get('url'))]


MONTHS = ('january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december')
APOD = re.compile(r'https://science\.nasa\.gov/image-article/apod-(\d{4})-([a-z]+)-(\d{1,2})-[a-z0-9-]+/')


def apod():
    """The newest Astronomy Picture of the Day, from its own page: the programming interface soon refuses a shared address."""
    raw = get_json('https://api.spaceflightnewsapi.net/v4/articles/?title_contains=APOD&limit=5&ordering=-published_at')
    days = {'%s-%02d-%02d' % (m.group(1), MONTHS.index(m.group(2)) + 1, int(m.group(3))): m.group(0)
            for m in (APOD.match(str(a.get('url'))) for a in raw.get('results', [])) if m and m.group(2) in MONTHS}
    date = max(days)
    return apod_page(get(days[date]).decode('utf-8', 'replace'), date, days[date])


def apod_page(page, date, url):
    def meta(name):
        m = re.search(r'<meta property="og:%s" content="([^"]*)"' % name, page)
        return entities.unescape(m.group(1)) if m else ''
    body = re.sub(r'<(script|style)\b.*?</\1>', ' ', page, flags=re.S)
    text = re.sub(r'\s+', ' ', entities.unescape(re.sub(r'<[^>]+>', ' ', body)))
    text = re.sub(r' ([,.;:!?\u2019])', r'\1', text).replace('\u201c ', '\u201c')
    words = re.search(r'Explanation: (.*?)(?: Tomorrow.s picture:| Date: |$)', text)
    credit = re.search(r'Credit: (.*?) Authors & editors:', text)
    title = re.sub(r'^APOD: \d{4} \w+ \d+\s*[-\u2013:]\s*| - NASA Science$', '', meta('title'))
    if not title or not link(meta('image')):
        raise ValueError('no picture on the page')
    return {'date': date, 'title': title[:140], 'image': link(meta('image')), 'words': words.group(1)[:900] if words else '',
            'credit': credit.group(1).strip()[:90] if credit else '', 'page': link(url)}


def cnsa_news():
    """CNSA's own home page lists its news as links with a title and a date (no feed, so read gently: what does not match is left out)."""
    try:
        html = get(CNSA).decode('utf-8', 'replace')
    except OSError:                                               # it sometimes drops the first connection
        time.sleep(4)
        html = get(CNSA).decode('utf-8', 'replace')
    out, seen = [], set()
    for m in re.finditer(r'<a\s+href="(n\d+/n\d+/c\d+/content\.html)"[^>]*title="([^"]{12,200})"[^>]*>(.*?)</a>', html, re.S):
        href, title, inner = m.groups()
        when = re.search(r'(\d\d)/(\d\d)/(\d{4})', inner)
        if href in seen or not when:
            continue
        seen.add(href)
        out.append({'title': re.sub(r'\s+', ' ', title).strip()[:150], 'url': CNSA + href, 'date': '%s-%s-%s' % (when.group(3), when.group(1), when.group(2))})
    out.sort(key=lambda a: a['date'], reverse=True)
    return out[:8]


def china_news():
    """When CNSA's site cannot be read: the same subject from the Spaceflight News API (its outlets, not the agency)."""
    raw = get_json('https://api.spaceflightnewsapi.net/v4/articles/?search=China&limit=12&ordering=-published_at')
    return [{'title': a['title'][:150], 'url': link(a.get('url')), 'date': a.get('published_at', '')[:10]} for a in raw.get('results', [])
            if link(a.get('url')) and CHINA_WORDS.search(a.get('title', ''))][:8]


def launches():
    raw = get_json('https://ll.thespacedevs.com/2.2.0/launch/upcoming/?limit=40&mode=list')
    out = []
    for x in raw.get('results', []):
        st = x.get('status')
        out.append({'name': str(x.get('name', ''))[:90], 'net': x.get('net'), 'lsp': str(x.get('lsp_name', ''))[:70],
                    'status': (st.get('abbrev') if isinstance(st, dict) else st) or ''})
    return out


def crew():
    raw = get_json('https://ll.thespacedevs.com/2.2.0/astronaut/?in_space=true&limit=40&mode=list')
    out = []
    for x in raw.get('results', []):
        ag, ty = x.get('agency'), x.get('type')
        out.append({'name': str(x.get('name', ''))[:50], 'agency': (ag.get('name') if isinstance(ag, dict) else ag) or '',
                    'type': (ty.get('name') if isinstance(ty, dict) else ty) or ''})
    return out


def tle():
    """The two stations' orbital elements (CelesTrak), from which the page computes their passes over Baghdad."""
    out = {}
    for key, number in (('iss', 25544), ('css', 48274)):
        rows = [r.strip() for r in get('https://celestrak.org/NORAD/elements/gp.php?CATNR=%d&FORMAT=TLE' % number).decode('ascii', 'replace').splitlines() if r.strip()]
        if len(rows) >= 3 and rows[1].startswith('1 ') and rows[2].startswith('2 '):
            out[key] = rows[1:3]
    if not out:
        raise ValueError('no elements')
    out['at'] = time.time()
    return out


SPACE_AR = re.compile(r'الفضاء|فضائ|ناسا|مسبار|قمر صناعي|القمر الصناعي|أقمار صناعية|أبولو|سويوز|سبوتن|فوياجر|هابل|رائد فضاء|رواد فضاء')
SPACE_EN = re.compile(r'\b(spacecraft|space (shuttle|station|probe|flight|telescope)|NASA|Apollo \d+|Soyuz|Sputnik|Voyager \d|Mariner \d|Pioneer \d+|astronauts?|cosmonauts?|Luna \d+|Venera \d+|lunar|moon landing|Hubble|Chang.e|Shenzhou|Tiangong)\b')


def on_this_day(now):
    """What happened in space on this date (Wikipedia, in Arabic first: its own words, not a translation)."""
    items, years = [], set()
    for lang, words in (('ar', SPACE_AR), ('en', SPACE_EN)):
        raw = get_json('https://%s.wikipedia.org/api/rest_v1/feed/onthisday/events/%02d/%02d' % (lang, now.month, now.day))
        for e in raw.get('events', []):
            year, text = e.get('year'), str(e.get('text', ''))
            if year in years or not words.search(text):
                continue
            years.add(year)
            page = (e.get('pages') or [{}])[0]
            items.append({'year': year, 'text': text[:300], 'lang': lang, 'url': link(((page.get('content_urls') or {}).get('desktop') or {}).get('page'))})
    items.sort(key=lambda i: (i['lang'] != 'ar', -int(i['year'] or 0)))
    return {'date': '%02d-%02d' % (now.month, now.day), 'items': items[:5]}


def main():
    out = os.path.join(sys.argv[1], 'space-data.js')
    head = 'window.SPACE = '
    try:
        with open(out, encoding='utf-8') as f:
            data = json.loads(f.read().strip()[len(head):].rstrip(';'))
    except (OSError, ValueError):
        data = {}
    today = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')
    errors = {}
    local = dt.datetime.now()
    for key, fn in (('apod', apod), ('neo', lambda: neo(today)), ('news_nasa', nasa_news), ('news_china', cnsa_news), ('launches', launches), ('crew', crew), ('tle', tle),
                    ('onthisday', lambda: on_this_day(local))):
        try:
            data[key] = fn()
            if key == 'news_china':
                data['news_china_from'] = 'CNSA'
        except Exception as e:
            errors[key] = '%s: %s' % (type(e).__name__, str(e)[:120])
            if key == 'news_china' and not (data.get('news_china_from') == 'CNSA' and data.get('news_china')):   # no word of the agency's at all: the same subject from the news service
                try:
                    data[key] = china_news()
                    data['news_china_from'] = 'Spaceflight News'
                except Exception as e2:
                    errors[key] += '; ' + str(e2)[:80]
    data['at'] = time.time()
    data['errors'] = errors
    tmp = out + '.part'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(head + json.dumps(data, ensure_ascii=False, indent=1) + ';\n')
    os.replace(tmp, out)


if __name__ == '__main__':
    main()
