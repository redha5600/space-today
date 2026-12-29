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


if __name__ == '__main__':
    unittest.main()
