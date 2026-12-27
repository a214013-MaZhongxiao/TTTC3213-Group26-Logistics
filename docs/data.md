# Delivery dates and review scores

Which deliveries should the logistics team look into first? We start by comparing the ratings of late and on-time orders. The business case is a Malaysian parcel service. The orders are from Brazil, so the figures describe the Olist sample.

## Run in Codespaces

From the project root, run `bash collect.sh`. This step needs Docker Compose and Python 3. No Kaggle login is required. The first run builds a Python container, gets six CSVs and requests daily weather for five cities. A repeat run checks the cached files and reuses the historical data. Set aside the cache in a separate local folder if you need a new download.

The script puts the original CSV and JSON files in the SeaweedFS bucket `group26-bronze`. It reads them back and checks their SHA-256 values before using them. The service stops when the script finishes. Its Docker volume keeps the objects. Do not commit the data folder or share its key.

Open `data/with_weather/` after a successful run.

| File | What to check |
| --- | --- |
| bronze.json | Object keys, sizes and checksums for all 11 files |
| profile.json | Raw row counts and blanks per column |
| summary.json | Delivery groups and average scores by order |
| orders.csv | One row per order, including excluded orders with a reason |
| order_sellers.csv | One row per order and seller |
| review_text.csv | One row per order and review with a title or message |
| weather_requests.json | Exact API requests and city coverage |
| weather.csv | One row per city and date, rain in mm and daily high in °C |

## How we count

- Count only delivered orders with a recorded arrival date. Eight delivered orders have no arrival date. Keep them for the quality report and leave them out of the late rate.
- Count an order as late if it arrives after the promised calendar date. Olist records the promised time at midnight. A timestamp comparison would flag 1,292 same-day arrivals.
- Average multiple reviews on each order first. Exclude unrated orders from the mean. A score still counts when there is no text. We use the text table separately for topic tagging.
- Some orders have several sellers. Count the order once in the overall rate. A delay on a shared order does not prove which seller caused it.
- Match weather on destination state, pilot city and promised date. Use the five cities with the most eligible orders. These city estimates do not describe weather along the whole route.

Keep raw reviews and the text table restricted. The script replaces obvious contact details and long numbers, but a name or address can remain. Only aggregates should go on the dashboard. Keys are local to the run environment. Rebuild related tables together when using a new Codespace.

## Sources

[Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), 2016–2018. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). We select tables, generalise locations, replace identifiers and derive delivery measures.

[Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api), ERA5 historical reanalysis, Copernicus Climate Change Service. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We use daily figures and link them to order dates.

Storage setup follows the [SeaweedFS Docker example](https://github.com/seaweedfs/seaweedfs#docker) with [boto3](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html).
