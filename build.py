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

LOGO_MARK = """<svg viewBox="0 0 96 96" aria-hidden="true"><rect width="96" height="96" rx="26" fill="{tile}"/><path d="M48 80C48 80 24 57 24 40a24 24 0 0 1 48 0c0 17-24 40-24 40Z" fill="#F7F4EE"/><path d="M48 31v18M39 40h18" stroke="#C9F05B" stroke-width="7" stroke-linecap="round"/></svg>"""


def logo(dark=False):
    return f'<a href="/" class="logo" aria-label="Nurcy home">{LOGO_MARK.format(tile="#0B6E66" if dark else "#12302F")}<span>nurcy</span></a>'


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
        out.append(f'<details><summary>{e(q)}{icon("chev")}</summary><p>{e(a)}</p></details>')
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


def header(path, dark=False):
    links = "".join(
        f'<a href="{h}"{" aria-current=\"page\"" if path.startswith(h) else ""}>{label}</a>' for h, label in NAV
    )
    mobile = "".join(
        f'<a class="row" href="{h}">{label}{icon("arrow", size=20)}</a>'
        for h, label in NAV + [("/about/", "About us"), ("/contact/", "Contact us"), ("/complaint/", "Raise a complaint")]
    )
    btn = "btn-lime" if dark else "btn-ink"
    return f"""
<a class="skip" href="#main">Skip to content</a>
<div class="emergency" role="note">{icon("phone", size=14)} Not for medical emergencies. Call <a href="tel:112"><u>112</u></a> or <a href="tel:108"><u>108</u></a></div>
<header class="site-header{' dark' if dark else ''}">
  <div class="wrap bar">
    {logo(dark)}
    <nav class="nav" aria-label="Main">{links}</nav>
    <div class="header-cta">
      <a class="btn btn-sm {btn}" href="/download/">{icon("download")} {GET_LABEL}</a>
      <button class="menu-btn" type="button" aria-expanded="false" aria-controls="menu" data-menu>
        <span class="open">{icon("menu")}</span><span class="close">{icon("x")}</span><span class="sr-only">Menu</span>
      </button>
    </div>
  </div>
</header>
<div class="mobile-menu" id="menu">
  <nav aria-label="Menu">{mobile}</nav>
  <a class="btn btn-ink" href="/download/">{icon("download")} {GET_LABEL}</a>
</div>"""


def footer():
    cols = "".join(
        f'<div><p>{title}</p><ul>' + "".join(f'<li><a href="{h}">{label}</a></li>' for h, label in links) + "</ul></div>"
        for title, links in FOOTER
    )
    short = {"terms_of_use": "Terms", "privacy_policy": "Privacy", "cancellation_refund_policy": "Refunds", "grievance_policy": "Grievances"}
    legal = "".join(f'<a href="/legal/{k}/">{short[k]}</a>' for k, _ in LEGAL)
    go = " · ".join(x for x in [G["name"], f'<a href="mailto:{G["email"]}">{G["email"]}</a>', G["phone"]] if x)
    return f"""
<footer class="site-footer">
  <div class="wrap">
    <div class="foot-grid">
      <div>
        {logo(True)}
        <p style="margin-top:1rem;max-width:22rem">Home nursing in {C['city']}. Booked through Nurcy, provided by registered partner hospitals through their own nurses.</p>
        <div class="foot-stores">{store_buttons()}</div>
        <div class="go-box"><b>{icon("shield")} Grievance Officer</b><p style="margin-top:.3rem">{go}</p><p class="tiny" style="opacity:.7">{G['hours']}</p></div>
        <p class="foot-emergency">{icon("phone")} Emergency? Call <a href="tel:112">112</a> or <a href="tel:108">108</a></p>
      </div>
      <nav class="foot-cols" aria-label="Footer">{cols}</nav>
    </div>
    <div class="foot-base">
      <p>© {YEAR} {CO['legal_name']} · CIN {CO['cin']}. Nurcy is operated by {CO['legal_name']}.</p>
      <nav aria-label="Legal">{legal}</nav>
    </div>
  </div>
</footer>"""


def page(path, title, desc, body, dark=False, body_cls="", extra_head=""):
    h = head(title, desc, path)
    if extra_head:
        h = h.replace("</head>", extra_head + "\n</head>")
    cls = f' class="{body_cls}"' if body_cls else ""
    return f"{h}\n<body{cls}>{header(path, dark)}\n<main id=\"main\">{body}</main>{footer()}\n</body>\n</html>\n"


def page_hero(eyebrow, title, lead, tone="", extra=""):
    glow = '<div class="glow" aria-hidden="true"></div>' if tone == "ink" else ""
    return f"""<section class="page-hero {tone}">{glow}<div class="wrap reveal">
<p class="eyebrow">{eyebrow}</p><h1>{title}</h1><p class="lead">{lead}</p>{extra}</div></section>"""


def cta_band(title="Care at home, a few taps away.", body="Download Nurcy, book a visit from a registered hospital, and cancel for free until the nurse sets off."):
    return f"""<section class="section"><div class="wrap"><div class="cta"><div class="glow" aria-hidden="true"></div>
<h2>{title}</h2><p>{body}</p>{store_buttons()}</div></div></section>"""


def head_block(eyebrow, title, lead=""):
    lp = f'<p class="lead">{lead}</p>' if lead else ""
    return f'<div class="head"><p class="eyebrow">{eyebrow}</p><h2>{title}</h2>{lp}</div>'


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def home():
    steps = [
        ("heart", "Choose a service", "Injection, wound dressing or a vitals check, for you or someone you care for."),
        ("calendar", "Pick a hospital and time", "Compare each partner hospital's published charge, then choose a 2-hour window."),
        ("nav", "Track the visit", "See which nurse is coming and follow each step, from confirmed to completed."),
    ]
    steps_html = "".join(
        f'<li class="step"><span class="tile">{icon(i)}</span><div><h3><span class="n">0{n+1}</span>{t}</h3><p class="muted">{b}</p></div></li>'
        for n, (i, t, b) in enumerate(steps)
    )
    model = [
        ("users", "", "You", "Choose the service, hospital and time in the app. Pay once, online."),
        ("phone2", "ink", "Nurcy", "Handles booking, payment, live updates, receipts and complaints."),
        ("hospital", "sage", "Partner hospital", "Accepts the booking, assigns its own nurse and provides the care."),
    ]
    model_html = []
    for n, (ic, tone, t, b) in enumerate(model):
        ic_cls = "icon-lime" if tone == "ink" else "icon-teal"
        model_html.append(f'<div class="card lg {tone}">{icon(ic, ic_cls)}<h3>{t}</h3><p class="muted">{b}</p></div>')
        if n < 2:
            model_html.append(f'<div class="arrow" aria-hidden="true">{icon("arrow")}</div>')
    svc = "".join(
        f'<li><a class="svc card {s["tone"]}" href="/services/#{s["id"]}"><span class="tile paper">{icon(s["icon"])}</span>'
        f'<span class="name">{s["name"]}</span><span class="desc">{s["desc"]}</span>'
        f'<span class="foot"><span class="small">About {s["mins"]} min{" · prescription needed" if s["rx"] else ""}</span><span class="go">{icon("arrow")}</span></span></a></li>'
        for s in SERVICES
    )
    trust = [
        ("shield", "Verified hospitals", "KPME registration, published charges, waste authorisation and insurance, checked before go-live."),
        ("usercheck", "Know your nurse", "See the nurse's name and registration number before the visit."),
        ("receipt", "No markup", "The hospital's published charge, with Nurcy's fee on a separate line."),
        ("lock", "Private by design", "Data stored in India, shared only with your hospital, every access logged."),
        ("clipboard", "Visit record", "The nurse records what was done before the visit can be marked complete."),
        ("nav", "Live updates", "Confirmed, on the way, started, completed: you see each step."),
    ]
    trust_html = "".join(f'<li class="card on-ink">{icon(i, "icon-lime")}<h3>{t}</h3><p class="small">{b}</p></li>' for i, t, b in trust)
    home_faq = [(q, FAQ_INDEX[q]) for q in ["Does Nurcy employ the nurses?", "How much does a visit cost?", "Can I cancel a booking?", "How do I get the Nurcy app?", "Is Nurcy for emergencies?"]]

    body = f"""
<section class="hero">
  <div class="glow" aria-hidden="true"></div>
  <div class="wrap">
    <div>
      <p class="pill reveal"><span class="dot" aria-hidden="true"></span> Now in {C['city']}</p>
      <h1 class="reveal">Hospital nurses,<br><span class="accent">at your home.</span></h1>
      <p class="lead reveal d1">Book a nurse from a registered {C['city']} hospital for injections, dressings and check-ups at home. See the price upfront and follow the visit live, all in the Nurcy app.</p>
      <div class="btn-row reveal d2" style="margin-top:2rem">{store_buttons()}</div>
      <ul class="trust-row reveal d3">
        <li>{icon("hospital")} KPME-registered hospitals</li>
        <li>{icon("steth")} The hospital's own nurses</li>
        <li>{icon("rupee")} Prices shown upfront</li>
      </ul>
    </div>
    <div class="reveal d2" style="position:relative">
      <div class="phone" role="img" aria-label="The Nurcy app showing a nurse on the way to a visit">
        <div class="screen">
          <div class="notch"></div>
          <div class="status"><b>{icon("nav")} Nurse on the way</b><span>Arriving 4:20 to 4:35 pm</span></div>
          <div class="who"><span class="avatar">A</span><span><b>Asha K.</b><small>Nurse · Sample Hospital</small></span></div>
          <ol>
            <li><span class="tick">{icon("check")}</span> Booked and paid</li>
            <li><span class="tick">{icon("check")}</span> Hospital confirmed</li>
            <li><span class="tick">{icon("check")}</span> Nurse assigned</li>
            <li><span class="now"></span> <b>On the way</b></li>
            <li class="next"><span class="todo"></span> Visit started</li>
            <li class="next"><span class="todo"></span> Visit completed</li>
          </ol>
          <div class="card"><b>Wound dressing</b><div class="row2"><span>Provided by Sample Hospital</span></div><div class="row2"><span>Booked through Nurcy</span></div></div>
        </div>
      </div>
      <div class="float-card a">{icon("shield")}<span><b>KPME-registered</b><br><span class="muted">hospital</span></span></div>
      <div class="float-card b">{icon("receipt")}<span><b>Itemised receipt</b><br><span class="muted">no hidden charges</span></span></div>
    </div>
  </div>
</section>

<section class="section"><div class="wrap">
  {head_block("How Nurcy is different", "Booked through Nurcy. Provided by a hospital.", "Nurcy doesn't employ nurses. Every visit is provided by a registered partner hospital, through a nurse on its own staff, under its own clinical responsibility.")}
  <div class="model">{''.join(model_html)}</div>
</div></section>

<section class="section" style="padding-top:0"><div class="wrap">
  <div class="head-row">{head_block("Services", "What a nurse can do at home")}<a class="link" href="/services/">Details of every service {icon("arrow")}</a></div>
  <ul class="grid g3">{svc}</ul>
  <p class="small muted" style="margin-top:1rem">Each hospital's published charge, and Nurcy's fee on a separate line, are shown in the app before you pay.</p>
</div></section>

<section class="section band-raised"><div class="wrap split">
  <div>
    {head_block("How it works", "Care at home in three steps")}
    <ol class="steps">{steps_html}</ol>
    <a class="link" href="/how-it-works/" style="margin-top:1rem">The full journey, step by step {icon("arrow")}</a>
  </div>
  <figure class="photo"><img src="/assets/img/nurse-home.jpg" width="1200" height="800" loading="lazy" decoding="async" alt="Illustration: a nurse checks an older woman's blood pressure at her bedside."><figcaption>AI-generated illustration · not a real nurse or patient</figcaption></figure>
</div></section>

<section class="section band-ink-700"><div class="wrap split top">
  <div>
    {head_block("Trust and safety", "Checked hospitals. Clear prices. A record of every visit.", "We check every partner hospital before it can take a booking, and keep a clear record from booking to receipt.")}
    <a class="btn btn-paper" href="/safety/">How we keep visits safe {ARROW}</a>
  </div>
  <ul class="grid g2">{trust_html}</ul>
</div></section>

<section class="section"><div class="wrap grid g2">
  <a class="card lg lavender" href="/hospitals/">{icon("hospital", "icon-teal")}<p class="eyebrow" style="margin-top:1.5rem">For hospitals</p><h2 style="font-size:1.9rem">Bring your nursing care home.</h2><p class="muted" style="margin-top:.6rem">Reach families across {C['city']} with your own nurses, at your own published charges. We handle booking, payment and support.</p><span class="link">Partner with Nurcy {icon("arrow")}</span></a>
  <a class="card lg blush" href="/complaint/">{icon("complaint", "icon-teal")}<p class="eyebrow" style="margin-top:1.5rem">Help and complaints</p><h2 style="font-size:1.9rem">Something not right? Tell us.</h2><p class="muted" style="margin-top:.6rem">We acknowledge every complaint within 24 hours and follow it up until it's closed, including with the hospital.</p><span class="link">Raise a complaint {icon("arrow")}</span></a>
</div></section>

<section class="section" style="padding-top:0"><div class="wrap narrow">
  {head_block("FAQs", "Common questions")}
  {faq_list(home_faq)}
  <a class="link" href="/faq/" style="margin-top:1rem">See all questions {icon("arrow")}</a>
</div></section>

{cta_band()}
<div class="sticky-get"><a class="btn btn-ink" href="/download/">{icon("download")} {GET_LABEL}</a></div>
"""
    org = {
        "@context": "https://schema.org", "@type": "Organization", "name": "Nurcy", "url": C["site_url"],
        "logo": C["site_url"] + "/apple-touch-icon.png", "legalName": CO["legal_name"],
        "address": {"@type": "PostalAddress", "streetAddress": CO["registered_office"], "addressLocality": "Bengaluru", "addressRegion": "Karnataka", "postalCode": "560045", "addressCountry": "IN"},
        "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "email": G["email"], "areaServed": "IN"},
    }
    ld = f'<script type="application/ld+json">{json.dumps(org)}</script>'
    return page("/", "Nurcy · Hospital nurses at your home in Bengaluru",
                "Book injections, wound dressings and vitals checks at home in Bengaluru, provided by KPME-registered partner hospitals through their own nurses. Download the Nurcy app.",
                body, dark=True, body_cls="has-sticky", extra_head=ld)


def services():
    blocks = []
    for s in SERVICES:
        rx = (f'<p class="note-box">{icon("file")}<span>A doctor\'s prescription is needed. Upload it in the app when you book and keep the medicine ready.</span></p>' if s["rx"] else "")
        inc = "".join(f"<li>{icon('check')}{x}</li>" for x in s["inc"])
        exc = "".join(f"<li>{icon('minus')}{x}</li>" for x in s["exc"])
        blocks.append(f"""
<article class="svc-detail" id="{s['id']}">
  <div class="left card {s['tone']}" style="border-radius:0;border:0">
    <span class="tile paper">{icon(s['icon'])}</span>
    <h2>{s['name']}</h2><p>{s['desc']}</p>
    <div class="facts"><div class="fact"><span>Price</span><b>Hospital's published charge</b></div><div class="fact"><span>{icon("clock", size=14)} Time</span><b>About {s['mins']} minutes</b></div></div>
    {rx}
  </div>
  <div class="right">
    <div><h3>Included</h3><ul class="check-list yes">{inc}</ul></div>
    <div><h3>Not included</h3><ul class="check-list no">{exc}</ul></div>
    <div class="full"><a class="btn btn-ink" href="/download/">Book in the app {ARROW}</a></div>
  </div>
</article>""")
    prices = [
        ("The hospital's charge", "Each partner hospital publishes its own charges, as Karnataka law requires. We show them exactly as published, with no markup."),
        ("Nurcy's platform fee", "Our fee for booking, payment, updates and support is always a separate line, with any GST on it, shown before you pay."),
        ("Nothing else", "No cancellation charges and no cash to the nurse. If anyone asks you for extra money, please tell us."),
    ]
    p_html = "".join(f'<div class="card"><h3 style="margin-top:0">{t}</h3><p class="muted">{b}</p></div>' for t, b in prices)
    body = (
        page_hero("Services", "Nursing care at home, clearly defined.", "Every service is provided by a registered partner hospital through its own nurse. Here is exactly what each visit includes, and what it doesn't, so you know what to expect.")
        + f'<section class="section tight-top"><div class="wrap" style="display:grid;gap:1.5rem">{"".join(blocks)}</div></section>'
        + f'<section class="section band-raised"><div class="wrap">{head_block("About prices", "What you pay, and why")}<div class="grid g3">{p_html}</div>'
        + '<p class="small muted" style="margin-top:1.5rem">Nurcy doesn\'t recommend services or give medical advice. If you\'re unsure which care is right, please ask your doctor.</p></div></section>'
        + cta_band()
    )
    return page("/services/", "Services · Nurcy", "Injections, wound dressing and vitals checks at home in Bengaluru, provided by registered partner hospitals. See what's included.", body)


def how():
    journey = [
        ("Before the visit", "sage", [
            ("download", "Download the Nurcy app", "Free on Google Play and the App Store. Sign in with your mobile number and a one-time code."),
            ("userplus", "Add the patient", "Yourself, a parent or anyone you care for, with the address the nurse should visit."),
            ("hospital", "Choose the service and hospital", "See each partner hospital's name, KPME registration and published charge, and pick one."),
            ("calendar", "Pick a date and arrival window", "2-hour windows from 8 am to 8 pm, from 2 hours ahead up to 30 days ahead."),
            ("card", "Review and pay", "Check the hospital's charge and Nurcy's fee, confirm you understand the hospital provides the care, then pay online."),
        ]),
        ("On the day", "lavender", [
            ("usercheck", "The hospital assigns a nurse", "You see the nurse's name and registration number in the app before the visit."),
            ("nav", "Follow each step", "On the way, started, completed. Updates appear as the nurse marks them."),
            ("clipboard", "The visit is recorded", "The nurse records what was done before the visit can be marked complete."),
        ]),
        ("After the visit", "blush", [
            ("receipt", "Get your receipt", "It names the hospital that provided the care and itemises every charge."),
            ("complaint", "Tell us if anything went wrong", "Raise a complaint in the app or on this website. We acknowledge it within 24 hours."),
        ]),
    ]
    phases = []
    for n, (title, tone, steps) in enumerate(journey):
        lis = "".join(f'<li><span class="tile {tone}">{icon(i)}</span><div><h3>{t}</h3><p class="muted">{b}</p></div></li>' for i, t, b in steps)
        phases.append(f'<div><p class="phase"><span>{n+1}</span>{title}</p><ol class="timeline">{lis}</ol></div>')
    nurcy = ["Shows hospitals, prices and available times", "Takes your booking and payment", "Sends updates and keeps your receipt", "Handles cancellations, refunds and complaints", "Checks partner hospitals before they go live"]
    hosp = ["Accepts or declines the booking", "Chooses and assigns one of its own nurses", "Provides the care and is clinically responsible for it", "Supervises its nurses", "Investigates complaints about care"]
    body = (
        page_hero("How it works", "From booking to receipt, nothing hidden.", "A typical booking takes a few minutes in the Nurcy app. Here is every step, including what the hospital does and what Nurcy does.")
        + f'<section class="section tight-top"><div class="wrap narrow" style="display:grid;gap:3.5rem">{"".join(phases)}</div></section>'
        + f"""<section class="section band-raised"><div class="wrap">{head_block("Who does what", "Clear roles, so you always know who to ask")}
<div class="grid g2"><div class="card lg ink"><h2 style="font-size:1.6rem">Nurcy</h2><ul class="bullets muted">{''.join(f'<li>{x}</li>' for x in nurcy)}</ul></div>
<div class="card lg sage"><h2 style="font-size:1.6rem">The partner hospital</h2><ul class="bullets muted">{''.join(f'<li>{x}</li>' for x in hosp)}</ul></div></div></div></section>"""
        + f"""<section class="section"><div class="wrap"><div class="card lg media"><span class="tile blush">{icon("undo")}</span><div><h2 style="font-size:1.6rem">Changed your mind? Cancel for free.</h2>
<p class="muted" style="margin-top:.5rem">Cancel any time until the nurse is on the way and get a full refund. If the hospital declines or cancels, you're refunded automatically. Refunds start within 1 working day.</p>
<a class="link" href="/legal/cancellation_refund_policy/">Read the refund policy {icon("arrow")}</a></div></div></div></section>"""
        + cta_band()
    )
    return page("/how-it-works/", "How it works · Nurcy", "From booking to receipt: how a home nursing visit booked through the Nurcy app works, step by step.", body)


def safety():
    checks = [
        ("hospital", "KPME registration", "A valid registration under the Karnataka Private Medical Establishments Act, 2007."),
        ("rupee", "Published charges", "The hospital's notified schedule of charges. We list its prices exactly as published."),
        ("file", "Bio-medical waste authorisation", "So used needles and dressings are disposed of safely."),
        ("shield", "Insurance", "Cover for the care its staff provide."),
        ("usercheck", "Its own nurses", "A declaration that every nurse it sends is on its own payroll and under its supervision."),
    ]
    during = [
        ("usercheck", "You know who's coming", "The nurse's name and registration number are in the app before the visit."),
        ("pin", "Every step is visible", "The nurse marks on the way, started and completed, and you see each update."),
        ("clipboard", "A visit record", "The nurse records what was done before the visit can be completed. Nurcy stores it but never reads or interprets it."),
        ("ban", "No cash, no extras", "Everything is paid online at booking. Nurses never collect cash or sell medicines or products."),
    ]
    data = ["Stored in India, on servers in Mumbai.", "Shared only with the hospital you book, and only for that visit.", "Every time someone opens patient information, it is logged with who, when and why.", "Nurcy staff can't read the clinical visit record.", "You can see, correct or delete your data, and withdraw consent, at any time."]

    limits = ["We don't diagnose, give medical advice or recommend treatment.", "We don't interpret prescriptions or test readings.", "We don't sell medicines, devices or consumables.", "We don't choose, employ or instruct nurses. Only the hospital does.", "We don't publish patient reviews or stories."]
    body = (
        page_hero("Trust and safety", 'Care you can <span class="accent">check.</span>', "We can't be in your home, but we can make sure the hospital that is meets the rules, that you know who's coming, and that there's a record of everything.", "ink")
        + f'<section class="section"><div class="wrap">{head_block("Before a hospital goes live", "What we check", "A hospital can’t take a single booking until we’ve checked these documents, and we track when each one expires.")}<ul class="grid g3">'
        + "".join(f'<li class="card"><span class="tile">{icon(i)}</span><h3>{t}</h3><p class="muted">{b}</p></li>' for i, t, b in checks)
        + "</ul></div></section>"
        + f'<section class="section band-sage"><div class="wrap">{head_block("During the visit", "Visible from start to finish")}<ul class="grid g2">'
        + "".join(f'<li class="card flat media"><span class="tile">{icon(i)}</span><div><h3>{t}</h3><p class="muted">{b}</p></div></li>' for i, t, b in during)
        + "</ul></div></section>"
        + f"""<section class="section"><div class="wrap split top">
<div>{head_block("Your data", "Private by design")}<ul class="icon-list">{''.join(f'<li>{icon("lock")}{x}</li>' for x in data)}</ul><a class="link" href="/legal/privacy_policy/" style="margin-top:1rem">Read our privacy policy {icon("arrow")}</a></div>
<div>{head_block("What we don't do", "Clear limits")}<ul class="icon-list">{''.join(f'<li>{icon("ban")}{x}</li>' for x in limits)}</ul></div>
</div></section>"""
        + f"""<section class="section" style="padding-top:0"><div class="wrap grid g2">
<div class="card lg flat" style="background:rgb(180 35 24 / .07)">{icon("phone", "icon-teal")}<h2 style="font-size:1.6rem;margin-top:1rem">In an emergency</h2><p class="muted" style="margin-top:.5rem">Nurcy is not an emergency service. If someone is seriously unwell, call straight away:</p>
<div class="btn-row" style="margin-top:1.25rem"><a class="btn" style="background:var(--alert);color:#fff" href="tel:112">Call 112</a><a class="btn btn-outline" href="tel:108">Ambulance 108</a></div></div>
<div class="card lg blush">{icon("alert", "icon-teal")}<h2 style="font-size:1.6rem;margin-top:1rem">Report a safety concern</h2><p class="muted" style="margin-top:.5rem">If something during or after a visit worried you, tell us. Safety concerns go to the hospital straight away.</p>
<div class="btn-row" style="margin-top:1.25rem"><a class="btn btn-ink" href="/complaint/">Raise a concern {ARROW}</a></div></div>
</div></section>"""
        + cta_band()
    )
    return page("/safety/", "Trust and safety · Nurcy", "How Nurcy checks partner hospitals, protects your data and handles concerns.", body)


def hospitals():
    portal = C["portal_url"]
    benefits = [
        ("users", "New families, no marketing spend", f"Families across {C['city']} find and book your home visits in the Nurcy app."),
        ("rupee", "Your charges, unchanged", "Families see your notified charge exactly. Nurcy's fee is a separate line."),
        ("calendar", "Paid bookings only", "Every request you receive is already paid. Cancellations and refunds are handled for you."),
        ("list", "Simple tools", "A hospital dashboard to accept, assign and track; a nurse login to update each visit."),
        ("steth", "You stay in charge of care", "Your nurses stay your employees under your clinical supervision. We never choose or instruct nurses."),
        ("chat", "We handle support", "Payments, refunds, receipts and first-line complaints are handled by Nurcy."),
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
        page_hero("For hospitals", 'Bring your nursing care <span class="accent">home.</span>',
                  f"Families in {C['city']} book home nursing visits through Nurcy. Your hospital provides them with your own nurses, at your own notified charges. We handle booking, payment and support.", "ink",
                  f'<div class="btn-row"><a class="btn btn-lime" href="{portal}/partner/signup">Apply to join {ARROW}</a><a class="btn btn-outline-dark" href="{portal}/partner/login">Hospital sign-in</a></div>')
        + f'<section class="section"><div class="wrap">{head_block("Why partner with Nurcy", "Home visits, without building the technology yourself")}<ul class="grid g3">'
        + "".join(f'<li class="card"><span class="tile lavender">{icon(i)}</span><h3>{t}</h3><p class="muted">{b}</p></li>' for i, t, b in benefits)
        + "</ul></div></section>"
        + f'<section class="section band-raised"><div class="wrap">{head_block("Getting started", "Live in five steps")}<ol class="grid g3">'
        + "".join(f'<li class="card" style="background:var(--paper)"><span class="num">{n+1}</span><h3>{t}</h3><p class="muted small">{b}</p></li>' for n, (t, b) in enumerate(steps))
        + "</ol></div></section>"
        + f"""<section class="section"><div class="wrap split top">
<div>{head_block("Questions", "Hospital FAQs")}{faq_list(faq)}
<div class="card blush flat" style="margin-top:1.5rem"><h3 style="margin-top:0">Are you a nurse?</h3><p class="muted">Your hospital creates your login and sends it to you.</p><a class="link" href="{portal}/nurse/login">Nurse sign-in {icon("arrow")}</a></div></div>
<div id="enquiry" class="card lg"><h2 style="font-size:1.6rem">Talk to our partnerships team</h2><p class="muted" style="margin-top:.4rem">Not ready to apply? Leave your details and we'll get in touch.</p><div style="margin-top:1.5rem">{form("partner")}</div></div>
</div></section>"""
    )
    return page("/hospitals/", "Nurcy for hospitals", "Offer home nursing visits to families across Bengaluru with your own nurses, at your own published charges.", body)


def faq_page():
    groups = "".join(
        f'<section class="faq-group" data-group="{gid}" aria-labelledby="g-{gid}"><h2 id="g-{gid}">{title}</h2>{faq_list(items)}</section>'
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
        page_hero("Help centre", "Frequently asked questions", "Everything about the app, booking, prices, cancellations, safety and complaints. Can't find your answer? We're here to help.")
        + f"""<section class="section tight-top"><div class="wrap faq-layout" data-faq>
<div class="faq-side"><label class="sr-only" for="faq-q">Search questions</label><div class="search">{icon("search")}<input id="faq-q" type="search" placeholder="Search, e.g. refund" autocomplete="off"></div>
<nav class="topics" aria-label="Topics">{topics}</nav></div>
<div aria-live="polite">{groups}<p class="card empty" data-empty>No questions match your search. Try another word, or <a href="/contact/">send us your question</a>.</p></div>
</div></section>
<section class="section" style="padding-top:0"><div class="wrap grid g2">
<a class="card lg sage media" href="/contact/">{icon("chat", "icon-teal")}<span><span class="display" style="font-size:1.5rem;display:block">Still have a question?</span><span class="muted">Send us a message and we'll reply.</span></span></a>
<a class="card lg blush media" href="/complaint/">{icon("complaint", "icon-teal")}<span><span class="display" style="font-size:1.5rem;display:block">Something went wrong?</span><span class="muted">Raise a complaint. We acknowledge within 24 hours.</span></span></a>
</div></section>"""
        + cta_band()
    )
    return page("/faq/", "FAQs · Nurcy", "Answers about the Nurcy app and booking home nursing in Bengaluru: services, prices, cancellations, refunds, safety and complaints.", body,
                extra_head=f'<script type="application/ld+json">{json.dumps(ld)}</script>')


# ---------------------------------------------------------------------------
# Forms (posted to /send.php, which emails the Nurcy team)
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
    "complaint": ("Your complaint is registered", "We'll acknowledge it within 24 hours and aim to resolve it within 15 days. Keep this reference to follow up. If you gave an email address, we've sent you a copy."),
    "contact": ("Message sent", "Thank you. Someone from the Nurcy team will usually reply within one working day."),
    "partner": ("Thanks for your interest", "Our partnerships team will get in touch within two working days."),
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
    parts.append(field("email", "Email", '<input id="email" name="email" type="email" autocomplete="email" maxlength="200">', optional=True,
                       hint="We'll send you a copy with your reference." if kind == "complaint" else ""))
    if kind == "complaint":
        parts.append(field("booking", "Booking number", '<input id="booking" name="booking" placeholder="NC-1001" autocapitalize="characters" maxlength="30">', optional=True,
                           hint="Starts with NC-. You'll find it in My bookings in the app."))
    label = {"complaint": "What happened?", "partner": "Tell us about your hospital", "contact": "Your message"}[kind]
    hint = {"complaint": "Include the date, what went wrong and what you'd like us to do.", "partner": "Location, KPME registration, and how many nurses could do home visits.", "contact": "Please don't include medical details."}[kind]
    parts.append(field("message", label, f'<textarea id="message" name="message" rows="{6 if kind == "complaint" else 5}" maxlength="4000" required></textarea>', hint=hint))
    extra = " and, where needed, share them with the hospital involved to resolve this complaint" if kind == "complaint" else ""
    parts.append(f'<div><label class="consent"><input type="checkbox" name="consent" id="consent"><span>Nurcy may use these details to reply to me{extra}. See the <a href="/legal/privacy_policy/" class="link" style="min-height:0;display:inline">privacy policy</a>.</span></label><p class="err" id="consent-err"></p></div>')
    parts.append(f'<p class="form-error" role="alert" data-error></p>')
    submit = {"complaint": "Submit complaint", "contact": "Send message", "partner": "Send enquiry"}[kind]
    parts.append(f'<button class="btn btn-ink" type="submit" style="justify-self:start;min-height:56px;padding-inline:2rem">{submit}</button></form>')
    t, b = SUCCESS[kind]
    parts.append(f'<div class="success" role="status" tabindex="-1" data-success>{icon("done")}<h3>{t}</h3><p class="small muted" style="margin-top:.75rem">Your reference <span class="ref" data-ref></span></p><p class="muted" style="margin-top:1rem">{b}</p><a class="link" href="/">Back to home</a></div>')
    return "".join(parts)


def complaint():
    phone = f'<div><dt>{icon("phone", size=14)} Phone</dt><dd><a href="tel:{e(G["phone"])}">{e(G["phone"])}</a></dd></div>' if G["phone"] else ""
    timeline = [("Straight away", "You get a complaint reference on screen."), ("Within 24 hours", "We acknowledge it and tell you who is handling it. Safety concerns go to the hospital at once."), ("Within 15 days", "We aim to resolve it and send you a written reply. Never later than one month.")]
    tl = "".join(f'<li class="media" style="margin-top:1rem"><span class="num" style="background:var(--ink-700);width:1.9rem;height:1.9rem;font-size:.9rem">{n+1}</span><span><b>{t}</b><br><span class="small muted">{b}</span></span></li>' for n, (t, b) in enumerate(timeline))
    body = (
        page_hero("Complaints and grievances", "Tell us what went wrong.", "Whether it's a booking, a payment, a refund, a visit or your data, we'll look into it and reply in writing. Complaints about care go to the hospital the same day, and we follow up until they're closed.")
        + f"""<section class="section tight-top"><div class="wrap split aside">
<div class="card lg">
  <div class="warn">{icon("phone")}<p><b>Is someone unwell right now?</b> Don't wait for us. Call <a href="tel:112"><b>112</b></a>, or <a href="tel:108"><b>108</b></a> for an ambulance.</p></div>
  <h2 style="font-size:1.6rem">Complaint form</h2><p class="muted" style="margin:.3rem 0 1.5rem">Takes about 2 minutes. Fields are required unless marked optional.</p>
  {form("complaint")}
</div>
<aside style="display:grid;gap:1rem">
  <div class="card lg ink"><b style="display:flex;gap:.5rem;align-items:center">{icon("clock", "icon-lime", 20)} What happens next</b><ol>{tl}</ol></div>
  <div class="card lg"><b style="display:flex;gap:.5rem;align-items:center">{icon("shield", "icon-teal", 20)} Grievance Officer</b>
    <dl class="details"><div><dt>Name</dt><dd>{e(G['name'])}</dd></div><div><dt>Email</dt><dd><a href="mailto:{G['email']}">{G['email']}</a></dd></div>{phone}
    <div><dt>Hours</dt><dd style="font-weight:400">{G['hours']}</dd></div><div><dt>By post</dt><dd style="font-weight:400">{CO['legal_name']}, {CO['registered_office']}</dd></div></dl>
    <a class="link" href="/legal/grievance_policy/">Read the grievance policy {icon("arrow")}</a></div>
  <div class="card lg sage"><b style="display:flex;gap:.5rem;align-items:center">{icon("phone2", "icon-teal", 20)} Have the app?</b><p class="small muted" style="margin-top:.5rem">Go to Help &amp; complaints and tap Raise a complaint to link it to your booking and follow replies in one thread.</p></div>
</aside></div></section>"""
    )
    return page("/complaint/", "Raise a complaint · Nurcy", "Raise a complaint about a Nurcy booking, payment, refund, visit or your data. We acknowledge every complaint within 24 hours.", body)


def contact():
    reach = []
    if C["support_phone"]:
        reach.append(f'<li class="media">{icon("phone", "icon-lime")}<a href="tel:{e(C["support_phone"])}"><b>{e(C["support_phone"])}</b></a></li>')
    if C["support_whatsapp"]:
        reach.append(f'<li class="media">{icon("chat", "icon-lime")}<a href="https://wa.me/{e(C["support_whatsapp"])}"><b>WhatsApp us</b></a></li>')
    reach.append(f'<li class="media">{icon("mail", "icon-lime")}<span>Complaints: <a href="mailto:{G["email"]}"><b>{G["email"]}</b></a></span></li>')
    reach.append(f'<li class="small" style="opacity:.75">{G["hours"]}</li>')
    shortcuts = [("/faq/", "help", "Read the FAQs", "Quick answers on the app, prices and refunds."), ("/complaint/", "complaint", "Raise a complaint", "About a booking, visit, payment or your data."), ("/hospitals/#enquiry", "hospital", "Hospital partnerships", "Offer home visits through Nurcy.")]
    sc = "".join(f'<li><a class="card media" href="{h}">{icon(i, "icon-teal")}<span><b>{t}</b><br><span class="small muted">{b}</span></span></a></li>' for h, i, t, b in shortcuts)
    body = (
        page_hero("Contact", "We're here to help.", "Questions, feedback or anything else: send us a message and the Nurcy team will reply.")
        + f"""<section class="section tight-top"><div class="wrap"><ul class="grid g3">{sc}</ul>
<div class="split aside" style="margin-top:2.5rem">
<div class="card lg"><h2 style="font-size:1.6rem">Send us a message</h2><p class="muted" style="margin:.3rem 0 1.5rem">For a problem with a booking, please use the <a href="/complaint/">complaint form</a> instead.</p>{form("contact")}</div>
<aside style="display:grid;gap:1rem;align-content:start">
<div class="card lg ink"><h2 style="font-size:1.6rem">Reach us</h2><ul style="display:grid;gap:1rem;margin-top:1.25rem">{''.join(reach)}</ul></div>
<div class="card lg small"><b>Registered office</b><p class="muted" style="margin-top:.5rem">{CO['legal_name']}<br>{CO['registered_office']}</p><p class="muted" style="margin-top:.75rem">CIN {CO['cin']}</p></div>
</aside></div></div></section>"""
    )
    return page("/contact/", "Contact us · Nurcy", "Get in touch with the Nurcy team in Bengaluru.", body)


def about():
    values = [("eye", "Transparent", "Every price, every party and every step is visible before you commit. No fine print, no hidden charges, no fake urgency."),
              ("scale", "Accountable", "Care comes from registered hospitals that are responsible for it. We stay responsible for your booking, payment and complaint until it's closed."),
              ("heart", "Respectful", "Your family's health information is private. We collect only what the visit needs and share it only with the hospital you choose.")]
    glance = [("City", C["city"]), ("What we are", "Booking and payment platform"), ("Who provides care", "KPME-registered partner hospitals"), ("Operated by", CO["legal_name"])]
    details = [("Legal name", CO["legal_name"]), ("CIN", CO["cin"]), ("Registered office", CO["registered_office"]), ("Grievance Officer", f'{G["name"]} · {G["email"]}')]
    body = (
        page_hero("About Nurcy", 'Where care <span class="accent" style="color:var(--teal)">comes home.</span>', f"Getting a nurse home in {C['city']} often means phone calls, uncertain prices and not knowing who will turn up. Nurcy makes it as simple as booking anything else, without cutting corners on who provides the care.")
        + f"""<section class="section tight-top"><div class="wrap split top">
<div class="muted" style="font-size:1.125rem;display:grid;gap:1.1rem">
<p><b style="color:var(--ink)">We built Nurcy for families</b> caring for parents, recovering from a hospital stay, or managing a routine treatment at home, who want a qualified nurse without the guesswork.</p>
<p>Instead of hiring nurses ourselves, we partner with hospitals registered under the Karnataka Private Medical Establishments Act. They provide the care through their own nurses, under their own clinical supervision. We provide the technology: booking, payment, live updates, receipts and support.</p>
<p>That way, every visit has a registered hospital behind it, and you always know who's responsible.</p></div>
<div class="card lg sage"><p class="display" style="font-size:1.6rem">Nurcy at a glance</p><dl class="details two" style="margin-top:1.25rem">{''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in glance)}</dl></div>
</div></section>
<section class="section band-raised"><div class="wrap">{head_block("What we stand for", "Three promises")}<ul class="grid g3">{''.join(f'<li class="card lg" style="background:var(--paper)"><span class="tile blush">{icon(i)}</span><h3 class="display" style="font-size:1.5rem;font-weight:400">{t}</h3><p class="muted">{b}</p></li>' for i, t, b in values)}</ul></div></section>
<section class="section"><div class="wrap narrow">{head_block("Company details", "The company behind Nurcy")}<dl class="table">{''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in details)}</dl></div></section>"""
        + cta_band()
    )
    return page("/about/", "About us · Nurcy", "Nurcy connects families in Bengaluru with registered hospitals for nursing care at home. Operated by Hoardy Labs Private Limited.", body)


def download():
    features = [("calendar", "Book in a few taps", "Your patients and addresses are saved."), ("nav", "Live visit updates", "Know when the nurse is on the way."),
                ("bell", "Notifications", "Confirmations and changes, straight to your phone."), ("receipt", "Receipts and history", "Every booking and receipt in one place."),
                ("users", "Care for family", f"Book for parents, wherever they live in {C['city']}."), ("complaint", "Help built in", "Raise and track complaints from your booking.")]
    status = ("Tap your store below to download Nurcy for free." if ANY_LIVE else "The Nurcy app is launching soon on Google Play and the App Store. The buttons below go live on launch day.")
    stores = json.dumps({"play": C["play_url"] if C["play_live"] else "", "ios": C["appstore_url"] if C["appstore_live"] else ""})
    body = (
        page_hero("The Nurcy app", 'Care at home, <span class="accent">in your pocket.</span>', status, "ink",
                  f'<div style="margin-top:2rem">{store_buttons()}</div><p class="store-note" style="color:rgb(247 244 238 / .7)">Free to download · Android and iPhone</p>')
        + f"""<section class="section"><div class="wrap"><div class="head"><p class="eyebrow">What you get</p><h2>Everything for a home visit, in one app</h2></div>
<ul class="grid g3">{''.join(f'<li class="card media"><span class="tile">{icon(i)}</span><div><h3>{t}</h3><p class="small muted">{b}</p></div></li>' for i, t, b in features)}</ul></div></section>"""
        + f'<script>window.NURCY_STORES={stores};</script>'
    )
    return page("/download/", "Download the Nurcy app", "Get Nurcy for Android and iPhone. Book home nursing from registered Bengaluru hospitals.", body)


def not_found():
    body = page_hero("Page not found", "We couldn't find that page.", "It may have moved. Try the home page, or find an answer in our FAQs.", "",
                     f'<div class="btn-row"><a class="btn btn-ink" href="/">Go to home {ARROW}</a><a class="btn btn-outline" href="/faq/">Read the FAQs</a></div>')
    return page("/404.html", "Page not found · Nurcy", "This page doesn't exist.", body)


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
    draft = '<span class="draft">Draft, pending legal review</span>' if "draft" in version else ""
    others = "".join(f'<li><a class="link" href="/legal/{k}/">{t}</a></li>' for k, t in LEGAL if k != kind)
    content = f"""<section class="page-hero"><div class="wrap"><p class="eyebrow">Legal</p><h1>{title}</h1><p class="muted" style="margin-top:.75rem">Version {e(version)} · {CO['legal_name']}</p>{draft}</div></section>
<section class="section tight-top"><div class="wrap split aside"><article class="legal">{md(fill(body))}</article>
<aside class="card lg" style="position:sticky;top:6rem"><b>Other policies</b><ul style="margin-top:.5rem">{others}</ul><p class="small muted" style="margin-top:1rem">Questions? Email <a href="mailto:{G['email']}">{G['email']}</a>.</p></aside></div></section>"""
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
