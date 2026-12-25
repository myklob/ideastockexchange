# Idea Stock Exchange: Android app

A Jetpack Compose app over the published site,
[myklob.github.io/ideastockexchange/beliefs](https://myklob.github.io/ideastockexchange/beliefs/),
with the site's play-money market in it. It reads the static site's JSON exports
(`tools/static-site`) and prints only numbers the site computed; it has no scoring
engine and no ledger of its own.

- **Browse**: every belief, searchable together with every claim on the site. A page
  leads, as the site's heading does, with *Counting every reason* (the share of the
  weight for) and prints the truth score and confidence beside it, then its
  tables in the site's order: reasons to agree and disagree, evidence for and against,
  benefits and costs (each with its magnitude, its unit, who it falls on, and its
  likelihood, which is the truth score of the claim that it happens), short- and
  long-term effects, what follows if the belief is true or false, and the evidence that
  would strengthen or weaken it. A row shows the truth score of the claim it names and
  its linkage and importance when those have pages of their own; a factor nobody has
  argued is left blank. Tap a row to open that claim's page and keep going down.
- **Play money**: every GitHub account starts with $10,000. On any page, *Underrated*
  invests for it at its truth score and *Overrated* invests against it at one minus the
  truth score (`market.py`: a share costs what the argument is worth, so money never moves
  a price). The app opens the site's stake form on GitHub with the stake filled in; the
  player presses Submit, `intake.yml` files it into `content/stakes.csv`, and the next
  build publishes it.
- **Portfolio**: the player's account as the site adds it up, read from
  `data/accounts.json`: cash, shares and what they are worth today, money made or lost,
  rank, and a Sell button per holding (again through the stake form).
- **Top 10**: the ten accounts worth the most today, from the same file. Only real
  accounts appear; until somebody stakes, the board says so.
- **Web**: the site itself in a `WebView`.

## What it reads

| File | What for |
|---|---|
| `data/pages_index.json` | every page's key, words, kind, truth score and confidence |
| `data/ise.json` | the rows: which claim sits in which table of which page, with its linkage, importance, magnitude, unit and source |
| `p/<key>.json` | one page's count of reasons for and against |
| `data/accounts.json` | every play-money account and holding, best first (`market.as_json`) |

The two large files are about 10 MB of JSON, roughly 2 MB gzipped on the wire, loaded
once per launch.

## Build

Prerequisites: JDK 17 or newer, Gradle 8.7 or newer (8.14 is what CI uses), and the
Android SDK with platform 35 and build-tools 35.0.0. Android Studio Iguana or newer
brings all three.

```bash
cd android
echo "sdk.dir=$ANDROID_HOME" > local.properties    # Android Studio writes this for you
gradle :app:assembleDebug :app:testDebugUnitTest
```

The APK lands at `app/build/outputs/apk/debug/app-debug.apk`. The unit tests check the
market arithmetic and the stake link against `market.py` and `render_site.stake_url`, and
the page tables against a small fixture. Set `ISE_EXPORT_DIR` to a folder holding the
site's `pages_index.json` and `ise.json` to also decode the live exports.

`.github/workflows/android.yml` runs the same build and tests on master and on any pull request that
touches `android/`.

## Configuration

`BuildConfig.BASE_URL` defaults to the published site. To point the app at a local
build of the site, set it in `android/local.properties` (gitignored):

```
ise.base.url=http://10.0.2.2:8000/
```

or pass `-PiseBaseUrl=...` to Gradle. Cleartext is allowed only for `10.0.2.2` and
`localhost` (`res/xml/network_security_config.xml`).

The domain `ideastockexchange.com`, which earlier versions of this app and the iOS app
defaulted to, no longer serves this project: as of December 2026 it is an unrelated
content site, and its `/api/*` paths redirect to its blog posts. No public deployment of
the Next.js app under `src/` is named anywhere in this repository, so the static site
is the one live source to read.

## Layout

```
android/app/src/
├── main/java/com/ideastockexchange/app/
│   ├── MainActivity.kt          # four tabs and the page navigation
│   ├── api/SiteApi.kt           # fetches and decodes the site's exports
│   ├── data/
│   │   ├── Site.kt              # the index and rows, joined into a page's tables
│   │   └── Repositories.kt      # shared caches, and the player's GitHub login
│   ├── model/
│   │   ├── Site.kt              # @Serializable mirrors of the exports
│   │   └── Market.kt            # prices and the stake-form link
│   └── ui/
│       ├── list/                # beliefs and search
│       ├── detail/              # a page, its tables, and the stake dialog
│       ├── portfolio/           # the player's account
│       ├── leaderboard/         # Top 10
│       └── web/                 # the site in a WebView
└── test/java/com/ideastockexchange/app/   # JVM unit tests
```

## Why no committed Gradle wrapper?

Android Studio regenerates `.gradle/`, `local.properties` and the wrapper on first
sync, and committing them conflicts on every SDK or AGP bump (the same reason `ios/`
does not commit its `.xcodeproj`). CI installs Gradle with `gradle/actions/setup-gradle`.
