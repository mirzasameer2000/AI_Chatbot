import os, asyncio, discord, aiohttp, json
TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = int(os.getenv("DISCORD_GUILD_ID", "0"))
INGEST_URL = os.getenv("INGEST_URL", "http://127.0.0.1:8000/api/tickets/ingest/")
INGEST_API_KEY = os.getenv("INGEST_API_KEY", "")

intents = discord.Intents.default()
bot = discord.Bot(intents=intents)

@bot.slash_command(guild_ids=[GUILD_ID], description="Create a support ticket")
async def ticket(ctx, message: str, email: str = "", subject: str = ""):
    await ctx.defer(ephemeral=True)
    async with aiohttp.ClientSession() as s:
        headers = {"Content-Type":"application/json","X-API-Key": INGEST_API_KEY}
        payload = {"message": message, "email": email, "subject": subject, "provider":"openai", "source":"discord"}
        async with s.post(INGEST_URL, headers=headers, data=json.dumps(payload)) as r:
            data = await r.json()
    if r.status == 201:
        await ctx.respond(f"✅ Ticket #{data['ticket']['id']} created (priority {data['priority']}).", ephemeral=True)
    else:
        await ctx.respond(f"❌ Error: {data}", ephemeral=True)

if __name__ == "__main__":
    bot.run(TOKEN)
