"""
services.py — OpenTripMap API integration and budget filtering logic.

Uses Nominatim (free) for geocoding or direct GPS coordinates, OpenTripMap API for attractions,
and includes fallback sample data for demo reliability.
Filters attractions into free, affordable, and skipped categories.
Produces formatted Outcome JSON matching API specification.
"""

import os
import requests
import json
import hashlib

# ──────────────────────────────────────────────
# OpenTripMap API Key
# Register at https://opentripmap.io/ for your own key
# ──────────────────────────────────────────────
API_KEY = os.getenv('OPENTRIPMAP_API_KEY', '5ae2e3f221c38a28845f05b6aed86e74a0fb70d9f8d7b8e42b4b0839')
BASE_URL = 'https://api.opentripmap.com/0.1/en/places'

# ──────────────────────────────────────────────
# Estimated entry fees (USD) by attraction kind
# ──────────────────────────────────────────────
PRICE_MAP = {
    'beaches': 0,
    'gardens_and_parks': 0,
    'natural': 0,
    'urban_environment': 0,
    'squares': 0,
    'marketplaces': 0,
    'historic': 5,
    'monuments_and_memorials': 3,
    'churches': 0,
    'mosques': 0,
    'temples': 3,
    'fortifications': 5,
    'archaeology': 8,
    'museums': 12,
    'art_galleries': 10,
    'zoos': 15,
    'aquariums': 18,
    'planetariums': 12,
    'amusement_parks': 40,
    'water_parks': 30,
    'sport': 15,
    'theatres_and_entertainments': 20,
}

# ──────────────────────────────────────────────
# FALLBACK SAMPLE DATA for demo reliability
# ──────────────────────────────────────────────
SAMPLE_ATTRACTIONS = {
    'india': [
        {'id': 'xid_ind_1', 'name': 'Taj Mahal Exterior & Gardens', 'price': 0, 'kinds': 'monuments, historic, architecture', 'description': 'Iconic white marble mausoleum visible from riverside gardens.', 'lat': 27.1751, 'lon': 78.0421},
        {'id': 'xid_ind_2', 'name': 'India Gate Memorial', 'price': 0, 'kinds': 'monuments, historic, parks', 'description': 'War memorial arch in New Delhi surrounded by lawns.', 'lat': 28.6129, 'lon': 77.2295},
        {'id': 'xid_ind_3', 'name': 'Gateway of India', 'price': 0, 'kinds': 'monuments, architecture, urban_environment', 'description': 'Historic 20th-century arch monument overlooking the Arabian Sea in Mumbai.', 'lat': 18.9220, 'lon': 72.8347},
        {'id': 'xid_ind_4', 'name': 'Red Fort (Qila-e-Mubarak)', 'price': 7, 'kinds': 'historic, fortifications, architecture', 'description': 'Historic Mughal fortress in Old Delhi.', 'lat': 28.6562, 'lon': 77.2410},
        {'id': 'xid_ind_5', 'name': 'Qutub Minar Complex', 'price': 8, 'kinds': 'historic, architecture, monuments', 'description': 'UNESCO World Heritage brick minaret and ancient ruins.', 'lat': 28.5245, 'lon': 77.1855},
        {'id': 'xid_ind_6', 'name': 'Lotus Temple', 'price': 0, 'kinds': 'temples, architecture, parks', 'description': 'Bahá\'í House of Worship famous for its flowerlike shape.', 'lat': 28.5535, 'lon': 77.2588},
    ],
    'paris': [
        {'id': 'xid_192837', 'name': 'Jardin du Luxembourg', 'price': 0, 'kinds': 'parks, natural, outdoor', 'description': 'A beautiful historic public park in the 6th arrondissement.', 'lat': 48.8462, 'lon': 2.3371},
        {'id': 'xid_992831', 'name': 'The Louvre Museum', 'price': 24, 'kinds': 'museums, art, indoor', 'description': 'World\'s largest art museum.', 'lat': 48.8606, 'lon': 2.3376},
        {'id': 'xid_883712', 'name': 'Eiffel Tower (Summit Access)', 'price': 32, 'kinds': 'monuments, architecture, observation_deck', 'description': 'Famous iron tower, highest viewing deck.', 'lat': 48.8584, 'lon': 2.2945},
        {'id': 'xid_774621', 'name': 'Catacombs of Paris', 'price': 16, 'kinds': 'history, underground, museum', 'description': 'Underground ossuaries holding the remains of millions.', 'lat': 48.8338, 'lon': 2.3324},
        {'id': 'xid_552199', 'name': 'Père Lachaise Cemetery', 'price': 0, 'kinds': 'history, monuments, outdoor', 'description': 'Historic cemetery where famous figures are buried.', 'lat': 48.8614, 'lon': 2.3933},
        {'id': 'xid_102938', 'name': 'Notre-Dame Cathedral Area', 'price': 0, 'kinds': 'churches, historic', 'description': 'Historic cathedral area on Île de la Cité, free to walk around.', 'lat': 48.8530, 'lon': 2.3499},
        {'id': 'xid_483920', 'name': 'Sacré-Cœur Basilica', 'price': 0, 'kinds': 'churches, historic', 'description': 'Stunning basilica atop Montmartre hill with panoramic views.', 'lat': 48.8867, 'lon': 2.3431},
        {'id': 'xid_583921', 'name': 'Musée d\'Orsay', 'price': 14, 'kinds': 'museums, art_galleries', 'description': 'Impressionist masterpieces in a former railway station.', 'lat': 48.8600, 'lon': 2.3266},
    ],
    'tokyo': [
        {'id': 'xid_201928', 'name': 'Meiji Shrine', 'price': 0, 'kinds': 'temples, historic, parks', 'description': 'Serene Shinto shrine surrounded by a forested area in Shibuya.', 'lat': 35.6764, 'lon': 139.6993},
        {'id': 'xid_201929', 'name': 'Senso-ji Temple', 'price': 0, 'kinds': 'temples, historic, cultural', 'description': 'Tokyo\'s oldest temple in Asakusa with iconic Thunder Gate.', 'lat': 35.7148, 'lon': 139.7967},
        {'id': 'xid_201930', 'name': 'Ueno Park', 'price': 0, 'kinds': 'parks, natural, outdoor', 'description': 'Spacious public park with museums, temples, and a zoo.', 'lat': 35.7146, 'lon': 139.7732},
        {'id': 'xid_201931', 'name': 'Shibuya Crossing', 'price': 0, 'kinds': 'urban_environment, outdoor', 'description': 'The world\'s busiest pedestrian crossing — a must-see spectacle.', 'lat': 35.6595, 'lon': 139.7004},
        {'id': 'xid_201932', 'name': 'Akihabara Electric Town', 'price': 0, 'kinds': 'urban_environment, marketplaces', 'description': 'Anime, manga, and electronics paradise. Free to explore!', 'lat': 35.7023, 'lon': 139.7745},
        {'id': 'xid_201933', 'name': 'Tokyo National Museum', 'price': 8, 'kinds': 'museums, art, indoor', 'description': 'Japan\'s largest art museum with extensive Asian art collection.', 'lat': 35.7189, 'lon': 139.7765},
        {'id': 'xid_201934', 'name': 'TeamLab Borderless', 'price': 25, 'kinds': 'museums, art, indoor', 'description': 'Immersive digital art museum — stunning but pricey.', 'lat': 35.6265, 'lon': 139.7823},
        {'id': 'xid_201935', 'name': 'Tokyo Skytree', 'price': 18, 'kinds': 'observation_deck, architecture', 'description': '634m tall broadcasting tower with observation deck.', 'lat': 35.7101, 'lon': 139.8107},
    ],
    'rome': [
        {'id': 'xid_301928', 'name': 'Pantheon', 'price': 0, 'kinds': 'historic, architecture, churches', 'description': 'Ancient Roman temple turned church with its famous open dome. Free entry.', 'lat': 41.8986, 'lon': 12.4769},
        {'id': 'xid_301929', 'name': 'Trevi Fountain', 'price': 0, 'kinds': 'monuments, historic, outdoor', 'description': 'Iconic Baroque fountain — toss a coin and make a wish!', 'lat': 41.9009, 'lon': 12.4833},
        {'id': 'xid_301930', 'name': 'Spanish Steps', 'price': 0, 'kinds': 'historic, architecture, outdoor', 'description': 'Famous monumental stairway of 135 steps connecting piazzas.', 'lat': 41.9060, 'lon': 12.4828},
        {'id': 'xid_301931', 'name': 'Piazza Navona', 'price': 0, 'kinds': 'squares, architecture, outdoor', 'description': 'Stunning Baroque square with Bernini\'s Fountain of the Four Rivers.', 'lat': 41.8992, 'lon': 12.4731},
        {'id': 'xid_301932', 'name': 'Villa Borghese Gardens', 'price': 0, 'kinds': 'parks, natural, outdoor', 'description': 'Large landscaped garden in the heart of Rome. Perfect for a walk.', 'lat': 41.9142, 'lon': 12.4921},
        {'id': 'xid_301933', 'name': 'Roman Forum', 'price': 16, 'kinds': 'historic, archaeology, outdoor', 'description': 'Ancient government center of the Roman Empire.', 'lat': 41.8925, 'lon': 12.4853},
        {'id': 'xid_301934', 'name': 'Colosseum', 'price': 16, 'kinds': 'historic, archaeology, monuments', 'description': 'Iconic amphitheatre and symbol of Imperial Rome.', 'lat': 41.8902, 'lon': 12.4922},
        {'id': 'xid_301935', 'name': 'Vatican Museums', 'price': 17, 'kinds': 'museums, art, indoor', 'description': 'Vast art collection including the Sistine Chapel.', 'lat': 41.9065, 'lon': 12.4536},
    ],
    'new york': [
        {'id': 'xid_401928', 'name': 'Central Park', 'price': 0, 'kinds': 'parks, natural, outdoor', 'description': 'Iconic 843-acre urban park in the heart of Manhattan.', 'lat': 40.7829, 'lon': -73.9654},
        {'id': 'xid_401929', 'name': 'Brooklyn Bridge Walk', 'price': 0, 'kinds': 'historic, architecture, outdoor', 'description': 'Walk across the iconic 1883 suspension bridge for stunning skyline views.', 'lat': 40.7061, 'lon': -73.9969},
        {'id': 'xid_401930', 'name': 'Times Square', 'price': 0, 'kinds': 'urban_environment, outdoor', 'description': 'The neon-lit crossroads of the world. Free to experience!', 'lat': 40.7580, 'lon': -73.9855},
        {'id': 'xid_401931', 'name': 'High Line Park', 'price': 0, 'kinds': 'parks, urban_environment, outdoor', 'description': 'Elevated linear park built on a former freight rail line.', 'lat': 40.7480, 'lon': -74.0048},
        {'id': 'xid_401932', 'name': 'Staten Island Ferry', 'price': 0, 'kinds': 'urban_environment, outdoor', 'description': 'Free ferry ride with views of Statue of Liberty and Manhattan skyline.', 'lat': 40.6437, 'lon': -74.0724},
        {'id': 'xid_401933', 'name': 'Metropolitan Museum of Art', 'price': 25, 'kinds': 'museums, art, indoor', 'description': 'World\'s largest art museum with 2 million works spanning 5,000 years.', 'lat': 40.7794, 'lon': -73.9632},
        {'id': 'xid_401934', 'name': 'Top of the Rock', 'price': 40, 'kinds': 'observation_deck, architecture', 'description': 'Observation deck at Rockefeller Center with stunning city views.', 'lat': 40.7587, 'lon': -73.9787},
    ],
    'london': [
        {'id': 'xid_501928', 'name': 'British Museum', 'price': 0, 'kinds': 'museums, history, indoor', 'description': 'World-class museum of human history and culture. Always free.', 'lat': 51.5194, 'lon': -0.1270},
        {'id': 'xid_501929', 'name': 'Hyde Park', 'price': 0, 'kinds': 'parks, natural, outdoor', 'description': 'One of London\'s largest royal parks, perfect for a morning jog.', 'lat': 51.5073, 'lon': -0.1657},
        {'id': 'xid_501930', 'name': 'Tate Modern', 'price': 0, 'kinds': 'museums, art, indoor', 'description': 'Free modern art gallery in a converted power station on the Thames.', 'lat': 51.5076, 'lon': -0.0994},
        {'id': 'xid_501931', 'name': 'National Gallery', 'price': 0, 'kinds': 'museums, art, indoor', 'description': 'Over 2,300 paintings spanning the 13th to 20th centuries. Free entry.', 'lat': 51.5089, 'lon': -0.1283},
        {'id': 'xid_501932', 'name': 'Borough Market', 'price': 0, 'kinds': 'marketplaces, food, outdoor', 'description': 'London\'s most renowned food market — free to browse!', 'lat': 51.5055, 'lon': -0.0910},
        {'id': 'xid_501933', 'name': 'Tower of London', 'price': 28, 'kinds': 'historic, architecture, monuments', 'description': 'Historic castle and home of the Crown Jewels.', 'lat': 51.5081, 'lon': -0.0759},
        {'id': 'xid_501934', 'name': 'London Eye', 'price': 30, 'kinds': 'observation_deck, architecture', 'description': 'Giant Ferris wheel on the South Bank of the Thames.', 'lat': 51.5033, 'lon': -0.1196},
    ],
}


def _estimate_price(kinds_str):
    if not kinds_str:
        return 0
    kinds = [k.strip().lower() for k in kinds_str.split(',')]
    for kind in kinds:
        if kind in PRICE_MAP:
            return PRICE_MAP[kind]
    return 3


def _get_city_key(destination):
    return destination.split(',')[0].strip().lower()


def get_coordinates(destination, input_lat=None, input_lon=None):
    """
    Convert city -> coordinates using Nominatim or direct GPS inputs.
    """
    if input_lat is not None and input_lon is not None:
        try:
            return float(input_lat), float(input_lon)
        except (ValueError, TypeError):
            pass

    # Check if destination string itself contains "lat, lon"
    if ',' in destination:
        parts = destination.split(',')
        try:
            return float(parts[0].strip()), float(parts[1].strip())
        except ValueError:
            pass

    try:
        resp = requests.get(
            'https://nominatim.openstreetmap.org/search',
            params={'q': destination, 'format': 'json', 'limit': 1},
            headers={'User-Agent': 'BrokeBackpackerAI/1.0'},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        if data:
            return float(data[0]['lat']), float(data[0]['lon'])
    except (requests.RequestException, ValueError, KeyError, IndexError):
        pass

    try:
        resp = requests.get(
            f'{BASE_URL}/geoname',
            params={'name': destination, 'apikey': API_KEY},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get('lat'), data.get('lon')
    except (requests.RequestException, ValueError, KeyError):
        pass

    return None, None


def get_attractions_from_api(lat, lon, radius=5000, limit=25, kinds='interesting_places'):
    url = f'{BASE_URL}/radius'
    params = {
        'radius': radius,
        'lon': lon,
        'lat': lat,
        'kinds': kinds,
        'format': 'json',
        'limit': limit,
        'apikey': API_KEY,
    }

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        places = resp.json()
        return [p for p in places if p.get('name', '').strip()]
    except (requests.RequestException, ValueError):
        return []


def get_place_details(xid):
    url = f'{BASE_URL}/xid/{xid}'
    params = {'apikey': API_KEY}
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except (requests.RequestException, ValueError):
        return {}


def _get_sample_attractions(destination):
    city_key = _get_city_key(destination)
    if city_key in SAMPLE_ATTRACTIONS:
        return SAMPLE_ATTRACTIONS[city_key]
    # Default fallback for unrecognised worldwide cities
    return [
        {'id': f'xid_gen_1_{city_key}', 'name': f'{destination.title()} City Center Plaza', 'price': 0, 'kinds': 'squares, urban_environment, outdoor', 'description': f'The vibrant public gathering square in the heart of {destination.title()}.', 'lat': 0.0, 'lon': 0.0},
        {'id': f'xid_gen_2_{city_key}', 'name': f'Historic Heritage Walk of {destination.title()}', 'price': 0, 'kinds': 'historic, architecture, outdoor', 'description': 'Free guided or self-guided walking tour through historic streets.', 'lat': 0.0, 'lon': 0.0},
        {'id': f'xid_gen_3_{city_key}', 'name': f'{destination.title()} Central Botanical Gardens', 'price': 0, 'kinds': 'parks, natural, outdoor', 'description': 'Peaceful green park perfect for relaxing and strolling.', 'lat': 0.0, 'lon': 0.0},
        {'id': f'xid_gen_4_{city_key}', 'name': f'{destination.title()} National Museum of History', 'price': 10, 'kinds': 'museums, history, indoor', 'description': 'Comprehensive cultural exhibits and regional history.', 'lat': 0.0, 'lon': 0.0},
        {'id': f'xid_gen_5_{city_key}', 'name': f'Observation Tower & Panorama Deck', 'price': 18, 'kinds': 'observation_deck, architecture', 'description': 'Panoramic views of the skyline and surrounding landscape.', 'lat': 0.0, 'lon': 0.0},
    ]


def _generate_xid(name):
    h = int(hashlib.md5(name.encode('utf-8')).hexdigest()[:6], 16)
    return f"xid_{100000 + (h % 900000)}"


def build_itinerary(destination, budget, days=1, interests=None, allergies=None,
                    travel_date='', user_id='', budget_usd=0, input_lat=None, input_lon=None):
    """
    Main AI Budget Planner logic:
    1. Geocoding API / GPS (Convert destination -> lat/lon)
    2. OpenTripMap API (Get attractions around coordinates)
    3. AI Ranking (Rank Free attractions first, prioritize high rating)
    4. Budget Planner (Filter free/cheap attractions within total budget)
    5. Generate Outcome JSON matching user spec.
    """
    from .agents import interests_to_kinds

    days = max(int(days or 1), 1)
    total_budget = budget * days if not budget_usd else budget_usd * days

    enriched = []

    # Step 1 & 2: Geocode & Fetch API
    lat, lon = get_coordinates(destination, input_lat, input_lon)
    if lat is not None and lon is not None:
        if interests:
            kinds = interests_to_kinds(interests)
        else:
            kinds = 'interesting_places'

        raw_places = get_attractions_from_api(lat, lon, kinds=kinds)
        if not raw_places and kinds != 'interesting_places':
            raw_places = get_attractions_from_api(lat, lon, kinds='interesting_places')

        for place in raw_places:
            details = get_place_details(place.get('xid', ''))
            point = place.get('point', {})
            p_lat = point.get('lat', lat)
            p_lon = point.get('lon', lon)
            p_name = place.get('name', 'Unknown')
            p_xid = place.get('xid') or _generate_xid(p_name)
            p_rate = place.get('rate', 0)

            place_kinds = place.get('kinds', '')
            matched_interests = _match_interests(place_kinds, interests)

            entry = {
                'id': p_xid,
                'name': p_name,
                'kinds': place_kinds.replace(',', ', '),
                'price': _estimate_price(place_kinds),
                'currency': 'USD',
                'rate': p_rate,
                'description': (
                    details.get('wikipedia_extracts', {}).get('text', '')
                    or details.get('info', {}).get('descr', '')
                    or 'A notable attraction worth exploring.'
                )[:200],
                'coordinates': {'lat': p_lat, 'lon': p_lon},
                'lat': p_lat,
                'lon': p_lon,
                'maps_url': f"https://www.google.com/maps/search/?api=1&query={p_lat},{p_lon}",
                'matched_interests': matched_interests,
            }
            enriched.append(entry)

    # Fallback to sample data if API returned nothing
    if not enriched:
        sample = _get_sample_attractions(destination)
        for i, s in enumerate(sample):
            matched_interests = _match_interests(s.get('kinds', ''), interests)
            p_name = s['name']
            p_xid = s.get('id') or _generate_xid(p_name)
            p_lat = s.get('lat', lat or 0.0)
            p_lon = s.get('lon', lon or 0.0)
            entry = {
                'id': p_xid,
                'name': p_name,
                'kinds': s.get('kinds', '').replace(',', ', '),
                'price': s['price'],
                'currency': 'USD',
                'rate': 7 - i,  # simulated popularity ranking
                'description': s.get('description', 'A popular local attraction.'),
                'coordinates': {'lat': p_lat, 'lon': p_lon},
                'lat': p_lat,
                'lon': p_lon,
                'maps_url': f"https://www.google.com/maps/search/?api=1&query={p_lat},{p_lon}",
                'matched_interests': matched_interests,
            }
            enriched.append(entry)

    # Step 3: AI Ranking — Free attractions first, then sorted by popularity/rating
    enriched.sort(key=lambda x: (x['price'] > 0, x['price'], -x.get('rate', 0)))

    # Step 4: Budget Planner filtering
    remaining_budget = total_budget
    free_places = []
    paid_places = []
    skipped = []

    for place in enriched:
        if place['price'] == 0:
            free_places.append(place)
        elif place['price'] <= remaining_budget:
            paid_places.append(place)
            remaining_budget -= place['price']
        else:
            skipped.append(place)

    # Step 5: Exact Outcome JSON matching requested specification
    outcome_dict = {
        "city": destination.title(),
        "total_attractions_found": len(enriched),
        "attractions": [
            {
                "id": p["id"],
                "name": p["name"],
                "kinds": p["kinds"],
                "description": p["description"],
                "coordinates": p["coordinates"],
                "price": p["price"],
                "currency": p["currency"]
            }
            for p in enriched
        ]
    }
    outcome_json_str = json.dumps(outcome_dict, indent=2, ensure_ascii=False)

    spent = total_budget - remaining_budget
    if spent == 0:
        score = 'Excellent — All Free! 🎉'
    elif remaining_budget >= total_budget * 0.5:
        score = 'Excellent 🌟'
    elif remaining_budget >= total_budget * 0.2:
        score = 'Good 👍'
    elif remaining_budget >= 0:
        score = 'Tight 💸'
    else:
        score = 'Over Budget ⚠️'

    lunch_estimate = min(int(total_budget * 0.3), 20 * days)

    return {
        'destination': destination.title(),
        'budget': budget,
        'days': days,
        'total_budget': total_budget,
        'budget_usd': budget_usd if budget_usd else budget,
        'free_places': free_places,
        'paid_places': paid_places,
        'skipped': skipped,
        'remaining_budget': remaining_budget,
        'lunch_estimate': lunch_estimate,
        'budget_score': score,
        'total_places': len(enriched),
        'outcome_json': outcome_dict,
        'outcome_json_str': outcome_json_str,
        'user_id': user_id,
        'travel_date': travel_date,
        'interests': interests or [],
        'interests_str': ', '.join(interests) if interests else '',
        'allergies': allergies or [],
        'allergies_str': ', '.join(allergies) if allergies else 'None',
    }


def _match_interests(kinds_str, interests):
    if not interests:
        return []
    from .agents import INTEREST_TO_KINDS
    place_kinds = kinds_str.lower()
    matched = []
    for interest in interests:
        key = interest.lower().strip()
        mapped = INTEREST_TO_KINDS.get(key, '')
        if any(mk.strip() in place_kinds for mk in mapped.split(',') if mk.strip()):
            matched.append(interest)
    return matched
