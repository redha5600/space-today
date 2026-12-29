# Changelog

## 2.0.0 (2026-12-29)

- **Exact station passes:** Fixed-grid scan with 1-second refinement for start, peak elevation, end and Earth-shadow entry/exit, independent of opening time.
- **Webb & Exoplanets sections live:** Added ESA/Webb Picture of the Month (with CC BY 4.0 attribution) and NASA Exoplanet Archive confirmed count to `space_fetch.py`, `check_data.py` and offline tests.
- **Choose your city:** Added 36 cities (`site/cities.json`, mostly Arab) plus local browser geolocation, city time zone formatting across the entire page, and per-city NASA Besselian calculation for the 2 August 2027 solar eclipse.
- **366 days of space history:** Curated bilingual events for every calendar day including 29 February (`site/days.json`), shown ahead of Wikipedia's live feed.
- **Sky calendar through end of 2028:** Expanded `site/events.json` to 55 verified eclipses, meteor showers, planetary oppositions, greatest elongations and naked-eye conjunctions with Arab-region visibility badges.
- **20 new mission cards:** Added Arab and international missions (Hope, Rashid, KhalifaSat, Muhammed Faris, Sultan bin Salman, Hazzaa AlMansoori, Hubble, Cassini, New Horizons, Rosetta, Ingenuity, Gaia, Euclid, Chandrayaan-3, Hayabusa2, Juno, OSIRIS-REx, Voyager 2, Perseverance, Kepler) with custom bilingual ink SVG diagrams.
- **Names in the dome of the sky** no longer cover one another when two planets stand close.

## 1.0.0 (2026-12-29)

First public version. The page has been read every day on its author's desktop since 1 November 2026.

- Live sections: picture of the day, Voyager 1, people in space, launches, space weather, passes of the two stations over Baghdad, tonight's planets and Moon, news of NASA and CNSA, the nearest asteroid, on this day.
- In Arabic and in English, on a computer and on a phone.
- Eleven mission cards with drawings.
- A GitHub Action refreshes the data every six hours.
