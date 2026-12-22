# Forever Market

Local-first WoW: Forever US auction dashboard. It checks [Forever AH](https://forever-ah.com/api/) after its expected hourly snapshots and credits Forever AH and the Blizzard Battle.net API. It is not affiliated with Blizzard.

## Run locally

Use an approved Python 3.12+ installation. The local database uses Python's built-in SQLite rather than SQLAlchemy; Windows security settings do not need to be changed. If application-control policy blocks the interpreter or another dependency's native DLL, use approved binaries.

Install dependencies once in PowerShell:

```powershell
cd C:\Users\Mspenguin\Allproject\wowAH_dataAnalysis
$python = 'C:\Users\Mspenguin\AppData\Local\Programs\Python\Python312\python.exe'
& $python -m pip install --user -r requirements.txt
```

In the first terminal, start the collector:

```powershell
cd C:\Users\Mspenguin\Allproject\wowAH_dataAnalysis
$python = 'C:\Users\Mspenguin\AppData\Local\Programs\Python\Python312\python.exe'
& $python collector.py --loop
```

Leave it running. In a second terminal, start the website:

```powershell
cd C:\Users\Mspenguin\Allproject\wowAH_dataAnalysis
$python = 'C:\Users\Mspenguin\AppData\Local\Programs\Python\Python312\python.exe'
& $python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 after the first collection completes. Both terminals must stay open and the computer must stay on. Press **Ctrl+C** in each terminal to stop it. The loop follows expected provider snapshots and handles dashboard refresh requests. Collection start, finish, and provider snapshot times are logged in the collector terminal. If a collector exits unexpectedly or an older version is stopped, its lease can take up to 30 seconds to expire before another collector can start. To fetch once and exit, omit `--loop`; this administrative command bypasses the dashboard refresh limit, so do not run it alongside the loop. Do not run multiple collectors for the same market. The collector requests a maximum of approximately one upstream request per 1.1 seconds and fetches each market in pages; failures are logged and surfaced on the dashboard. If Python is installed elsewhere, change `$python` to its actual path.

### Direct Blizzard collection

The optional direct source uses a Battle.net API client ID and client secret. It has been tested with simulated API responses, not yet with a live account; WoW Forever endpoints and house-to-ruleset labels are not confirmed by Blizzard documentation. Do not post credentials in chat or commit them. Back up `market.db`, stop the current collector with **Ctrl+C**, and allow its lease to expire before starting this one. Restart the website to load the updated database schema and code.

Install or update the dependencies using the command above. Open `.env` in the project folder and enter the client ID and a new client secret:

```text
BLIZZARD_CLIENT_ID=your-client-id
BLIZZARD_CLIENT_SECRET=your-client-secret
```

Save it privately: `.env` stores the secret as plaintext and Git ignore is not encryption. The collector reads this file automatically, so you only need to configure it once. Then run:

```powershell
cd C:\Users\Mspenguin\Allproject\wowAH_dataAnalysis
$python = 'C:\Users\Mspenguin\AppData\Local\Programs\Python\Python312\python.exe'
& $python collector.py --source blizzard --loop
```

Environment variables take precedence over `.env`. The website does not need the credentials. Git and Docker ignore `.env` and `.env.*` files; ignore rules do not protect already tracked files or force-added files. For Kubernetes, use a Kubernetes Secret and inject the two variables only into the collector; never put the secret value in the manifest or image.

Direct collection currently supports only US house ID 110 (`HOUSE_KEYS=2`). It fetches regular auctions and commodities separately, using each endpoint's `Last-Modified` as its item observation time. Both must succeed and their timestamps must be within five minutes; otherwise the collector reports an error and leaves the previous snapshot intact. The displayed market snapshot is the older of the two times. Different endpoints may publish late; retries do not make Blizzard update faster. Price history is preserved, and a conflicting existing observation is rejected rather than overwritten.

Blizzard listings have item IDs but not names or categories. The direct collector uses previously collected item metadata and the local recipe catalog; it will not automatically discover newly listed items absent from both. To update the metadata, temporarily run the default Forever AH collector and then switch back. Direct data has no Forever AH 14-day market value or disappeared-auction estimate, so those fields display a dash. The current average is an unfiltered quantity-weighted listing average, rounded to copper, not Booty Bay Broker's filtered value.

## Preload recipes and item icons

The project includes a local recipe catalog. To refresh it and preload icons, pause the collector with **Ctrl+C** and run:

```powershell
cd C:\Users\Mspenguin\Allproject\wowAH_dataAnalysis
$python = 'C:\Users\Mspenguin\AppData\Local\Programs\Python\Python312\python.exe'
& $python recipe_catalog.py
& $python icon_cache.py
```

The first command stores recipe definitions in `data/recipes.json` and merges individually checked additions from `data/extra_recipes.json`. It defaults to US house key 2; `--house 3` selects another US house. It overwrites the generated catalog only after all pages validate. The second command needs at least one market collection and saves icons for collected items and all local recipe products and ingredients to `icon_cache`. Requests are spaced approximately 1.1 seconds apart, so the first icon run can take several minutes. Already-cached valid icons are skipped; rerun after collecting new items, or use `--refresh` to download all icons again. If interrupted, rerun to resume. Missing icons are reported, and network or provider errors stop the command.

Restart the collector afterwards. Restart the website if its code changed, then refresh the page. If recipe names still appear only in English after an update, use **Ctrl+F5** for a hard refresh. Recipe definitions and collected prices load locally; uncached icons still require Forever AH and internet access. The icon cache is ignored by Git. Review source, recipe data, and icon licensing before distributing the catalog or a container image containing it.

## Using the dashboard

- Search by English name, Traditional Chinese name, or item ID. Item names show Chinese first with English below when a translation is available.
- The heatmap includes every ingredient in the local recipe catalog and the restored bar, essence, acid, dye and Fire Oil outputs. Use **Ingredients** to filter ingredients, including herbs and vials. Items without a current collected observation show **No collected price**; they may be unlisted or awaiting collection. Their history page can still show earlier observations.
- Right-click a tile or use its star to add or remove a favorite; select **Favorites** to see saved items. Favorites use browser local storage without an expiry and a backup cookie with a 24-hour lifetime, renewed on dashboard visits and changes. The backup restores favorites if the local-storage entry is missing; a warning appears if it cannot be saved. Cookies are sent to servers on the same host, including other local ports. Favorites are separate per browser profile and website origin, are not synced across devices, and can be lost when site data is cleared or browser storage is evicted. Private browsing may discard them when closed; use the same address and browser profile each time.
- **Size by** ranks and sizes the visible tiles by lowest unit price, estimated activity, daily increase, or daily decrease. **Equal** gives every tile the same size. Daily change compares the current lowest listed unit price to yesterday's last recorded lowest price, falling back to today's first recorded lowest price if yesterday's is unavailable. Days start at midnight US Pacific, with daylight saving applied. Green indicates an increase, red a decrease, and neutral means unchanged or unavailable. Missing, stale, or zero-baseline prices show no change; neither asking prices nor their changes are confirmed sales. Missing values and items moving in the opposite direction remain small.
- Tiles show listed units, the age of the item's observation, the current quantity-weighted average, and Forever AH's 14-day market value: a recency-weighted average of daily 10th-percentile prices. Neither average is Booty Bay Broker's filtered current-listing market value. Values are saved on collection and show a dash when unavailable; older snapshots are not backfilled unless collected again. Daily change remains a same-house comparison, not a faction difference.
- **HOT** marks the top 10 available items in the selected house by estimated disappeared auctions per day, independently of the current filter. Select **Estimated activity** to rank the full heatmap. These estimates may include cancellations, count auctions rather than units, and are not confirmed sales or last-hour volume.
- Select a tile to open its own price-history page with lowest and average listing-price lines for the last seven days and a deposit estimate. Adjust quantity and duration to recalculate the deposit. Use **Back to market** to return.
- Use the arrow at the middle of the right edge to open the sliding recipe drawer; close it with **Close**, the arrow, or Escape. It uses the local catalog of alchemy formulas, plus individually verified additions, including transmutations, Fire Oil and acids. Recipe products and ingredients use locally stored Traditional Chinese names when available; transmutations show their output and, for one-reagent conversions, their input in Chinese, alongside the full English recipe name. Search by recipe or ingredient; recipe names link to the history page when their product is on the heatmap. Recipe calculations reuse the selected house's collected market prices.
- Use a recipe's star or right-click its card to add or remove a recipe favorite, and select **Favorite recipes only** to filter the list. Recipe favorites are separate from item favorites and use the same browser storage, across markets.
- Each formula estimates ingredient cost, output value, 5% auction cut and profit for one craft using the selected house's lowest listed unit prices from the same collected snapshot as the heatmap. The collector also tracks auctionable recipe outputs that are not displayed in the heatmap; their prices become available after a successful collection. It assumes sufficient quantity is available at those minima and all output sells in one listing at the minimum; actual prices and quantities can differ. Listings are asking prices, not confirmed trades. Missing or older-than-snapshot prices are unavailable, shown as a dash rather than guessed. Cards with negative estimated profit are red. The 2- and 8-hour amounts are deposits lost if the listing expires, calculated from the output's vendor **sell** value; a successful sale returns the deposit.
- The heatmap and recipe list each scroll independently; the search fields narrow their respective sections.
- Uncached item icons load from Forever AH as they become visible, at approximately one request every 1.2 seconds per page. They can take time to appear and contact Forever AH directly from the browser. Preloaded icons are served locally. The tab icon and coin symbols are original graphics.
- The collector checks automatically one hour and three minutes after the latest saved provider snapshot. For example, a 14:32 snapshot is followed by a check around 15:35. If the provider is late, returns the same snapshot, or the check fails, the collector retries every five minutes until a newer snapshot is saved. Manual checks do not reset the expected snapshot time; however, automatic checks wait at least five minutes after any collection start. Manual requests have a shared two-minute minimum. **Refresh market** queues a check for US PvP Alliance. The page detects completed collections and also reloads local data every five minutes; these page checks do not contact Forever AH. The button reports when the collector is offline, busy or cooling down. The collector and web app must use the same database. Provider timing and availability are not guaranteed. The dashboard only displays US PvP Alliance (house key 2, house ID 110).
- Update times show the viewer's local time and US Pacific time, with daylight saving applied. The market snapshot is the provider's source time; the last collection is when the local collector finished. The history page shows each item's observation time. US Pacific is a reference zone, **not a verified WoW: Forever realm/game clock**.

The default provider house **key** is 2 (US PvP Alliance, house ID 110). The collector and API can still collect or serve other houses via `HOUSE_KEYS`, but the dashboard does not display them. House-to-ruleset labels are unconfirmed.

Local storage defaults to `market.db` (SQLite). For PostgreSQL, set `DATABASE_URL` for **both** processes, for example `postgresql://USER:PASSWORD@HOST:5432/DBNAME`; URL-encode special characters in credentials. PostgreSQL requires an approved, working psycopg installation and has not been integration-tested here. Configure secrets outside source control. Tables are created on first startup; startup also adds the price and snapshot-batch columns needed by current versions. Back up existing databases before upgrading; other schema migrations are not provided.

Older databases may retain unused account tables from a previous version; upgrading does not automatically delete existing data.

## Interpretation and limitations

- Each observation is a provider snapshot, deduplicated by house, item and source timestamp. Non-ingredient items disappear from the heatmap when absent from the last successful complete snapshot; recipe ingredients remain visible without a price. Removed items retain their stored history. The chart plots the provider's minimum and mean unit listing prices at their observed times, not completed sales. Dashed lines connect observations across missing values or observations more than 90 minutes apart; prices in those gaps are unknown. Mean prices are stored from this version onward; older averages remain unavailable unless the same snapshot is collected again. History starts when collection starts.
- Estimated auctions per day is the provider's estimate, not item quantity or confirmed transactions; cancelled auctions may be included. Listed quantity is supply, not volume.
- Deposit uses Alliance/Horde rates supplied for 2/8/24 hours (5/20/60% of vendor value, minimum 1 copper). Integer rounding is assumed to be down and is not verified in-game. Neutral/Blackwater is unsupported, and unavailable vendor prices are not guessed.
- Recipe auction cuts are rounded down to whole copper. Deposit and cut rounding are estimates and have not been verified in-game. Recipe deposits use the Alliance/Horde rates and are not estimates for Blackwater/neutral houses.
- Traditional Chinese names are stored locally by item ID. The 195 items listed in the US PvP Alliance snapshot were checked against [Wowhead Forever](https://www.wowhead.com/forever) Traditional Chinese tooltips on 2026-12-18; names needed for the restored recipes were checked on 2026-12-19. Newly listed items without a translation fall back to English; update `catalog.py` to add them. Review data-source and translated-name licensing before a public launch. House-to-ruleset labels are unconfirmed.
- Collection covers currently listed herbs, potions, elixirs, flasks, items with “vial” in their English names, recipe ingredients, and auctionable recipe outputs across item classes. Recipe-only outputs are priced without adding extra heatmap tiles. Restart the collector after updating the recipe catalog. Newly added items have no collected price until a successful collection. The source may change item categories, availability, timestamps, or terms. Review source terms and translated-name licensing before a public launch.
- Recipe definitions come from Forever AH and the individually linked Wowhead Forever spell tooltips in `data/extra_recipes.json`; the list may still be incomplete or change. Some independently indexed formulas lack a verified output and are not included. Verify formulas in-game; an unavailable recipe is not proof that no formula exists. The site uses an installed Friz Quadrata font if available, otherwise the bundled [Cinzel](https://github.com/google/fonts/tree/main/ofl/cinzel) font (SIL Open Font License; see `static/Cinzel-OFL.txt`) and system fallbacks. It does not bundle Blizzard's font. Review the source and game-asset terms for icons before public use.

## Kubernetes / AWS

`Dockerfile` builds the web and collector image. `k8s.yaml` is a starting point for EKS: replace the image, provide the `forever-market-db` Kubernetes Secret containing `database-url`, and configure `HOUSE_KEYS`. Use an external PostgreSQL service such as Amazon RDS with private networking and backups; never store the database password in the manifest. The single-replica collector Deployment uses the loop to schedule checks and handle manual refreshes. If upgrading an earlier deployment, remove the old `forever-market-collector` CronJob so it cannot start duplicate collectors. Do not also run the local `--loop` collector.

The manifests do not create an EKS cluster, ingress, TLS, domain, monitoring, production secret management, rate limiting, or database. Configure and review those before public use. AWS resources incur costs.

### Multi-user readiness

Favorites are private to each browser profile, not server accounts. SQLite is appropriate for local/small use, but concurrent writes, file durability and multi-pod sharing make it unsuitable for a typical Kubernetes deployment. Use a private, backed-up PostgreSQL instance; the PostgreSQL path and concurrent multi-replica behavior still require integration/load testing. Keep one collector per market. Each visitor still requests uncached icons directly from Forever AH, so traffic and upstream rate limits grow with users; shared server-side caching and a provider-terms review are needed before scaling. The example manifests are a starting point, not a production-ready deployment.

## Tests

```powershell
python -m unittest discover -s tests -v
```

Frontend tests additionally use Node.js's built-in test runner: `node --test tests\recipe_pricing.test.js tests\history_chart.test.js`.
