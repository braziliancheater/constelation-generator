# Star Map Generator

A minimal Python poster generator that creates a starmap for a chosen city and date/time for your love.
This project was built as a free alternative to paid tools and services that charge absourd amounts for a PDF.

## Requirements

- Python 3.9 or newer
- Dependencies listed in `requirements.txt`
- Internet access on the first run to fetch astronomy data and geocode locations from NASA.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python gerador_mapa.py
```

The script will ask for a city and a date/time in the format `YYYY-MM-DD HH:MM`, then generates a `Poster_<CITY>.png` image in the project folder.

## Credits

braziliancheater