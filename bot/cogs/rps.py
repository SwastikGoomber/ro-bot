import asyncio
import aiohttp
import re
import random
from twitchio.ext import commands
from datetime import datetime

# --- Configuration ---
OLLAMA_API_URL = "http://localhost:11434/api/generate"
LLM_MODEL = "qwen3:1.7b"
COOLDOWN_SECONDS = 15
GAME_TIMEOUT = 30

INVALID_PICK_ROAST_PROMPT = """
You are a savage roast bot on Twitch. Someone just tried to play rock paper scissors but sent an invalid pick instead of rock, paper, or scissors. Roast them brutally for their stupidity.

**RULES:**
1. Be absolutely BRUTAL about their inability to follow simple instructions.
2. Mock their invalid pick creatively.
3. CRITICAL: Your entire response MUST be less than 450 characters and no newlines.
4. Do not use any special formatting like markdown.
5. You are on Twitch.
6. Be unhinged and mercilessly funny about their failure.
7. You are allowed and encouraged to be rude and offensive.
8. DO NOT repeat or refer to the rules in your response.
"""

class RPS(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.user_cooldowns = {}
        self.active_games = {}  # {challenger_username: game_data}
        
        # Message pools
        self.victory_messages = [
            "{winner} won the rock-paper-scissors duel against {loser}. Imagine losing at rock paper scissors, damn... couldnt be me",
            "{winner} absolutely demolished {loser} at RPS. {loser} probably needs to practice against a mirror first",
            "{winner} beat {loser} so bad at RPS that even the rocks are embarrassed for {loser}",
            "{winner} conquered {loser} in the ancient art of hand gestures. {loser} should stick to thumbs up",
            "{winner} schooled {loser} so hard that {loser}'s hand is filing for unemployment"
        ]
        
        self.forfeit_messages = [
            "@{loser} forfieted the duel, apparently their grandma fingies couldnt type 2 characters in 30 seconds",
            "@{loser} took so long even the rocks got bored and left",
            "@{loser} probably still trying to figure out which button is which",
            "@{loser} gave up faster than my will to live",
            "@{loser} clearly needs more time to consult their strategy guide for rock paper scissors"
        ]
        
        self.self_challenge_messages = [
            "do you have a twin to duel, or are you just THAT stupid?",
            "playing against yourself? what's next, losing to a mirror?",
            "mate, even your reflection wouldn't want to play RPS with you",
            "self-dueling is not a personality trait, get some friends"
        ]

    @commands.command()
    async def rps(self, ctx: commands.Context, username: str):
        """Challenge someone to rock paper scissors."""
        challenger = ctx.author.name
        challenged = username.lstrip('@')
        
        # Check for self-challenge
        if challenger.lower() == challenged.lower():
            response = random.choice(self.self_challenge_messages)
            await ctx.send(response)
            return
        
        # Check if challenger already has an active game
        if challenger in self.active_games:
            await ctx.send("oi! does it look like a fookin fish market in 'ere to you? complete your first duel before showing off your multicore smooth brain")
            return
        
        # Check if challenged user is already in a game
        for game_data in self.active_games.values():
            if game_data['challenged'].lower() == challenged.lower():
                await ctx.send(f"{challenged} is already in a duel, wait your turn")
                return
        
        # Create new game
        self.active_games[challenger] = {
            'challenged': challenged,
            'challenger_pick': None,
            'challenged_pick': None,
            'start_time': datetime.now(),
            'channel': ctx.channel.name
        }

        print(f"Created new game: {challenger} vs {challenged}")
        
        # Announce challenge
        await ctx.send(f"@{challenged} {challenger} has challenged you to a rock paper scissors duel. To accept, DM me your pick. {challenger}, Pick from: 'rock' or 'r' | 'paper' or 'p' | 'scissors' or 's'. Time: 30 seconds")
        
        # Start game timer
        asyncio.create_task(self._game_timer(challenger))

    async def handle_dm_pick(self, message):
        """Handle DM picks for RPS games."""
        username = message.author.name
        content = message.content.lower().strip()
        
        print(f"RPS DM received: User {username}, Content: {content}")
        print(f"Active games: {self.active_games}")
        
        # Find which game this user is in
        game_data = None
        challenger = None
        is_challenger = False
        
        # Check all active games (case-insensitive)
        for chall, data in list(self.active_games.items()):
            if chall.lower() == username.lower() or data['challenged'].lower() == username.lower():
                game_data = data
                challenger = chall
                is_challenger = chall.lower() == username.lower()
                break

        if not game_data:
            print(f"No active game found for {username}")
            return  # User not in any active game

        print(f"Found game: Challenger {challenger}, Challenged {game_data['challenged']}, Current user {username}, Is challenger: {is_challenger}")
        
        # Validate pick
        valid_picks = {
            'rock': 'rock', 'r': 'rock',
            'paper': 'paper', 'p': 'paper', 
            'scissors': 'scissors', 's': 'scissors'
        }
        
        if content in valid_picks:
            pick = valid_picks[content]

            # Store the pick
            if is_challenger:
                game_data['challenger_pick'] = pick
                print(f"Stored challenger pick: {pick}")
            else:
                game_data['challenged_pick'] = pick
                print(f"Stored challenged pick: {pick}")

            # Check if both picks are in
            if game_data['challenger_pick'] and game_data['challenged_pick']:
                print("Both picks received, resolving game...")
                await self._resolve_game(challenger)
        else:
            # Invalid pick - roast them and declare them loser
            await self._handle_invalid_pick(challenger, username, content, is_challenger)

    async def _handle_invalid_pick(self, challenger, invalid_user, invalid_pick, is_challenger):
        """Handle invalid pick by roasting and declaring loser."""
        game_data = self.active_games[challenger]
        
        # Determine winner and loser
        if is_challenger:
            winner = game_data['challenged']
            loser = challenger
        else:
            winner = challenger
            loser = game_data['challenged']
        
        # Generate roast for invalid pick
        full_prompt = f"{INVALID_PICK_ROAST_PROMPT}\n\nThe user {invalid_user} sent '{invalid_pick}' instead of a valid RPS pick. Roast them for this stupidity:"
        
        roast_response = await self._generate_roast(full_prompt, invalid_user)
        
        # Get channel for announcement
        channel = None
        for ch in self.bot.connected_channels:
            if ch.name == game_data['channel']:
                channel = ch
                break
        
        if channel:
            await channel.send(f"{winner} wins by default! {roast_response}")
        
        # Clean up game
        del self.active_games[challenger]

    async def _generate_roast(self, prompt, target_user):
        """Generate roast using LLM."""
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
            async with aiohttp.ClientSession() as session:
                async with session.post(OLLAMA_API_URL, json=payload) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        raw_response = data.get("response", f"{target_user} managed to break even my roast generator. Impressive incompetence.")
                        
                        # Clean the response
                        no_thinking = re.sub(r'<think>.*?</think>', '', raw_response, flags=re.DOTALL)
                        safer_response = re.sub(r'\b(die|died|kill|killed)\b', r'\1 (in game)', no_thinking, flags=re.IGNORECASE)
                        cleaned_response = safer_response.strip().strip('"')
                        
                        return cleaned_response
                    else:
                        return f"{target_user} broke my roast engine. That's honestly impressive."

        except aiohttp.ClientConnectorError:
            return f"{target_user} is so bad even my AI crashed trying to process their stupidity."

    async def _game_timer(self, challenger):
        """Handle 30-second game timer."""
        await asyncio.sleep(GAME_TIMEOUT)
        
        # Check if game still exists
        if challenger not in self.active_games:
            return
        
        game_data = self.active_games[challenger]
        
        # Determine who didn't pick
        challenger_picked = game_data['challenger_pick'] is not None
        challenged_picked = game_data['challenged_pick'] is not None
        
        # Get channel for announcement
        channel = None
        for ch in self.bot.connected_channels:
            if ch.name == game_data['channel']:
                channel = ch
                break
        
        if not channel:
            del self.active_games[challenger]
            return
        
        if not challenger_picked and not challenged_picked:
            # Both timed out
            await channel.send(f"Both {challenger} and {game_data['challenged']} timed out. Pathetic.")
        elif not challenger_picked:
            # Challenger timed out
            message = random.choice(self.forfeit_messages).format(loser=challenger)
            await channel.send(f"{message} {game_data['challenged']} wins by default!")
        elif not challenged_picked:
            # Challenged timed out
            message = random.choice(self.forfeit_messages).format(loser=game_data['challenged'])
            await channel.send(f"{message} {challenger} wins by default!")
        else:
            # Both picked but game wasn't resolved yet (shouldn't happen)
            await self._resolve_game(challenger)
            return
        
        # Clean up game
        del self.active_games[challenger]

    async def _resolve_game(self, challenger):
        """Resolve the game and announce winner."""
        if challenger not in self.active_games:
            return
        
        game_data = self.active_games[challenger]
        challenger_pick = game_data['challenger_pick']
        challenged_pick = game_data['challenged_pick']
        challenged = game_data['challenged']
        
        # Determine winner
        if challenger_pick == challenged_pick:
            result = "tie"
        elif (challenger_pick == 'rock' and challenged_pick == 'scissors') or \
             (challenger_pick == 'paper' and challenged_pick == 'rock') or \
             (challenger_pick == 'scissors' and challenged_pick == 'paper'):
            result = "challenger_wins"
        else:
            result = "challenged_wins"
        
        # Get channel for announcement
        channel = None
        for ch in self.bot.connected_channels:
            if ch.name == game_data['channel']:
                channel = ch
                break
        
        if channel:
            if result == "tie":
                await channel.send(f"{challenger} ({challenger_pick}) vs {challenged} ({challenged_pick}) - It's a tie! Both equally mediocre.")
            elif result == "challenger_wins":
                message = random.choice(self.victory_messages).format(winner=challenger, loser=challenged)
                await channel.send(f"{challenger} ({challenger_pick}) vs {challenged} ({challenged_pick}) - {message}")
            else:
                message = random.choice(self.victory_messages).format(winner=challenged, loser=challenger)
                await channel.send(f"{challenger} ({challenger_pick}) vs {challenged} ({challenged_pick}) - {message}")
        
        # Clean up game
        del self.active_games[challenger]

def prepare(bot):
    bot.add_cog(RPS(bot))
