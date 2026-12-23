"""Who does not renew, and why: logistic regression with held-out accuracy.

An effect is the change in the average probability of leaving when one thing is switched for every
policy and everything else is left as it was. On real data this is an association, not proof of cause.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from ..synth import renewals

# label, column, value without the driver, value with it
DRIVERS = [
    ("Claim rejected (against no claim)", "claim", "none", "rejected"),
    ("Claim only partly paid (against no claim)", "claim", "none", "partly paid"),
    ("Premium up 30% (against 10%)", "premium_change_pct", 10.0, 30.0),
    ("Raised a complaint", "complaint", False, True),
    ("First renewal", "tenure_years", 3, 1),
    ("Aged under 30", "age", 40, 27),
    ("Bought online (against through an agent)", "sales_channel", "agent", "online"),
    ("Paying by instalment", "instalment", False, True),
    ("Contacted before renewal", "contacted", False, True),
]

# title, how the policies would change
ACTIONS = [
    ("Overturn half of claim rejections", lambda p: p.assign(
        claim=p.claim.where(~((p.claim == "rejected") & (p.index % 2 == 0)), "paid"))),
    ("Keep yearly premium rises to 15%", lambda p: p.assign(premium_change_pct=p.premium_change_pct.clip(upper=15))),
    ("Contact every customer before renewal", lambda p: p.assign(contacted=True)),
    ("Offer instalments that half of customers take up", lambda p: p.assign(
        instalment=p.instalment | (p.index % 2 == 0))),
]


def design(p: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "premium_change": p.premium_change_pct / 10,
        "claim_paid": p.claim == "paid",
        "claim_partial": p.claim == "partly paid",
        "claim_rejected": p.claim == "rejected",
        "complaint": p.complaint,
        "first_year": p.tenure_years == 1,
        "under_30": p.age < 30,
        "online": p.sales_channel == "online",
        "bank": p.sales_channel == "bank",
        "instalment": p.instalment,
        "contacted": p.contacted,
    }).astype(float)


def analyse(policies: pd.DataFrame, truth: pd.DataFrame | None = None, seed: int = 0) -> dict:
    """`truth` exists only for synthetic data and is used to check the answers, never to fit."""
    p = policies.reset_index(drop=True)
    left = ~p.renewed.astype(bool)
    train, test = train_test_split(p.index, test_size=0.25, random_state=seed, stratify=left)
    model = LogisticRegression(C=10, max_iter=2000).fit(design(p.loc[train]), left[train])
    predict = lambda frame: model.predict_proba(design(frame))[:, 1]

    scored = pd.DataFrame({"risk": predict(p.loc[test]), "left": left[test].to_numpy()})
    scored["decile"] = 10 - pd.qcut(scored.risk.rank(method="first"), 10, labels=False)
    deciles = scored.groupby("decile")[["risk", "left"]].mean()

    drivers = []
    for label, column, without, with_ in DRIVERS:
        low, high = p.assign(**{column: without}), p.assign(**{column: with_})
        row = {"driver": label, "effect": float((predict(high) - predict(low)).mean())}
        if truth is not None:
            row["true_effect"] = float((renewals.true_probability(high) - renewals.true_probability(low)).mean())
        drivers.append(row)

    now = predict(p).sum()
    actions = [{"action": title, "customers_kept": float(now - predict(change(p)).sum()),
                "share_of_leavers": float((now - predict(change(p)).sum()) / now)} for title, change in ACTIONS]

    by = lambda column: [{"group": str(k), "policies": int(len(g)), "left_share": float(1 - g.renewed.mean())}
                         for k, g in p.groupby(column, observed=True)]
    bands = pd.cut(p.age, [0, 29, 44, 59, 200], labels=["Under 30", "30 to 44", "45 to 59", "60 and over"])
    return {
        "policies": int(len(p)),
        "left_share": float(left.mean()),
        "premium_lost": float(p.premium[left].sum()),
        "test_auc": float(roc_auc_score(scored.left, scored.risk)),
        "risk_deciles": [{"decile": int(d), "predicted": float(r.risk), "actual": float(r.left)}
                         for d, r in deciles.iterrows()],
        "drivers": sorted(drivers, key=lambda d: -d["effect"]),
        "actions": sorted(actions, key=lambda a: -a["customers_kept"]),
        "by_product": by("product_id"),
        "by_claim": by("claim"),
        "by_age": by(bands),
    }
