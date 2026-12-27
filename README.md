# RFM and cohort analysis | Online Retail

**Who drives sales, and when do buyers return?** From December 2010 through November 2011, 4,297 identified customers placed 17,754 orders worth £8,370,018.45 in gross sales. Just 525 Champions accounted for 57.88% of sales. Among customers with a full next calendar month available, 23.65% bought again that month.

## Run the analysis

Use Python 3.13 (verified on Windows). Extract the submission ZIP first. Open PowerShell in the folder containing `analysis.py` and run these commands in order.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe analysis.py
```

On macOS or Linux, use `python3.13 -m venv .venv`, then use `.venv/bin/python` for the last two commands. Installation requires internet access. Leave `data/retail.zip` compressed. The script reads it locally and runs offline.

On later runs, use just the last command. Close open output CSVs in Excel before rerunning. The script prints the segment summary and replaces the tables and charts in [results](results/). Open this README in Markdown preview to see the charts. The written findings refer to the included data and original rules.

## Data and preparation

The source is Daqing Chen (2015), [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [original archive](https://archive.ics.uci.edu/static/public/352/online+retail.zip) is included unchanged. The tables and graphics are derived from it.

The workbook describes purchases at a UK online gift retailer with wholesale customers. Each row represents an invoice line with an invoice number, product code, description, quantity, invoice date and time, unit price in pounds, customer ID and country. A single order may span many lines. The source covers 1 December 2010 to 9 December 2011. We stop before 1 December 2011 to avoid comparing nine days with full months.

[analysis.py](analysis.py) uses pandas and the Calamine Excel reader. It standardizes IDs, parses timestamps and converts quantities and prices to numbers. The [cleaning log](results/cleaning.csv) counts each rejected line under its first applicable reason.

| Step | Lines removed | Reason |
|---|---:|---|
| Missing customer | 135,080 | Anonymous orders cannot be linked reliably across visits. |
| Missing invoice or invalid date | 0 | Both are needed to count and date purchases. |
| Outside the 12 full months | 17,661 | Exclude partial December 2011. |
| Cancellation | 8,548 | Invoice numbers beginning with C indicate cancellations. |
| Missing, nonpositive or fractional quantity | 0 | Count whole units sold. |
| Missing or invalid price | 40 | Keep positive, finite prices. |
| Exact duplicate | 4,914 | Keep the first copy of each identical row. |

Of 541,909 input lines, **375,666 remain**. Missing descriptions do not prevent calculating spend. Identical lines may occasionally be legitimate purchases because the source has no unique line ID. We retain large orders because wholesalers may buy in bulk. Gross sales equal quantity multiplied by unit price, summed over retained lines. Returns are excluded without reversing earlier sales, so these figures can overstate realized revenue. They describe identified buyers only.

## Purchase trends

![Monthly gross sales and distinct customers](results/monthly.png)

November 2011 led with 1,664 buyers and £1,156,205.61 in sales. From October to November, orders rose from 1,929 to 2,657 while average order value fell from £536.88 to £435.15. More orders drove the increase. Plan fulfillment capacity around order volume and monitor basket size separately. One year of data cannot establish recurring seasonality.

[Monthly figures](results/monthly.csv) count distinct customers and invoices within each month. Average order value is monthly gross sales divided by invoices. Buyers can appear in several months.

## Customer value and behavior

The [customer table](results/customers.csv) has one row per customer. **Recency** is calendar days between the last purchase and 1 December 2011. A purchase on 30 November gives one day. **Frequency** counts distinct invoices across the year. **Monetary** sums the customer's gross sales in pounds.

The first matching rule wins. The 30-day and 90-day cutoffs approximate a month and a quarter. The invoice and spend thresholds are illustrative business choices that can be changed in `segment()`. They have not been calibrated to predict churn.

| Segment | Rule | Buyers | Median days since purchase | Median orders | Median spend | Sales share |
|---|---|---:|---:|---:|---:|---:|
| At Risk | Over 90 days and either 3+ orders or £1,000+ spent | 368 | 148 | 3 | £1,109.09 | 8.02% |
| Dormant | Remaining buyers over 90 days | 1,089 | 226 | 1 | £272.48 | 4.11% |
| Champions | Within 30 days, 5+ orders and £2,000+ spent | 525 | 10 | 11 | £4,058.32 | 57.88% |
| Loyal | Remaining buyers with 3+ orders | 1,148 | 27 | 4 | £1,295.87 | 22.66% |
| Recent One-Time | Remaining buyers with 1 order | 674 | 41 | 1 | £301.07 | 3.20% |
| Promising | Remaining buyers with 2 orders | 493 | 30 | 2 | £567.36 | 4.13% |

![Customer share and gross sales share by segment](results/segments.png)

The [segment summary](results/segments.csv) shows a concentration of sales among Champions. Offer these customers early access or priority service and track repeat orders and margin. The At Risk group previously spent £671,618.61. Try a reorder reminder for a randomly selected portion of this group and compare 30-day repurchase rates against an untreated group. Past spend does not predict how much a campaign can recover.

## Cohort retention

Assign each buyer to the month of their first observed purchase. Count each buyer once per active month. Month 0 is the entry month, month 1 is the next calendar month, and so on across year boundaries. Divide distinct buyers active at each age by the original cohort size and multiply by 100. For example, 92 of 417 January entrants purchased in February, giving **22.06%** retention.

![Monthly retention percentages by cohort](results/retention.png)

The chart rounds percentages to whole numbers. See [buyer counts](results/cohort_counts.csv) and [percentages](results/retention_pct.csv) for the underlying tables. Blank cells represent months beyond the cutoff. Zero would mean an observed month without any returning buyers. Customers can skip a month and return later, so the curves can rise.

![First three cohorts over nine shared follow-up months](results/curves.png)

December 2010 had 324 of 885 buyers return in month 1 (36.61%), compared with 71 of 380 (18.68%) for February 2011. December may include established buyers whose earlier history is unavailable. The curves start at month 1 because every cohort starts at 100%.

Across all eligible cohorts, 940 of 3,974 buyers returned in month 1. November's 323 entrants have no follow-up month and are excluded from both counts. Separately, 1,538 customers (35.79%) placed only one order in the whole window. Late entrants had less time to reorder. To evaluate a welcome campaign, compare next-month retention for randomly assigned groups within the same entry month, then track margin after discounts.

[charts.py](charts.py) uses Matplotlib to save all four figures. To explore the analysis, start with the cleaning log, follow one customer from the customer table to their cohort, then compare the segment and retention summaries.
