from twitchio.ext import commands

class Bot(commands.Bot):

    def __init__(self, token, prefix, initial_channels, db):
        super().__init__(
            token=token,
            prefix=prefix,
            initial_channels=initial_channels,
        )
        self.db = db

    async def event_ready(self):
        print(f'Logged in as | {self.nick}')
        print(f'User id is | {self.user_id}')

    async def event_channel_join(self, channel):
        print(f"Successfully joined channel: {channel.name}")

    async def event_message(self, message):
        if message.echo:
            return

        print(f"Message from {message.author.name}: {message.content}")
        # print(f"Channel: {message.channel}, Channel type: {type(message.channel)}")
        # if hasattr(message.channel, 'name'):
        #     print(f"Channel name: {message.channel.name}")

        # Handle DM messages for RPS game picks
        # DMs in twitchio don't have a proper channel or have channel as None
        if message.channel is None or (hasattr(message.channel, 'name') and message.channel.name is None):
            # print(f"Detected DM from {message.author.name}")
            # This is a DM - check if it's an RPS pick
            if hasattr(self, 'get_cog') and self.get_cog('RPS'):
                rps_cog = self.get_cog('RPS')
                await rps_cog.handle_dm_pick(message)
            return

        # Store non-command messages for prophecy/roast features (only for channel messages)
        if not message.content.startswith('$') and message.channel and hasattr(message.channel, 'name') and message.channel.name:
            # Get or create user
            user = self.db.get_user(message.author.name)
            if not user:
                user_id = self.db.add_user(message.author.name)
            else:
                user_id = user[0]
            
            # Store message (keeps only last 10 per user)
            self.db.add_message(user_id, message.content, message.channel.name)

        await self.handle_commands(message)

    async def event_command(self, ctx: commands.Context):
        print(f"Command executed: {ctx.command.name} by {ctx.author.name}")
        return await super().event_command(ctx)

    @commands.command()
    async def list(self, ctx: commands.Context):
        """List all available commands with descriptions."""
        help_text = [
            "Available Commands:",
            "• $help <query> - get help",
            "• $prophecy <username>", 
            "• $roastme - get roasted",
            "• $roast <username> - roast someone",
            "• $rps <username> - rock paper scissors", 
            "• $wishlist <username> - add someone to your wishlist, dont ask why", 
            "• $wishlist_stats <username> - wishlist stats",
            "• $my_stats - your wishlist stats",
            "• $praisero - praise Ro (with a twist)"
        ]
        
        # Split into multiple messages to avoid Twitch character limits
        for i in range(0, len(help_text), 9):
            chunk_items = help_text[i:i+9]
            chunk = " | ".join(chunk_items)
            print(f"Sending chunk {i//4 + 1}: {chunk}")
            await ctx.send(chunk)



