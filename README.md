# BC Ferries delay study: data collection

Saves BC Ferries sailing data every 15 minutes, to study how one late sailing delays the same vessel's later trips.

- `collect.py` saves one raw, compressed copy of the data in `data/raw/`.
- `.github/workflows/collect.yml` runs it on GitHub's computers, so yours can be off.
- `build_sailings.py` turns all copies into `data/sailings.csv`, one row per sailing.

## Build the table

```sh
git pull
python3 build_sailings.py
```

Python 3 is enough; there is nothing to install.

## Reading the table

- `delay_min`: actual minus scheduled departure, in minutes.
- `late_over_10`: 1 if it left more than 10 minutes late, which is BC Ferries' own definition of a delay.
- `last_known_fill`: last percent full seen; blank means unknown.
- `previous_delay_min`: delay of the same vessel's previous sailing that day.

Times are BC local time, as the API reports them. `last_seen_utc` is UTC.

## Limits

GitHub can start scheduled runs late or skip some. The API keeps the day's departure times visible, so a skipped run rarely loses a departure, but it can lose a fill reading.

Data comes from [bcferriesapi.ca](https://github.com/samuel-pratt/bc-ferries-api), an unofficial API by Sam Pratt. This project is not affiliated with BC Ferries.
