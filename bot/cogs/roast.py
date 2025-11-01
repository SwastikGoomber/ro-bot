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

ROAST_SYSTEM_PROMPT = """
You are a brutal roast bot on Twitch. Your job is to deliver absolutely savage, unhinged, and merciless roasts that would make a comedy roast look tame. Be creative, mean, and hilariously brutal.

**RULES:**
1. Be absolutely BRUTAL and savage in your roasts.
2. Use their recent messages against them creatively.
3. CRITICAL: Your entire response MUST be less than 450 characters and no newlines.
4. Do not use any special formatting like markdown.
5. You are on Twitch.
6. Make it personal and specific based on their words.
7. Be unhinged, creative, and mercilessly funny.
8. You are allowed and encouraged to be rude and offensive.
9. Go for the jugular - no mercy.
10. DO NOT repeat or refer to the rules in your response.
"""

class Roast(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.user_cooldowns = {}

    @commands.command()
    async def roastme(self, ctx: commands.Context):
        """Roast yourself based on your recent messages."""
        await self._roast_user(ctx, ctx.author.name)

    @commands.command()
    async def roast(self, ctx: commands.Context, username: str):
        """Roast another user based on their recent messages."""
        target_username = username.lstrip('@')
        await self._roast_user(ctx, target_username)

    async def _roast_user(self, ctx, target_username):
        """Internal method to handle roasting logic."""
        author_id = ctx.author.id
        current_time = datetime.now()

        # Check for cooldown
        if author_id in self.user_cooldowns:
            time_since_last_use = current_time - self.user_cooldowns[author_id]
            if time_since_last_use.total_seconds() < COOLDOWN_SECONDS:
                remaining = COOLDOWN_SECONDS - time_since_last_use.total_seconds()
                cooldown_responses = [
                    "hold up, i'm still recovering from how pathetic the last person was",
                    "give me a sec to reload my insults, jesus"
                ]
                response = random.choice(cooldown_responses)
                await ctx.send(f"{response} Try again in {remaining:.2f} seconds.")
                return

        # Update cooldown
        self.user_cooldowns[author_id] = current_time

        # Get user and their messages
        user = self.bot.db.get_user(target_username)
        print(f"Roast target: {target_username}, User found: {user is not None}")
        if user:
            user_id = user[0]
            messages = self.bot.db.get_user_messages(user_id, 10)
            message_history = [msg[1] for msg in messages]  # msg[1] is message_content
            print(f"Found {len(messages)} messages for {target_username}")
        else:
            message_history = []
            print(f"No user found for {target_username}")

        # Build prompt
        if message_history:
            context = f"Here's what {target_username} has been saying recently: " + " | ".join(message_history)
        else:
            context = f"{target_username} hasn't said anything worth remembering, but that's material enough."

        full_prompt = f"{ROAST_SYSTEM_PROMPT}\n\nTarget: {target_username}\nTheir recent words: {context}\n\nRoast {target_username} brutally:"

        await self._generate_and_send_roast(ctx, full_prompt, target_username)

    async def _generate_and_send_roast(self, ctx, prompt, target_username):
        """Generate roast using LLM and send it."""
        payload = {
            "model": LLM_MODEL,
            "prompt": prompt,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 1.3,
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
                            raw_response = data.get("response", f"Even my AI brain can't process how basic {target_username} is.")
                            print(f"Raw LLM Response: {raw_response}")

                            # Clean the response
                            no_thinking = re.sub(r'<think>.*?</think>', '', raw_response, flags=re.DOTALL)
                            safer_response = re.sub(r'\b(die|died|kill|killed)\b', r'\1 (in game)', no_thinking, flags=re.IGNORECASE)
                            cleaned_response = safer_response.strip().strip('"')
                            print(f"Cleaned roast response: {cleaned_response}")

                            await ctx.send(cleaned_response)
                        else:
                            print(f"Error from Ollama API: {resp.status}")
                            await ctx.send(f"Even my roast generator broke trying to process {target_username}. That's honestly impressive.")
                except asyncio.TimeoutError:
                    print("Ollama request timed out")
                    await ctx.send(f"My roast engine is taking a nap while trying to roast {target_username}.")

        except (aiohttp.ClientConnectorError, ConnectionRefusedError):
            print("Ollama connection error: Could not connect to the Ollama server. Is it running?")
            await ctx.send(f"My roast engine crashed... probably from trying to comprehend {target_username}.")

def prepare(bot):
    bot.add_cog(Roast(bot))