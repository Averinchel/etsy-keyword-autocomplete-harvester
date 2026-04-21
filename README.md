# etsy-keyword-autocomplete-harvester

Small Python script that harvests Google Autocomplete suggestions for a list of Etsy-related seed queries. No API key, no dependencies — just Python stdlib.

Built during keyword research for [Brimley](https://getbrimley.com) — profit analytics for Etsy sellers. Released as a standalone utility for anyone doing similar free-stack SEO research without Ahrefs or SEMrush.

## What it does

Hits Google's Autocomplete endpoint for each seed query, collects the returned suggestions, writes results as JSON (canonical) + Markdown (human-readable). Respects a 1-second rate limit between requests.

Country-specific seeds can be run twice — once with `gl=us` (what a US searcher sees) and once with the matching country `gl` (what a local searcher sees) — because `gl` materially changes localized suggestions.

## Usage

```bash
# Run with built-in Etsy fee seed list (22 seeds, ~30 seconds)
python3 harvester.py

# Custom output directory
python3 harvester.py --output ./my-data

# Custom seed file
python3 harvester.py --seeds my-seeds.txt
```

### Seed file format

One seed per line. Optional `gl` after a tab (defaults to `us`):

```
etsy fee calculator
etsy fees uk	gb
etsy fees canada	ca
# comments start with hash
```

## Output

Two files per run, timestamped by date:

- `autocomplete-YYYY-MM-DD.json` — full results with metadata (seed, gl, suggestions, errors)
- `autocomplete-YYYY-MM-DD.md` — formatted Markdown, one section per seed

## Why this exists

I was doing keyword research for Brimley and didn't want to pay for Ahrefs/SEMrush. Google Autocomplete surfaces user-typed phrasings for free, which is enough signal to shape content targeting decisions (though not a substitute for volume data — spot-check shortlisted queries in [Google Keyword Planner](https://ads.google.com/aw/keywordplanner/) before committing content labor).

The default seed list targets Etsy fee-related queries. Adapt via `--seeds` for any other topic.

## What it doesn't do

- **No recursion / L2 expansion** — first-pass only. If L1 results feel thin, run a second pass with top suggestions as new seeds.
- **No volume data** — Google Autocomplete doesn't expose traffic numbers.
- **No SERP scraping** — just the Autocomplete suggest endpoint. Google's SERP pages block non-browser UAs aggressively; if you need People Also Ask or related searches, use a dedicated tool like [AlsoAsked](https://alsoasked.com).
- **No production error handling** — single try/except per seed. Script is a research one-off, not a service.

## License

MIT — see [LICENSE](LICENSE).

## Author

Built by Evgeniy Averin as part of research for [Brimley](https://getbrimley.com). PRs welcome for bug fixes; feature scope deliberately minimal.
