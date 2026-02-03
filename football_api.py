import os
import logging
import requests

logger = logging.getLogger(__name__)
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("API_FOOTBALL_API_KEY")
BASE_URL = os.getenv("API_FOOTBALL_BASE_URL", "https://v3.football.api-sports.io")

HEADERS = {
    "x-apisports-key": API_KEY
}

def get_all_live_fixtures():
    """Get all live fixtures globally in one request."""
    url = f"{BASE_URL}/fixtures"
    params = {"live": "all"}
    logger.info("API Request: Getting all live fixtures globally")
    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        data = response.json()
        
        if data.get("errors"):
            logger.error(f"API Error in get_all_live_fixtures: {data['errors']}")
            return []
            
        return data.get("response", [])
    except Exception as e:
        logger.error(f"API Exception in get_all_live_fixtures: {str(e)}")
        return []

def search_teams(team_name):
    """Search for teams and return a list of (id, name, logo, country)."""
    url = f"{BASE_URL}/teams"
    params = {"search": team_name}
    logger.info(f"API Request: Searching for teams with query '{team_name}'")
    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        data = response.json()
        
        # Check for errors in the meta-data from API-Football
        if data.get("errors"):
            logger.error(f"API Error: {data['errors']}")
            return []

        results = []
        if data.get("response"):
            for item in data["response"]:
                team = item["team"]
                results.append({
                    "id": team["id"],
                    "name": team["name"],
                    "country": team["country"],
                    "logo": team["logo"]
                })
            logger.info(f"API Success: Found {len(results)} teams for '{team_name}'")
        else:
            logger.warning(f"API Warning: No teams found for '{team_name}'")
        return results
    except Exception as e:
        logger.error(f"API Exception in search_teams: {str(e)}")
    return []

# def get_live_fixtures(team_ids):
#     """Get live scores and minutes for specific teams."""
#     if not team_ids:
#         return []
#         
#     ids_str = "-".join(map(str, team_ids))
#     url = f"{BASE_URL}/fixtures"
#     params = {"ids": ids_str, "live": "all"}
#     logger.info(f"API Request: Getting live fixtures for IDs: {ids_str}")
#     try:
#         response = requests.get(url, headers=HEADERS, params=params)
#         response.raise_for_status()
#         data = response.json()
#         
#         if data.get("errors"):
#             logger.error(f"API Error in get_live_fixtures: {data['errors']}")
#             return []
#             
#         return data.get("response", [])
#     except Exception as e:
#         logger.error(f"API Exception in get_live_fixtures: {str(e)}")
#         return []

def get_next_goal_odds(fixture_id, is_h1, total_goals):
    """
    Fetch in-play odds for the 'Over/Under' market.
    Full Match: Market ID 36 ('Over/Under Line')
    1st Half: Market ID 49 ('Over/Under (1st Half)')
    """
    url = f"{BASE_URL}/odds/live"
    params = {"fixture": fixture_id}
    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        data = response.json()
        
        odds_list = data.get("response", [])
        if not odds_list:
            return None
            
        target_market_id = 49 if is_h1 else 36
        target_handicap = f"{total_goals + 0.5}"
        
        for odds_info in odds_list:
            markets = odds_info.get("odds", [])
            for market in markets:
                # Check both ID and Name to be safe
                m_id = market.get("id")
                m_name = market.get("name", "")
                
                is_correct_market = (m_id == target_market_id) or \
                                    (is_h1 and "Over/Under (1st Half)" in m_name) or \
                                    (not is_h1 and "Over/Under Line" == m_name)
                                    
                if is_correct_market:
                    values = market.get("values", [])
                    for val in values:
                        if val.get("value") == "Over" and val.get("handicap") == target_handicap:
                            return float(val.get("odd"))
    except Exception as e:
        logger.error(f"API Exception in get_next_goal_odds: {str(e)}")
    return None

def get_live_fixture_for_team(team_id):
    """Fetch live fixtures for a specific team."""
    url = f"{BASE_URL}/fixtures"
    params = {"team": team_id, "live": "all"}
    logger.info(f"API Request: Checking live fixtures for team ID {team_id}")
    try:
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        data = response.json()
        
        if data.get("errors"):
            logger.error(f"API Error in get_live_fixture_for_team: {data['errors']}")
            return None
            
        fixtures = data.get("response", [])
        if fixtures:
            return fixtures[0] # Return the first live fixture found
    except Exception as e:
        logger.error(f"API Exception in get_live_fixture_for_team: {str(e)}")
    return None

def get_fixture_details(fixture_id):
    """Get final details of a fixture to check outcome."""
    url = f"{BASE_URL}/fixtures"
    params = {"id": fixture_id}
    response = requests.get(url, headers=HEADERS, params=params)
    data = response.json()
    return data.get("response", [None])[0]
