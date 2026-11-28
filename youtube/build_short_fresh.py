#!/usr/bin/env python3
"""Shorts builder v4 — FRESH remake of the Rockefeller Short.

Deliberately different from v3:
  - New story beats (Gilded Age -> empire -> breakup -> giving)
  - New visual treatments per scene
  - New captions / pacing
  - Same quality bar + QA gate

No paid media API required. Source code lives in this repo.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/home/codespace/cloud/projects/cloud-bloud/youtube")
import build_short_v3 as bs

NEW_SCENES = [
    ("Oil derrick 1870s", "NINETY PERCENT", "By 1880, one man controlled ninety percent of America's oil.", 6.5, "+15%", "-2Hz"),
    ("Gilded Age mansion", "THE EMPIRE GREW FAST", "In less than a decade, he built an empire.", 6.5, "+15%", "-2Hz"),
    ("Oil barrels", "HE BOUGHT WHAT OTHERS FEARED", "He bought the refineries nobody wanted.", 6.5, "+20%", "-3Hz"),
    ("Railroad map", "ONE COMPANY. ONE VISION.", "One company. One vision. One man.", 6.5, "+20%", "-3Hz"),
    ("Standard Oil headquarters", "THEY CALLED IT MONOPOLY", "They called it a monopoly. He called it efficiency.", 6.5, "+25%", "-3Hz"),
    ("Courtroom 1911", "THE END STARTED", "In 1911, the end started.", 6.5, "+20%", "-2Hz"),
    ("Rockefeller giving money", "HE GAVE IT AWAY", "He gave it away.", 6.5, "+15%", "-1Hz"),
    ("University campus", "THE FIRST BILLIONAIRE", "The first billionaire gave it all away.", 8.0, "+10%", "+0Hz"),
]


def main() -> None:
    bs.SCENES = NEW_SCENES
    with tempfile.TemporaryDirectory(prefix="shorts-fresh-") as tmp:
        bs.build(Path(tmp), Path.home() / "cloud/deliverables/youtube/short-01-rockefeller.mp4")


if __name__ == "__main__":
    main()
