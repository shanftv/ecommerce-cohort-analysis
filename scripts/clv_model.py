"""Forward-looking customer lifetime value (CLV).

Fits two standard probabilistic models from the `lifetimes` package on
clean_retail and writes one row per customer to the clv_estimates table:

  * BG/NBD       - how many purchases a customer will make, and the
                   probability they are still "alive" (not churned)
  * Gamma-Gamma  - how much they spend per purchase

predicted_clv_12m = expected discounted revenue over the next 12 months.

Run after sql/04_rfm.sql. Use --validate to check the purchase model on a
holdout period first (fit on all but the last 6 months, compare predicted
vs actual purchases in those months).
"""

import argparse
import os

import pandas as pd
from dotenv import load_dotenv
from lifetimes import BetaGeoFitter, GammaGammaFitter
from lifetimes.utils import calibration_and_holdout_data, summary_data_from_transaction_data
from sqlalchemy import create_engine, text

HORIZON_MONTHS = 12
MONTHLY_DISCOUNT_RATE = 0.01
BGNBD_PENALIZER = 0.001  # mild regularisation for the purchase model only
HOLDOUT_DAYS = 182


def get_engine():
    load_dotenv()
    return create_engine(
        f"postgresql+psycopg2://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
        f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    )


def load_orders(engine) -> pd.DataFrame:
    """One row per invoice: customer, date, order revenue."""
    query = """
        SELECT customer_id,
               MIN(invoice_date)::DATE AS order_date,
               SUM(revenue)            AS order_revenue
        FROM clean_retail
        GROUP BY customer_id, invoice
    """
    orders = pd.read_sql(query, engine, parse_dates=["order_date"])
    orders["order_revenue"] = orders["order_revenue"].astype(float)
    return orders


def validate(orders: pd.DataFrame) -> None:
    end = orders["order_date"].max()
    calibration_end = end - pd.Timedelta(days=HOLDOUT_DAYS)
    cal = calibration_and_holdout_data(
        orders, "customer_id", "order_date",
        calibration_period_end=calibration_end, observation_period_end=end, freq="D",
    )
    bgf = BetaGeoFitter(penalizer_coef=BGNBD_PENALIZER)
    bgf.fit(cal["frequency_cal"], cal["recency_cal"], cal["T_cal"])
    predicted = bgf.conditional_expected_number_of_purchases_up_to_time(
        cal["duration_holdout"], cal["frequency_cal"], cal["recency_cal"], cal["T_cal"]
    )
    actual = cal["frequency_holdout"]
    mae = (predicted - actual).abs().mean()
    print(f"Holdout: {calibration_end.date()} -> {end.date()} ({len(cal):,} customers)")
    print(f"  predicted repeat purchases: {predicted.sum():,.0f}")
    print(f"  actual repeat purchases:    {actual.sum():,.0f}")
    print(f"  mean absolute error per customer: {mae:.2f}")
    print(f"  correlation predicted vs actual:  {predicted.corr(actual):.2f}")


def build_clv(orders: pd.DataFrame) -> pd.DataFrame:
    summary = summary_data_from_transaction_data(
        orders, "customer_id", "order_date", monetary_value_col="order_revenue", freq="D",
    )

    bgf = BetaGeoFitter(penalizer_coef=BGNBD_PENALIZER)
    bgf.fit(summary["frequency"], summary["recency"], summary["T"])

    # Gamma-Gamma is fitted on repeat customers only (monetary_value is the
    # mean of repeat orders, so it is 0 for one-time buyers).
    repeat = summary[(summary["frequency"] > 0) & (summary["monetary_value"] > 0)]
    corr = repeat["frequency"].corr(repeat["monetary_value"])
    print(f"Frequency/spend correlation among repeat buyers: {corr:.2f} "
          "(Gamma-Gamma assumes this is close to 0)")
    # No penalizer here: on this data even a small one pushes q below 1, where
    # the model's expected order value is undefined and predictions go negative.
    ggf = GammaGammaFitter(penalizer_coef=0.0)
    ggf.fit(repeat["frequency"], repeat["monetary_value"])
    if ggf.params_["q"] <= 1:
        raise RuntimeError(f"Gamma-Gamma fit is invalid (q={ggf.params_['q']:.3f} <= 1); "
                           "expected order values would be negative.")

    summary["prob_alive"] = bgf.conditional_probability_alive(
        summary["frequency"], summary["recency"], summary["T"]
    )
    summary["predicted_purchases_12m"] = bgf.conditional_expected_number_of_purchases_up_to_time(
        HORIZON_MONTHS * 30, summary["frequency"], summary["recency"], summary["T"]
    )
    # One-time buyers get the population-average order value
    summary["expected_order_value"] = ggf.conditional_expected_average_profit(
        summary["frequency"], summary["monetary_value"]
    )
    summary["predicted_clv_12m"] = ggf.customer_lifetime_value(
        bgf, summary["frequency"], summary["recency"], summary["T"], summary["monetary_value"],
        time=HORIZON_MONTHS, freq="D", discount_rate=MONTHLY_DISCOUNT_RATE,
    )

    summary = summary.rename(columns={
        "frequency": "repeat_orders",
        "recency": "recency_days_since_first",
        "T": "age_days",
        "monetary_value": "avg_repeat_order_value",
    })
    return summary.reset_index().round(4)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--validate", action="store_true",
                        help="score the purchase model on a 6-month holdout and exit")
    args = parser.parse_args()

    engine = get_engine()
    orders = load_orders(engine)
    print(f"Loaded {len(orders):,} orders for {orders['customer_id'].nunique():,} customers.")

    if args.validate:
        validate(orders)
        return

    clv = build_clv(orders)
    segments = pd.read_sql("SELECT customer_id, monetary AS historical_revenue, rfm_segment "
                           "FROM rfm_segments", engine)
    clv = clv.merge(segments, on="customer_id", how="left")
    clv = clv.sort_values("predicted_clv_12m", ascending=False)

    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS clv_estimates CASCADE"))
    clv.to_sql("clv_estimates", engine, index=False, chunksize=10_000, method="multi")
    print(f"Wrote {len(clv):,} rows to clv_estimates.")
    print("\nAverage predicted 12-month CLV by RFM segment:")
    print(clv.groupby("rfm_segment")["predicted_clv_12m"].agg(["count", "mean", "median"]).round(2))


if __name__ == "__main__":
    main()
