"""Sentiment and theme tagging for posts, keyword growth. A small transparent lexicon;
adequate for demonstration, replace with a trained multilingual classifier for real text."""
import re

import pandas as pd

from ..db import query

POSITIVE = {"quickly", "helpful", "good", "happy", "easy", "clear", "great", "well", "cheaper"}
NEGATIVE = {"rejected", "slow", "increased", "confusing", "expensive", "limited", "surprise", "poor"}
THEMES = {
    "Claims": r"claim|cashless", "Premium and price": r"premium|cheaper|expensive|gst",
    "Waiting period / pre-existing": r"waiting|pre-existing|diabetes",
    "Maternity": r"maternity", "OPD cover": r"opd|consultation", "Senior citizens": r"senior|parents",
    "Room rent limits": r"room rent", "Hospital network": r"network|hospital",
    "Purchase and service": r"purchase|agent|support|documents",
}
PRODUCT_KEYWORD = {
    "FHO": "family floater plan", "COMP": "health insurance", "SUPER": "super top up",
    "YOUNG": "health insurance", "SCRC": "senior citizen health insurance",
    "DIAB": "diabetes health insurance", "WOMEN": "maternity insurance", "ASSURE": "family floater plan",
}


def sentiment(text: str) -> int:
    words = re.findall(r"[a-z]+", text.lower())
    score = sum(w in POSITIVE for w in words) - sum(w in NEGATIVE for w in words)
    return (score > 0) - (score < 0)


def keywords(start=None, end=None) -> tuple[pd.DataFrame, dict]:
    k = query("SELECT week_start, keyword, interest FROM mi.keyword_interest")
    k["week_start"] = pd.to_datetime(k["week_start"])
    last = k.week_start.max()
    recent = k[k.week_start > last - pd.Timedelta(weeks=52)].groupby("keyword").interest.mean()
    prior = k[(k.week_start <= last - pd.Timedelta(weeks=52)) &
              (k.week_start > last - pd.Timedelta(weeks=104))].groupby("keyword").interest.mean()
    growth = (recent / prior - 1).to_dict()
    if start:
        k = k[k.week_start >= pd.Timestamp(start)]
    if end:
        k = k[k.week_start <= pd.Timestamp(end)]
    return k, growth


def posts(start=None, end=None, region=None) -> pd.DataFrame:
    p = query("SELECT posted, region_id, source, insurer, body FROM mi.social_post")
    p["posted"] = pd.to_datetime(p["posted"])
    if start:
        p = p[p.posted >= pd.Timestamp(start)]
    if end:
        p = p[p.posted <= pd.Timestamp(end) + pd.Timedelta(days=6)]
    if region:
        p = p[p.region_id == region]
    p = p.copy()
    p["sentiment"] = p.body.map(sentiment).astype(int)
    p["themes"] = p.body.map(lambda t: [k for k, rx in THEMES.items() if re.search(rx, t.lower())])
    return p
