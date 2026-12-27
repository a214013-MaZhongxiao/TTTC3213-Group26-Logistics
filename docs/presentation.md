# Group 26 rehearsal

Use the working Codespace. Start it before the session. Check the latest run with `bash project.sh status`, open Airflow on port 8080 and load the dashboard on port 8501. Do not rebuild the environment during the talk. Have a short screen recording ready in case the network fails. Each person should be able to explain their own part and answer one question.

## 0:00–2:40 · Ma Zhongxiao

**Open the project README.** We are Group 26. Imagine a parcel manager who has time to investigate one region today. Should they choose the region with the most late deliveries, or the one with a high late rate? We built this for a Malaysian parcel service. Our test data comes from Brazil, so we would need local data before using the result here.

**Switch to the Codespaces terminal. Run `bash project.sh demo` and show the new manual run on the Airflow grid.** This starts the full pipeline. We have already downloaded the original files. We can use them again because this is a fixed historical dataset. Airflow will check the files, rebuild the tables and run the tests.

**Show the architecture in the README.** We use six Olist tables and five responses from the Open-Meteo API. We keep the source files in SeaweedFS. That means we can always compare the cleaned data with the original. We read the files back and check their hashes. Python checks for missing dates, duplicate keys and invalid scores.

**Show the summary.** One detail changed our result. The promised time was midnight. If an order arrived at three in the afternoon on that same day, a timestamp check would mark it late. We compare calendar dates. That keeps 1,292 same-day deliveries in the on-time group. Wang Rui will show how we count each order once.

## 2:40–5:35 · Wang Rui

**Show the Gold diagram and the Airflow grid.** An order can have several sellers or several reviews. If we join all these rows first, one order may count several times. Our delivery table keeps one row for each order. We put the seller links in a separate table and average the ratings for each order. We also have a date table and a destination table.

PostgreSQL lets us join the records and keep the review vectors in the same database. We use dbt because the table definitions and tests are in the repository. For example, the order key must be unique, and every review must point to an order. The contract also checks the delivery table's columns and types.

This job is scheduled at two in the morning in Malaysia when the Codespace is running. Each task can retry twice after a 30-second wait. If a check keeps failing, the next task cannot proceed.

**Refresh the grid. Show the new run, then `bash project.sh status` and `bash project.sh gold`.** These are the actual Gold tables. Here are four late orders with their promised and actual dates. Across the whole sample, we kept 96,470 deliveries with a known outcome. We left out 2,963 orders without delivered status and eight delivered orders with no arrival date.

**Run `bash project.sh check`.** The reporting account can read Gold. This check also tries to read the restricted review table and confirms that PostgreSQL blocks it.

## 5:35–9:30 · Xia Mingcong

**Open Overview.** Out of about 96,000 deliveries, 6,534 were late. That's 6.77 percent. Customers gave late orders an average rating of 2.27 out of five. On-time orders got 4.29. That's about a two-point gap. The product and service can also affect the score, so we cannot say delay caused the whole difference.

**Select RJ and open Orders & sellers.** São Paulo had more late orders, but it handled over 40,000 deliveries. Rio de Janeiro had a late rate of 12.11 percent, compared with 4.49 percent in São Paulo. We would check handover times in Rio first. This seller list only uses orders with one seller and requires at least 50 deliveries in this selection.

**Return to All destinations. Open Review topics.** A low score does not tell us what went wrong. We took the 42,687 reviews with a title or message and used multilingual MiniLM to turn each one into 384 numbers. We stored the vectors in pgvector. We compare each review with six groups of Portuguese examples and take the nearest topic. About 49 percent of comments on late orders got the delay tag. For on-time orders it was about 6 percent. We use dates to decide if an order was actually late.

**Read the agreement and compare one mismatch.** The model matched 23 of our 30 decisions. It only found two of the nine comments we marked positive. Comment 29 says three days late, but the model chose packaging. Some manual choices included wrong or incomplete items. We kept those answers, so the check also shows why we need clearer instructions for a second reviewer.

**Open Weather pilot.** We matched 27,903 deliveries in five cities. On days with at least one millimetre of rain, 8.34 percent of deliveries were late. Below that threshold it was 5.01 percent. It tells us about rain in the destination city, but we do not know the road conditions along the full route.

**Close.** Our first action is to check carrier handovers in Rio. We would also watch the total number of late deliveries in São Paulo. Next we would collect route and dispatch data and ask another Portuguese reader to check the review labels. Thank you.

## Questions to practise

- **Why not divide by 99,441?** We only know whether a parcel was late when it has delivered status and an arrival date.
- **Why use Brazil?** It gives us linked public orders, delivery dates and feedback. We are testing a method for a Malaysian service. The rates describe Brazil.
- **How is the API used?** We use the median coordinates of each pilot city to request daily rain and temperature. We match the state, city and promised date.
- **How do you avoid counting a parcel twice?** One delivery row per order. Seller links and text reviews stay separate.
- **What happens if a source changes?** The checks stop the run. We would inspect the file and check the new version before updating the expected totals.
- **Why is a warm run faster?** Identical cleaned text and model files reuse the stored vector. The pipeline still assigns a topic to every text row.
- **Why only 42,687 reviews?** Olist has 99,224 review rows. The rest have neither a usable title nor a message. We still use their scores.
- **Are the data anonymous?** We remove customer IDs, replace other IDs with keyed hashes and mask likely contacts. Names can remain in text, so we restrict it.
- **Why does a late topic appear on an on-time delivery?** A customer may write before the parcel arrives. A model can also misread a comment.
- **Can the dashboard change data?** No. The reporting role can only read Gold. We test those permissions in the final task.
