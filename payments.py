import pandas as pd


def approved_eur(tx, players, fx):
    """Return approved transactions of real accounts with their EUR amount."""
    tx = tx.assign(date=tx["created_at"].str[:10])
    n = len(tx)
    # validate="m:1": many transactions per key, but each player and each (date, currency) rate only once;
    # a duplicate raises an error instead of silently double counting.
    tx = tx.merge(players[["player_id", "brand", "account_type"]], on="player_id", validate="m:1")
    tx = tx.merge(fx, on=["date", "currency"], validate="m:1")
    # Inner joins drop rows without a player or FX rate; fail instead of losing money silently.
    assert len(tx) == n, "transactions without player or FX rate"
    tx["eur"] = tx["amount"] * tx["rate_to_eur"]
    tx["month"] = tx["date"].str[:7]
    return tx[(tx["status"] == "approved") & (tx["account_type"] == "real")]


def net_deposits(deposits, withdrawals, players, fx):
    """Return deposits, withdrawals and net deposits in EUR per brand and month."""
    # Aggregate before combining to avoid double counting.
    keys = ["brand", "month"]
    kpi = pd.DataFrame({
        "deposits_eur": approved_eur(deposits, players, fx).groupby(keys)["eur"].sum(),
        "withdrawals_eur": approved_eur(withdrawals, players, fx).groupby(keys)["eur"].sum(),
    }).fillna(0)
    kpi["net_deposits_eur"] = kpi["deposits_eur"] - kpi["withdrawals_eur"]
    return kpi.round(2).reset_index()
