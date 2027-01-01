#!/usr/bin/env python3
"""Generate museum-grade 1920x1080 historical cartography & documentary fact-illustration plates."""
from __future__ import annotations

import base64
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHOTS_ROOT = ROOT / "data" / "assets" / "cinematic_shots"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]


def find_browser() -> str:
    for p in BROWSER_CANDIDATES:
        if p.exists():
            return str(p)
    for name in ("msedge", "chrome", "chromium", "google-chrome"):
        found = shutil.which(name)
        if found:
            return found
    raise RuntimeError("No headless Chromium/Edge browser found for rendering documentary plates.")


def _img_data_uri(rel_path: str) -> str:
    p = SHOTS_ROOT / rel_path
    if not p.exists():
        return ""
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64}"


BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1920px; height: 1080px; overflow: hidden;
  background: #120d09;
  color: #f3e8d2;
  font-family: 'Nirmala UI', 'Noto Serif', Georgia, serif;
}
.canvas {
  position: relative; width: 1920px; height: 1080px; overflow: hidden;
  background: radial-gradient(ellipse at 50% 42%, #2b1f15 0%, #17100b 62%, #0c0805 100%);
}
.bg-photo {
  position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
  opacity: 0.24; filter: sepia(0.55) contrast(1.08) brightness(0.62) blur(1.5px);
}
.parchment-grain {
  position: absolute; inset: 0;
  background:
    radial-gradient(circle at 20% 25%, rgba(214,174,104,0.10), transparent 55%),
    radial-gradient(circle at 80% 75%, rgba(164,116,58,0.10), transparent 55%),
    repeating-linear-gradient(0deg, rgba(255,240,210,0.015) 0px, rgba(255,240,210,0.015) 2px, transparent 2px, transparent 5px);
}
.frame-outer {
  position: absolute; inset: 46px; border: 2px solid rgba(196,154,84,0.55); pointer-events: none;
}
.frame-inner {
  position: absolute; inset: 58px; border: 1px solid rgba(218,178,108,0.82); pointer-events: none;
}
.corner {
  position: absolute; width: 30px; height: 30px; border-color: #d9b066; border-style: solid;
}
.c-tl { top: 40px; left: 40px; border-width: 3px 0 0 3px; }
.c-tr { top: 40px; right: 40px; border-width: 3px 3px 0 0; }
.c-bl { bottom: 40px; left: 40px; border-width: 0 0 3px 3px; }
.c-br { bottom: 40px; right: 40px; border-width: 0 3px 3px 0; }
.content {
  position: relative; z-index: 5; width: 100%; height: 100%;
  padding: 96px 128px 110px 128px;
  display: flex; flex-direction: column; justify-content: space-between;
}
.eyebrow {
  font-family: 'Noto Serif', Georgia, serif;
  font-size: 26px; letter-spacing: 6px; text-transform: uppercase;
  color: #d4a657; font-weight: 700;
}
.title-bn {
  font-family: 'Nirmala UI', sans-serif;
  font-size: 62px; font-weight: 700; color: #f6ecd7;
  line-height: 1.2; margin-top: 10px;
  text-shadow: 0 4px 20px rgba(0,0,0,0.65);
}
.title-en {
  font-family: 'Noto Serif', Georgia, serif;
  font-size: 30px; color: #cfb992; margin-top: 6px; letter-spacing: 0.8px;
}
.gold-rule {
  height: 2px; width: 340px; margin-top: 18px;
  background: linear-gradient(90deg, #d8ab5c, rgba(216,171,92,0.12));
}
.card {
  background: linear-gradient(145deg, rgba(38,27,18,0.88), rgba(20,14,10,0.92));
  border: 1px solid rgba(212,168,94,0.45);
  border-radius: 6px;
  padding: 28px 34px;
  box-shadow: 0 18px 40px rgba(0,0,0,0.52), inset 0 1px 0 rgba(255,226,170,0.12);
}
.wax-seal {
  width: 118px; height: 118px; border-radius: 50%;
  background: radial-gradient(circle at 35% 30%, #c93b2e 0%, #8f1d14 60%, #570d08 100%);
  border: 4px solid #b53226;
  box-shadow: 0 8px 24px rgba(0,0,0,0.65), inset 0 2px 10px rgba(255,180,150,0.35);
  display: flex; align-items: center; justify-content: center; flex-direction: column;
  color: #f4d6a0; font-weight: 700; text-align: center;
}
.footer-note {
  font-family: 'Noto Serif', Georgia, serif;
  font-size: 22px; color: #b59a6e; letter-spacing: 2px;
  border-top: 1px solid rgba(206,166,94,0.30);
  padding-top: 16px;
  display: flex; justify-content: space-between;
}
"""


def _wrap_html(body_inner: str, bg_rel: str = "", extra_css: str = "") -> str:
    bg_tag = f'<img class="bg-photo" src="{_img_data_uri(bg_rel)}" />' if bg_rel else ""
    return f"""<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="utf-8" />
<style>{BASE_CSS}\n{extra_css}</style>
</head>
<body>
<div class="canvas">
  {bg_tag}
  <div class="parchment-grain"></div>
  <div class="frame-outer"></div>
  <div class="frame-inner"></div>
  <div class="corner c-tl"></div><div class="corner c-tr"></div>
  <div class="corner c-bl"></div><div class="corner c-br"></div>
  <div class="content">{body_inner}</div>
</div>
</body>
</html>"""


def build_plates_spec() -> dict[str, str]:
    plates: dict[str, str] = {}

    # 1. Scene 1: 1651 Hooghly Trade Map & Bengal Wealth
    plates["s01_hooghly_first_factory/fact_01_bengal_trade_map.jpg"] = _wrap_html(
        """
        <div>
          <div class="eyebrow">1651 · HISTORICAL ARCHIVE · SUBAH BENGAL</div>
          <div class="title-bn">হুগলি নদীর বাণিজ্যপথ ও বাংলার সম্পদ</div>
          <div class="title-en">The Hooghly Trade Corridor &amp; Bengal's Prized Exports</div>
          <div class="gold-rule"></div>
        </div>
        <div style="display:grid; grid-template-columns: 1.15fr 0.85fr; gap: 40px; align-items: center; flex: 1; margin: 26px 0;">
          <div class="card" style="padding: 20px; height: 520px; display:flex; align-items:center; justify-content:center; background: radial-gradient(circle at 50% 50%, #3d2e1e, #241910);">
            <svg viewBox="0 0 820 480" width="100%" height="100%">
              <defs>
                <linearGradient id="river1" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="#6fa3b8"/>
                  <stop offset="100%" stop-color="#2c596e"/>
                </linearGradient>
                <filter id="glow"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
              </defs>
              <rect x="8" y="8" width="804" height="464" rx="4" fill="#2d2116" stroke="#b98f4d" stroke-width="1.5" stroke-dasharray="6,4"/>
              <!-- Coastline & Bay of Bengal -->
              <path d="M 140 468 Q 340 415 520 432 Q 670 445 805 400 L 805 468 Z" fill="#1d3b4a" opacity="0.72"/>
              <text x="530" y="454" fill="#9cc2d1" font-family="Georgia,serif" font-size="18" letter-spacing="5">BAY OF BENGAL</text>
              <!-- Bhagirathi-Hooghly River -->
              <path d="M 270 18 C 310 95, 250 155, 315 215 C 375 270, 320 330, 365 400 C 385 430, 395 452, 405 468" fill="none" stroke="url(#river1)" stroke-width="24" stroke-linecap="round"/>
              <path d="M 270 18 C 310 95, 250 155, 315 215 C 375 270, 320 330, 365 400 C 385 430, 395 452, 405 468" fill="none" stroke="#a9d4e6" stroke-width="2" stroke-dasharray="8,8" opacity="0.6"/>
              <!-- Tributaries -->
              <path d="M 290 120 Q 450 135 615 95" fill="none" stroke="#4d7b8e" stroke-width="8" opacity="0.7"/>
              <path d="M 332 285 Q 500 315 680 265" fill="none" stroke="#4d7b8e" stroke-width="6" opacity="0.6"/>
              <!-- Trade route arrow from sea -->
              <path d="M 455 445 Q 415 395 385 335 Q 360 278 338 228" fill="none" stroke="#e4b761" stroke-width="4" stroke-dasharray="10,7" filter="url(#glow)"/>
              <polygon points="338,215 328,236 350,234" fill="#f3cb77"/>
              <!-- Murshidabad -->
              <circle cx="282" cy="82" r="8" fill="#d9b066" stroke="#18100a" stroke-width="2"/>
              <text x="302" y="80" fill="#e9d8b8" font-family="Nirmala UI,sans-serif" font-size="22" font-weight="700">মুর্শিদাবাদ · Murshidabad</text>
              <text x="302" y="102" fill="#bfa477" font-family="Georgia,serif" font-size="15">Mughal Revenue Seat</text>
              <!-- Hooghly 1651 highlight -->
              <circle cx="315" cy="208" r="24" fill="rgba(228,175,84,0.22)" stroke="#f0c46c" stroke-width="2"/>
              <circle cx="315" cy="208" r="10" fill="#e5533d" stroke="#f7e2b3" stroke-width="3"/>
              <text x="352" y="198" fill="#f7e7c4" font-family="Nirmala UI,sans-serif" font-size="27" font-weight="700">হুগলি কুঠি (১৬৫১)</text>
              <text x="352" y="224" fill="#e2be79" font-family="Georgia,serif" font-size="18">First English Factory · Hooghly</text>
              <!-- Future Calcutta site -->
              <circle cx="348" cy="316" r="7" fill="#c9ab78" opacity="0.8"/>
              <text x="370" y="314" fill="#c8b38d" font-family="Nirmala UI,sans-serif" font-size="19">সুতানুটি · কালিকাতা (১৬৯০)</text>
              <!-- Dhaka Muslin east -->
              <circle cx="678" cy="148" r="7" fill="#d9b066"/>
              <text x="640" y="128" fill="#e4d0aa" font-family="Nirmala UI,sans-serif" font-size="20" font-weight="700">ঢাকা · Dhaka</text>
              <text x="632" y="174" fill="#bda071" font-family="Georgia,serif" font-size="15">Finest Muslin Hub</text>
              <!-- Compass Rose -->
              <g transform="translate(110,360)" opacity="0.85">
                <circle cx="0" cy="0" r="46" fill="none" stroke="#c89e58" stroke-width="1.5"/>
                <polygon points="0,-42 8,-8 0,-14 -8,-8" fill="#e4b761"/>
                <polygon points="0,42 8,8 0,14 -8,8" fill="#8b6935"/>
                <polygon points="42,0 8,8 14,0 8,-8" fill="#8b6935"/>
                <polygon points="-42,0 -8,8 -14,0 -8,-8" fill="#8b6935"/>
                <text x="-6" y="-50" fill="#e4b761" font-family="Georgia,serif" font-size="16" font-weight="700">N</text>
              </g>
            </svg>
          </div>
          <div style="display:flex; flex-direction:column; gap: 22px;">
            <div class="card">
              <div style="color:#d9aa59; font-size:21px; letter-spacing:3px; font-weight:700;">01 · RAW SILK &amp; MUSLIN</div>
              <div style="font-size:34px; font-weight:700; margin-top:6px;">বাংলার রেশম ও ঢাকাই মসলিন</div>
              <div style="font-size:22px; color:#cab692; margin-top:6px;">Bengal's silk and gossamer muslin commanded Europe's highest prices.</div>
            </div>
            <div class="card">
              <div style="color:#d9aa59; font-size:21px; letter-spacing:3px; font-weight:700;">02 · SALTPETRE &amp; INDIGO</div>
              <div style="font-size:34px; font-weight:700; margin-top:6px;">সোরা (বারুদ) ও নীল</div>
              <div style="font-size:22px; color:#cab692; margin-top:6px;">Saltpetre from Bengal &amp; Bihar fueled European gunpowder supply.</div>
            </div>
            <div class="card" style="border-color: rgba(217,114,82,0.65);">
              <div style="color:#e68a6a; font-size:21px; letter-spacing:3px; font-weight:700;">03 · THE SILENT FOOTHOLD</div>
              <div style="font-size:32px; font-weight:700; margin-top:6px;">বাণিজ্যের কুঠি থেকে রাজনৈতিক শক্তির বীজ</div>
              <div style="font-size:21px; color:#cab692; margin-top:6px;">What began as a humble riverside warehouse opened Bengal's river gate.</div>
            </div>
          </div>
        </div>
        <div class="footer-note">
          <span>EAST INDIA COMPANY · HOOGHLY FACTORY ESTABLISHED 1651</span>
          <span>SUBAH BENGAL · MUGHAL EMPIRE</span>
        </div>
        """,
        bg_rel="s01_hooghly_first_factory/shot_01.jpg",
    )

    # 2. Scene 2: 1651 Shah Shuja Nishan & 3,000 Rupees Flat Tribute
    plates["s02_nawab_petition/fact_02_shah_shuja_nishan.jpg"] = _wrap_html(
        """
        <div>
          <div class="eyebrow">1651 – 1700 · IMPERIAL DECREE &amp; FISCAL TENSION</div>
          <div class="title-bn">শাহ সুজার নিশান ও শুল্ক-বিতর্ক</div>
          <div class="title-en">Shah Shuja's 1651 Nishan &amp; the Clash Over Bengal's Revenue</div>
          <div class="gold-rule"></div>
        </div>
        <div style="display:grid; grid-template-columns: 1fr 1fr; gap: 44px; align-items: stretch; flex: 1; margin: 34px 0;">
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between; border-color: rgba(226,184,104,0.7);">
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <div>
                <div style="color:#d9aa59; font-size:22px; letter-spacing:3px; font-weight:700;">1651 · SHAH SHUJA'S NISHAN</div>
                <div style="font-size:44px; font-weight:700; margin-top:8px;">বছরে মাত্র ৩,০০০ টাকা</div>
                <div style="font-size:24px; color:#d0bc98; margin-top:6px;">Flat Annual Tribute: 3,000 Silver Rupees</div>
              </div>
              <div class="wax-seal">
                <div style="font-size:24px;">১৬৫১</div>
                <div style="font-size:14px; letter-spacing:2px;">NISHAN</div>
              </div>
            </div>
            <div style="margin-top:24px; font-size:26px; line-height:1.55; color:#eadcc3;">
              মোগল সুবেদার শাহ সুজা বার্ষিক মাত্র ৩,০০০ টাকার বিনিময়ে ইংরেজ কোম্পানিকে বাংলায় শুল্কমুক্ত বাণিজ্যের অনুমতি দেন।
            </div>
            <div style="margin-top:16px; font-size:22px; color:#bfa882; border-top:1px solid rgba(212,168,94,0.28); padding-top:14px;">
              A single fixed fee exempted the Company from normal customs across Bengal's markets.
            </div>
          </div>
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between; border-color: rgba(214,108,82,0.65);">
            <div>
              <div style="color:#e68a6a; font-size:22px; letter-spacing:3px; font-weight:700;">THE GROWING IMBALANCE</div>
              <div style="font-size:44px; font-weight:700; margin-top:8px;">লাখ টাকার বাণিজ্য, স্থির খাজনা</div>
              <div style="font-size:24px; color:#d0bc98; margin-top:6px;">Exports Soared — While Royal Revenue Stood Frozen</div>
            </div>
            <div style="display:flex; flex-direction:column; gap:18px; margin: 22px 0;">
              <div>
                <div style="display:flex; justify-content:space-between; font-size:22px; margin-bottom:6px;">
                  <span>কোম্পানির বার্ষিক রপ্তানি (Company Trade Volume)</span><span style="color:#f0c46c; font-weight:700;">লাখ লাখ টাকা ↑</span>
                </div>
                <div style="height:20px; background:rgba(255,255,255,0.08); border-radius:4px; overflow:hidden;">
                  <div style="width:92%; height:100%; background:linear-gradient(90deg, #b88232, #f2c974);"></div>
                </div>
              </div>
              <div>
                <div style="display:flex; justify-content:space-between; font-size:22px; margin-bottom:6px;">
                  <span>নবাবের কোষাগারে প্রদত্ত খাজনা (Fixed Annual Fee)</span><span style="color:#e68a6a; font-weight:700;">₹৩,০০০ (স্থির)</span>
                </div>
                <div style="height:20px; background:rgba(255,255,255,0.08); border-radius:4px; overflow:hidden;">
                  <div style="width:11%; height:100%; background:linear-gradient(90deg, #a63428, #de5947);"></div>
                </div>
              </div>
            </div>
            <div style="font-size:22px; color:#bfa882; border-top:1px solid rgba(212,168,94,0.28); padding-top:14px;">
              Later Bengal administrators like Murshid Quli Khan fiercely resisted expanding such exemptions.
            </div>
          </div>
        </div>
        <div class="footer-note">
          <span>SUBAH BENGAL · CUSTOMS EXEMPTION CONFLICT</span>
          <span>1651 NISHAN → 1700s FISCAL RESISTANCE</span>
        </div>
        """,
        bg_rel="s02_nawab_petition/shot_01.jpg",
    )

    # 3. Scene 3: 24 August 1690 — Three Villages River Chart
    plates["s03_birth_of_calcutta/fact_03_three_villages_map.jpg"] = _wrap_html(
        """
        <div>
          <div class="eyebrow">24 AUGUST 1690 · MONSOON ANCHORAGE</div>
          <div class="title-bn" style="font-size:52px;">তিন গ্রাম থেকে কলকাতা: সুতানুটি · কালিকাতা · গোবিন্দপুর</div>
          <div class="title-en">Three Muddy Villages That Became an Imperial Port</div>
          <div class="gold-rule"></div>
        </div>
        <div style="display:grid; grid-template-columns: 1.15fr 0.85fr; gap: 40px; align-items: center; flex: 1; margin: 26px 0;">
          <div class="card" style="padding: 18px; height: 520px; background: radial-gradient(circle at 48% 50%, #2b2922, #181713);">
            <svg viewBox="0 0 820 480" width="100%" height="100%">
              <rect x="8" y="8" width="804" height="464" rx="4" fill="#211f1a" stroke="#8ea19c" stroke-width="1.5" stroke-dasharray="6,4"/>
              <!-- Wide Hooghly bend on left -->
              <path d="M 190 12 C 165 130, 215 215, 225 290 C 235 365, 190 420, 145 468 L 8 468 L 8 12 Z" fill="#264754" opacity="0.88"/>
              <path d="M 190 12 C 165 130, 215 215, 225 290 C 235 365, 190 420, 145 468" fill="none" stroke="#8cc0d4" stroke-width="4"/>
              <text x="48" y="250" fill="#9bc9db" font-family="Georgia,serif" font-size="22" letter-spacing="4" transform="rotate(-84 48 250)">HOOGHLY RIVER</text>
              <!-- Salt Lakes marsh to the east -->
              <ellipse cx="732" cy="255" rx="68" ry="155" fill="#263830" opacity="0.72" stroke="#587a6a" stroke-dasharray="5,5"/>
              <text x="688" y="246" fill="#8fb3a2" font-family="Georgia,serif" font-size="14" letter-spacing="1.5">SALT MARSHES</text>
              <text x="682" y="268" fill="#8fb3a2" font-family="Georgia,serif" font-size="13">(Natural Defense)</text>
              <!-- Village 1: Sutanuti -->
              <circle cx="242" cy="112" r="22" fill="rgba(228,180,92,0.22)" stroke="#e7b863" stroke-width="2"/>
              <circle cx="242" cy="112" r="9" fill="#f0c46c"/>
              <text x="278" y="106" fill="#f5e9d0" font-family="Nirmala UI,sans-serif" font-size="27" font-weight="700">১. সুতানুটি (Sutanuti)</text>
              <text x="278" y="132" fill="#c7b595" font-family="Georgia,serif" font-size="16">Cotton-yarn bazaar · Charnock's landing (1690)</text>
              <!-- Village 2: Kalikata -->
              <circle cx="268" cy="245" r="26" fill="rgba(229,83,61,0.24)" stroke="#e56c54" stroke-width="2.5"/>
              <circle cx="268" cy="245" r="10" fill="#e5533d" stroke="#f7e2b3" stroke-width="2"/>
              <text x="306" y="238" fill="#f5e9d0" font-family="Nirmala UI,sans-serif" font-size="27" font-weight="700">২. কালিকাতা (Kalikata)</text>
              <text x="306" y="264" fill="#e8b88a" font-family="Georgia,serif" font-size="16">Deep-water anchorage · Future Fort William</text>
              <!-- Village 3: Gobindapur -->
              <circle cx="250" cy="378" r="22" fill="rgba(228,180,92,0.22)" stroke="#e7b863" stroke-width="2"/>
              <circle cx="250" cy="378" r="9" fill="#f0c46c"/>
              <text x="286" y="372" fill="#f5e9d0" font-family="Nirmala UI,sans-serif" font-size="27" font-weight="700">৩. গোবিন্দপুর (Gobindapur)</text>
              <text x="286" y="398" fill="#c7b595" font-family="Georgia,serif" font-size="16">Weavers' &amp; fishermen's riverside settlement</text>
              <!-- Connecting spine -->
              <path d="M 242 122 L 268 235 L 250 368" fill="none" stroke="#e4b761" stroke-width="2.5" stroke-dasharray="6,6"/>
            </svg>
          </div>
          <div style="display:flex; flex-direction:column; gap: 22px;">
            <div class="card">
              <div style="color:#8cc0d4; font-size:21px; letter-spacing:3px; font-weight:700;">WHY THIS MUDDY SITE?</div>
              <div style="font-size:34px; font-weight:700; margin-top:6px;">গভীর নদীপথ ও প্রাকৃতিক সুরক্ষা</div>
              <div style="font-size:22px; color:#cab692; margin-top:8px;">Deep Hooghly anchorage let ocean-going East Indiamen dock directly, while marshes shielded the east flank.</div>
            </div>
            <div class="card">
              <div style="color:#d9aa59; font-size:21px; letter-spacing:3px; font-weight:700;">FROM HUTS TO FORTRESS</div>
              <div style="font-size:34px; font-weight:700; margin-top:6px;">ফোর্ট উইলিয়ামের ভিত্তি</div>
              <div style="font-size:22px; color:#cab692; margin-top:8px;">Within a decade, brick ramparts and warehouses turned three villages into Britain's eastern stronghold.</div>
            </div>
          </div>
        </div>
        <div class="footer-note">
          <span>JOB CHARNOCK · LANDED AT SUTANUTI 24 AUGUST 1690</span>
          <span>FOUNDATION OF CALCUTTA</span>
        </div>
        """,
        bg_rel="s03_birth_of_calcutta/shot_01.jpg",
    )

    # 4. Scene 4: 1698 Bribes & Zamindari Purchase
    plates["s04_bribes_zamindari/fact_04_zamindari_deal.jpg"] = _wrap_html(
        """
        <div>
          <div class="eyebrow">1698 · THE SECRET TRANSACTION</div>
          <div class="title-bn">১৬৯৮: উপঢৌকন ও তিন গ্রামের জমিদারি ক্রয়</div>
          <div class="title-en">How Bribes &amp; 1,300 Rupees Bought Legal Power on Bengal's Soil</div>
          <div class="gold-rule"></div>
        </div>
        <div style="display:grid; grid-template-columns: 1fr 1fr 1fr; gap: 30px; align-items: stretch; flex: 1; margin: 36px 0;">
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <div style="color:#d9aa59; font-size:20px; letter-spacing:3px; font-weight:700;">STEP 1 · ROYAL BRIBE</div>
              <div style="font-size:52px; font-weight:700; color:#f2c974; margin-top:16px;">₹১৬,০০০</div>
              <div style="font-size:26px; font-weight:700; margin-top:10px;">শাহজাদা আজিম-উস-শান</div>
              <div style="font-size:20px; color:#c8b28d; margin-top:6px;">Prince Azim-us-Shan (Mughal Subahdar)</div>
            </div>
            <div style="font-size:22px; color:#e6d6b8; line-height:1.5; border-top:1px solid rgba(212,168,94,0.28); padding-top:16px;">
              মোগল সুবেদারকে ১৬,০০০ টাকার উপঢৌকন দিয়ে তিন গ্রামের জমিদারি কেনার অনুমতি আদায় করে কোম্পানি।
            </div>
          </div>
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between; border-color: rgba(226,184,104,0.75);">
            <div>
              <div style="color:#d9aa59; font-size:20px; letter-spacing:3px; font-weight:700;">STEP 2 · ZAMINDARI DEED</div>
              <div style="font-size:52px; font-weight:700; color:#f2c974; margin-top:16px;">₹১,৩০০</div>
              <div style="font-size:26px; font-weight:700; margin-top:10px;">সাবর্ণ রায়চৌধুরী পরিবার</div>
              <div style="font-size:20px; color:#c8b28d; margin-top:6px;">Sabarna Roy Choudhury Zamindars</div>
            </div>
            <div style="font-size:22px; color:#e6d6b8; line-height:1.5; border-top:1px solid rgba(212,168,94,0.28); padding-top:16px;">
              সুতানুটি, কালিকাতা ও গোবিন্দপুর—এই তিন গ্রামের জমিদারি স্বত্ব (বাইনানামা) কেনা হয় মাত্র ১,৩০০ টাকায়।
            </div>
          </div>
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between; border-color: rgba(217,96,74,0.75);">
            <div>
              <div style="color:#e68a6a; font-size:20px; letter-spacing:3px; font-weight:700;">THE CONSEQUENCE</div>
              <div style="font-size:44px; font-weight:700; color:#f5a08c; margin-top:16px;">আইনি শাসনক্ষমতা</div>
              <div style="font-size:24px; font-weight:700; margin-top:10px;">From Traders to Landlords</div>
            </div>
            <div style="font-size:22px; color:#e6d6b8; line-height:1.5; border-top:1px solid rgba(212,168,94,0.28); padding-top:16px;">
              খাজনা আদায়, বিচারকার্য ও দুর্গ রক্ষার আইনি অধিকার—বিদেশি বণিক প্রথমবার বাংলার জমিদার হয়ে উঠল।
            </div>
          </div>
        </div>
        <div class="footer-note">
          <span>BAINANAMA SIGNED · 9 NOVEMBER 1698</span>
          <span>SUTANUTI · KALIKATA · GOBINDAPUR</span>
        </div>
        """,
        bg_rel="s04_bribes_zamindari/shot_03.jpg",
    )

    # 5. Scene 5: 1717 Emperor Farrukhsiyar's Royal Farman & Dastak Abuse
    plates["s05_dastak/fact_05_farman_1717.jpg"] = _wrap_html(
        """
        <div>
          <div class="eyebrow">1717 · DELHI IMPERIAL COURT · THE ROYAL FARMAN</div>
          <div class="title-bn">ফররুখসিয়ারের ফরমান ও ‘দস্তক’-এর অপব্যবহার</div>
          <div class="title-en">Emperor Farrukhsiyar's 1717 Farman &amp; How Dastak Became a Weapon</div>
          <div class="gold-rule"></div>
        </div>
        <div style="display:grid; grid-template-columns: 0.95fr 1.05fr; gap: 38px; align-items: stretch; flex: 1; margin: 30px 0;">
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between; border-color: rgba(226,184,104,0.75);">
            <div style="display:flex; justify-content:space-between; align-items:flex-start;">
              <div>
                <div style="color:#d9aa59; font-size:21px; letter-spacing:3px; font-weight:700;">THE ROYAL SEAL (1717)</div>
                <div style="font-size:40px; font-weight:700; margin-top:8px;">সম্রাট ফররুখসিয়ারের ফরমান</div>
                <div style="font-size:22px; color:#c8b28d; margin-top:6px;">Surman Embassy · Surgeon William Hamilton</div>
              </div>
              <div class="wax-seal">
                <div style="font-size:24px;">১৭১৭</div>
                <div style="font-size:13px; letter-spacing:2px;">FARMAN</div>
              </div>
            </div>
            <div style="font-size:25px; line-height:1.55; color:#eee1c8; margin: 18px 0;">
              দিল্লির সম্রাট ফররুখসিয়ারের রোগমুক্তির পর ইংরেজরা বাংলায় বছরে মাত্র ৩,০০০ টাকায় শুল্কমুক্ত বাণিজ্য ও ‘দস্তক’ (ছাড়পত্র) প্রদানের শাহী ফরমান লাভ করে।
            </div>
            <div style="font-size:20px; color:#bfa780;">Often called the “Magna Carta of the East India Company” in Bengal.</div>
          </div>
          <div style="display:flex; flex-direction:column; gap:24px;">
            <div class="card" style="flex:1; border-color: rgba(126,186,142,0.55);">
              <div style="color:#8cd49e; font-size:20px; letter-spacing:3px; font-weight:700;">WHAT THE LAW PERMITTED · বৈধ অধিকার</div>
              <div style="font-size:32px; font-weight:700; margin-top:8px;">শুধু কোম্পানির বিদেশি আমদানি-রপ্তানি পণ্য</div>
              <div style="font-size:22px; color:#cab692; margin-top:8px;">Dastak passes legally covered ONLY official Company export/import cargo.</div>
            </div>
            <div class="card" style="flex:1; border-color: rgba(226,96,74,0.75); background: linear-gradient(145deg, rgba(58,20,16,0.90), rgba(26,12,10,0.94));">
              <div style="color:#f28c7a; font-size:20px; letter-spacing:3px; font-weight:700;">HOW IT WAS ABUSED · অবৈধ অপব্যবহার</div>
              <div style="font-size:32px; font-weight:700; margin-top:8px;">ব্যক্তিগত বাণিজ্য ও দস্তক বিক্রি</div>
              <div style="font-size:22px; color:#e5c3b8; margin-top:8px;">Company servants smuggled private salt (লবণ), betel nut (সুপারি) &amp; tobacco duty-free — and even sold forged dastaks for bribes!</div>
            </div>
          </div>
        </div>
        <div class="footer-note">
          <span>ROYAL FARMAN ISSUED BY EMPEROR FARRUKHSIYAR · 1717</span>
          <span>DASTAK = SEALED CUSTOMS EXEMPTION PASS</span>
        </div>
        """,
        bg_rel="s05_dastak/shot_01.jpg",
    )

    # 6. Scene 6: Two Boats — Economic Inequality Split
    plates["s06_two_boats/fact_06_unequal_tax.jpg"] = _wrap_html(
        """
        <div>
          <div class="eyebrow">1717 · SAME RIVER · TWO DIFFERENT LAWS</div>
          <div class="title-bn">একই নদীতে বৈষম্যের অর্থনীতি</div>
          <div class="title-en">How Duty-Free Dastaks Crushed Bengal's Native Merchants</div>
          <div class="gold-rule"></div>
        </div>
        <div style="display:grid; grid-template-columns: 1fr 1fr; gap: 44px; align-items: stretch; flex: 1; margin: 34px 0;">
          <div class="card" style="border-color: rgba(228,116,86,0.75); display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <div style="color:#f09278; font-size:21px; letter-spacing:3px; font-weight:700;">BENGALI MERCHANT BOAT</div>
              <div style="font-size:42px; font-weight:700; margin-top:8px;">দেশীয় বাঙালি বণিকের নৌকা</div>
            </div>
            <div style="margin: 20px 0;">
              <div style="font-size:66px; font-weight:700; color:#f28c74;">২.৫% – ৫% শুল্ক</div>
              <div style="font-size:25px; color:#dfc5b8; margin-top:8px;">+ প্রতিটি নদী-চৌকিতে তল্লাশি ও পথকর (Transit Tolls)</div>
            </div>
            <div style="font-size:23px; color:#d2bc9e; border-top:1px solid rgba(255,255,255,0.14); padding-top:16px;">
              Native traders paid customs at every checkpoint, making local goods pricier in their own homeland.
            </div>
          </div>
          <div class="card" style="border-color: rgba(226,184,104,0.85); display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <div style="color:#f0c46c; font-size:21px; letter-spacing:3px; font-weight:700;">BRITISH COMPANY &amp; PRIVATE BOAT</div>
              <div style="font-size:42px; font-weight:700; margin-top:8px;">কোম্পানির দস্তকধারী নৌকা</div>
            </div>
            <div style="margin: 20px 0;">
              <div style="font-size:66px; font-weight:700; color:#f2c974;">০% শুল্ক</div>
              <div style="font-size:25px; color:#e6d7b8; margin-top:8px;">দস্তক দেখালেই তল্লাশি ছাড়া অবাধ যাতায়াত</div>
            </div>
            <div style="font-size:23px; color:#d2bc9e; border-top:1px solid rgba(255,255,255,0.14); padding-top:16px;">
              Zero duty and zero inspection let Company officials undercut Bengali merchants and drain the state treasury.
            </div>
          </div>
        </div>
        <div class="footer-note">
          <span>UNFAIR COMPETITION ON THE HOOGHLY · 1717</span>
          <span>BENGALI TRADERS RUINED · COMPANY PROFITS SOARED</span>
        </div>
        """,
        bg_rel="s06_two_boats/shot_01.jpg",
    )

    # 7. Scene 7: 1717 Emptying Treasury & Path to Plassey (1757)
    plates["s07_empty_revenue/fact_07_treasury_drain.jpg"] = _wrap_html(
        """
        <div>
          <div class="eyebrow">1717 → 1757 · THE ROAD TO PLASSEY</div>
          <div class="title-bn">৬৬ বছরে বণিক থেকে শাসকের পথে</div>
          <div class="title-en">From a Riverside Trading Post to Bengal's Sovereign Crisis</div>
          <div class="gold-rule"></div>
        </div>
        <div style="display:flex; flex-direction:column; gap: 30px; flex:1; justify-content:center; margin: 24px 0;">
          <div style="display:grid; grid-template-columns: repeat(5, 1fr); gap: 18px;">
            <div class="card" style="padding:22px 20px;">
              <div style="color:#f0c46c; font-size:32px; font-weight:700;">১৬৫১</div>
              <div style="font-size:24px; font-weight:700; margin-top:8px;">হুগলির কুঠি</div>
              <div style="font-size:18px; color:#c8b28d; margin-top:8px;">First English factory &amp; Shah Shuja's ₹3,000 Nishan.</div>
            </div>
            <div class="card" style="padding:22px 20px;">
              <div style="color:#f0c46c; font-size:32px; font-weight:700;">১৬৯০</div>
              <div style="font-size:24px; font-weight:700; margin-top:8px;">কলকাতার পত্তন</div>
              <div style="font-size:18px; color:#c8b28d; margin-top:8px;">Job Charnock settles at Sutanuti in the monsoon.</div>
            </div>
            <div class="card" style="padding:22px 20px;">
              <div style="color:#f0c46c; font-size:32px; font-weight:700;">১৬৯৮</div>
              <div style="font-size:24px; font-weight:700; margin-top:8px;">তিন গ্রামের জমিদারি</div>
              <div style="font-size:18px; color:#c8b28d; margin-top:8px;">Legal landlord rights bought via bribes &amp; ₹1,300 deed.</div>
            </div>
            <div class="card" style="padding:22px 20px; border-color: rgba(235,148,96,0.75);">
              <div style="color:#f4a26e; font-size:32px; font-weight:700;">১৭১৭</div>
              <div style="font-size:24px; font-weight:700; margin-top:8px;">ফরমান ও দস্তক</div>
              <div style="font-size:18px; color:#dec3ad; margin-top:8px;">Royal Farman triggers mass customs evasion &amp; treasury loss.</div>
            </div>
            <div class="card" style="padding:22px 20px; border-color: rgba(226,82,64,0.88); background: linear-gradient(145deg, rgba(68,18,14,0.92), rgba(28,10,8,0.95));">
              <div style="color:#ff7b66; font-size:32px; font-weight:700;">১৭৫৭</div>
              <div style="font-size:24px; font-weight:700; margin-top:8px;">পলাশীর প্রান্তর</div>
              <div style="font-size:18px; color:#f0c7be; margin-top:8px;">Conflict over dastaks, forts &amp; sovereignty erupts at Plassey.</div>
            </div>
          </div>
          <div class="card" style="display:flex; justify-content:space-between; align-items:center; padding: 26px 36px;">
            <div>
              <div style="color:#e68a6a; font-size:20px; letter-spacing:3px; font-weight:700;">BENGAL'S FISCAL ALARM · মুর্শিদকুলি খানের আশঙ্কা</div>
              <div style="font-size:30px; font-weight:700; margin-top:6px;">বাংলার ১ কোটি+ টাকার বার্ষিক রাজস্বের ভিত্তি নড়ে উঠল</div>
            </div>
            <div style="font-size:23px; color:#d2bc98; max-width: 520px; text-align:right;">
              Unchecked merchant privileges created a state within a state — setting Bengal on a collision course with 1757.
            </div>
          </div>
        </div>
        <div class="footer-note">
          <span>EPISODE 01 · THE MERCHANT'S PRIVILEGE (1651–1717)</span>
          <span>NEXT: PROTEST, CONSPIRACY &amp; PLASSEY (1757)</span>
        </div>
        """,
        bg_rel="s07_empty_revenue/shot_04.jpg",
    )

    return plates


def generate_all_fact_plates() -> list[Path]:
    browser = find_browser()
    specs = build_plates_spec()
    created: list[Path] = []
    with tempfile.TemporaryDirectory(prefix="zv_fact_plates_") as tmp:
        tmp_dir = Path(tmp)
        for rel_out, html in specs.items():
            out_path = SHOTS_ROOT / rel_out
            out_path.parent.mkdir(parents=True, exist_ok=True)
            html_file = tmp_dir / (out_path.stem + ".html")
            png_file = tmp_dir / (out_path.stem + ".png")
            html_file.write_text(html, encoding="utf-8")
            subprocess.run(
                [
                    browser,
                    "--headless=new",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    "--force-device-scale-factor=1",
                    "--window-size=1920,1080",
                    f"--screenshot={png_file}",
                    html_file.as_uri(),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            with Image.open(png_file) as im:
                im.convert("RGB").save(out_path, format="JPEG", quality=94, optimize=True)
            created.append(out_path)
            print(f"Generated fact plate: {out_path}")
    return created


if __name__ == "__main__":
    generate_all_fact_plates()
