# Forever Market

A local-first auction house dashboard for **WoW: Forever US PvP Alliance**. Forever Market collects auction snapshots, tracks alchemy-related prices over time, and estimates crafting profitability and listing deposits. It is an independent project and is not affiliated with Blizzard.

The dashboard focuses on herbs, potions, elixirs, flasks, vials, and recipe ingredients and outputs. Its market is currently house key **2**, house ID **110**; the house-to-ruleset label has not been officially confirmed.

## Features

### Market heatmap

Search items by English name, Traditional Chinese name, or ID. Filter by category or favorites, and size tiles by price, estimated activity, daily change, or equally. Each tile can show the lowest listing, quantity-weighted average, listed quantity, observation age, and daily change.

![Market heatmap with filters and item prices](docs/screenshots/heatmap.png)

### Price history and deposits

Select an item to see up to seven days of locally recorded lowest and average listing prices. Dashed connectors mark missing observations; the prices between those points are unknown. The deposit calculator estimates listing deposits by quantity and duration.

![Ghost Mushroom price history and deposit calculator](docs/screenshots/history.png)

### Alchemy recipe profitability

Open the recipe drawer to search formulas and ingredients, see estimated ingredient cost, output value, auction cut, profit, and potential deposits lost on expiry. Recipe prices use the same collected snapshot as the heatmap. Item and recipe favorites are saved separately in the browser.

![Alchemy recipe drawer with ingredients and profit estimates](docs/screenshots/recipes.png)

Screenshots are examples of a particular snapshot, not live prices. Game item names and icons are third-party assets; review their applicable terms before redistribution.

## How it works

```text
Forever AH or Blizzard API
          |
          v
  Python collector -----> SQLite / PostgreSQL
                                  |
                                  v
                         FastAPI + web dashboard
                         heatmap, history, recipes
```

- The collector checks around one hour and three minutes after the latest saved provider snapshot. Late, unchanged, or failed snapshots are retried after five minutes. Manual refreshes have a shared two-minute minimum.
- The default source is [Forever AH](https://forever-ah.com/api/). An optional Blizzard source fetches regular auctions and commodities separately. The web app and collector must use the same database.
- History is built from snapshots **you collect**. The project cannot backfill missing hours from Blizzard. Keep the collector and computer running to accumulate observations; missing or failed collections create gaps.
- SQLite is the local default. PostgreSQL support and the Kubernetes manifests are available for deployment work, but have not been integration/load tested.

## Requirements

- Python 3.12 or newer and `pip`.
- Node.js with the built-in test runner for frontend tests.
- Internet access for collection and uncached item icons.

The following Windows PowerShell examples use `$python` for your Python executable. Replace the path with your installation; if `python` is on your PATH, you can use `$python = 'python'` instead.

```powershell
cd C:\path\to\wowAH_dataAnalysis
$python = 'C:\path\to\python.exe'
& $python -m pip install -r requirements.txt
```

### Run the default collector

In the first PowerShell terminal:

```powershell
cd C:\path\to\wowAH_dataAnalysis
$python = 'C:\path\to\python.exe'
& $python collector.py --loop
```

Leave it running. In a second terminal, start the website:

```powershell
cd C:\path\to\wowAH_dataAnalysis
$python = 'C:\path\to\python.exe'
& $python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000> after the first successful collection. Stop each process with **Ctrl+C**. To collect once, omit `--loop`; do not run the one-shot command alongside the loop or run multiple collectors for the same market. After an unexpected exit, the collector lease can take up to 30 seconds to expire.

### Use the Blizzard collector

1. Back up `market.db`, stop the current collector, and allow its lease to expire.
2. Obtain a Battle.net API client ID and client secret. Create a `.env` file in the project root:

   ```text
   BLIZZARD_CLIENT_ID=your-client-id
   BLIZZARD_CLIENT_SECRET=your-client-secret
   ```

3. Start the collector in PowerShell:

   ```powershell
   cd C:\path\to\wowAH_dataAnalysis
   $python = 'C:\path\to\python.exe'
   & $python collector.py --source blizzard --loop
   ```

4. Restart the website if it was running an older version. The website itself does not need the credentials.

Environment variables take precedence over `.env`. Git and Docker ignore `.env` and `.env.*`, but these files store plaintext and ignore rules do not protect force-added or already tracked files. Never commit or share credentials; rotate a secret if it is exposed.

The direct source is limited to US house ID 110. Both auction endpoints must succeed, provide valid `Last-Modified` timestamps, and be within five minutes of one another; otherwise the previous snapshot is retained. The older timestamp represents the combined snapshot. Existing item metadata and the local recipe catalog supply names and categories, so entirely new items absent from both are not discovered automatically. Temporarily use the default collector to refresh metadata if needed. Endpoint behavior and market mapping may change.

### Refresh recipes and icons

Pause the collector before refreshing supporting data:

```powershell
& $python recipe_catalog.py
& $python icon_cache.py
```

The recipe command validates pages before replacing `data/recipes.json` and merges additions from `data/extra_recipes.json`. It defaults to US house key 2; `--house 3` selects another US house. Icon preloading requires a market snapshot, skips valid cached files, and can be resumed by rerunning it; `--refresh` redownloads icons. Requests are rate-limited and may take several minutes. Restart the collector afterward. The icon cache is ignored by Git; uncached icons are requested from Forever AH by the browser.

## Reading the numbers

- Prices are **listing snapshots**, not confirmed sales. Listed units indicate supply, not trading volume.
- Daily change compares the current lowest price with the previous US Pacific day's last recorded lowest price, or today's first if the previous close is unavailable. The Pacific clock is a reference, not a verified game clock.
- The current average is an unfiltered quantity-weighted mean. Forever AH's separate 14-day market value is a recency-weighted average of daily 10th-percentile prices; it and estimated disappeared auctions are unavailable from the direct Blizzard source. Disappeared-auction estimates can include cancellations.
- Recipe profit assumes all output sells at the current lowest listing price and sufficient ingredients are available at their lowest prices. The 5% auction cut and deposit rounding are estimates. Missing or stale prices are shown as unavailable, not guessed.
- Alliance/Horde deposits use estimated 2/8/24-hour rates of 5/20/60% of vendor sell value, with a one-copper minimum. The rounding has not been verified in-game; neutral/Blackwater deposits are unsupported. Deposits are returned on sale and lost on expiration or cancellation.
- Favorites are stored per browser profile and origin in local storage, with a renewable 24-hour backup cookie. They are not synced between devices and may disappear when browser data is cleared. Backup errors are reported in the dashboard.
- Recipe definitions, translations, and item categories may be incomplete or change. Verify recipes in-game. Review data-provider, translated-name, and icon licensing before publishing.

## Project layout

| Path | Purpose |
| --- | --- |
| `collector.py`, `blizzard.py`, `refresh.py` | Provider collection, aggregation, scheduling, and collector lease |
| `app.py`, `db.py` | FastAPI endpoints, database access, and schema setup |
| `catalog.py`, `recipe_catalog.py`, `data/` | Item categories, translations, and recipe catalog |
| `icon_cache.py`, `static/` | Icon preloading and browser dashboard |
| `tests/` | Backend and JavaScript tests |
| `Dockerfile`, `k8s.yaml` | Container and initial Kubernetes deployment configuration |

The API includes `/api/market`, `/api/history/{house}/{item_id}`, `/api/recipes`, `/api/deposit`, and `/api/refresh/{house}`. Interactive API documentation is available at `/docs` while the website is running.

## Tests

Run the backend tests with the same Python environment as the application:

```powershell
& $python -m unittest discover -s tests -v
```

Run the frontend tests with Node.js:

```powershell
node --test tests\recipe_pricing.test.js tests\history_chart.test.js
```

- **Backend:** tests refresh scheduling and leases; mocked provider responses, Blizzard auctions and commodities; snapshot validation, rollback, migrations, and history; market filtering, recipe prices, deposits, translations, and icon/catalog handling.
- **Frontend:** tests recipe calculations and missing prices; favorites and backup behavior; dashboard filters, refresh, time display, recipe drawer, and history chart rendering including missing-data connectors.

The tests use temporary SQLite data and mocked providers/browser objects. They do **not** establish live provider availability, confirm in-game prices or deposit rounding, or integration-test PostgreSQL, AWS, Kubernetes, or a real browser. In the latest local run, 41 backend and 29 frontend tests passed.

## Deployment and operations

`Dockerfile` builds the application image; `k8s.yaml` provides starter web and single-replica collector deployments. The example uses the default Forever AH collector. For Blizzard, configure the collector command and inject credentials from a Kubernetes Secret; do not put secrets in an image or manifest.

For PostgreSQL, set the same `DATABASE_URL` for both processes, such as `postgresql://USER:PASSWORD@HOST:5432/DBNAME`, with special characters URL-encoded. Use private networking and backups. SQLite is suitable for local/small use, but not typical multi-pod sharing. Back up existing databases before upgrading; startup creates tables and adds supported columns, but does not provide general migrations.

The manifests do not create an EKS cluster, ingress, TLS, domain, production secret management, monitoring, rate limiting, or database. Review provider terms, security, capacity, and costs before public deployment. AWS resources can incur charges.

## Credits

Market data and related resources are provided by [Forever AH](https://forever-ah.com/api/) and the [Blizzard Battle.net API](https://develop.battle.net/). Recipe additions reference Wowhead Forever spell tooltips in `data/extra_recipes.json`. The bundled [Cinzel font](https://github.com/google/fonts/tree/main/ofl/cinzel) is distributed under the SIL Open Font License; see `static/Cinzel-OFL.txt`.
