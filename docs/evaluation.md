# A blind check on 30 reviews

Question for the reviewer: does the customer explicitly report a late or still undelivered order? Wrong products or missing parts alone were outside the definition. The lead read short Chinese translations of the Portuguese comments before seeing any predictions. The translations were AI-assisted.

The original positive decisions were 2, 6, 7, 8, 13, 14, 21, 27 and 29. We kept them unchanged. Several decisions include partial deliveries or wrong items. This makes the reference broader than the written rule, so a disagreement can come from either the classifier or the wording. A second reviewer should resolve the mixed cases independently.

We used the first 30 distinct cleaned texts ordered by SHA-256 of "group26|" plus the text. The file sample_ids.json fixes their order without publishing personal details. The comparison is binary, one delivery issue versus all other topics. It does not validate every topic or show that a delivery actually arrived late. A classifier always predicting no would agree on 21 of the 30. The dashboard reports the measured count, false positives and false negatives.

## Measured result

The manual run matched 23 of 30 decisions (76.7%). The model marked 2 of 9 manual positives and all 21 manual negatives correctly. It missed seven manual positives (2, 6, 7, 8, 14, 21 and 29). There were no false positives in this small sample. Recall against these labels was 22.2%. An always-negative rule would match 21 of 30. The model only improves on that by two decisions.

Two errors are particularly useful. Comment 7 describes a different lamp, so the manual decision is broader than the written rule. Comment 29 explicitly reports a three-day delay, yet the classifier assigned packaging or damage. That is a clear model miss. Do not use the tag to decide if an individual parcel was late.

Among text reviews linked to late orders, 1,887 of 3,847 (49.05%) received the delay topic. Among those linked to on-time orders, the figure was 2,343 of 36,932 (6.34%). These percentages use the number of text reviews in each group. The delivery KPI uses orders and measured dates. A customer may write before a parcel arrives.
