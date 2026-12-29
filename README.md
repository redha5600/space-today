<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/banner_dark.jpg">
  <img src="docs/banner_light.jpg" alt="Kankoon, beside the path of a space station over the dome of the sky">
</picture>

# Space Today · الفضاء اليوم

**English** · [العربية](README.ar.md) · [What is new](CHANGELOG.md)

[![Pages](https://github.com/redha5600/space-today/actions/workflows/pages.yml/badge.svg)](https://github.com/redha5600/space-today/actions/workflows/pages.yml)
![License](https://img.shields.io/badge/License-MIT-yellow)

A daily newspaper of space, drawn in ink and paper, with live data, in Arabic and English. One HTML page: no account, no tracking, nothing to install.

**Read it: <https://redha5600.github.io/space-today/?lang=en>**

| The front page | Tonight over Baghdad (in Arabic) |
|---|---|
| ![The front page: NASA's picture of the day, Voyager 1, the people in space](docs/1-front-page.jpg) | ![Space weather, and the passes of the stations over Baghdad](docs/2-tonight-over-baghdad.jpg) |
| **Mission of the day, launches and news** | **On a phone, in both languages** |
| ![A mission drawn in ink, the coming launches and NASA's news](docs/3-mission-launches-news.jpg) | ![The page on a phone in Arabic and in English](docs/4-on-a-phone.jpg) |

## What is on the page

| Section | Where it comes from |
|---|---|
| NASA's picture of the day, with its owner's name | APOD |
| Voyager 1: how long its signal takes to reach us, now | worked out in the page from a JPL Horizons position and speed |
| Who is in space now, and the coming launches | The Space Devs, Launch Library 2 |
| Space weather: Kp, solar flares, solar wind, the R, S and G scales | NOAA Space Weather Prediction Center |
| Visible passes of the ISS and Tiangong over your city | CelesTrak orbits and SGP4, in the page |
| The planets and the Moon tonight, sunrise and sunset | worked out in the page (JPL's approximate elements, the Astronomical Almanac's short series) |
| News | NASA, and the China National Space Administration |
| The nearest asteroid today | NASA NeoWs |
| ESA/Webb's picture of the month, with its credit | esawebb.org (CC BY 4.0) |
| How many planets are known around other stars | NASA Exoplanet Archive |
| Dates in the sky until the end of 2028 | IMO, NASA, and worked out from JPL's elements |
| On this day | an event for each of the 366 days, written for this page, each with its source; then Wikipedia |
| Mission of the day | thirty-one cards with drawings |

The city is Baghdad until you choose another: press its name at the top of the page. There are 36, most of them Arab, or your own place. The choice stays in your browser.

A pass is listed only when it can be seen: the station at least 10° up, the Sun at least 6° under the horizon, and the station itself in sunlight.

## How it works

The page asks its sources itself when it is opened, and keeps each answer for a while in the browser. Every six hours a GitHub Action runs `tools/space_fetch.py`, which writes `site/space-data.js`: it holds what will not answer a page directly (CNSA's site) and the last answers for a reader whose network fails. A source that fails keeps its last answer.

What comes from outside is put on the page as text, never as HTML, and only `http` and `https` links are kept.

## Have it on your computer

**Code → Download ZIP**, then open `site/index.html`. It asks its sources by itself, so it is up to date as long as you are connected.

To write the data file yourself, or to change the page and look at it:

```
python tools/space_fetch.py site
python -m http.server --directory site 8000
```

Then open <http://localhost:8000>. Python 3.10 or newer, and nothing to install. The tests need no network: `python -m unittest discover -s tests`.

## What it does not do yet

- The hours are written in the chosen city's time zone, not your device's.
- The planets are good to a fraction of a degree, and the Moon to a few tenths: enough for a drawing of the sky, not for a telescope.
- News titles stay in their own language. In Arabic each has a link to a machine translation.

## Credits

The data, the news and the photographs belong to their sources, and every title opens its source. In the pictures above, the photograph of Uranus is by NASA, ESA, CSA and STScI. The orbits are worked out by [satellite.js](https://github.com/shashwatak/satellite-js) (MIT). The drawings of the missions are made by code.

The page was made by Ridha Abbas Ibrahim Al-Musawi, physics student at Al-Nahrain University, Baghdad. AI models wrote the code, from what I asked for and tried on my own desktop.

[MIT license](LICENSE)
