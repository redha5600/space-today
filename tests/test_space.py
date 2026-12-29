"""The fetcher against answers written here (no network), and the page against its own rules."""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import check_data  # noqa: E402
import space_fetch as F  # noqa: E402

PAGE = (ROOT / 'site' / 'index.html').read_text(encoding='utf-8')


class Fetcher(unittest.TestCase):
    def test_only_web_links_are_kept(self):
        self.assertIsNone(F.link('javascript:alert(1)'))
        self.assertIsNone(F.link(None))
        self.assertEqual(F.link('https://www.nasa.gov/a'), 'https://www.nasa.gov/a')

    def test_the_nearest_asteroid_comes_first(self):
        def one(name, lunar):
            return {'name': name, 'is_potentially_hazardous_asteroid': False, 'estimated_diameter': {'meters': {'estimated_diameter_max': 30.0}},
                    'close_approach_data': [{'miss_distance': {'lunar': str(lunar)}, 'relative_velocity': {'kilometers_per_second': '9.5'}}]}
        with mock.patch.object(F, 'get_json', return_value={'near_earth_objects': {'2026-12-29': [one('far', 90), one('near', 2.5)]}}):
            got = F.neo('2026-12-29')
        self.assertEqual([a['name'] for a in got['items']], ['near', 'far'])
        self.assertEqual(got['count'], 2)

    def test_the_news_of_cnsa_newest_first_and_once(self):
        row = '<a href="n1/n2/c%d/content.html" title="%s"><span>%s</span></a>'
        html = row % (1, 'An older piece of news', '11/02/2026') + row % (2, 'A newer piece of news', '12/20/2026') + row % (2, 'A newer piece of news', '12/20/2026')
        with mock.patch.object(F, 'get', return_value=html.encode()):
            got = F.cnsa_news()
        self.assertEqual([n['date'] for n in got], ['2026-12-20', '2026-11-02'])

    def test_the_picture_of_the_day_comes_with_its_words_and_its_owner(self):
        page = ('<meta property="og:title" content="APOD: 2026 December 29 - The Rings &amp; Moons - NASA Science" />'
                '<meta property="og:image" content="https://assets.science.nasa.gov/uranus.jpg?w=1024&amp;h=740" />'
                '<p><b>Explanation:</b> A <a href="x">planet</a> , seen in infrared. Tomorrow\'s picture: a meteor</p><p>Credit: NASA , ESA</p><p>Authors & editors: A. B.</p>')
        got = F.apod_page(page, '2026-12-29', 'https://science.nasa.gov/image-article/x/')
        self.assertEqual((got['title'], got['words'], got['credit']), ('The Rings & Moons', 'A planet, seen in infrared.', 'NASA, ESA'))
        self.assertEqual(got['image'], 'https://assets.science.nasa.gov/uranus.jpg?w=1024&h=740')

    def test_a_source_that_fails_keeps_its_last_answer(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            old = Path(d, 'space-data.js')
            old.write_text('window.SPACE = {"crew": [{"name": "A"}]};', encoding='utf-8')
            with mock.patch.object(F, 'get', side_effect=OSError('no network')), mock.patch.object(F.time, 'sleep'), mock.patch.object(sys, 'argv', ['x', d]):
                F.main()
            data = check_data.read(str(old))
        self.assertEqual(data['crew'], [{'name': 'A'}])
        self.assertIn('crew', data['errors'])

    def test_webb_picture_of_the_month_and_credit(self):
        rss = ('<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel>'
               '<item><title>Bringing hidden stars to light</title>'
               '<link>https://esawebb.org/images/potm2612a/</link>'
               '<pubDate>Fri, 18 Dec 2026 10:00:00 +0100</pubDate>'
               '<enclosure url="https://cdn.esawebb.org/archives/images/screen/potm2612a.jpg" type="image/jpeg"/></item>'
               '</channel></rss>')
        page = '<strong>Credit:</strong> <div class="credit"><p>ESA/Webb, NASA &amp; CSA, P. Zeidler</p></div>'
        with mock.patch.object(F, 'get', side_effect=[rss.encode(), page.encode()]):
            got = F.webb()
        self.assertEqual(got['title'], 'Bringing hidden stars to light')
        self.assertEqual(got['date'], '2026-12-18')
        self.assertEqual(got['credit'], 'ESA/Webb, NASA & CSA, P. Zeidler')
        self.assertEqual(got['image'], 'https://cdn.esawebb.org/archives/images/screen/potm2612a.jpg')
        self.assertEqual(check_data.faults({'launches': [1], 'crew': [1], 'tle': {'iss': []}, 'webb': got}), [])

    def test_exoplanet_count_from_archive(self):
        with mock.patch.object(F, 'get_json', return_value=[{'n': 6488}]):
            got = F.exo()
        self.assertEqual(got, {'count': 6488})
        self.assertEqual(check_data.faults({'launches': [1], 'crew': [1], 'tle': {'iss': []}, 'exo': got}), [])
        self.assertTrue(check_data.faults({'launches': [1], 'crew': [1], 'tle': {'iss': []}, 'exo': {'count': 0}}))


class Page(unittest.TestCase):
    def test_the_data_file_is_whole(self):
        self.assertEqual(check_data.faults(check_data.read(str(ROOT / 'site' / 'space-data.js'))), [])

    def test_every_script_from_elsewhere_has_its_fingerprint(self):
        for tag in re.findall(r'<script src="https?://[^>]*>', PAGE):
            self.assertIn('integrity="sha384-', tag)

    def test_every_figure_of_the_cards_is_there(self):
        text = (ROOT / 'site' / 'figures' / 'cards.js').read_text(encoding='utf-8')
        cards = json.loads(text[text.index('['):text.rindex(']') + 1])
        self.assertGreaterEqual(len(cards), 10)
        for c in cards:
            for folder in ('', 'en'):
                self.assertTrue((ROOT / 'site' / 'figures' / folder / (c['key'] + '.png')).is_file(), c['key'])
            self.assertTrue(c['en']['title'] and c['en']['words'], c['key'])

    def test_every_sentence_written_in_the_page_has_its_english(self):
        static = PAGE[PAGE.index('<main'):PAGE.index('</main>')]
        english = json.loads(re.search(r'const PAGE_EN = (\{.*?\n\});', PAGE, re.S).group(1))
        arabic = [s.strip() for s in re.findall(r'>([^<>]+)<', static) if re.search('[\u0621-\u064a]', s)]
        self.assertGreater(len(arabic), 30)
        self.assertEqual([s for s in arabic if s not in english], [])

    def test_cities_file_is_valid_and_has_baghdad(self):
        cities = json.loads((ROOT / 'site' / 'cities.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(cities), 30)
        keys = [c['key'] for c in cities]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertIn('baghdad', keys)
        for c in cities:
            self.assertTrue(re.search('[\u0621-\u064a]', c['ar']))
            self.assertTrue(c['en'] and '/' in c['tz'])
            self.assertLessEqual(abs(c['lat']), 66)
            self.assertLessEqual(abs(c['lon']), 180)

    def test_events_file_covers_through_end_of_2028(self):
        import datetime as dt
        events = json.loads((ROOT / 'site' / 'events.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(events), 40)
        dates = []
        for e in events:
            dates.append(dt.datetime.fromisoformat(e['at'].replace('Z', '+00:00')).date())
            self.assertTrue(re.search('[\u0621-\u064a]', e['ar']))
            self.assertTrue(e['en'])
            if e.get('url'):
                self.assertTrue(e['url'].startswith(('http://', 'https://')))
                self.assertNotIn('skywatching', e['url'])
                self.assertNotIn('visible-planets-tonight', e['url'])
            else:
                self.assertTrue(e.get('src_ar') and e.get('src_en'))
            self.assertIsInstance(e.get('arab'), bool)
        self.assertGreaterEqual(max(dates), dt.date(2028, 12, 1))

    def test_local_data_files_are_loaded_as_scripts_without_fetch(self):
        for name in ('cities.js', 'events.js', 'days.js'):
            self.assertTrue((ROOT / 'site' / name).is_file(), name)
            self.assertIn(f'<script src="{name}"></script>', PAGE)
        self.assertIsNone(re.search(r"fetch\s*\(\s*['\"](cities|events|days)\.json", PAGE))

    def test_rashid_card_states_landing_loss(self):
        text = (ROOT / 'site' / 'figures' / 'svg-cards.js').read_text(encoding='utf-8')
        cards = json.loads(text[text.index('['):text.rindex(']') + 1])
        rashid = next(c for c in cards if c['key'] == 'rashid')
        self.assertTrue('تحطم' in rashid['words'] or 'فُقد' in rashid['words'])
        self.assertIn('2023', rashid['words'])
        self.assertIn('crashed', rashid['en']['words'])

    def test_svg_cards_are_safe_light_and_bilingual(self):
        text = (ROOT / 'site' / 'figures' / 'svg-cards.js').read_text(encoding='utf-8')
        cards = json.loads(text[text.index('['):text.rindex(']') + 1])
        self.assertGreaterEqual(len(cards), 20)
        for c in cards:
            self.assertNotIn('quote', c)
            self.assertNotIn('page', c)
            self.assertTrue(c['en']['title'] and c['en']['words'])
            for field in ('svg', 'svg_en'):
                svg = c[field]
                self.assertTrue(svg.startswith('<svg'))
                self.assertLessEqual(len(svg.encode('utf-8')), 6144)
                self.assertIsNone(re.search(r'(?i)<script|<image|<foreignObject|\bon\w+=', svg))

    def test_build_days_strips_quotes_and_pages(self):
        import build_days
        sample = {'12-24': [{'year': 1968, 'text': 'نص عربي', 'text_en': 'English text', 'url': 'https://www.nasa.gov/x', 'page': 'a.txt', 'quote': 'verbatim quote here'}]}
        light = build_days.strip_days(sample)
        self.assertEqual(set(light['12-24'][0].keys()), {'year', 'text', 'text_en', 'url'})

    def test_page_has_no_heavy_filters_and_refines_passes_and_eclipse(self):
        self.assertNotIn('background-attachment:fixed', PAGE.replace(' ', ''))
        self.assertNotIn('<feTurbulence', PAGE)
        self.assertIn('shadowEnd', PAGE)
        self.assertIn('eclipse2027At', PAGE)
        self.assertIn('LEFT_OF', PAGE)
        self.assertIn('RIGHT_OF', PAGE)

    def test_light_days_file_has_no_quotes_if_present(self):
        p = ROOT / 'site' / 'days.json'
        if not p.is_file():
            return
        d = json.loads(p.read_text(encoding='utf-8'))
        self.assertEqual(len(d), 366)
        for items in d.values():
            for x in items:
                self.assertNotIn('quote', x)
                self.assertNotIn('page', x)
                self.assertTrue(x.get('year') and x.get('text') and x.get('text_en') and x.get('url'))


if __name__ == '__main__':
    unittest.main()
