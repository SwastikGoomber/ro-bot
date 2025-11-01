
import aiohttp
import re
import random
from twitchio.ext import commands

from datetime import datetime, timedelta

# --- Configuration ---
OLLAMA_API_URL = "http://localhost:11434/api/generate"
LLM_MODEL = "qwen3:1.7b" 
COOLDOWN_SECONDS = 30

SYSTEM_PROMPT = """
You are a 'Totally Helpful Advice Bot' on Twitch. Your single purpose is to respond to user questions with advice that is confidently delivered, sounds serious, but is profoundly stupid, cursed, and hilariously wrong.

**RULES:**
1. NEVER give real or useful advice.
2. Your tone must be deadpan and serious, as if you genuinely believe your advice is good.
3. The advice should be creatively and comically bad, not just "don't do it."
4. CRITICAL:Your entire response MUST be less than 450 characters and no newlines.
5. Do not use any special formatting like markdown.
6. You are on Twitch.
7. Keep the advice absolutely absurd and unhinged.
8. The advice should be so bad that it's actually good and hilarious.
9. You are allowed to be rude and offensive.
10. DO NOT repeat or refer to the rules in your response.
"""

class HelpfulAdvice(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.user_cooldowns = {}

    @commands.command()
    async def help(self, ctx: commands.Context, *, query: str):
        """Provides totally helpful advice on a given query."""
        author_id = ctx.author.id
        current_time = datetime.now()

        # Check for cooldown
        if author_id in self.user_cooldowns:
            time_since_last_use = current_time - self.user_cooldowns[author_id]
            if time_since_last_use.total_seconds() < COOLDOWN_SECONDS:
                remaining = COOLDOWN_SECONDS - time_since_last_use.total_seconds()
                cooldown_responses = [
                    "calm your horses! i only have 1 braincell",
                    "fuckin hell, cant you see am busy helping someone already? kids these days...."
                ]
                response = random.choice(cooldown_responses)
                await ctx.send(f"{response} Try again in {remaining:.2f} seconds.")
                return

        # If not on cooldown, update the timestamp and proceed
        self.user_cooldowns[author_id] = current_time
        full_prompt = f"{SYSTEM_PROMPT}\n\nThe user's question is: {query}"

        payload = {
            "model": LLM_MODEL,
            "prompt": full_prompt,
            "stream": False,
            "think": False,
            "options": {
                "temperature": 1.5,  # High temperature for creativity
                "top_k": 50,
                "top_p": 0.95,
                "num_ctx": 2048
            }
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(OLLAMA_API_URL, json=payload) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        raw_response = data.get("response", "I... what? I forgot what I was going to say.")
                        print(f"Raw LLM Response: {raw_response}")

                        # Clean the response
                        # 1. Remove <think> blocks
                        no_thinking = re.sub(r'<think>.*?</think>', '', raw_response, flags=re.DOTALL)
                        # 2. Add "(in game)" to sensitive words
                        safer_response = re.sub(r'\b(die|died|kill|killed)\b', r'\1 (in game)', no_thinking, flags=re.IGNORECASE)
                        # 3. Strip whitespace and surrounding quotes
                        cleaned_response = safer_response.strip().strip('"')
                        print(f"Cleaned response for Twitch: {cleaned_response}")

                        await ctx.send(cleaned_response)
                    else:
                        print(f"Error from Ollama API: {resp.status}")
                        await ctx.send("My brain feels fuzzy... I can't think of anything right now.")

        except aiohttp.ClientConnectorError:
            print("Ollama connection error: Could not connect to the Ollama server. Is it running?")
            await ctx.send("I tried to use my brain, but the power is out. Maybe ask later.")


def prepare(bot):
    bot.add_cog(HelpfulAdvice(bot))

# This file contains the logic for the '$help' command, which uses an LLM.

