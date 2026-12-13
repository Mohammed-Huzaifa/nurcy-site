#!/usr/bin/env python3
"""Builds the Nurcy website (nurcy.com) into ./dist. No dependencies: python3 build.py

Everything you may need to change is in CONFIG below. Upload the contents of dist/
to the Hostinger public_html folder. Pages are written as folder/index.html, so
links like /faq/ work on any static host.

Legal pages are built from legal/*.md (copied from the Nurcy app's legal texts).
When the app's legal texts change, refresh them with: python3 build.py --sync-legal
"""

import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
LEGAL_DIR = ROOT / "legal"
LEGAL_SQL = ROOT.parent / "healhome-web" / "supabase" / "migrations" / "20261118000017_legal_texts_v1.sql"

# ---------------------------------------------------------------------------
# CONFIG: the only part you normally edit.
# ---------------------------------------------------------------------------
CONFIG = {
    "site_url": "https://nurcy.com",
    # App store links. Set *_live to True once the listing is public; until then
    # the buttons show "Coming soon" and don't link anywhere.
    "play_url": "https://play.google.com/store/apps/details?id=com.nurcy.app",
    "play_live": False,
    "appstore_url": "",  # e.g. https://apps.apple.com/in/app/nurcy/id0000000000
    "appstore_live": False,
    # Hospital and nurse portal (the Nurcy web app used in the pilot).
    "portal_url": "https://heal-home.vercel.app",
    "city": "Bengaluru",
    # Where the site is hosted: "vercel" (forms go to api/send.js) or "hostinger" (forms go to send.php).
    "host": "vercel",
    "company": {
        "legal_name": "Hoardy Labs Private Limited",
        "cin": "U81100KA2026PTC231544",
        "registered_office": "D3 Block, Embassy Manyata Business Park, Arabic College, Bangalore North, Bengaluru 560045, Karnataka",
    },
    "grievance": {
        "name": "To be appointed",
        "email": "grievance@nurcy.com",
        "phone": "",
        "hours": "Monday to Saturday, 9 am to 7 pm",
    },
    # Website forms are emailed here by send.php (Hostinger PHP mail). The "from" address
    # must be a mailbox on the nurcy.com domain in Hostinger, or mail may be rejected.
    "form_to": "grievance@nurcy.com",
    "form_copy_to": "huzaifa@hoardy.ai",  # second inbox, so nothing is lost while nurcy.com mailboxes are set up
    "form_from": "no-reply@nurcy.com",
    "support_phone": "",  # shown on Contact when set, e.g. "+91 80 0000 0000"
    "support_whatsapp": "",  # digits only with country code, e.g. "918000000000"
    "retention_days": 30,
}
C = CONFIG
G = C["grievance"]
CO = C["company"]
YEAR = date.today().year
e = html.escape

# ---------------------------------------------------------------------------
# Icons (Lucide, MIT). Inline SVG so the site needs no icon font.
# ---------------------------------------------------------------------------
ICONS = {
    "arrow": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "chev": '<path d="m6 9 6 6 6-6"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
    "minus": '<path d="M5 12h14"/>',
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4M12 17h.01"/>',
    "hospital": '<path d="M12 6v4M14 14h-4M14 18h-4M14 8h-4"/><path d="M18 12h2a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2h2"/><path d="M18 22V4a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v18"/>',
    "steth": '<path d="M11 2v2M5 2v2M5 3H4a2 2 0 0 0-2 2v4a6 6 0 0 0 12 0V5a2 2 0 0 0-2-2h-1"/><path d="M8 15a6 6 0 0 0 12 0v-3"/><circle cx="20" cy="10" r="2"/>',
    "rupee": '<path d="M6 3h12M6 8h12M6 13l8.5 8M6 13h3M9 13c6.667 0 6.667-10 0-10"/>',
    "syringe": '<path d="m18 2 4 4M17 7l3-3M19 9 8.7 19.3c-1 1-2.5 1-3.4 0l-.6-.6c-1-1-1-2.5 0-3.4L15 5M9 11l4 4M5 19l-3 3M14 4l6 6"/>',
    "bandage": '<path d="M10 10.01h.01M10 14.01h.01M14 10.01h.01M14 14.01h.01M18 6v12M6 6v12"/><rect x="2" y="6" width="20" height="12" rx="2"/>',
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "heart": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/><path d="m9 16 2 2 4-4"/>',
    "nav": '<polygon points="3 11 22 2 13 21 11 13 3 11"/>',
    "usercheck": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="m16 11 2 2 4-4"/>',
    "userplus": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M19 8v6M22 11h-6"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "phone2": '<rect x="5" y="2" width="14" height="20" rx="2"/><path d="M12 18h.01"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "clipboard": '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
    "receipt": '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8M12 17.5v-11"/>',
    "file": '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4M10 9H8M16 13H8M16 17H8"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "pin": '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    "complaint": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><path d="M12 7v2M12 13h.01"/>',
    "chat": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "help": '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3M12 17h.01"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "done": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/>',
    "ban": '<circle cx="12" cy="12" r="10"/><path d="m4.9 4.9 14.2 14.2"/>',
    "undo": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
    "bell": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
    "eye": '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    "scale": '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1ZM2 16l3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1ZM7 21h10M12 3v18M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
    "card": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    "loader": '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>',
}


def icon(name, cls="", size=None):
    s = f' width="{size}" height="{size}"' if size else ""
    c = f' class="{cls}"' if cls else ""
    return f'<svg{c}{s} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>'


ARROW = icon("arrow", "arrow")

# Nurcy logo: arch with a house, and the "Nurcy" wordmark (brand/ arch version).
WORD_PATH = "M337.9 216Q333.5 216 330.2 212.7Q327 209.5 327 205.1V86.9Q327 82.5 330.2 79.3Q333.5 76 337.9 76H347.3Q358.2 76 363.2 85.6L403.5 161.7Q403.5 161.9 403.7 161.9Q403.9 161.9 403.9 161.7V86.9Q403.9 82.5 407.1 79.3Q410.4 76 414.8 76H424.2Q428.6 76 431.9 79.3Q435.1 82.5 435.1 86.9V205.1Q435.1 209.5 431.9 212.7Q428.6 216 424.2 216H414.8Q403.9 216 398.9 206.4L358.6 130.3Q358.6 130.1 358.4 130.1Q358.2 130.1 358.2 130.3V205.1Q358.2 209.5 355 212.7Q351.7 216 347.3 216Z M493.4 217.9Q476.6 217.9 469 208.5Q461.4 199.1 461.4 176.3V127.2Q461.4 122.8 464.7 119.5Q467.9 116.3 472.3 116.3H480.8Q485.2 116.3 488.5 119.5Q491.7 122.8 491.7 127.2V174.2Q491.7 185.3 494.7 189.4Q497.7 193.6 504.9 193.6Q511.7 193.6 517.2 188.1Q522.8 182.6 522.8 176.3V127.2Q522.8 122.8 526 119.5Q529.3 116.3 533.7 116.3H542.9Q547.3 116.3 550.6 119.5Q553.9 122.8 553.9 127.2V205.1Q553.9 209.5 550.6 212.7Q547.3 216 542.9 216H535.1Q530.5 216 527.3 212.8Q524.1 209.7 523.9 205.1V203.5Q523.9 203.3 523.7 203.3L523.4 203.7Q510.9 217.9 493.4 217.9Z M589.9 216Q585.5 216 582.3 212.7Q579.2 209.5 579.2 205.1V127.2Q579.2 122.8 582.3 119.5Q585.5 116.3 589.9 116.3H599.3Q603.7 116.3 606.9 119.5Q610 122.8 610 127.2V135.3Q610 135.5 610.2 135.5Q610.6 135.5 610.6 135.3Q622.5 119.3 643.8 116.7Q648.2 116.1 651.4 119.3Q654.5 122.6 654.5 127.2V128.7Q654.5 133.2 651.4 136.4Q648.2 139.7 643.6 140.1Q628.1 141.8 619.5 150.7Q611 159.6 611 173.8V205.1Q611 209.5 607.8 212.7Q604.7 216 600.3 216Z M720.5 217.9Q695.8 217.9 682.5 204.9Q669.3 191.8 669.3 166.1Q669.3 141 682.1 127.7Q694.8 114.4 718.6 114.4Q726.5 114.4 739.5 116.1Q744.3 116.8 747.3 120.4Q750.2 123.9 750.2 128.7V130.7Q750.2 134.7 747 137.2Q743.7 139.7 739.7 138.9Q731.8 137.6 723.4 137.6Q712.5 137.6 707.2 144.4Q701.9 151.2 701.9 166.1Q701.9 181.5 707.6 188.1Q713.2 194.7 725.3 194.7Q734.3 194.7 741.4 193.2Q745.4 192.2 748.6 194.7Q751.8 197.2 751.8 201.2V203.2Q751.8 207.9 748.7 211.7Q745.6 215.4 741 216.2Q730.5 217.9 720.5 217.9Z M802.8 214.5 770.4 126.4Q768.8 122.8 771.1 119.5Q773.4 116.3 777.5 116.3H789.6Q794.2 116.3 798 119.2Q801.8 122.2 803 126.8L817.6 186.5Q817.6 186.7 817.7 186.7Q817.9 186.7 817.9 186.5L835.4 126.6Q836.5 122 840.5 119.2Q844.4 116.3 849.4 116.3H859.9Q863.8 116.3 866.1 119.5Q868.4 122.8 867 126.4L821.8 248Q820 252.6 816 255.4Q812 258.2 807.2 258.2H796.6Q792.6 258.2 790.5 255Q788.4 251.9 789.9 248.2L802.8 217.5Q803 216.8 803 216Q803 215.2 802.8 214.5Z"


def logo_svg(dark=False, mark_only=False, cls="", label="Nurcy"):
    arch, stroke, house, door, word = ("#F7F4EE", "#12302F", "#9BB89A", "#F7F4EE", "#F7F4EE") if dark else ("#12302F", "#F7F4EE", "#9BB89A", "#12302F", "#12302F")
    mark = (f'<path d="M0 285V140a140 140 0 0 1 280 0v145Z" fill="{arch}"/>'
            f'<path d="M66 263V159l74-60 74 60v104" fill="none" stroke="{stroke}" stroke-width="38" stroke-linejoin="round"/>'
            f'<path d="M66 263V159l74-60 74 60v104Z" fill="{house}"/>'
            f'<rect x="116" y="192" width="48" height="93" fill="{door}"/>')
    c = f' class="{cls}"' if cls else ""
    if mark_only:
        return f'<svg{c} viewBox="0 0 280 285" role="img" aria-label="{label}">{mark}</svg>'
    return f'<svg{c} viewBox="0 0 876 285" role="img" aria-label="{label}">{mark}<path d="{WORD_PATH}" fill="{word}"/></svg>'


def logo(dark=False):
    return f'<a href="/" class="logo" aria-label="Nurcy home">{logo_svg(dark, label="Nurcy")}</a>'


PLAY_ICON = """<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#00d7fe" d="M3.6 2.1 13.7 12 3.6 21.9c-.4-.2-.6-.6-.6-1.1V3.2c0-.5.2-.9.6-1.1z"/><path fill="#ffce00" d="m17.1 8.6-3.4 3.4 3.4 3.4 3.9-2.2c1.1-.6 1.1-1.8 0-2.4z"/><path fill="#ff3a44" d="M13.7 12 3.6 21.9c.4.2.9.2 1.4-.1l12.1-6.4z"/><path fill="#00f076" d="M3.6 2.1c.4-.2.9-.2 1.4.1l12.1 6.4-3.4 3.4z"/></svg>"""
APPLE_ICON = """<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#fff" d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M13 3.5c.73-.83 1.94-1.46 2.94-1.5.13 1.17-.34 2.35-1.04 3.19-.69.85-1.83 1.51-2.95 1.42-.15-1.15.41-2.35 1.05-3.11z"/></svg>"""


def store_buttons(extra_cls=""):
    def btn(live, url, ico, small, big, label):
        if live and url:
            return f'<a class="store" href="{e(url)}" rel="noopener" data-store="{label}">{ico}<span><small>{small}</small><b>{big}</b></span></a>'
        return f'<span class="store soon" aria-label="{big}: coming soon">{ico}<span><small>Coming soon to</small><b>{big}</b></span></span>'

    return (
        f'<div class="stores {extra_cls}">'
        + btn(C["play_live"], C["play_url"], PLAY_ICON, "GET IT ON", "Google Play", "play")
        + btn(C["appstore_live"], C["appstore_url"], APPLE_ICON, "Download on the", "App Store", "appstore")
        + "</div>"
    )


ANY_LIVE = (C["play_live"] and C["play_url"]) or (C["appstore_live"] and C["appstore_url"])
GET_LABEL = "Download the app" if ANY_LIVE else "Get the app"

# ---------------------------------------------------------------------------
# Content shared across pages
# ---------------------------------------------------------------------------
NAV = [("/services/", "Services"), ("/how-it-works/", "How it works"), ("/safety/", "Safety"), ("/hospitals/", "For hospitals"), ("/faq/", "FAQs")]

FOOTER = [
    ("Nurcy", [("/about/", "About us"), ("/how-it-works/", "How it works"), ("/safety/", "Trust and safety"), ("/download/", "Download the app")]),
    ("Care at home", [("/services/", "All services"), ("/services/#injection", "Injections"), ("/services/#wound-dressing", "Wound dressing"), ("/services/#vitals-check", "Vitals check")]),
    ("Help", [("/faq/", "FAQs"), ("/contact/", "Contact us"), ("/complaint/", "Raise a complaint"), ("/legal/grievance_policy/", "Grievance policy")]),
    ("Hospitals", [("/hospitals/", "Partner with Nurcy"), (f'{C["portal_url"]}/partner/signup', "Apply to join"), (f'{C["portal_url"]}/partner/login', "Hospital sign-in"), (f'{C["portal_url"]}/nurse/login', "Nurse sign-in")]),
]

LEGAL = [
    ("terms_of_use", "Terms of use"),
    ("privacy_policy", "Privacy policy"),
    ("cancellation_refund_policy", "Cancellation and refund policy"),
    ("grievance_policy", "Grievance redressal policy"),
]

SERVICES = [
    {
        "id": "injection", "icon": "syringe", "tone": "sage", "name": "Injection administration", "mins": 30, "rx": True,
        "desc": "A qualified nurse from the partner hospital gives a prescribed injection at home.",
        "inc": ["Giving one prescribed injection", "Checking the prescription and medicine label", "Safe disposal of the used needle"],
        "exc": ["Supplying the medicine", "Deciding the dose or medicine", "IV drips", "Medical advice"],
    },
    {
        "id": "wound-dressing", "icon": "bandage", "tone": "blush", "name": "Wound dressing", "mins": 45, "rx": False,
        "desc": "A qualified nurse from the partner hospital cleans and dresses a wound at home.",
        "inc": ["Cleaning and dressing one wound", "Safe disposal of used dressing material"],
        "exc": ["Stitching or removing stitches unless prescribed", "Diagnosing infections", "Medical advice"],
    },
    {
        "id": "vitals-check", "icon": "activity", "tone": "lavender", "name": "Vitals check", "mins": 30, "rx": False,
        "desc": "A qualified nurse from the partner hospital checks vital signs at home.",
        "inc": ["Blood pressure", "Pulse", "Temperature", "Oxygen saturation", "Blood sugar (glucometer)"],
        "exc": ["Interpreting results or giving medical advice", "Changing medication"],
    },
]

FAQ = [
    ("about", "About Nurcy", [
        ("What is Nurcy?", "Nurcy is a booking and payment platform for home nursing in Bengaluru. You book through the Nurcy app, and the visit is provided by a partner hospital registered under the Karnataka Private Medical Establishments (KPME) Act, through a nurse it employs."),
        ("Does Nurcy employ the nurses?", "No. Every nurse is an employee of the partner hospital named on your booking. The hospital chooses and assigns the nurse and is responsible for the care. Nurcy handles booking, payment, updates and support."),
        ("Where is Nurcy available?", "In Bengaluru. We're adding partner hospitals across the city, and the app shows every hospital you can book, with its price, before you choose."),
        ("Who runs Nurcy?", f"Nurcy is operated by {CO['legal_name']}, a company registered in Bengaluru. Our registered details are at the bottom of every page."),
    ]),
    ("app", "The app", [
        ("How do I get the Nurcy app?", "Download Nurcy from Google Play on Android or the App Store on iPhone. Use the buttons on our Download page; they take you straight to the right store."),
        ("Is the app free?", "Yes. The app is free to download and use. You pay only for the visits you book."),
        ("How do I sign in?", "With your mobile number. We send a one-time code by SMS, so there's no password to remember."),
        ("Which phones does it work on?", "Android phones and iPhones. The app is built to work well on everyday phones and slower mobile networks."),
    ]),
    ("booking", "Booking a visit", [
        ("Which services can I book?", "Injection administration (for an injection a doctor has prescribed), wound dressing, and a vitals check (blood pressure, pulse, temperature, oxygen and blood sugar). The Services page lists exactly what is and isn't included."),
        ("How do I book?", "In the app, add the patient's details, choose a service, pick a partner hospital and a 2-hour arrival window, check the price, and pay. The hospital then accepts the booking and assigns one of its nurses."),
        ("How soon can a nurse come?", "You can book from 2 hours ahead up to 30 days ahead. Arrival windows run from 8 am to 8 pm, in 2-hour slots."),
        ("Do I need a prescription?", "For injections, yes. Upload a photo of the prescription when you book, and keep the medicine ready: the nurse checks the prescription and the medicine label before giving it. Wound dressing and vitals checks don't need one."),
        ("Can I choose a particular nurse?", "No. The hospital assigns one of its own nurses. Before the visit you see the nurse's name and registration number in the app."),
        ("Can I book for my parents or someone else?", "Yes. Add each person as a patient in your account and choose them when you book, wherever they live in Bengaluru."),
        ("What if the hospital doesn't accept my booking?", "If the hospital declines or doesn't respond in time, the booking is cancelled and you get a full refund automatically. You can then book with another hospital."),
    ]),
    ("pricing", "Prices and payment", [
        ("How much does a visit cost?", "You pay the hospital's own published charge for the service, with no markup, plus Nurcy's platform fee as a separate line. The app shows both, and the total, before you pay. There are no hidden charges."),
        ("Why do prices differ between hospitals?", "Each hospital sets its own charges and publishes them, as Karnataka law requires. Nurcy shows each hospital's charge exactly as published, so you can compare before choosing."),
        ("How do I pay?", "Online in the app when you book, through our regulated payment partner. Nurses never collect cash or ask for extra payment. If anyone does, please tell us."),
        ("Will I get a receipt?", "Yes. Every booking has a receipt in the app, naming the hospital that provided the visit and showing the hospital's charge and Nurcy's fee separately."),
    ]),
    ("cancellations", "Cancellations and refunds", [
        ("Can I cancel a booking?", "Yes. Cancel from My bookings in the app at any time until the nurse is on the way, and you get a full refund. There is no cancellation charge."),
        ("When will I get my refund?", "We start the refund within 1 working day. It goes back to the way you paid, and your bank or UPI app usually shows it within 5 to 7 working days."),
        ("What if the nurse doesn't arrive?", "Raise a complaint in the app or on our complaint page. Once we confirm with the hospital, we cancel the booking and refund you in full."),
        ("I used a promo code. What is refunded?", "The amount you actually paid. The discount itself isn't paid out as cash."),
    ]),
    ("safety", "Safety and privacy", [
        ("How do you check partner hospitals?", "Before a hospital can take bookings, we check its KPME registration, its published schedule of charges, its bio-medical waste authorisation, its insurance, and its declaration that every nurse it sends is on its own payroll."),
        ("Does Nurcy give medical advice?", "No. Nurcy doesn't diagnose, recommend treatment or interpret prescriptions. For medical advice, speak to your doctor."),
        ("Is Nurcy for emergencies?", "No. In an emergency, call 112, or 108 for an ambulance, straight away."),
        ("How is my data protected?", "Your data is stored in India and shared only with the hospital you book, for that visit. Every time someone opens patient information it is logged. You can see, correct or delete your data, and withdraw consent, at any time."),
    ]),
    ("help", "Complaints and help", [
        ("How do I raise a complaint?", "Use Help & complaints in the app, the complaint form on this website, or email our Grievance Officer. You get a complaint reference straight away."),
        ("How quickly will you respond?", "We acknowledge every complaint within 24 hours and aim to resolve it within 15 days, and never later than one month."),
        ("What happens to a complaint about the care?", "The hospital is responsible for the care, so we send clinical complaints to the hospital the same day. Nurcy keeps ownership of your complaint, follows up, and replies to you until it is closed."),
    ]),
]
FAQ_INDEX = {q: a for _, _, items in FAQ for q, a in items}


def faq_list(items):
    out = ['<div class="faq">']
    for q, a in items:
        out.append(f'<details><summary>{e(q)}<span class="pm" aria-hidden="true"></span></summary><p>{e(a)}</p></details>')
    out.append("</div>")
    return "".join(out)


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
def head(title, desc, path):
    url = C["site_url"] + path
    return f"""<!doctype html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#F7F4EE">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/assets/fonts/manrope-normal-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/fraunces-normal-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v={BUILD_ID}">
<script>document.documentElement.classList.add("js")</script>
<meta property="og:type" content="website">
<meta property="og:site_name" content="Nurcy">
<meta property="og:locale" content="en_IN">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{C['site_url']}/og.png">
<meta name="twitter:card" content="summary_large_image">
<script src="/assets/site.js?v={BUILD_ID}" defer></script>
</head>"""


def header(path):
    links = "".join(
        f'<a href="{h}"{" aria-current=\"page\"" if path.startswith(h) else ""}>{label}</a>' for h, label in NAV
    )
    rows = NAV + [("/about/", "About us"), ("/contact/", "Contact"), ("/complaint/", "Raise a complaint")]
    mobile = "".join(f'<a class="row" href="{h}">{label}<span>{n+1:02d}</span></a>' for n, (h, label) in enumerate(rows))
    return f"""
<a class="skip" href="#main">Skip to content</a>
<div class="emergency" role="note">{icon("phone")} Not for medical emergencies. Call <a href="tel:112">112</a> or <a href="tel:108">108</a></div>
<header class="site-header">
  <div class="bar">
    {logo()}
    <nav class="nav" aria-label="Main">{links}</nav>
    <div class="header-cta">
      <a class="btn btn-sm btn-ink" href="/download/">{GET_LABEL}</a>
      <button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu" data-menu>
        <span class="open">{icon("menu")}</span><span class="close">{icon("x")}</span><span class="sr-only">Menu</span>
      </button>
    </div>
  </div>
</header>
<div class="mobile-menu" id="menu"><nav aria-label="Menu">{mobile}</nav>{store_buttons()}</div>"""


def footer():
    cols = "".join(
        f'<div><p>{title}</p><ul>' + "".join(f'<li><a href="{h}">{label}</a></li>' for h, label in links) + "</ul></div>"
        for title, links in FOOTER
    )
    short = {"terms_of_use": "Terms", "privacy_policy": "Privacy", "cancellation_refund_policy": "Refunds", "grievance_policy": "Grievances"}
    legal = "".join(f'<a href="/legal/{k}/">{short[k]}</a>' for k, _ in LEGAL)
    go = " · ".join(x for x in [e(G["name"]), f'<a href="mailto:{G["email"]}">{G["email"]}</a>', e(G["phone"])] if x)
    return f"""
<footer class="site-footer">
  <div class="wrap">
    <div class="foot-top">
      <div>
        {logo(True)}
        <p class="serif" style="margin-top:2rem">Care at home, booked <em>with care.</em></p>
        {store_buttons()}
      </div>
      <nav class="foot-cols" aria-label="Footer">{cols}</nav>
    </div>
    <div class="foot-mid">
      <div><span class="label">Grievance Officer</span><p>{go}</p><p class="tiny" style="opacity:.6;margin-top:.25rem">{G['hours']}</p></div>
      <div><span class="label">Emergency</span><p>Nurcy is not for emergencies. Call <a href="tel:112">112</a>, or <a href="tel:108">108</a> for an ambulance.</p></div>
      <div><span class="label">How Nurcy works</span><p>Booked through Nurcy. Care provided by KPME-registered partner hospitals through their own nurses.</p></div>
    </div>
    <div class="foot-base">
      <p>© {YEAR} {CO['legal_name']} · CIN {CO['cin']}</p>
      <nav aria-label="Legal">{legal}</nav>
    </div>
    <svg class="wordmark" viewBox="322 70 552 192" aria-hidden="true"><path d="{WORD_PATH}" fill="currentColor"/></svg>
  </div>
</footer>"""


def page(path, title, desc, body, body_cls="", extra_head=""):
    h = head(title, desc, path)
    if extra_head:
        h = h.replace("</head>", extra_head + "\n</head>")
    cls = f' class="{body_cls}"' if body_cls else ""
    return f"{h}\n<body{cls}>{header(path)}\n<main id=\"main\">{body}</main>{footer()}\n</body>\n</html>\n"


def page_head(label, title, lead="", dark=False, extra=""):
    lp = f'<p class="lead">{lead}</p>' if lead else ""
    return f"""<section class="page-head{' dark on-dark' if dark else ''}"><div class="wrap">
<span class="label rise-now">{label}</span>
<div class="row"><h1 class="rise-now d1">{title}</h1><div class="rise-now d2">{lp}{extra}</div></div>
</div></section>"""


def sec_head(label, title, lead="", split=True):
    lp = f'<p class="lead">{lead}</p>' if lead else ""
    return f'<div class="sec-head{" split" if split and lead else ""} rise"><div><span class="label teal" style="display:block;margin-bottom:1rem">{label}</span><h2>{title}</h2></div>{lp}</div>'


def ticker(items):
    spans = "".join(f"<span>{e(x)}</span>" for x in items)
    return f'<div class="ticker" aria-hidden="true"><div class="ticker-track">{spans}{spans}</div></div>'


def cta(title="Care at home, <em>a few taps away.</em>", lead="Download Nurcy, book a visit from a registered hospital, and cancel for free until the nurse sets off."):
    return f"""<section class="section sand"><div class="wrap cta rise">
<span class="label">The Nurcy app</span><h2>{title}</h2><p class="lead">{lead}</p>{store_buttons()}
</div></section>"""


def phone_mock():
    return f"""<div class="phone" role="img" aria-label="The Nurcy app during a visit: nurse on the way, with an itemised receipt">
  <div class="screen">
    <div class="island"></div>
    <div class="appbar">{logo_svg(cls="mini")}<span>NC-1042</span></div>
    <div class="status"><small>Live · Wound dressing</small><b>Nurse on the way</b><span>Arriving 4:20 to 4:35 pm</span><div class="bar2"><i></i></div></div>
    <div class="who"><span class="avatar">A</span><span><b>Asha K.</b><small>Reg. KNC 00000 · Sample Hospital</small></span></div>
    <ol>
      <li><span class="tick">{icon("check")}</span> Booked and paid</li>
      <li><span class="tick">{icon("check")}</span> Accepted by the hospital</li>
      <li><span class="tick">{icon("check")}</span> Nurse assigned</li>
      <li><span class="now"></span> <b>On the way</b></li>
      <li class="next"><span class="todo"></span> Visit started</li>
      <li class="next"><span class="todo"></span> Visit completed</li>
    </ol>
    <div class="receipt">
      <div><span>Hospital charge</span><b>Published rate</b></div>
      <div><span>Nurcy fee</span><b>Separate line</b></div>
      <div><span>Provided by</span><b>Sample Hospital</b></div>
    </div>
  </div>
</div>"""


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def home():
    roles = [
        ("01", "You", "Choose the service, the hospital and a 2-hour window in the app. Pay once, online, with every charge shown upfront."),
        ("02", "Nurcy", "Takes the booking and payment, sends live updates, keeps your receipt, and handles cancellations, refunds and complaints."),
        ("03", "The partner hospital", "A KPME-registered hospital accepts the booking, assigns one of its own nurses and is responsible for the care."),
    ]
    roles_html = "".join(f'<div class="rise d{i}"><span class="num">{n}</span><h3>{t}</h3><p>{b}</p></div>' for i, (n, t, b) in enumerate(roles))
    svc_html = "".join(
        f"""<article class="rise d{i}"><div class="meta"><span class="label teal">{i+1:02d}</span><span class="label">About {s['mins']} min</span></div>
<h3 class="h3">{s['name']}</h3><p class="desc">{s['desc']}</p>
<ul class="dash-list">{''.join(f'<li>{x}</li>' for x in s['inc'])}</ul>
<div class="foot"><a class="more" href="/services/#{s['id']}">What's included {icon('arrow')}</a></div></article>"""
        for i, s in enumerate(SERVICES)
    )
    steps = [
        ("Choose a service", "Injection, wound dressing or a vitals check, for yourself or someone you care for."),
        ("Pick a hospital and a time", "Compare each partner hospital's published charge, then choose a 2-hour window from 8 am to 8 pm."),
        ("Follow the visit", "See who's coming and their registration number, then each step from on the way to completed."),
        ("Get your receipt", "Itemised, naming the hospital that provided the care. Something wrong? Raise it in the app."),
    ]
    steps_html = "".join(f'<li><span class="n">{n+1:02d}</span><h3>{t}</h3><p>{b}</p></li>' for n, (t, b) in enumerate(steps))
    trust = [
        ("Verified hospitals", "KPME registration, published charges, waste authorisation and insurance, checked before a hospital goes live."),
        ("Know your nurse", "The nurse's name and registration number are in the app before the visit."),
        ("No markup", "The hospital's published charge, exactly. Nurcy's fee is always a separate line."),
        ("Private by design", "Data stored in India, shared only with the hospital you book. Every access is logged."),
        ("A record of every visit", "The nurse records what was done before a visit can be marked complete."),
        ("Free cancellation", "Cancel until the nurse sets off and get a full refund. No cancellation charges."),
    ]
    trust_html = "".join(f'<div class="rise d{i % 2}"><span class="num">{n+1:02d}</span><h3>{t}</h3><p>{b}</p></div>' for i, (n, (t, b)) in enumerate(enumerate(trust)))
    home_faq = [(q, FAQ_INDEX[q]) for q in ["Does Nurcy employ the nurses?", "How much does a visit cost?", "Can I cancel a booking?", "How do I get the Nurcy app?", "Is Nurcy for emergencies?"]]

    body = f"""
<section class="hero on-dark">
  <div class="hero-frame">
    <img src="/assets/img/nurse-home.jpg" width="1536" height="1024" alt="Illustration: a nurse in a blue uniform checks an older woman's blood pressure at her bedside." fetchpriority="high">
    <div class="hero-body">
      <span class="label rise-now"><span class="dot"></span>Home nursing · {C['city']}</span>
      <h1 class="rise-now d1">Hospital nurses, <em>at your home.</em></h1>
      <p class="lead rise-now d2">Book a nurse from a registered {C['city']} hospital for injections, dressings and check-ups at home. See the price upfront and follow the visit live.</p>
      <div class="rise-now d3">{store_buttons()}</div>
    </div>
    <div class="hero-facts rise-now d3">
      <div><b>KPME</b><span>registered partner hospitals</span></div>
      <div><b>8 am – 8 pm</b><span>2-hour arrival windows</span></div>
      <div><b>No markup</b><span>on the hospital's charge</span></div>
      <div><b>₹0</b><span>to cancel before the nurse sets off</span></div>
    </div>
  </div>
</section>

{ticker(["KPME-registered hospitals", "The hospital's own nurses", "Prices shown before you pay", "Free cancellation", "Live visit updates", "Data stored in India", "Itemised receipts", "Complaints answered in 24 hours"])}

<section class="section"><div class="wrap">
  <span class="label teal rise" style="display:block;margin-bottom:2rem">How Nurcy is different</span>
  <p class="statement rise">Nurcy doesn't employ nurses. <span class="dim">Every visit you book is provided by a</span> registered partner hospital, <span class="dim">through a nurse on its own staff, under its own clinical responsibility.</span> <em>You always know who's responsible.</em></p>
  <div class="ruled c3" style="margin-top:clamp(3rem,6vw,5rem)">{roles_html}</div>
</div></section>

<section class="section flush-top"><div class="wrap">
  {sec_head("Services", "Three services, <em>clearly defined.</em>", "Every visit lists exactly what's included and what isn't, so there are no surprises at the door.")}
  <div class="columns">{svc_html}</div>
</div></section>

<section class="section sand"><div class="wrap cols-2 center">
  <div class="stage rise" style="background:var(--paper)">
    {phone_mock()}
    <div class="note-chip a">{icon("shield")}<span><b>KPME-registered</b>partner hospital</span></div>
    <div class="note-chip b">{icon("receipt")}<span><b>Itemised receipt</b>no hidden charges</span></div>
  </div>
  <div>
    {sec_head("How it works", "From booking <em>to your door.</em>", split=False)}
    <ol class="steps rise">{steps_html}</ol>
    <div class="actions" style="margin-top:2rem"><a class="more" href="/how-it-works/">The full journey {icon("arrow")}</a></div>
  </div>
</div></section>

<section class="section"><div class="wrap">
  {sec_head("Who it's for", "For the people <em>you care for.</em>", "Book for yourself, a parent across the city, or anyone in your family, from one account.")}
  <div class="photos">
    <a class="photo rise" href="/services/"><img src="/assets/img/family.jpg" width="1000" height="667" loading="lazy" alt="An older woman smiles at a baby lying on a bed."><span class="ai-tag">Illustrative photo</span>
      <div class="cap"><span class="label">Families</span><p class="h3">Care that fits around your home.</p><p>Injections, dressings and checks without the trip, the queue or the wait.</p></div></a>
    <a class="photo rise d1" href="/how-it-works/"><img src="/assets/img/elder.jpg" width="1000" height="1333" loading="lazy" alt="Portrait of an older woman resting her head on her hand."><span class="ai-tag">Illustrative photo</span>
      <div class="cap"><span class="label">Parents</span><p class="h3">Book for them, from anywhere.</p><p>Add a parent as a patient and follow every visit from your phone.</p></div></a>
  </div>
</div></section>

<section class="section dark on-dark"><div class="wrap cols-2 wide-right">
  <div class="sticky">
    <span class="label" style="display:block;margin-bottom:1rem">Trust and safety</span>
    <h2 class="rise">Care you can <em>check.</em></h2>
    <p class="lead rise" style="margin-top:1.5rem">We can't be in your home. So we make sure the hospital that is meets the rules, that you know who's coming, and that there's a record of everything.</p>
    <div class="actions" style="margin-top:2rem"><a class="more" href="/safety/">How we keep visits safe {icon("arrow")}</a></div>
  </div>
  <div class="ruled c2">{trust_html}</div>
</div></section>

<section class="section"><div class="wrap cols-2">
  <div class="sticky">
    <span class="label teal" style="display:block;margin-bottom:1rem">Questions</span>
    <h2 class="rise">Good to <em>know.</em></h2>
    <div class="actions" style="margin-top:2rem"><a class="more" href="/faq/">All questions {icon("arrow")}</a><a class="more" href="/complaint/">Raise a complaint {icon("arrow")}</a></div>
  </div>
  <div class="rise">{faq_list(home_faq)}</div>
</div></section>

<section class="section flush-top"><div class="wrap split-panels">
  <div class="panel ink on-dark rise"><span class="label">For hospitals</span><p class="h3">Bring your nursing care home.</p><p class="muted">Reach families across {C['city']} with your own nurses, at your own published charges. We handle booking, payment and support.</p><div class="actions"><a class="more" href="/hospitals/">Partner with Nurcy {icon("arrow")}</a></div></div>
  <div class="panel raised rise d1"><span class="label">Help</span><p class="h3">Something not right? Tell us.</p><p class="muted">We acknowledge every complaint within 24 hours and follow it up until it's closed, including with the hospital.</p><div class="actions"><a class="more" href="/complaint/">Raise a complaint {icon("arrow")}</a><a class="more" href="/contact/">Contact us {icon("arrow")}</a></div></div>
</div></section>

{cta()}
<div class="sticky-get" data-sticky><a class="btn btn-ink" href="/download/">{GET_LABEL} {ARROW}</a></div>
"""
    org = {
        "@context": "https://schema.org", "@type": "Organization", "name": "Nurcy", "url": C["site_url"],
        "logo": C["site_url"] + "/apple-touch-icon.png", "legalName": CO["legal_name"],
        "address": {"@type": "PostalAddress", "streetAddress": CO["registered_office"], "addressLocality": "Bengaluru", "addressRegion": "Karnataka", "postalCode": "560045", "addressCountry": "IN"},
        "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "email": G["email"], "areaServed": "IN"},
    }
    return page("/", "Nurcy · Hospital nurses at your home in Bengaluru",
                "Book injections, wound dressings and vitals checks at home in Bengaluru, provided by KPME-registered partner hospitals through their own nurses. Get the Nurcy app.",
                body, body_cls="has-sticky", extra_head=f'<script type="application/ld+json">{json.dumps(org)}</script>')


def services():
    rows = []
    for i, s in enumerate(SERVICES):
        rx = '<p class="small" style="margin-top:1.25rem;color:var(--teal)">Needs a doctor\'s prescription. Upload it in the app and keep the medicine ready.</p>' if s["rx"] else ""
        rows.append(f"""<article id="{s['id']}" class="cols-2 wide-right rise" style="padding-block:clamp(2.5rem,5vw,4rem);border-top:1px solid var(--rule-strong);scroll-margin-top:7rem">
  <div><span class="label teal">{i+1:02d} · About {s['mins']} minutes</span><h2 style="margin-top:1rem;font-size:clamp(2rem,3.6vw,3rem)">{s['name']}</h2><p class="lead" style="margin-top:1rem">{s['desc']}</p>{rx}</div>
  <div class="ruled c2" style="align-self:end">
    <div><span class="label">Included</span><ul class="dash-list">{''.join(f'<li>{x}</li>' for x in s['inc'])}</ul></div>
    <div><span class="label">Not included</span><ul class="dash-list off">{''.join(f'<li>{x}</li>' for x in s['exc'])}</ul></div>
  </div>
</article>""")
    prices = [
        ("The hospital's charge", "Each partner hospital publishes its own charges, as Karnataka law requires. We show them exactly as published, with no markup."),
        ("Nurcy's platform fee", "Our fee for booking, payment, updates and support is always a separate line, with any GST on it, shown before you pay."),
        ("Nothing else", "No cancellation charges, and no cash to the nurse. If anyone asks you for extra money, please tell us."),
    ]
    p_html = "".join(f'<div class="rise d{i}"><span class="num">{i+1:02d}</span><h3>{t}</h3><p>{b}</p></div>' for i, (t, b) in enumerate(prices))
    body = (
        page_head("Services", "Nursing care at home, <em>clearly defined.</em>", "Every service is provided by a registered partner hospital through its own nurse. Here is exactly what each visit includes, and what it doesn't.")
        + f'<section class="section" style="padding-top:clamp(2rem,4vw,3rem)"><div class="wrap">{"".join(rows)}</div></section>'
        + f'<section class="section sand"><div class="wrap">{sec_head("About prices", "What you pay, <em>and why.</em>", "You see every line before you pay. Prices differ between hospitals because each sets its own charges.")}<div class="ruled c3">{p_html}</div>'
        + '<p class="small muted" style="margin-top:2rem">Nurcy doesn\'t recommend services or give medical advice. If you\'re unsure which care is right, please ask your doctor.</p></div></section>'
        + cta()
    )
    return page("/services/", "Services · Nurcy", "Injections, wound dressing and vitals checks at home in Bengaluru, provided by registered partner hospitals. See what's included.", body)


def how():
    journey = [
        ("Before the visit", [
            ("Download the Nurcy app", "Free on Google Play and the App Store. Sign in with your mobile number and a one-time code."),
            ("Add the patient", "Yourself, a parent or anyone you care for, with the address the nurse should visit."),
            ("Choose the service and hospital", "See each partner hospital's name, KPME registration and published charge, and pick one."),
            ("Pick a date and arrival window", "2-hour windows from 8 am to 8 pm, from 2 hours ahead up to 30 days ahead."),
            ("Review and pay", "Check the hospital's charge and Nurcy's fee, confirm you understand the hospital provides the care, then pay online."),
        ]),
        ("On the day", [
            ("The hospital assigns a nurse", "You see the nurse's name and registration number in the app before the visit."),
            ("Follow each step", "On the way, started, completed. Updates appear as the nurse marks them."),
            ("The visit is recorded", "The nurse records what was done before the visit can be marked complete."),
        ]),
        ("After the visit", [
            ("Get your receipt", "It names the hospital that provided the care and itemises every charge."),
            ("Tell us if anything went wrong", "Raise a complaint in the app or on this website. We acknowledge it within 24 hours."),
        ]),
    ]
    n = 0
    phases = []
    for title, steps in journey:
        lis = ""
        for t, b in steps:
            n += 1
            lis += f'<li><span class="n">{n:02d}</span><h3>{t}</h3><p>{b}</p></li>'
        phases.append(f'<div class="rise" style="margin-bottom:3rem"><span class="label teal" style="display:block;margin-bottom:1rem">{title}</span><ol class="steps">{lis}</ol></div>')
    nurcy = ["Shows hospitals, prices and available times", "Takes your booking and payment", "Sends updates and keeps your receipt", "Handles cancellations, refunds and complaints", "Checks partner hospitals before they go live"]
    hosp = ["Accepts or declines the booking", "Chooses and assigns one of its own nurses", "Provides the care and is clinically responsible for it", "Supervises its nurses", "Investigates complaints about care"]
    body = (
        page_head("How it works", "From booking to receipt, <em>nothing hidden.</em>", "A typical booking takes a few minutes in the Nurcy app. Here is every step, including what the hospital does and what Nurcy does.")
        + f"""<section class="section"><div class="wrap cols-2 wide-right">
<div class="sticky"><div class="stage">{phone_mock()}</div></div>
<div>{''.join(phases)}</div></div></section>
<section class="section dark on-dark"><div class="wrap">{sec_head("Who does what", "Clear roles, <em>so you know who to ask.</em>")}
<div class="ruled c2"><div><span class="num">Nurcy</span><p class="h3" style="color:var(--paper)">The booking</p><ul class="dash-list" style="color:var(--paper)">{''.join(f'<li style="color:rgb(247 244 238 / .78)">{x}</li>' for x in nurcy)}</ul></div>
<div><span class="num">Partner hospital</span><p class="h3" style="color:var(--paper)">The care</p><ul class="dash-list">{''.join(f'<li style="color:rgb(247 244 238 / .78)">{x}</li>' for x in hosp)}</ul></div></div></div></section>
<section class="section"><div class="wrap narrow rise" style="text-align:center"><span class="label teal">Changed your mind?</span><h2 style="margin-top:1rem">Cancel for free, <em>any time</em> before the nurse sets off.</h2>
<p class="lead" style="margin:1.25rem auto 0">If the hospital declines or cancels, you're refunded automatically. Refunds start within 1 working day.</p>
<div class="actions" style="justify-content:center;margin-top:2rem"><a class="more" href="/legal/cancellation_refund_policy/">Read the refund policy {icon("arrow")}</a></div></div></section>"""
        + cta()
    )
    return page("/how-it-works/", "How it works · Nurcy", "From booking to receipt: how a home nursing visit booked through the Nurcy app works, step by step.", body)


def safety():
    checks = [
        ("KPME registration", "A valid registration under the Karnataka Private Medical Establishments Act, 2007."),
        ("Published charges", "The hospital's notified schedule of charges. We list its prices exactly as published."),
        ("Bio-medical waste authorisation", "So used needles and dressings are disposed of safely."),
        ("Insurance", "Cover for the care its staff provide."),
        ("Its own nurses", "A declaration that every nurse it sends is on its own payroll and under its supervision."),
        ("Expiry tracking", "We record when each document expires and ask for renewals before it lapses."),
    ]
    during = [
        ("You know who's coming", "The nurse's name and registration number are in the app before the visit."),
        ("Every step is visible", "The nurse marks on the way, started and completed, and you see each update."),
        ("A visit record", "The nurse records what was done before the visit can be completed. Nurcy stores it but never reads or interprets it."),
        ("No cash, no extras", "Everything is paid online at booking. Nurses never collect cash or sell medicines or products."),
    ]
    data = ["Stored in India, on servers in Mumbai.", "Shared only with the hospital you book, and only for that visit.", "Every time someone opens patient information, it is logged with who, when and why.", "Nurcy staff can't read the clinical visit record.", "You can see, correct or delete your data, and withdraw consent, at any time."]
    limits = ["We don't diagnose, give medical advice or recommend treatment.", "We don't interpret prescriptions or test readings.", "We don't sell medicines, devices or consumables.", "We don't choose, employ or instruct nurses. Only the hospital does.", "We don't publish patient reviews or stories."]
    body = (
        page_head("Trust and safety", "Care you can <em>check.</em>", "We can't be in your home, but we can make sure the hospital that is meets the rules, that you know who's coming, and that there's a record of everything.", dark=True)
        + f'<section class="section"><div class="wrap">{sec_head("Before a hospital goes live", "What we <em>check.</em>", "A hospital can’t take a single booking until we’ve checked these documents.")}<div class="ruled c3">'
        + "".join(f'<div class="rise d{i % 3}"><span class="num">{i+1:02d}</span><h3>{t}</h3><p>{b}</p></div>' for i, (t, b) in enumerate(checks))
        + "</div></div></section>"
        + f'<section class="section sand"><div class="wrap">{sec_head("During the visit", "Visible from <em>start to finish.</em>")}<div class="ruled c2">'
        + "".join(f'<div class="rise d{i % 2}"><span class="num">{i+1:02d}</span><h3>{t}</h3><p>{b}</p></div>' for i, (t, b) in enumerate(during))
        + "</div></div></section>"
        + f"""<section class="section"><div class="wrap cols-2">
<div class="rise"><span class="label teal">Your data</span><h2 style="margin-top:1rem">Private <em>by design.</em></h2><ul class="dash-list" style="margin-top:2rem;font-size:1rem">{''.join(f'<li>{x}</li>' for x in data)}</ul><div class="actions" style="margin-top:2rem"><a class="more" href="/legal/privacy_policy/">Privacy policy {icon("arrow")}</a></div></div>
<div class="rise d1"><span class="label teal">What we don't do</span><h2 style="margin-top:1rem">Clear <em>limits.</em></h2><ul class="dash-list" style="margin-top:2rem;font-size:1rem">{''.join(f'<li>{x}</li>' for x in limits)}</ul></div>
</div></section>
<section class="section flush-top"><div class="wrap split-panels">
<div class="panel rise" style="background:rgb(180 35 24 / .07)"><span class="label" style="color:var(--alert)">In an emergency</span><p class="h3">Nurcy is not an emergency service.</p><p class="muted">If someone is seriously unwell, call straight away.</p><div class="actions"><a class="btn" style="background:var(--alert);color:#fff" href="tel:112">Call 112</a><a class="btn btn-line" href="tel:108">Ambulance 108</a></div></div>
<div class="panel ink on-dark rise d1"><span class="label">Report a concern</span><p class="h3">Something worried you?</p><p class="muted">Tell us about anything during or after a visit. Safety concerns go to the hospital straight away.</p><div class="actions"><a class="btn btn-paper" href="/complaint/">Raise a concern {ARROW}</a></div></div>
</div></section>"""
        + cta()
    )
    return page("/safety/", "Trust and safety · Nurcy", "How Nurcy checks partner hospitals, protects your data and handles concerns.", body)


def hospitals():
    portal = C["portal_url"]
    benefits = [
        ("New families, no marketing spend", f"Families across {C['city']} find and book your home visits in the Nurcy app."),
        ("Your charges, unchanged", "Families see your notified charge exactly. Nurcy's fee is a separate line."),
        ("Paid bookings only", "Every request you receive is already paid. Cancellations and refunds are handled for you."),
        ("Simple tools", "A hospital dashboard to accept, assign and track; a nurse login to update each visit."),
        ("You stay in charge of care", "Your nurses stay your employees under your clinical supervision. We never choose or instruct nurses."),
        ("We handle support", "Payments, refunds, receipts and first-line complaints are handled by Nurcy."),
    ]
    steps = [
        ("Apply", "Create your hospital's account with your KPME registration details. It takes about 5 minutes."),
        ("Upload documents", "KPME certificate, notified schedule of charges, bio-medical waste authorisation, insurance and nurse payroll declaration."),
        ("Get verified", "We check your documents and enter your prices exactly as notified. No markup."),
        ("Add your nurses", "Add your nurses and give each one a login. Only your nurses visit your patients."),
        ("Receive bookings", "Families book and pay in the app. You accept, assign a nurse, and the nurse updates the visit."),
    ]
    faq = [
        ("Which hospitals can join?", "Hospitals in Bengaluru registered under the KPME Act, with a notified schedule of charges and nurses on their own payroll."),
        ("Who decides the price?", "You do. We show your notified charge exactly as published. Nurcy's platform fee is shown separately to the family."),
        ("How do we get paid?", "Families pay online when they book, so every request you receive is already paid. How and when your charges are settled to you is set out in your partner agreement."),
        ("Can Nurcy assign or replace our nurse?", "No. Only your hospital assigns nurses. Nurcy never selects, employs, rates or supervises nurses."),
        ("What about complaints about care?", "Clinical complaints are sent to your hospital the same day for investigation. Nurcy keeps the family informed and follows up until the complaint is closed."),
    ]
    body = (
        page_head("For hospitals", "Bring your nursing care <em>home.</em>", f"Families in {C['city']} book home nursing visits through Nurcy. Your hospital provides them with your own nurses, at your own notified charges.", dark=True,
                  extra=f'<div class="actions"><a class="btn btn-paper" href="{portal}/partner/signup">Apply to join {ARROW}</a><a class="more" href="{portal}/partner/login">Hospital sign-in {icon("arrow")}</a></div>')
        + f'<section class="section"><div class="wrap">{sec_head("Why partner with Nurcy", "Home visits, <em>without building the technology.</em>")}<div class="ruled c3">'
        + "".join(f'<div class="rise d{i % 3}"><span class="num">{i+1:02d}</span><h3>{t}</h3><p>{b}</p></div>' for i, (t, b) in enumerate(benefits))
        + "</div></div></section>"
        + f"""<section class="section sand"><div class="wrap cols-2">
<div class="sticky">{sec_head("Getting started", "Live in <em>five steps.</em>", split=False)}<p class="lead">Most hospitals are ready to take bookings once their documents are checked.</p></div>
<ol class="steps rise">{''.join(f'<li><span class="n">{i+1:02d}</span><h3>{t}</h3><p>{b}</p></li>' for i, (t, b) in enumerate(steps))}</ol>
</div></section>
<section class="section"><div class="wrap cols-2">
<div><span class="label teal">Questions</span><h2 style="margin:1rem 0 2rem">Hospital <em>FAQs.</em></h2>{faq_list(faq)}
<p class="muted small" style="margin-top:2rem">Are you a nurse? Your hospital creates your login. <a class="text-link" href="{portal}/nurse/login">Nurse sign-in</a></p></div>
<div id="enquiry" class="panel raised" style="scroll-margin-top:7rem"><span class="label">Partnerships</span><p class="h3" style="margin:.75rem 0 .5rem">Talk to our team</p><p class="muted" style="margin-bottom:2rem">Not ready to apply? Leave your details and we'll get in touch.</p>{form("partner")}</div>
</div></section>"""
    )
    return page("/hospitals/", "Nurcy for hospitals", "Offer home nursing visits to families across Bengaluru with your own nurses, at your own published charges.", body)


def faq_page():
    groups = "".join(
        f'<section class="faq-group" data-group="{gid}" aria-labelledby="g-{gid}"><span class="label teal" id="g-{gid}">{title}</span>{faq_list(items)}</section>'
        for gid, title, items in FAQ
    )
    topics = '<button type="button" aria-pressed="true" data-topic="">All topics</button>' + "".join(
        f'<button type="button" aria-pressed="false" data-topic="{gid}">{title}</button>' for gid, title, _ in FAQ
    )
    ld = {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for _, _, items in FAQ for q, a in items],
    }
    body = (
        page_head("Help centre", "Questions, <em>answered.</em>", "Everything about the app, booking, prices, cancellations, safety and complaints. Can't find your answer? We're here to help.")
        + f"""<section class="section" style="padding-top:clamp(2.5rem,5vw,4rem)"><div class="wrap faq-layout" data-faq>
<div class="faq-side"><label class="sr-only" for="faq-q">Search questions</label><div class="search">{icon("search")}<input id="faq-q" type="search" placeholder="Search, e.g. refund" autocomplete="off"></div>
<nav class="topics" aria-label="Topics">{topics}</nav></div>
<div aria-live="polite">{groups}<p class="empty" data-empty>No questions match your search. Try another word, or <a class="text-link" href="/contact/">send us your question</a>.</p></div>
</div></section>
<section class="section flush-top"><div class="wrap split-panels">
<div class="panel raised"><span class="label">Still have a question?</span><p class="h3">Send us a message.</p><p class="muted">The Nurcy team usually replies within one working day.</p><div class="actions"><a class="more" href="/contact/">Contact us {icon("arrow")}</a></div></div>
<div class="panel ink on-dark"><span class="label">Something went wrong?</span><p class="h3">Raise a complaint.</p><p class="muted">We acknowledge every complaint within 24 hours.</p><div class="actions"><a class="more" href="/complaint/">Complaint form {icon("arrow")}</a></div></div>
</div></section>"""
    )
    return page("/faq/", "FAQs · Nurcy", "Answers about the Nurcy app and booking home nursing in Bengaluru: services, prices, cancellations, refunds, safety and complaints.", body,
                extra_head=f'<script type="application/ld+json">{json.dumps(ld)}</script>')


# ---------------------------------------------------------------------------
# Forms (posted to api/send.js on Vercel, or send.php on Hostinger)
# ---------------------------------------------------------------------------
COMPLAINT_CATEGORIES = [
    ("booking", "A booking or cancellation"), ("payment", "A payment or receipt"), ("refund", "A refund"),
    ("conduct", "Conduct of a nurse or hospital staff"), ("clinical", "The care given during a visit"),
    ("safety", "A safety concern during or after a visit"), ("privacy", "My personal data or privacy"),
    ("app", "The app or website"), ("other", "Something else"),
]
CONTACT_TOPICS = [
    ("question", "A question about Nurcy"), ("app_help", "Help with the app"), ("feedback", "Feedback or a suggestion"),
    ("media", "Press or media"), ("careers", "Working with Nurcy"), ("other", "Something else"),
]
SUCCESS = {
    "complaint": ("Your complaint is registered.", "We'll acknowledge it within 24 hours and aim to resolve it within 15 days. Keep this reference to follow up."),
    "contact": ("Message sent.", "Thank you. Someone from the Nurcy team will usually reply within one working day."),
    "partner": ("Thanks for your interest.", "Our partnerships team will get in touch within two working days."),
}


def field(name, label, inp, optional=False, hint=""):
    opt = ' <span class="opt">(optional)</span>' if optional else ""
    h = f'<p class="hint">{hint}</p>' if hint else ""
    return f'<div class="field"><label for="{name}">{label}{opt}</label>{inp}<p class="err" id="{name}-err"></p>{h}</div>'


def select(name, options):
    opts = '<option value="" disabled selected>Choose one</option>' + "".join(f'<option value="{v}">{e(t)}</option>' for v, t in options)
    return f'<select id="{name}" name="{name}" required aria-describedby="{name}-err">{opts}</select>'


def form(kind):
    action = "/api/send" if C["host"] == "vercel" else "/send.php"
    parts = [f'<form class="form" data-form="{kind}" novalidate action="{action}" method="post"><input type="hidden" name="kind" value="{kind}">']
    parts.append('<div class="hp" aria-hidden="true"><label for="website">Website</label><input id="website" name="website" tabindex="-1" autocomplete="off"></div>')
    if kind == "complaint":
        parts.append(field("category", "What is it about?", select("category", COMPLAINT_CATEGORIES)))
    if kind == "contact":
        parts.append(field("category", "Topic", select("category", CONTACT_TOPICS)))
    if kind == "partner":
        parts.append(field("organisation", "Hospital name", '<input id="organisation" name="organisation" autocomplete="organization" required maxlength="200">'))
    parts.append('<div class="two">')
    parts.append(field("name", "Your name and role" if kind == "partner" else "Your name", '<input id="name" name="name" autocomplete="name" required maxlength="120">'))
    parts.append(field("phone", "Mobile number", '<input id="phone" name="phone" type="tel" inputmode="numeric" autocomplete="tel-national" placeholder="10-digit number" maxlength="16">', optional=kind != "complaint"))
    parts.append("</div>")
    parts.append(field("email", "Email", '<input id="email" name="email" type="email" autocomplete="email" maxlength="200">', optional=True))
    if kind == "complaint":
        parts.append(field("booking", "Booking number", '<input id="booking" name="booking" placeholder="NC-1001" autocapitalize="characters" maxlength="30">', optional=True,
                           hint="Starts with NC-. You'll find it in My bookings in the app."))
    label = {"complaint": "What happened?", "partner": "Tell us about your hospital", "contact": "Your message"}[kind]
    hint = {"complaint": "Include the date, what went wrong and what you'd like us to do.", "partner": "Location, KPME registration, and how many nurses could do home visits.", "contact": "Please don't include medical details."}[kind]
    parts.append(field("message", label, f'<textarea id="message" name="message" rows="{6 if kind == "complaint" else 5}" maxlength="4000" required></textarea>', hint=hint))
    extra = " and, where needed, share them with the hospital involved to resolve this complaint" if kind == "complaint" else ""
    parts.append(f'<div><label class="consent"><input type="checkbox" name="consent" id="consent"><span>Nurcy may use these details to reply to me{extra}. See the <a href="/legal/privacy_policy/" class="text-link">privacy policy</a>.</span></label><p class="err" id="consent-err"></p></div>')
    parts.append('<p class="form-error" role="alert" data-error></p>')
    submit = {"complaint": "Submit complaint", "contact": "Send message", "partner": "Send enquiry"}[kind]
    parts.append(f'<button class="btn btn-ink" type="submit" style="justify-self:start;min-height:52px;padding-inline:1.75rem">{submit} {ARROW}</button></form>')
    t, b = SUCCESS[kind]
    parts.append(f'<div class="success" role="status" tabindex="-1" data-success>{icon("done")}<p class="h3">{t}</p><p class="small muted" style="margin-top:.75rem">Your reference <span class="ref" data-ref></span></p><p class="muted" style="margin-top:1rem">{b}</p><div class="actions" style="margin-top:1.5rem"><a class="more" href="/">Back to home {icon("arrow")}</a></div></div>')
    return "".join(parts)


def complaint():
    phone = f'<div><dt>Phone</dt><dd><a class="text-link" href="tel:{e(G["phone"])}">{e(G["phone"])}</a></dd></div>' if G["phone"] else ""
    timeline = [("Straight away", "You get a complaint reference on screen."), ("Within 24 h", "We acknowledge it and tell you who is handling it. Safety concerns go to the hospital at once."), ("Within 15 days", "We aim to resolve it and send you a written reply. Never later than one month.")]
    tl = "".join(f"<li><b>{t}</b><span>{b}</span></li>" for t, b in timeline)
    body = (
        page_head("Complaints and grievances", "Tell us what <em>went wrong.</em>", "Whether it's a booking, a payment, a refund, a visit or your data, we'll look into it and reply in writing. Complaints about care go to the hospital the same day.")
        + f"""<section class="section" style="padding-top:clamp(2.5rem,5vw,4rem)"><div class="wrap cols-2 wide-left">
<div>
  <p class="warn"><span><b>Is someone unwell right now?</b> Don't wait for us. Call <a href="tel:112">112</a>, or <a href="tel:108">108</a> for an ambulance.</span></p>
  {form("complaint")}
</div>
<aside class="sticky">
  <div class="panel ink on-dark" style="padding:2rem"><span class="label">What happens next</span><ol class="timeline-mini" style="margin-top:1rem">{tl}</ol></div>
  <div style="margin-top:2.5rem">
    <div class="side-block"><span class="label teal">Grievance Officer</span><dl class="kv"><div><dt>Name</dt><dd>{e(G['name'])}</dd></div><div><dt>Email</dt><dd><a class="text-link" href="mailto:{G['email']}">{G['email']}</a></dd></div>{phone}<div><dt>Hours</dt><dd>{G['hours']}</dd></div><div><dt>By post</dt><dd>{CO['legal_name']}, {CO['registered_office']}</dd></div></dl>
      <div class="actions" style="margin-top:1.25rem"><a class="more" href="/legal/grievance_policy/">Grievance policy {icon("arrow")}</a></div></div>
    <div class="side-block"><span class="label teal">Have the app?</span><p>Go to Help &amp; complaints and tap Raise a complaint to link it to your booking and follow replies in one thread.</p></div>
  </div>
</aside></div></section>"""
    )
    return page("/complaint/", "Raise a complaint · Nurcy", "Raise a complaint about a Nurcy booking, payment, refund, visit or your data. We acknowledge every complaint within 24 hours.", body)


def contact():
    reach = []
    if C["support_phone"]:
        reach.append(f'<div><dt>Phone</dt><dd><a class="text-link" href="tel:{e(C["support_phone"])}">{e(C["support_phone"])}</a></dd></div>')
    if C["support_whatsapp"]:
        reach.append(f'<div><dt>WhatsApp</dt><dd><a class="text-link" href="https://wa.me/{e(C["support_whatsapp"])}">Message us</a></dd></div>')
    reach.append(f'<div><dt>Complaints</dt><dd><a class="text-link" href="mailto:{G["email"]}">{G["email"]}</a></dd></div>')
    reach.append(f'<div><dt>Hours</dt><dd>{G["hours"]}</dd></div>')
    shortcuts = [("/faq/", "Read the FAQs", "Quick answers on the app, prices and refunds."), ("/complaint/", "Raise a complaint", "About a booking, visit, payment or your data."), ("/hospitals/#enquiry", "Hospital partnerships", "Offer home visits through Nurcy.")]
    sc = "".join(f'<a href="{h}" style="text-decoration:none"><span class="num">{i+1:02d}</span><h3>{t} →</h3><p>{b}</p></a>' for i, (h, t, b) in enumerate(shortcuts))
    body = (
        page_head("Contact", "We're here <em>to help.</em>", "Questions, feedback or anything else: send us a message and the Nurcy team will reply.")
        + f"""<section class="section" style="padding-top:clamp(2.5rem,5vw,4rem)"><div class="wrap">
<div class="ruled c3" style="margin-bottom:clamp(3rem,6vw,5rem)">{sc}</div>
<div class="cols-2 wide-left">
<div><p class="h3" style="margin-bottom:.5rem">Send us a message</p><p class="muted" style="margin-bottom:2rem">For a problem with a booking, please use the <a class="text-link" href="/complaint/">complaint form</a>.</p>{form("contact")}</div>
<aside class="sticky"><div class="side-block"><span class="label teal">Reach us</span><dl class="kv">{''.join(reach)}</dl></div>
<div class="side-block"><span class="label teal">Registered office</span><p>{CO['legal_name']}<br>{CO['registered_office']}</p><p class="tiny" style="margin-top:.75rem;color:var(--faint)">CIN {CO['cin']}</p></div></aside>
</div></div></section>"""
    )
    return page("/contact/", "Contact us · Nurcy", "Get in touch with the Nurcy team in Bengaluru.", body)


def about():
    values = [("Transparent", "Every price, every party and every step is visible before you commit. No fine print, no hidden charges, no fake urgency."),
              ("Accountable", "Care comes from registered hospitals that are responsible for it. We stay responsible for your booking, payment and complaint until it's closed."),
              ("Respectful", "Your family's health information is private. We collect only what the visit needs and share it only with the hospital you choose.")]
    details = [("Legal name", CO["legal_name"]), ("CIN", CO["cin"]), ("Registered office", CO["registered_office"]), ("Grievance Officer", f'{e(G["name"])} · {G["email"]}')]
    body = (
        page_head("About Nurcy", "Where care <em>comes home.</em>", f"Getting a nurse home in {C['city']} often means phone calls, uncertain prices and not knowing who will turn up. We're changing that.")
        + f"""<section class="section"><div class="wrap">
<p class="statement rise">We built Nurcy for families caring for parents, recovering from a hospital stay, or managing a routine treatment at home, <span class="dim">who want a qualified nurse</span> <em>without the guesswork.</em></p>
<div class="cols-2" style="margin-top:clamp(3rem,6vw,5rem)">
<div class="rise"><p class="lead" style="max-width:none">Instead of hiring nurses ourselves, we partner with hospitals registered under the Karnataka Private Medical Establishments Act. They provide the care through their own nurses, under their own clinical supervision.</p></div>
<div class="rise d1"><p class="lead" style="max-width:none">We provide the technology: booking, payment, live updates, receipts and support. That way, every visit has a registered hospital behind it, and you always know who's responsible.</p></div>
</div></div></section>
<section class="section sand"><div class="wrap">{sec_head("What we stand for", "Three <em>promises.</em>")}
<div class="ruled c3">{''.join(f'<div class="rise d{i}"><span class="num">{i+1:02d}</span><p class="h3">{t}</p><p>{b}</p></div>' for i, (t, b) in enumerate(values))}</div></div></section>
<section class="section"><div class="wrap cols-2 wide-right"><div><span class="label teal">Company</span><h2 style="margin-top:1rem">The company <em>behind Nurcy.</em></h2></div>
<dl class="table">{''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in details)}</dl></div></section>"""
        + cta()
    )
    return page("/about/", "About us · Nurcy", "Nurcy connects families in Bengaluru with registered hospitals for nursing care at home. Operated by Hoardy Labs Private Limited.", body)


def download():
    features = [("Book in a few taps", "Your patients and addresses are saved."), ("Live visit updates", "Know when the nurse is on the way."),
                ("Notifications", "Confirmations and changes, straight to your phone."), ("Receipts and history", "Every booking and receipt in one place."),
                ("Care for family", f"Book for parents, wherever they live in {C['city']}."), ("Help built in", "Raise and track complaints from your booking.")]
    status = ("Download Nurcy for free on Android and iPhone." if ANY_LIVE else "Launching soon on Google Play and the App Store. The buttons go live on launch day.")
    stores = json.dumps({"play": C["play_url"] if C["play_live"] else "", "ios": C["appstore_url"] if C["appstore_live"] else ""})
    body = f"""<section class="section dark on-dark" style="padding-top:clamp(3.5rem,8vw,6rem)"><div class="wrap cols-2 center">
<div><span class="label rise-now">The Nurcy app</span><h1 class="rise-now d1" style="margin-top:1.5rem">Care at home, <em>in your pocket.</em></h1><p class="lead rise-now d2" style="margin-top:1.5rem">{status}</p><div class="rise-now d3" style="margin-top:2.25rem">{store_buttons()}</div><p class="label" style="margin-top:1.25rem">Free · Android and iPhone</p></div>
<div class="stage rise-now d2" style="background:var(--ink-2)">{phone_mock()}</div>
</div></section>
<section class="section"><div class="wrap">{sec_head("What you get", "Everything for a home visit, <em>in one app.</em>")}
<div class="ruled c3">{''.join(f'<div class="rise d{i % 3}"><span class="num">{i+1:02d}</span><h3>{t}</h3><p>{b}</p></div>' for i, (t, b) in enumerate(features))}</div></div></section>
<script>window.NURCY_STORES={stores};</script>"""
    return page("/download/", "Download the Nurcy app", "Get Nurcy for Android and iPhone. Book home nursing from registered Bengaluru hospitals.", body)


def not_found():
    body = page_head("404", "We couldn't find <em>that page.</em>", "It may have moved. Try the home page, or find an answer in our FAQs.",
                     extra=f'<div class="actions"><a class="btn btn-ink" href="/">Go to home {ARROW}</a><a class="more" href="/faq/">Read the FAQs {icon("arrow")}</a></div>')
    return page("/404.html", "Page not found · Nurcy", "This page doesn't exist.", body + '<div style="height:20vh"></div>')

# ---------------------------------------------------------------------------
# Legal pages, generated from the app's legal texts (Markdown subset)
# ---------------------------------------------------------------------------
def md_inline(text):
    out, last = [], 0
    for m in re.finditer(r"\*\*(.+?)\*\*|\*(.+?)\*|\[([^\]]+)\]\((https?://[^)\s]+)\)", text):
        out.append(e(unesc(text[last:m.start()])))
        if m.group(1) is not None:
            out.append(f"<strong>{md_inline(m.group(1))}</strong>")
        elif m.group(2) is not None:
            out.append(f"<em>{md_inline(m.group(2))}</em>")
        else:
            out.append(f'<a href="{e(m.group(4))}" rel="noopener" target="_blank">{e(unesc(m.group(3)))}</a>')
        last = m.end()
    out.append(e(unesc(text[last:])))
    return "".join(out)


def unesc(s):
    return re.sub(r"\\([\\`*_\[\]()#+\-.!|])", r"\1", s)


def md(source):
    lines = source.replace("\r\n", "\n").split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        h = re.match(r"^(#{2,3}) (.*)$", line)
        if h:
            out.append(f"<h{len(h.group(1))}>{md_inline(h.group(2))}</h{len(h.group(1))}>")
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in re.sub(r"^\||\|$", "", lines[i].strip()).split("|")]
                if not all(re.match(r"^:?-{3,}:?$", c) for c in cells):
                    rows.append(cells)
                i += 1
            head, *rest = rows
            t = "<table>"
            if any(head):
                t += "<thead><tr>" + "".join(f"<th>{md_inline(c)}</th>" for c in head) + "</tr></thead>"
            t += "<tbody>" + "".join("<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in r) + "</tr>" for r in rest) + "</tbody></table>"
            out.append(f'<div class="tablewrap">{t}</div>')
            continue
        item = re.match(r"^(-|\d+\.) (.*)$", line)
        if item:
            ordered = item.group(1) != "-"
            items = []
            while i < len(lines):
                top = re.match(r"^(-|\d+\.) (.*)$", lines[i])
                nested = re.match(r"^ {2,}(?:-|\d+\.) (.*)$", lines[i])
                if top and (top.group(1) != "-") == ordered:
                    items.append([top.group(2), []])
                elif nested and items:
                    items[-1][1].append(nested.group(1))
                else:
                    break
                i += 1
            tag = "ol" if ordered else "ul"
            lis = "".join(
                f"<li>{md_inline(t)}" + (("<ul>" + "".join(f"<li>{md_inline(c)}</li>" for c in ch) + "</ul>") if ch else "") + "</li>"
                for t, ch in items
            )
            out.append(f"<{tag}>{lis}</{tag}>")
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{2,3} |\||-|\d+\. )", lines[i]):
            para.append(lines[i])
            i += 1
        out.append(f"<p>{md_inline(' '.join(para))}</p>")
    return "\n".join(out)


def legal_texts():
    texts = {}
    for f in LEGAL_DIR.glob("*.md"):
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"<!-- version: (.+?) -->\n", raw)
        texts[f.stem] = (m.group(1) if m else "1.0", raw[m.end():] if m else raw)
    return texts


def sync_legal():
    """Copies the current legal texts from the Nurcy app repo into legal/."""
    sql = LEGAL_SQL.read_text(encoding="utf-8")
    LEGAL_DIR.mkdir(exist_ok=True)
    for m in re.finditer(r"\('(\w+)', '([^']+)', 'en', \$legal\$(.*?)\$legal\$", sql, re.S):
        if m.group(1) in dict(LEGAL):
            (LEGAL_DIR / f"{m.group(1)}.md").write_text(f"<!-- version: {m.group(2)} -->\n{m.group(3)}\n", encoding="utf-8")
            print("Updated", m.group(1), m.group(2))


def fill(body):
    values = {
        "cin": CO["cin"], "registered_office": CO["registered_office"], "grievance_name": G["name"],
        "grievance_email": G["email"], "grievance_phone": G["phone"] or "To be published",
        "grievance_hours": G["hours"], "retention_days": C["retention_days"],
    }
    return re.sub(r"\{([a-z_]+)\}", lambda m: str(values.get(m.group(1), m.group(0))), body)


def legal_page(kind, title, version, body):
    draft = '<span class="draft">Draft · pending legal review</span>' if "draft" in version else ""
    others = "".join(f'<a href="/legal/{k}/">{t}<span>→</span></a>' for k, t in LEGAL if k != kind)
    content = f"""<section class="page-head"><div class="wrap"><span class="label">Legal · Version {e(version)}</span>
<h1 style="max-width:18ch">{title}</h1><p class="muted" style="margin-top:1rem">{CO['legal_name']}</p>{draft}</div></section>
<section class="section" style="padding-top:clamp(2.5rem,5vw,4rem)"><div class="wrap cols-2 wide-left"><article class="legal">{md(fill(body))}</article>
<aside class="sticky"><span class="label teal">Other policies</span><nav class="toc" style="margin-top:1rem">{others}</nav><p class="small muted" style="margin-top:1.5rem">Questions? Email <a class="text-link" href="mailto:{G['email']}">{G['email']}</a>.</p></aside></div></section>"""
    return page(f"/legal/{kind}/", f"{title} · Nurcy", f"Nurcy {title.lower()}.", content)


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
BUILD_ID = date.today().strftime("%Y%m%d")


def write(path, content):
    p = DIST / path.strip("/")
    if not path.endswith(".html") and not path.endswith(".txt") and not path.endswith(".xml"):
        p = p / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(SRC, DIST)
    pages = {
        "/": home(), "/services/": services(), "/how-it-works/": how(), "/safety/": safety(), "/hospitals/": hospitals(),
        "/faq/": faq_page(), "/complaint/": complaint(), "/contact/": contact(), "/about/": about(), "/download/": download(),
        "/404.html": not_found(),
    }
    texts = legal_texts()
    for kind, title in LEGAL:
        if kind not in texts:
            raise SystemExit(f"Legal text {kind} not found in {LEGAL_DIR}")
        version, body = texts[kind]
        pages[f"/legal/{kind}/"] = legal_page(kind, title, version, body)
    for path, html_ in pages.items():
        write(path, html_)
    urls = [p for p in pages if p != "/404.html"]
    write("/sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join(f"  <url><loc>{C['site_url']}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    write("/robots.txt", f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {C['site_url']}/sitemap.xml\n")
    if C["host"] != "hostinger":
        # PHP and Apache files only work on Hostinger; never serve them as plain files elsewhere.
        for f in ("send.php", ".htaccess"):
            (DIST / f).unlink(missing_ok=True)
        print(f"Built {len(pages)} pages into {DIST}")
        return
    # The form handler reads the recipients from here so they live with the rest of the settings.
    (DIST / "send-config.php").write_text(
        "<?php\n// Generated by build.py. Edit CONFIG there, not here.\nreturn " + php_array({
            "to": C["form_to"], "copy_to": C["form_copy_to"], "from": C["form_from"],
            "grievance_email": G["email"], "site_url": C["site_url"],
        }) + ";\n", encoding="utf-8")
    print(f"Built {len(pages)} pages into {DIST}")


def php_array(d):
    return "[" + ", ".join(f"'{k}' => '{str(v).replace(chr(39), '')}'" for k, v in d.items()) + "]"


if __name__ == "__main__":
    import sys
    sync_legal() if "--sync-legal" in sys.argv else main()
