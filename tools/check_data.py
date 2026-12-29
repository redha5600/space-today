"""Says whether a space-data.js is whole and holds nothing but the fields the page reads.

    python tools/check_data.py site/space-data.js"""
import json
import sys

HEAD = 'window.SPACE = '
KNOWN = {'apod', 'neo', 'news_nasa', 'news_china', 'news_china_from', 'launches', 'crew', 'tle', 'webb', 'exo', 'onthisday', 'at', 'errors'}


def read(path):
    with open(path, encoding='utf-8') as f:
        text = f.read().strip()
    if not text.startswith(HEAD):
        raise ValueError('it does not begin with ' + HEAD)
    return json.loads(text[len(HEAD):].rstrip(';'))


def faults(data):
    out = ['an unknown field: ' + k for k in data if k not in KNOWN]
    out += ['nothing in ' + k for k in ('launches', 'crew', 'tle') if not data.get(k)]
    for key in ('news_nasa', 'news_china'):
        for item in data.get(key) or []:
            out += ['%s: not a web link: %r' % (key, item[f]) for f in ('url', 'image') if item.get(f) and not str(item[f]).lower().startswith(('https://', 'http://'))]
    webb = data.get('webb')
    if webb is not None:
        if not isinstance(webb, dict) or not webb.get('title') or not webb.get('credit'):
            out.append('webb: missing title or credit')
        else:
            out += ['webb: not a web link: %r' % (webb.get(f),) for f in ('url', 'image') if not str(webb.get(f, '')).lower().startswith(('https://', 'http://'))]
    exo = data.get('exo')
    if exo is not None:
        if not isinstance(exo, dict) or not isinstance(exo.get('count'), int) or exo['count'] <= 0:
            out.append('exo: count must be a positive integer')
    return out


if __name__ == '__main__':
    try:
        found = faults(read(sys.argv[1]))
    except (OSError, ValueError) as e:
        found = [str(e)]
    print('\n'.join(found) or 'the data file is whole')
    sys.exit(bool(found))
