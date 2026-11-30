import networkx as nx
import pandas as pd


def linked_groups(players, bonuses):
    """Group real accounts sharing a device or payment account and flag likely bonus abuse."""
    # 1. Real accounts only.
    players = players[players["account_type"] == "real"]
    # 2. Link player ↔ device and player ↔ payment account.
    graph = nx.Graph()
    for col in ("device_id", "payment_account_id"):
        # Skip blank IDs, otherwise all players with a missing ID would be linked to each other.
        ids = players[col].astype("string").str.strip()
        linked = players[ids.notna() & (ids != "")]
        # Prefix the ID with its type, so a device and a payment account with the same value stay apart.
        graph.add_edges_from(zip(linked["player_id"], col + ":" + linked[col].astype(str)))

    # 3. Bonus € per player.
    claims = bonuses.groupby("player_id")["bonus_amount_eur"].sum()
    rows = []
    # 4. Each group of linked nodes.
    for group in nx.connected_components(graph):
        # Keep players, drop device and payment nodes.
        ids = sorted(group & set(players["player_id"]))
        # A single account is no group.
        if len(ids) > 1:
            # NaN = no bonus claimed.
            bonus = claims.reindex(ids)
            rows.append({
                "accounts": len(ids),
                "share_with_bonus": bonus.notna().mean(),
                "bonus_eur": bonus.sum(),
                "player_ids": " ".join(ids),
            })
    # Fixed columns, so an input without any linked accounts returns an empty table instead of crashing.
    groups = pd.DataFrame(rows, columns=["accounts", "share_with_bonus", "bonus_eur", "player_ids"])
    # 5. Flag: 3+ accounts and 80%+ with bonus; a pair alone is weak evidence (may be a shared household).
    groups["flag"] = (groups["accounts"] >= 3) & (groups["share_with_bonus"] >= 0.8)
    # 6. Largest group first.
    return groups.sort_values("accounts", ascending=False)
