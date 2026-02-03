from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
import database
import football_api
import logging

logger = logging.getLogger(__name__)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "⚽ *Football Monitoring Bot*\n\n"
        "Commands:\n"
        "/add <team_name> [H1] - Add team (optional H1 flag for first half only)\n"
        "/remove <team_name> - Remove team from watchlist\n"
        "/list - Show your watched teams\n"
        "/history - Show recent alerts and results\n"
        "\n*Logic:*\n"
        "- Full Match: Scans after 60th minute if drawing.\n"
        "- H1 Flag: Scans after 15th minute if drawing.\n"
        "- Notification sent if 'Next Goal' odds >= 2.0."
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")

async def add_team(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /add <team_name> [H1]")
        return

    logger.info(f"User command: /add {' '.join(context.args)}")
    h1 = "H1" in [arg.upper() for arg in context.args]
    h1_val = 1 if h1 else 0
    
    # Clean up team name
    team_query = " ".join([arg for arg in context.args if arg.upper() != "H1"])
    
    await update.message.reply_text(f"🔍 Searching for '{team_query}'...")
    try:
        results = football_api.search_teams(team_query)
        
        if not results:
            await update.message.reply_text(f"❌ No teams found for '{team_query}'.")
            return

        if len(results) == 1:
            team = results[0]
            database.add_team(team["id"], team["name"], h1)
            mode = "1st Half Only" if h1 else "Full Match"
            
            # Check for live match and add to active queue
            live_fixture = football_api.get_live_fixture_for_team(team["id"])
            queue_text = ""
            if live_fixture:
                fixture_id = live_fixture["fixture"]["id"]
                selection_type = "H1" if h1 else "Full"
                database.add_active_fixture(fixture_id, team["id"], team["name"], selection_type)
                queue_text = f"\n🔥 *Monitoring Started!* (FID: `{fixture_id}`)"

            await update.message.reply_text(f"✅ Added *{team['name']}* ({mode}){queue_text}", parse_mode="Markdown")
        else:
            # Show top 5 results as buttons
            keyboard = []
            for team in results[:8]: # Limit to 8 to avoid huge keyboard
                callback_data = f"team:{team['id']}:{h1_val}"
                btn_text = f"{team['name']} ({team['country']})"
                keyboard.append([InlineKeyboardButton(btn_text, callback_data=callback_data)])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                "Multiple teams found. Please select the correct one:",
                reply_markup=reply_markup
            )
            
    except Exception as e:
        logger.error(f"Error in add_team handler: {str(e)}")
        await update.message.reply_text("❌ An error occurred while searching for the team.")

async def team_selection_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle team selection from inline keyboard."""
    query = update.callback_query
    await query.answer()
    
    data = query.data.split(":")
    if data[0] != "team":
        return
        
    team_id = int(data[1])
    h1 = bool(int(data[2]))
    
    # Get team name from the button text (clean it up)
    # Button text was: "Team Name (Country)"
    full_text = query.message.reply_markup.inline_keyboard[0][0].text # This is wrong if it's not the first button
    # Better: find the button that was clicked
    selected_name = "Selected Team"
    for row in query.message.reply_markup.inline_keyboard:
        for button in row:
            if button.callback_data == query.data:
                selected_name = button.text.split(" (")[0] # Remove country part
                break

    database.add_team(team_id, selected_name, h1)
    mode = "1st Half Only" if h1 else "Full Match"
    
    # Check for live match immediately
    live_fixture = football_api.get_live_fixture_for_team(team_id)
    if live_fixture:
        fixture_id = live_fixture["fixture"]["id"]
        selection_type = "H1" if h1 else "Full"
        database.add_active_fixture(fixture_id, team_id, selected_name, selection_type)
        
        home = live_fixture["teams"]["home"]["name"]
        away = live_fixture["teams"]["away"]["name"]
        score = f"{live_fixture['goals']['home']}-{live_fixture['goals']['away']}"
        elapsed = live_fixture["fixture"]["status"]["elapsed"]
        live_text = f"\n\n🔥 *Monitoring Started!*\n{home} vs {away}\nScore: {score}\nMinute: {elapsed}'\nFixture ID: `{fixture_id}`"

    await query.edit_message_text(
        text=f"✅ Added *{selected_name}* ({mode}){live_text}",
        parse_mode="Markdown"
    )
    logger.info(f"Team {selected_name} ({team_id}) added. Live match: {bool(live_fixture)}")

async def remove_team(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /remove <team_name>")
        return

    team_name = " ".join(context.args)
    # Since we store by ID, we might need a search or just match by name in DB
    # For simplicity, let's search API again or just search DB names
    teams = database.get_teams()
    target_id = None
    for tid, name, h1 in teams:
        if team_name.lower() in name.lower():
            target_id = tid
            team_name = name
            break
            
    if target_id:
        database.remove_team(target_id)
        await update.message.reply_text(f"🗑 Removed *{team_name}*", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ Team '{team_name}' not found in your list.")

async def list_teams(update: Update, context: ContextTypes.DEFAULT_TYPE):
    fixtures = database.get_active_fixtures()
    if not fixtures:
        await update.message.reply_text("There are no teams currently being monitored in live matches.")
        return

    text = "*Currently Monitoring:*\n"
    for fid, tid, name, selection_type in fixtures:
        text += f"- {name} ({selection_type}) | FID: `{fid}`\n"
    await update.message.reply_text(text, parse_mode="Markdown")

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history_data = database.get_history()
    if not history_data:
        await update.message.reply_text("No alert history yet.")
        return

    text = "*Recent Alerts:*\n"
    for name, ts, score, odds, outcome in history_data:
        icon = "✅" if outcome == "Win" else "❌" if outcome == "Loss" else "⏳"
        text += f"{icon} {name} | {score} | Odds: {odds} | {outcome}\n"
    await update.message.reply_text(text, parse_mode="Markdown")
