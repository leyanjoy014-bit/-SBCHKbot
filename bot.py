import re
import os
import logging
from telebot import TeleBot, types

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get bot token from environment variable
BOT_TOKEN = os.environ.get('BOT_TOKEN') or os.environ.get('TELEGRAM_BOT_TOKEN')
if not BOT_TOKEN:
    raise ValueError("No BOT_TOKEN found. Set BOT_TOKEN environment variable.")

bot = TeleBot(BOT_TOKEN)

# Dictionary to store user sessions (for multi-step regex testing)
user_sessions = {}

# /start command
@bot.message_handler(commands=['start'])
def send_welcome(message):
    welcome_text = (
        "🤖 *Regex Tester Bot*\n\n"
        "Test your regular expressions instantly!\n\n"
        "📌 *Commands:*\n"
        "/regex `pattern` `text` - Test a regex pattern\n"
        "/test - Start interactive regex testing\n"
        "/help - Show this message\n\n"
        "📝 *Example:*\n"
        "`/regex ^\\d+$ 12345`\n\n"
        "⚡ *Features:*\n"
        "• Shows matched text & groups\n"
        "• Explains the pattern\n"
        "• Supports all Python regex syntax"
    )
    bot.reply_to(message, welcome_text, parse_mode='Markdown')

# /help command
@bot.message_handler(commands=['help'])
def send_help(message):
    help_text = (
        "🔍 *How to use this bot:*\n\n"
        "1️⃣ *Quick Test:*\n"
        "`/regex pattern text`\n"
        "Example: `/regex \\b\\w+\\b Hello World`\n\n"
        "2️⃣ *Interactive Mode:*\n"
        "`/test` - Then follow the prompts\n\n"
        "3️⃣ *Common Patterns:*\n"
        "`\\d+` - Match digits\n"
        "`\\w+` - Match word characters\n"
        "`^...$` - Match entire string\n"
        "`(\\d+)-(\\w+)` - Match groups\n\n"
        "📚 *Need help with regex?*\n"
        "Visit: https://regex101.com"
    )
    bot.reply_to(message, help_text, parse_mode='Markdown')

# /regex command - Main regex testing
@bot.message_handler(commands=['regex'])
def test_regex(message):
    try:
        # Parse command: /regex pattern text
        parts = message.text.split(maxsplit=2)
        
        if len(parts) < 3:
            bot.reply_to(
                message,
                "⚠️ *Usage:* `/regex pattern text`\n"
                "Example: `/regex ^\\d+$ 12345`\n\n"
                "💡 Use `/test` for interactive mode.",
                parse_mode='Markdown'
            )
            return
        
        pattern = parts[1]
        test_text = parts[2]
        
        # Try to compile and test the regex
        compiled = re.compile(pattern)
        match = compiled.search(test_text)
        
        # Build response
        response = f"🔍 *Testing:* `{pattern}`\n"
        response += f"📝 *Text:* `{test_text}`\n"
        response += "─" * 20 + "\n"
        
        if match:
            response += "✅ *Match Found!*\n\n"
            response += f"🎯 *Matched:* `{match.group()}`\n"
            response += f"📍 *Position:* {match.start()}-{match.end()}\n"
            
            if match.groups():
                response += "\n📦 *Groups:*\n"
                for i, group in enumerate(match.groups(), 1):
                    response += f"  Group {i}: `{group}`\n"
            
            if match.groupdict():
                response += "\n🏷️ *Named Groups:*\n"
                for name, value in match.groupdict().items():
                    response += f"  {name}: `{value}`\n"
        else:
            response += "❌ *No match found.*"
        
        bot.reply_to(message, response, parse_mode='Markdown')
        
    except re.error as e:
        bot.reply_to(
            message,
            f"⚠️ *Invalid Regex Pattern*\n\n"
            f"Error: `{str(e)}`\n\n"
            f"💡 Tip: Check your pattern syntax.",
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error in test_regex: {e}")
        bot.reply_to(message, f"⚠️ An error occurred: {str(e)}")

# /test command - Interactive regex testing
@bot.message_handler(commands=['test'])
def start_interactive(message):
    user_sessions[message.chat.id] = {'step': 'pattern'}
    bot.reply_to(
        message,
        "🎯 *Interactive Regex Tester*\n\n"
        "Step 1: Send me your regex pattern.\n"
        "Example: `^\\d{3}-\\d{2}-\\d{4}$`\n\n"
        "Type /cancel to quit.",
        parse_mode='Markdown'
    )

# /cancel command
@bot.message_handler(commands=['cancel'])
def cancel_interactive(message):
    if message.chat.id in user_sessions:
        del user_sessions[message.chat.id]
        bot.reply_to(message, "✅ Interactive session cancelled.")
    else:
        bot.reply_to(message, "ℹ️ No active session to cancel.")

# Handle text messages for interactive mode
@bot.message_handler(func=lambda message: True, content_types=['text'])
def handle_interactive(message):
    if message.chat.id not in user_sessions:
        return
    
    session = user_sessions[message.chat.id]
    
    if session['step'] == 'pattern':
        session['pattern'] = message.text
        session['step'] = 'text'
        bot.reply_to(
            message,
            f"📝 Pattern saved: `{session['pattern']}`\n\n"
            "Step 2: Now send me the text you want to test.\n"
            "Type /cancel to quit.",
            parse_mode='Markdown'
        )
    
    elif session['step'] == 'text':
        pattern = session['pattern']
        test_text = message.text
        
        try:
            compiled = re.compile(pattern)
            match = compiled.search(test_text)
            
            response = f"🔍 *Testing Pattern:* `{pattern}`\n"
            response += f"📝 *Text:* `{test_text}`\n"
            response += "─" * 20 + "\n"
            
            if match:
                response += "✅ *Match Found!*\n\n"
                response += f"🎯 *Matched:* `{match.group()}`\n"
                
                if match.groups():
                    response += "\n📦 *Groups:*\n"
                    for i, group in enumerate(match.groups(), 1):
                        response += f"  Group {i}: `{group}`\n"
            else:
                response += "❌ *No match found.*"
            
            bot.reply_to(message, response, parse_mode='Markdown')
            
            # Ask if user wants to test another pattern
            del user_sessions[message.chat.id]
            bot.reply_to(
                message,
                "🔄 Test complete!\n\n"
                "To test another pattern, use:\n"
                "/regex pattern text - Quick test\n"
                "/test - Interactive mode",
                parse_mode='Markdown'
            )
            
        except re.error as e:
            bot.reply_to(
                message,
                f"⚠️ *Invalid Regex Pattern*\n\nError: `{str(e)}`",
                parse_mode='Markdown'
            )
            # Reset to pattern step
            session['step'] = 'pattern'
            bot.reply_to(message, "📝 Please send a valid regex pattern:")

# Error handler
@bot.message_handler(func=lambda message: True)
def echo_all(message):
    bot.reply_to(
        message,
        "🤖 *I'm a Regex Tester Bot!*\n\n"
        "Use `/regex pattern text` to test your regex.\n"
        "Or `/test` for interactive mode.\n"
        "Type `/help` for more info.",
        parse_mode='Markdown'
    )

# Start the bot
if __name__ == '__main__':
    logger.info("Starting Regex Tester Bot...")
    try:
        bot.infinity_polling(timeout=60, long_polling_timeout=60)
    except Exception as e:
        logger.error(f"Bot stopped: {e}")
