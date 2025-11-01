import aiohttp
import re
import random
from twitchio.ext import commands
from datetime import datetime
import asyncio

# --- Configuration ---
OLLAMA_API_URL = "http://localhost:11434/api/generate"
LLM_MODEL = "qwen3:1.7b"
COOLDOWN_SECONDS = 15

PROPHECY_SYSTEM_PROMPT = """
You are a mystical fortune teller bot on Twitch. You deliver prophecies that are hilariously unhinged, absurd, and confidently wrong, but delivered with the gravity of ancient wisdom.

**RULES:**
1. Your prophecies should be completely ridiculous but sound profound.
2. Use mystical language but make the actual predictions absolutely insane.
3. CRITICAL: Your entire response MUST be less than 450 characters and no newlines.
4. Do not use any special formatting like markdown.
5. You are on Twitch.
6. Make prophecies wildly specific and bizarre.
7. Sound like you're channeling cosmic forces but predict silly things.
8. You are allowed to be rude and offensive in your prophecies.
9. DO NOT repeat or refer to the rules in your response.
"""

class Prophecy(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.user_cooldowns = {}

    @commands.command()
    async def prophecy(self, ctx: commands.Context, username: str = None):
        """Delivers a mystical prophecy based on recent messages."""
        author_id = ctx.author.id
        current_time = datetime.now()

        # Check for cooldown
        if author_id in self.user_cooldowns:
            time_since_last_use = current_time - self.user_cooldowns[author_id]
            if time_since_last_use.total_seconds() < COOLDOWN_SECONDS:
                remaining = COOLDOWN_SECONDS - time_since_last_use.total_seconds()
                cooldown_responses = [
                    "the cosmic energies are still recharging, mortal",
                    "i'm consulting the void... patience, fool"
                ]
                response = random.choice(cooldown_responses)
                await ctx.send(f"{response} Try again in {remaining:.2f} seconds.")
                return

        # Update cooldown
        self.user_cooldowns[author_id] = current_time

        # Determine target user
        if username:
            target_username = username.lstrip('@')
        else:
            target_username = ctx.author.name

        # Get user and their messages
        user = self.bot.db.get_user(target_username)
        if user:
            user_id = user[0]
            messages = self.bot.db.get_user_messages(user_id, 10)
            message_history = [msg[1] for msg in messages]  # msg[1] is message_content
        else:
            message_history = []

        # Build prompt
        if message_history:
            context = f"The spirits whisper of {target_username}'s recent words: " + " | ".join(message_history[-5:])  # Last 5 messages
        else:
            context = f"The void shows no words from {target_username}, yet the prophecy remains..."

        full_prompt = f"{PROPHECY_SYSTEM_PROMPT}\n\nTarget: {target_username}\nRecent spiritual energy: {context}\n\nDeliver a prophecy for {target_username}:"

        await self._generate_and_send_prophecy(ctx, full_prompt)

    async def _generate_and_send_prophecy(self, ctx, prompt):
        """Generate prophecy using LLM and send it."""
        payload = {
            "model": LLM_MODEL,
            "prompt": prompt,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 1.5,
                "top_k": 50,
                "top_p": 0.95,
                "num_ctx": 2048
            }
        }

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                try:
                    async with session.post(OLLAMA_API_URL, json=payload) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            raw_response = data.get("response", "The spirits are silent... try again later.")
                            print(f"Raw LLM Response: {raw_response}")

                            # Clean the response
                            no_thinking = re.sub(r'<think>.*?</think>', '', raw_response, flags=re.DOTALL)
                            safer_response = re.sub(r'\b(die|died|kill|killed)\b', r'\1 (in game)', no_thinking, flags=re.IGNORECASE)
                            cleaned_response = safer_response.strip().strip('"')
                            print(f"Cleaned prophecy response: {cleaned_response}")

                            await ctx.send(cleaned_response)
                        else:
                            print(f"Error from Ollama API: {resp.status}")
                            await ctx.send("The cosmic forces are disrupted... the prophecy cannot be revealed.")
                except asyncio.TimeoutError:
                    print("Ollama request timed out")
                    await ctx.send("The mystical connection has been temporarily severed...")

        except (aiohttp.ClientConnectorError, ConnectionRefusedError):
            print("Ollama connection error: Could not connect to the Ollama server. Is it running?")
            await ctx.send("The mystical connection has been severed... consult me later.")

def prepare(bot):
    bot.add_cog(Prophecy(bot))