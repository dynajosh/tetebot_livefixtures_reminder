import asyncio
import database
import football_api
from telegram.ext import ContextTypes
from datetime import datetime
import os
import logging

logger = logging.getLogger(__name__)

# We'll track fixtures that have already sent an alert today to avoid double alerts
sent_alerts = set()

async def monitor_matches(context: ContextTypes.DEFAULT_TYPE):
    """Main loop for monitoring matches."""
    chat_id = context.job.chat_id
    teams = database.get_teams()
    if not teams:
        return

    # 1. Fetch Active Fixtures Queue from Database
    active_fixtures = database.get_active_fixtures()
    
    if not active_fixtures:
        return

    # 3. Monitor the Active Queue
    for fixture_id, tid, team_name, selection_type in active_fixtures:
        # Fetch current data for this specific fixture
        fixture_data = football_api.get_fixture_details(fixture_id)
        
        if not fixture_data:
            continue
            
        status = fixture_data["fixture"]["status"]["short"]
        
        # 4. Check if Match Ended or Flag Period Ended -> Remove from Queue
        # FT = Finished, AET = After Extra Time, PEN = Penalty
        is_ended = status in ["FT", "AET", "PEN", "PST", "CANC", "ABD"]
        
        # If H1 and we are past Halftime
        if selection_type == "H1" and status in ["HT", "2H", "ET", "P", "FT"]:
            # If we haven't resolved outcome yet, do it now
            if fixture_id in sent_alerts:
                 check_and_update_outcome(fixture_id)
            database.remove_active_fixture(fixture_id)
            if fixture_id in sent_alerts: sent_alerts.remove(fixture_id)
            logger.info(f"Fixture {fixture_id} (H1) removed from queue. Status: {status}")
            continue

        if is_ended:
            if fixture_id in sent_alerts:
                check_and_update_outcome(fixture_id)
            database.remove_active_fixture(fixture_id)
            if fixture_id in sent_alerts: sent_alerts.remove(fixture_id)
            logger.info(f"Fixture {fixture_id} removed from queue. Status: {status}")
            continue

        # Skip if we already sent an alert but match is still ongoing
        if fixture_id in sent_alerts:
            continue

        # 5. Monitoring Logic (Minute, Score, Odds)
        minutes = fixture_data["fixture"]["status"]["elapsed"]
        goals_home = fixture_data["goals"].get("home", 0)
        goals_away = fixture_data["goals"].get("away", 0)
        total_goals = (goals_home or 0) + (goals_away or 0)
        
        is_h1 = (selection_type == "H1")
        if is_h1:
            if not (19 <= minutes <= 45) or total_goals != 0:
                continue
        else:
            if minutes < 60:
                continue

        # Check Odds
        next_goal_odd = football_api.get_next_goal_odds(fixture_id, is_h1, total_goals)
        
        if next_goal_odd and next_goal_odd >= 2.0:
            score = f"{goals_home}-{goals_away}"
            target_line = f"Over {total_goals + 0.5}"
            message = (
                f"🚨 *Next Goal Alert!* 🚨\n\n"
                f"🏟 Match: {fixture_data['teams']['home']['name']} vs {fixture_data['teams']['away']['name']}\n"
                f"⏱ Minute: {minutes}'\n"
                f"🔢 Score: {score}\n"
                f"⚖️ Market: *{target_line}*\n"
                f"📈 Odds: *{next_goal_odd}*\n"
                f"🏳 Flag: {selection_type}\n\n"
                f"Team tracked: {team_name}"
            )
            await context.bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")
            
            database.add_alert(fixture_id, tid, team_name, selection_type, score, total_goals, next_goal_odd)
            sent_alerts.add(fixture_id)
            # User wants to stop tracking after market condition is met
            database.remove_active_fixture(fixture_id)
            logger.info(f"Fixture {fixture_id} alerted and removed from active monitoring.")

def check_and_update_outcome(fixture_id):
    """Checks if a goal was scored AFTER the alert was sent."""
    alert_info = database.get_pending_alert(fixture_id)
    if not alert_info:
        return

    selection_type, goals_at_alert = alert_info
    fixture_data = football_api.get_fixture_details(fixture_id)
    
    if not fixture_data:
        return
        
    # Get final scores based on selection type
    scores = fixture_data.get("score", {})
    home_final = 0
    away_final = 0
    
    if selection_type == "H1":
        # Check halftime score
        ht_scores = scores.get("halftime", {})
        home_final = ht_scores.get("home")
        away_final = ht_scores.get("away")
    else:
        # Check fulltime score
        ft_scores = scores.get("fulltime", {})
        home_final = ft_scores.get("home")
        away_final = ft_scores.get("away")

    # If scores are null (match cancelled?), keep pending or mark as unknown
    if home_final is None or away_final is None:
        return

    final_total_goals = home_final + away_final
    outcome = "Win" if final_total_goals > goals_at_alert else "Loss"
    
    database.update_alert_outcome(fixture_id, outcome)
    logger.info(f"Fixture {fixture_id} resolved as {outcome} ({selection_type}). Final: {home_final}-{away_final}")
