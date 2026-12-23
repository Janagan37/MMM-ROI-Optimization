"""Product master. Names and launch notes come from public search results (unverified
against starhealth.in, which refuses automated access). Premiums, demand shares and
growth rates are SYNTHETIC."""

PRODUCTS = [
    # id, name, segment, synthetic avg premium (INR), synthetic share, synthetic annual growth, status, public note
    {"id": "FHO", "name": "Family Health Optima", "segment": "Families (floater)", "premium": 17500, "share": 0.27, "growth": -0.10, "status": "existing", "note": ""},
    {"id": "COMP", "name": "Star Comprehensive", "segment": "Individuals and families wanting wide cover", "premium": 21000, "share": 0.18, "growth": 0.02, "status": "existing", "note": "Search results show a 2026 relaunch listing"},
    {"id": "SUPER", "name": "Super Star", "segment": "Affluent, high sum insured", "premium": 24000, "share": 0.12, "growth": 0.30, "status": "new", "note": "Reported as crossing INR 1,250 crore premium in first year"},
    {"id": "YOUNG", "name": "Young Star", "segment": "Young adults", "premium": 11000, "share": 0.13, "growth": 0.14, "status": "existing", "note": ""},
    {"id": "SCRC", "name": "Senior Citizens Red Carpet", "segment": "Age 60+", "premium": 29000, "share": 0.11, "growth": 0.06, "status": "existing", "note": ""},
    {"id": "DIAB", "name": "Diabetes Safe", "segment": "People with diabetes", "premium": 19000, "share": 0.07, "growth": 0.08, "status": "existing", "note": ""},
    {"id": "WOMEN", "name": "Star Women Care", "segment": "Women", "premium": 15000, "share": 0.08, "growth": 0.10, "status": "existing", "note": ""},
    {"id": "ASSURE", "name": "Star Health Assure", "segment": "Families, multi-generation", "premium": 18500, "share": 0.04, "growth": 0.04, "status": "existing", "note": ""},
]

# Listed as withdrawn in search results; excluded from the synthetic sales series.
DISCONTINUED = [
    {"id": "TRUEV", "name": "Star True Value", "segment": "-", "status": "discontinued", "note": "Listed as withdrawn (2021-2023)"},
    {"id": "DELITE", "name": "Star Family Delite", "segment": "-", "status": "discontinued", "note": "Listed as withdrawn (2021-2023)"},
]

# Which products each channel tends to promote (synthetic).
AFFINITY = {
    "google": ["FHO", "COMP", "SUPER", "SCRC", "DIAB"],
    "meta": ["YOUNG", "WOMEN", "SUPER", "FHO"],
    "youtube": ["YOUNG", "SUPER", "FHO", "WOMEN"],
    "tv": ["FHO", "SCRC", "COMP", "SUPER"],
    "print": ["SCRC", "DIAB", "FHO"],
    "affiliate": ["COMP", "FHO", "YOUNG", "SUPER"],
    "email": ["ASSURE", "DIAB", "WOMEN", "COMP"],
    "sms": ["SCRC", "ASSURE", "FHO"],
    "radio": ["FHO", "YOUNG", "SCRC", "ASSURE"],
    "outdoor": ["SUPER", "FHO", "COMP", "YOUNG"],
    "cinema": ["YOUNG", "SUPER", "WOMEN"],
}
