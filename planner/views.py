from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .services import build_itinerary
from .agents import load_agents, get_agent_by_id


def home(request):
    """Render the home page with the destination/budget form + agent selector."""
    agents = load_agents()
    return render(request, 'home.html', {'agents': agents})


@csrf_exempt
def generate(request):
    """
    Handle form submission:
    Step 1: READ budget and days from Excel (agent) or manual form input
    Step 2: Geocode / GPS coordinates -> CALL OpenTripMap API
    Step 3: AI Ranking & Budget filtering logic
    Supports JSON response if requested via ?format=json or accept header.
    """
    if request.method in ('POST', 'GET') and (request.GET.get('format') == 'json' or 'application/json' in request.headers.get('Accept', '')):
        agent_id = request.GET.get('agent_id') or request.POST.get('agent_id', '').strip()
        try:
            days = int(request.GET.get('days') or request.POST.get('days', 3))
        except (ValueError, TypeError):
            days = 3
        lat = request.GET.get('lat') or request.POST.get('lat')
        lon = request.GET.get('lon') or request.POST.get('lon')

        if agent_id:
            agent = get_agent_by_id(agent_id)
            if not agent:
                return JsonResponse({'error': f'Agent "{agent_id}" not found.'}, status=404)
            result = build_itinerary(
                destination=agent['destination'],
                budget=agent['budget_usd'],
                days=days,
                interests=agent['interests'],
                allergies=agent['allergies'],
                travel_date=agent['travel_date'],
                user_id=agent['user_id'],
                budget_usd=agent['budget_usd'],
                input_lat=lat,
                input_lon=lon
            )
        else:
            destination = request.GET.get('destination') or request.POST.get('destination', 'Paris').strip()
            try:
                budget = int(request.GET.get('budget') or request.POST.get('budget', 50))
            except (ValueError, TypeError):
                budget = 50
            result = build_itinerary(destination, budget, days=days, input_lat=lat, input_lon=lon)

        if 'error' in result:
            return JsonResponse({'error': result['error']}, status=400)

        return JsonResponse(result.get('outcome_json', {}), json_dumps_params={'indent': 2})

    if request.method == 'POST':
        agent_id = request.POST.get('agent_id', '').strip()
        try:
            days = int(request.POST.get('days', 3))
        except (ValueError, TypeError):
            days = 3
        lat = request.POST.get('lat')
        lon = request.POST.get('lon')

        if agent_id:
            agent = get_agent_by_id(agent_id)
            if not agent:
                agents = load_agents()
                return render(request, 'home.html', {
                    'error': f'Agent "{agent_id}" not found in Excel data.',
                    'agents': agents,
                })

            result = build_itinerary(
                destination=agent['destination'],
                budget=agent['budget_usd'],
                days=days,
                interests=agent['interests'],
                allergies=agent['allergies'],
                travel_date=agent['travel_date'],
                user_id=agent['user_id'],
                budget_usd=agent['budget_usd'],
                input_lat=lat,
                input_lon=lon
            )
        else:
            destination = request.POST.get('destination', '').strip()
            try:
                budget = int(request.POST.get('budget', 0))
            except (ValueError, TypeError):
                budget = 0

            if not destination or budget <= 0:
                agents = load_agents()
                return render(request, 'home.html', {
                    'error': 'Please enter a valid destination and budget (> 0).',
                    'agents': agents,
                })

            result = build_itinerary(destination, budget, days=days, input_lat=lat, input_lon=lon)

        return render(request, 'result.html', result)

    agents = load_agents()
    return render(request, 'home.html', {'agents': agents})


@csrf_exempt
def api_outcome(request):
    """Direct API endpoint returning exact JSON outcome structure required."""
    agent_id = request.GET.get('agent_id', '').strip()
    try:
        days = int(request.GET.get('days', 3))
    except (ValueError, TypeError):
        days = 3
    lat = request.GET.get('lat')
    lon = request.GET.get('lon')

    if agent_id:
        agent = get_agent_by_id(agent_id)
        if not agent:
            return JsonResponse({'error': f'Agent "{agent_id}" not found.'}, status=404)
        result = build_itinerary(
            destination=agent['destination'],
            budget=agent['budget_usd'],
            days=days,
            interests=agent['interests'],
            allergies=agent['allergies'],
            travel_date=agent['travel_date'],
            user_id=agent['user_id'],
            budget_usd=agent['budget_usd'],
            input_lat=lat,
            input_lon=lon
        )
    else:
        destination = request.GET.get('destination', 'Paris').strip()
        try:
            budget = int(request.GET.get('budget', 50))
        except (ValueError, TypeError):
            budget = 50
        result = build_itinerary(destination, budget, days=days, input_lat=lat, input_lon=lon)

    if 'error' in result:
        return JsonResponse({'error': result['error']}, status=400)

    return JsonResponse(result.get('outcome_json', {}), json_dumps_params={'indent': 2})
