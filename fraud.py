import networkx as nx
import pandas as pd


def linked_groups(players, bonuses):
    """Group real accounts sharing a device or payment account and flag likely bonus abuse."""
    players = players[players["account_type"] == "real"]  # 1. real accounts only
    graph = nx.Graph()
    for col in ("device_id", "payment_account_id"):  # 2. link player ↔ device and player ↔ payment account
        graph.add_edges_from(zip(players["player_id"], players[col]))

    claims = bonuses.groupby("player_id")["bonus_amount_eur"].sum()  # 3. bonus € per player
    rows = []
    for group in nx.connected_components(graph):  # 4. each group of linked nodes
        ids = sorted(group & set(players["player_id"]))  # keep players, drop device/payment nodes
        if len(ids) > 1:  # a single account is no group
            bonus = claims.reindex(ids)  # NaN = no bonus claimed
            rows.append({
                "accounts": len(ids),
                "share_with_bonus": bonus.notna().mean(),
                "bonus_eur": bonus.sum(),
                "player_ids": " ".join(ids),
            })
    groups = pd.DataFrame(rows)
    # 5. flag: 3+ accounts and 80%+ with bonus; a pair alone is weak evidence (may be a shared household)
    groups["flag"] = (groups["accounts"] >= 3) & (groups["share_with_bonus"] >= 0.8)
    return groups.sort_values("accounts", ascending=False)  # 6. largest group first
