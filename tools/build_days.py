"""Strip private verification fields (quote, page) from a sourced days.json and write the light site/days.json.

    python tools/build_days.py ../days.json site/days.json"""
import json
import sys
from pathlib import Path


def strip_days(sourced: dict) -> dict:
    light = {}
    for mmdd in sorted(sourced):
        light[mmdd] = [
            {
                'year': int(item['year']),
                'text': str(item['text']),
                'text_en': str(item['text_en']),
                'url': str(item['url']),
            }
            for item in sourced[mmdd]
        ]
    return light


def main():
    if len(sys.argv) < 3:
        raise SystemExit('usage: build_days.py <sourced_days.json> <site/days.json> [site/days.js]')
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    dst_js = Path(sys.argv[3]) if len(sys.argv) > 3 else dst.with_suffix('.js')
    data = json.loads(src.read_text(encoding='utf-8-sig'))
    out = strip_days(data)
    payload = json.dumps(out, ensure_ascii=False, indent=1)
    tmp = dst.with_suffix(dst.suffix + '.part')
    tmp.write_text(payload + '\n', encoding='utf-8')
    tmp.replace(dst)
    tmp_js = dst_js.with_suffix(dst_js.suffix + '.part')
    tmp_js.write_text('window.SPACE_DAYS = ' + payload + ';\n', encoding='utf-8')
    tmp_js.replace(dst_js)
    print(f'wrote {len(out)} days to {dst} and {dst_js}')


if __name__ == '__main__':
    main()
