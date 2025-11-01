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

PRAISE_SYSTEM_PROMPT = """
You are a praise bot for a Twitch streamer named Ro. Your job is to genuinely praise Ro, but with a subtle, witty and brutally sarcastic undertone. 

**RULES:**
1. Genuinely highlight Ro's positive qualities
2. Include a subtle, witty sarcastic twist
3. CRITICAL: Your entire response MUST be less than 450 characters and no newlines
4. Do not use any special formatting like markdown
5. You are on Twitch
6. Make the praise sound sincere but with a hint of playful mockery
7. Be creative and entertaining
8. Avoid being mean-spirited
9. DO NOT repeat or refer to the rules in your response
"""

class Praise(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.user_cooldowns = {}

    @commands.command()
    async def praisero(self, ctx: commands.Context):
        """Praise Ro with a touch of sarcasm."""
        author_id = ctx.author.id
        current_time = datetime.now()

        # Check for cooldown
        if author_id in self.user_cooldowns:
            time_since_last_use = current_time - self.user_cooldowns[author_id]
            if time_since_last_use.total_seconds() < COOLDOWN_SECONDS:
                remaining = COOLDOWN_SECONDS - time_since_last_use.total_seconds()
                cooldown_responses = [
                    "hold up, i'm still processing how awesome Ro is",
                    "patience, the praise machine is warming up"
                ]
                response = random.choice(cooldown_responses)
                await ctx.send(f"{response} Try again in {remaining:.2f} seconds.")
                return

        # Update cooldown
        self.user_cooldowns[author_id] = current_time

        # Prepare prompt
        full_prompt = f"{PRAISE_SYSTEM_PROMPT}\n\nPraise Ro in a way that's genuinely complimentary but with a subtle sarcastic twist:"

        await self._generate_and_send_praise(ctx, full_prompt)

    async def _generate_and_send_praise(self, ctx, prompt):
        """Generate praise using LLM and send it."""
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
                            raw_response = data.get("response", "Ro is... well, Ro is definitely someone who exists.")
                            print(f"Raw LLM Response: {raw_response}")

                            # Clean the response
                            no_thinking = re.sub(r'<think>.*?</think>', '', raw_response, flags=re.DOTALL)
                            safer_response = re.sub(r'\b(die|died|kill|killed)\b', r'\1 (in game)', no_thinking, flags=re.IGNORECASE)
                            cleaned_response = safer_response.strip().strip('"')
                            print(f"Cleaned praise response: {cleaned_response}")

                            await ctx.send(cleaned_response)
                        else:
                            print(f"Error from Ollama API: {resp.status}")
                            await ctx.send("The praise generator is temporarily out of order. Ro will have to remain unappreciated for now.")
                except asyncio.TimeoutError:
                    print("Ollama request timed out")
                    await ctx.send("The praise machine is taking a coffee break...")

        except (aiohttp.ClientConnectorError, ConnectionRefusedError):
            print("Ollama connection error: Could not connect to the Ollama server. Is it running?")
            await ctx.send("Praise machine broke down. Ro will have to settle for a manual compliment.")

def prepare(bot):
    bot.add_cog(Praise(bot))
