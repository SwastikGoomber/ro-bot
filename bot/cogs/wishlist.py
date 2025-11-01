from twitchio.ext import commands

class Wishlist(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def wishlist(self, ctx: commands.Context, username: str):
        wisher = ctx.author.name
        wished = username.lstrip('@')

        if wisher.lower() == wished.lower():
            await ctx.send("You can't wishlist yourself, you silly goose!")
            return

        # Get or add wisher
        wisher_user = self.bot.db.get_user(wisher)
        if not wisher_user:
            wisher_id = self.bot.db.add_user(wisher)
        else:
            wisher_id = wisher_user[0]

        # Get or add wished
        wished_user = self.bot.db.get_user(wished)
        if not wished_user:
            wished_id = self.bot.db.add_user(wished)
        else:
            wished_id = wished_user[0]

        self.bot.db.add_wishlist(wisher_id, wished_id)

        total_wishlists = self.bot.db.get_wishlist_count(wished_id)

        await ctx.send(f"{wisher} has wishlisted {wished}! They have now been wishlisted {total_wishlists} times.")

    @commands.command(name="wishlist_stats")
    async def wishlist_stats(self, ctx: commands.Context, username: str):
        username = username.lstrip('@')
        user = self.bot.db.get_user(username)
        if not user:
            await ctx.send(f"No stats found for {username}")
            return

        user_id = user[0]
        total_wishlists = self.bot.db.get_wishlist_count(user_id)
        stats = self.bot.db.get_wishlist_stats(user_id)

        if not stats:
            await ctx.send(f"{username} has not been wishlisted yet.")
            return

        response = f"{username} has been wishlisted {total_wishlists} times. "
        response += "Wishlisted by: "

        for i, (wisher, count) in enumerate(stats):
            percentage = (count / total_wishlists) * 100
            response += f"{wisher} ({percentage:.2f}%) "
            if i < len(stats) - 1:
                response += ", "

        await ctx.send(response)

    @commands.command(name="my_stats")
    async def my_stats(self, ctx: commands.Context):
        user = self.bot.db.get_user(ctx.author.name)
        if not user:
            await ctx.send("You haven't wishlisted anyone yet!")
            return

        user_id = user[0]
        count = self.bot.db.get_user_wishlist_count(user_id)

        await ctx.send(f"You have wishlisted others {count} times.")

def prepare(bot):
    bot.add_cog(Wishlist(bot))

