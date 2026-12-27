"""Analyze the twelve complete months in UCI Online Retail."""

from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from charts import plot_monthly, plot_retention, plot_segments

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "results"
START = pd.Timestamp("2010-12-01")
SNAPSHOT = pd.Timestamp("2011-12-01")  # Exclusive end of the observation window


def load_sales():
    """Keep identified purchase lines and account for each discarded row once."""
    with ZipFile(ROOT / "data" / "retail.zip") as archive:
        with archive.open("Online Retail.xlsx") as workbook:
            lines = pd.read_excel(workbook, engine="calamine")

    # Excel stores the five-digit customer numbers as numeric cells.
    lines["CustomerID"] = lines.CustomerID.astype("Int64").astype("string")
    for column in ["InvoiceNo", "StockCode"]:
        lines[column] = lines[column].astype("string").str.strip().replace("", pd.NA)
    lines["InvoiceDate"] = pd.to_datetime(lines["InvoiceDate"], errors="coerce")
    for column in ["Quantity", "UnitPrice"]:
        lines[column] = pd.to_numeric(lines[column], errors="coerce")

    audit = {"Input": len(lines)}
    exclusions = {
        "Missing customer": lines.CustomerID.isna(),
        "Missing invoice or date": lines.InvoiceNo.isna() | lines.InvoiceDate.isna(),
        "Outside full months": (lines.InvoiceDate < START) | (lines.InvoiceDate >= SNAPSHOT),
        "Cancellation": lines.InvoiceNo.str.upper().str.startswith("C"),
        "Invalid quantity": ~((lines.Quantity > 0) & (lines.Quantity % 1 == 0)),
        "Invalid price": ~((lines.UnitPrice > 0) & (lines.UnitPrice < float("inf"))),
        "Duplicate line": lines.duplicated(),
    }
    keep = pd.Series(True, index=lines.index)
    for reason, excluded in exclusions.items():
        audit[reason] = (keep & excluded).sum()
        keep &= ~excluded.fillna(False)

    sales = lines.loc[keep].copy()
    if sales.empty:
        raise ValueError("No identified purchases in the analysis period.")
    audit["Kept"] = len(sales)
    sales["GBP"] = sales.Quantity * sales.UnitPrice
    sales["Month"] = sales.InvoiceDate.dt.to_period("M")
    return sales, pd.Series(audit, name="Rows")


def segment(customer):
    """Apply the first matching rule, using days, invoice counts and pounds."""
    if customer.Recency > 90:
        if customer.Frequency >= 3 or customer.Monetary >= 1000:
            return "At Risk"
        return "Dormant"
    if customer.Recency <= 30 and customer.Frequency >= 5 and customer.Monetary >= 2000:
        return "Champions"
    if customer.Frequency >= 3:
        return "Loyal"
    if customer.Frequency == 1:
        return "Recent One-Time"
    return "Promising"


def calculate_rfm(sales):
    customers = sales.groupby("CustomerID").agg(
        LastPurchase=("InvoiceDate", "max"),
        Frequency=("InvoiceNo", "nunique"),
        Monetary=("GBP", "sum"),
        Cohort=("Month", "min"),
    )
    customers["Recency"] = (SNAPSHOT - customers.LastPurchase.dt.normalize()).dt.days
    customers["Monetary"] = customers.Monetary.round(2)
    customers["Segment"] = customers.apply(segment, axis=1)

    summary = customers.groupby("Segment").agg(
        Customers=("Frequency", "size"),
        MedianDays=("Recency", "median"),
        MedianOrders=("Frequency", "median"),
        MedianSpendGBP=("Monetary", "median"),
        SalesGBP=("Monetary", "sum"),
    ).sort_values("SalesGBP", ascending=False)
    summary["CustomerPct"] = 100 * summary.Customers / len(customers)
    summary["SalesPct"] = 100 * summary.SalesGBP / summary.SalesGBP.sum()
    return customers, summary


def calculate_retention(sales, customers):
    """Count each buyer once per active month, including returns after gaps."""
    visits = sales[["CustomerID", "Month"]].drop_duplicates().join(
        customers["Cohort"], on="CustomerID"
    )
    # Period ordinals count calendar months, including across year boundaries.
    visits["Age"] = visits.Month.astype(int) - visits.Cohort.astype(int)
    counts = visits.groupby(["Cohort", "Age"]).size().unstack()
    last_month = SNAPSHOT.to_period("M") - 1
    ages = range(last_month.ordinal - START.to_period("M").ordinal + 1)
    counts = counts.reindex(columns=ages).fillna(0)
    for age in ages:
        # A future month is unknown, whereas an observed month can have zero buyers.
        counts.loc[counts.index + age > last_month, age] = float("nan")
    retention = counts.div(counts[0], axis="index") * 100
    return counts, retention


def main():
    sales, audit = load_sales()
    monthly = sales.groupby("Month").agg(
        Customers=("CustomerID", "nunique"),
        Orders=("InvoiceNo", "nunique"),
        SalesGBP=("GBP", "sum"),
    )
    monthly["AverageOrderGBP"] = monthly.SalesGBP / monthly.Orders
    customers, summary = calculate_rfm(sales)
    counts, retention = calculate_retention(sales, customers)

    OUTPUT.mkdir(exist_ok=True)
    audit.to_csv(OUTPUT / "cleaning.csv", index_label="Step")
    for name, table in {
        "monthly": monthly, "customers": customers, "segments": summary,
        "cohort_counts": counts.astype("Int64"), "retention_pct": retention,
    }.items():
        table.to_csv(OUTPUT / f"{name}.csv", float_format="%.2f")
    plot_monthly(monthly, OUTPUT)
    plot_segments(summary, OUTPUT)
    plot_retention(retention, OUTPUT)
    print(summary.round(2).to_string())
    print(f"Saved tables and charts to {OUTPUT}")


if __name__ == "__main__":
    main()
