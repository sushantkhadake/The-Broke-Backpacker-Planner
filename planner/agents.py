"""
agents.py — Loads student agent profiles from the Excel data file.

Reads the Agent Data.xlsx spreadsheet and exposes agent profiles
as a list of dictionaries for use in views and templates.
"""

import os
from datetime import datetime

import openpyxl


# Path to the Excel file
EXCEL_PATH = os.path.join(
    os.path.dirname(__file__), 'Static', 'Agent Data.xlsx'
)


def load_agents():
    """
    Load all agent profiles from the Excel spreadsheet.
    Returns a list of dicts with normalised keys.
    """
    if not os.path.exists(EXCEL_PATH):
        return []

    wb = openpyxl.load_workbook(EXCEL_PATH, read_only=True, data_only=True)
    ws = wb.active

    rows = list(ws.iter_rows(min_row=1, values_only=True))
    if len(rows) < 2:
        return []

    headers = [str(h).strip() for h in rows[0]]
    agents = []

    for row in rows[1:]:
        raw = dict(zip(headers, row))

        # Parse travel date
        travel_date = raw.get('Travel_Date', '')
        if isinstance(travel_date, datetime):
            travel_date = travel_date.strftime('%Y-%m-%d')
        else:
            travel_date = str(travel_date).strip()

        # Parse budget (USD)
        try:
            budget_usd = float(raw.get('Daily_Budget_USD', 0))
        except (ValueError, TypeError):
            budget_usd = 0

        # Parse interests into a list
        interests_str = str(raw.get('User_Interests', '') or '')
        interests = [i.strip() for i in interests_str.split(',') if i.strip()]

        # Parse allergies
        allergies_str = str(raw.get('Dietary_Allergies', '') or '')
        if allergies_str.lower() in ('none', ''):
            allergies = []
        else:
            allergies = [a.strip() for a in allergies_str.split(',') if a.strip()]

        agent = {
            'user_id': str(raw.get('User_ID', '')).strip(),
            'destination': str(raw.get('Destination_City', '')).strip(),
            'travel_date': travel_date,
            'budget_usd': budget_usd,
            'allergies': allergies,
            'allergies_str': ', '.join(allergies) if allergies else 'None',
            'interests': interests,
            'interests_str': ', '.join(interests) if interests else 'General',
        }
        agents.append(agent)

    wb.close()
    return agents


def get_agent_by_id(user_id):
    """Return a single agent dict by User_ID, or None."""
    for agent in load_agents():
        if agent['user_id'] == user_id:
            return agent
    return None


# ──────────────────────────────────────────────
# Map user interests → OpenTripMap 'kinds' filter
# ──────────────────────────────────────────────
INTEREST_TO_KINDS = {
    'history':              'historic,fortifications,monuments_and_memorials,archaeology',
    'art':                  'art_galleries,museums',
    'nature':               'natural,gardens_and_parks,beaches',
    'anime':                'cultural,urban_environment',
    'technology':           'museums,industrial_facilities',
    'food':                 'foods,marketplaces',
    'architecture':         'architecture,historic,urban_environment',
    'theater':              'theatres_and_entertainments',
    'theatre':              'theatres_and_entertainments',
    'museums':              'museums',
    'nightlife':            'nightclubs,bars',
    'literature':           'libraries,museums',
    'pubs':                 'pubs,bars',
    'beaches':              'beaches',
    'temples':              'temples,churches,mosques',
    'traditional culture':  'cultural,historic,temples',
    'cycling':              'sport,urban_environment',
    'canals':               'waterways,urban_environment',
    'wildlife':             'zoos,natural',
    'surfing':              'sport,beaches',
    'hiking':               'natural,mountains',
    'wine':                 'wineries,foods',
}


def interests_to_kinds(interests):
    """
    Convert a list of user interest strings to a comma-separated
    OpenTripMap 'kinds' filter string.
    Falls back to 'interesting_places' if nothing matches.
    """
    kinds_set = set()
    for interest in interests:
        key = interest.lower().strip()
        if key in INTEREST_TO_KINDS:
            for k in INTEREST_TO_KINDS[key].split(','):
                kinds_set.add(k.strip())

    if not kinds_set:
        return 'interesting_places'

    return ','.join(sorted(kinds_set))
