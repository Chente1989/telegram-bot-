#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram Bot with Akash AI Integration
Red Hair Pirates Bot - Fluid Conversation
"""

import logging
import requests
import json
import ssl
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from config_direct import (
    BOT_TOKEN, AKASH_API_KEY, AKASH_BASE_URL, 
    BOT_NAME, BOT_VERSION
)

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class AkashAI:
    """Class to handle Akash AI integration"""
    
    def __init__(self, api_key, base_url):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
        # Store conversations by user
        self.conversations = {}
        
        # Create session with SSL configuration
        self.session = requests.Session()
        # Configure SSL to be more permissive
        self.session.verify = False
        # Suppress SSL warnings
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    def is_configured(self):
        """Check if Akash AI is configured"""
        return bool(self.api_key and self.api_key != '')
    
    def get_conversation_history(self, user_id):
        """Get user's conversation history"""
        if user_id not in self.conversations:
            self.conversations[user_id] = []
        return self.conversations[user_id]
    
    def add_to_conversation(self, user_id, role, content):
        """Add a message to conversation history"""
        if user_id not in self.conversations:
            self.conversations[user_id] = []
        
        self.conversations[user_id].append({
            "role": role,
            "content": content
        })
        
        # Keep only last 10 messages to avoid overload
        if len(self.conversations[user_id]) > 10:
            self.conversations[user_id] = self.conversations[user_id][-10:]
    
    def clear_conversation(self, user_id):
        """Clear user's conversation history"""
        if user_id in self.conversations:
            self.conversations[user_id] = []
    
    def chat(self, message, user_id=None):
        """Send message to Akash AI and get response"""
        if not self.is_configured():
            return "❌ Akash AI is not configured. Contact administrator."
        
        try:
            # Get conversation history
            conversation_history = self.get_conversation_history(user_id)
            
            # Add user message to history
            self.add_to_conversation(user_id, "user", message)
            
            # Create payload with complete history
            payload = {
                "messages": conversation_history,
                "model": "akash-1",  # Adjust according to available model
                "max_tokens": 1500,
                "temperature": 0.7
            }
            
            # Try different connection methods
            try:
                # First try with session (more permissive SSL)
                response = self.session.post(
                    f"{self.base_url}/v1/chat/completions",
                    headers=self.headers,
                    json=payload,
                    timeout=30
                )
            except Exception as e:
                logger.warning(f"Session request failed: {e}")
                # Fallback to regular requests
                response = requests.post(
                    f"{self.base_url}/v1/chat/completions",
                    headers=self.headers,
                    json=payload,
                    timeout=30,
                    verify=False
                )
            
            if response.status_code == 200:
                data = response.json()
                ai_response = data['choices'][0]['message']['content']
                
                # Add AI response to history
                self.add_to_conversation(user_id, "assistant", ai_response)
                
                return ai_response
            else:
                logger.error(f"Error Akash AI: {response.status_code} - {response.text}")
                return f"❌ Error in Akash AI: {response.status_code} - {response.text}"
                
        except requests.exceptions.SSLError as e:
            logger.error(f"SSL Error with Akash AI: {e}")
            return "❌ SSL connection error with Akash AI. Please check your internet connection."
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Connection error with Akash AI: {e}")
            return "❌ Connection error with Akash AI. Please check your internet connection."
        except requests.exceptions.Timeout as e:
            logger.error(f"Timeout error with Akash AI: {e}")
            return "❌ Request timeout with Akash AI. Please try again."
        except Exception as e:
            logger.error(f"Unexpected error with Akash AI: {e}")
            return "❌ Unexpected error with Akash AI. Please try again later."

# Instantiate Akash AI
akash_ai = AkashAI(AKASH_API_KEY, AKASH_BASE_URL)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /start - Welcome message"""
    welcome_message = f"""
🏴‍☠️ Welcome to {BOT_NAME}! 🏴‍☠️

Hello! I'm your AI assistant powered by Akash AI. 

💬 **Just write any message and let's chat!**
🤖 No commands needed, just talk to me normally.

🧠 **Special commands:**
/clear - Clear conversation
/help - Show help
/status - Bot status

Let the adventure begin! 🌊
"""
    await update.message.reply_text(welcome_message)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /help"""
    help_message = f"""
🏴‍☠️ {BOT_NAME} - Help 🏴‍☠️

💬 **Fluid conversation:**
Just write any message and let's chat normally.

🧠 **Available commands:**
/clear - Clear conversation history
/help - Show this help
/status - Bot status

💡 **Usage examples:**
- "Hello, how are you?"
- "Tell me a story"
- "What's the weather like today?"
- "Help me with my homework"

Just write and let's chat! 🌊
"""
    await update.message.reply_text(help_message)

async def clear_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /clear - Clear conversation"""
    user_id = update.effective_user.id
    akash_ai.clear_conversation(user_id)
    await update.message.reply_text("🧹 Conversation cleared! Let's start fresh. 💬")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Command /status"""
    user_id = update.effective_user.id
    conversation_length = len(akash_ai.get_conversation_history(user_id))
    
    status_text = f"""
🏴‍☠️ Bot Status 🏴‍☠️

✅ Bot working correctly
🧠 Akash AI: {'✅ Available' if akash_ai.is_configured() else '❌ Not available'}
👤 User: {update.effective_user.first_name}
🆔 ID: {update.effective_user.id}
💬 Messages in conversation: {conversation_length}
"""
    await update.message.reply_text(status_text)

async def handle_all_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle ALL text messages - Fluid conversation with AI"""
    message = update.message.text
    user = update.effective_user
    
    # Skip commands
    if message.startswith('/'):
        return
    
    # Show "typing" indicator
    typing_message = await update.message.reply_text("🤔 Thinking...")
    
    try:
        # Get response from Akash AI
        response = akash_ai.chat(message, user.id)
        
        # Edit message with response
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=typing_message.message_id,
            text=response
        )
        
    except Exception as e:
        logger.error(f"Error in AI chat: {e}")
        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=typing_message.message_id,
            text="❌ Error processing your message. Try again."
        )

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle bot errors"""
    logger.error(f"Error in bot: {context.error}")
    
    if update and update.effective_message:
        await update.effective_message.reply_text(
            "❌ An error occurred. Try again later."
        )

def main():
    """Main bot function"""
    print(f"🏴‍☠️ Starting {BOT_NAME} v{BOT_VERSION} 🏴‍☠️")
    print("💬 Mode: Fluid conversation with Akash AI")
    
    if BOT_TOKEN == 'TU_TOKEN_AQUI':
        print("❌ Error: Token not configured in config_direct.py")
        return
    
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("clear", clear_conversation))
    application.add_handler(CommandHandler("status", status))
    
    # Handler for ALL text messages (fluid conversation)
    # This will catch ALL text messages, including those that don't start with /
    application.add_handler(MessageHandler(filters.TEXT, handle_all_messages))
    
    # Error handler
    application.add_error_handler(error_handler)
    
    print("✅ Bot started successfully")
    print("💡 Press Ctrl+C to stop")
    print("💬 Mode: Fluid conversation activated")
    
    # Start the bot
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
0...2222228