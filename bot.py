import os
import datetime
import discord
from discord.ext import commands
from discord import app_commands
import motor.motor_asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

TOKEN = os.getenv('DISCORD_TOKEN')
MONGO_URI = os.getenv('MONGO_URI')

if not TOKEN or not MONGO_URI:
    print("⚠️ Error: DISCORD_TOKEN and MONGO_URI must be set in environment variables.")
    exit(1)

# Initialize MongoDB
# motor is the async driver for MongoDB, necessary for discord.py
db_client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_URI)
db = db_client['instagram_bot']
posts_collection = db['posts']

class CommentModal(discord.ui.Modal, title='Add a Comment'):
    comment = discord.ui.TextInput(
        label='Your Comment',
        style=discord.TextStyle.long,
        placeholder='Type your comment here...',
        required=True,
        max_length=500
    )

    def __init__(self, post_id: int):
        super().__init__()
        self.post_id = post_id

    async def on_submit(self, interaction: discord.Interaction):
        # Save comment to DB
        comment_data = {
            "user_id": interaction.user.id,
            "text": self.comment.value,
            "timestamp": datetime.datetime.now(datetime.timezone.utc)
        }
        
        await posts_collection.update_one(
            {"_id": self.post_id},
            {"$push": {"comments": comment_data}}
        )
        
        # Fetch updated post to reflect accurate counts
        post = await posts_collection.find_one({"_id": self.post_id})
        if post:
            embed = interaction.message.embeds[0]
            likes_count = len(post.get("likes", []))
            comments_count = len(post.get("comments", []))
            
            # Update footer with new stats
            embed.set_footer(text=f"❤️ {likes_count} Likes | 💬 {comments_count} Comments")
            
            # Edit the original post to update the embed counts
            await interaction.message.edit(embed=embed)
            
            # Post the comment visually under the message for Option B style
            # Uses reply/reference to keep context
            await interaction.channel.send(
                content=f"💬 **{interaction.user.display_name}**:\n> {self.comment.value}",
                reference=interaction.message
            )
            
            await interaction.response.send_message("✅ Comment added successfully!", ephemeral=True)
        else:
            await interaction.response.send_message("❌ Post not found in database.", ephemeral=True)

class PostView(discord.ui.View):
    # timeout=None is REQUIRED for persistent views
    def __init__(self):
        super().__init__(timeout=None)

    # custom_id makes the button persistent across restarts
    @discord.ui.button(label='Like', style=discord.ButtonStyle.secondary, custom_id='post_like_button', emoji='❤️')
    async def like_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        post_id = interaction.message.id
        user_id = interaction.user.id
        
        # Fetch post state
        post = await posts_collection.find_one({"_id": post_id})
        if not post:
            await interaction.response.send_message("❌ Post not found in database.", ephemeral=True)
            return

        likes = post.get("likes", [])
        
        # Toggle like logic
        if user_id in likes:
            likes.remove(user_id)
            liked = False
        else:
            likes.append(user_id)
            liked = True

        # Update DB
        await posts_collection.update_one(
            {"_id": post_id},
            {"$set": {"likes": likes}}
        )

        # Update Embed
        likes_count = len(likes)
        comments_count = len(post.get("comments", []))

        embed = interaction.message.embeds[0]
        embed.set_footer(text=f"❤️ {likes_count} Likes | 💬 {comments_count} Comments")

        await interaction.response.edit_message(embed=embed)

    @discord.ui.button(label='Comment', style=discord.ButtonStyle.secondary, custom_id='post_comment_button', emoji='💬')
    async def comment_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Open the modal
        await interaction.response.send_modal(CommentModal(post_id=interaction.message.id))

    @discord.ui.button(label='Refresh', style=discord.ButtonStyle.secondary, custom_id='post_refresh_button', emoji='🔄')
    async def refresh_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        post_id = interaction.message.id
        post = await posts_collection.find_one({"_id": post_id})
        
        if not post:
            await interaction.response.send_message("❌ Post not found in database.", ephemeral=True)
            return

        likes_count = len(post.get("likes", []))
        comments_count = len(post.get("comments", []))

        embed = interaction.message.embeds[0]
        embed.set_footer(text=f"❤️ {likes_count} Likes | 💬 {comments_count} Comments")
        
        await interaction.response.edit_message(embed=embed)


class InstagramBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True  # Needed to read/reply to messages properly
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # Register the persistent view on startup
        self.add_view(PostView())
        print("✅ Registered persistent views.")
        
        # Sync slash commands
        await self.tree.sync()
        print("✅ Synced application commands.")

bot = InstagramBot()

@bot.event
async def on_ready():
    print(f'🚀 Logged in as {bot.user} (ID: {bot.user.id})')
    print('------')

@bot.tree.command(name="post", description="Create a new Instagram-style post")
@app_commands.describe(image="The image to post", caption="Caption for the post")
async def create_post(interaction: discord.Interaction, image: discord.Attachment, caption: str):
    # Validate attachment type
    if not image.content_type or not image.content_type.startswith('image/'):
        await interaction.response.send_message("❌ Please upload a valid image file.", ephemeral=True)
        return

    # Defer response since processing/uploading might take a moment
    await interaction.response.defer()

    # Create UI Embed
    embed = discord.Embed(
        description=f"**{interaction.user.display_name}**: {caption}",
        color=discord.Color.from_str("#E1306C"), # Instagram pinkish color
        timestamp=discord.utils.utcnow()
    )
    
    # Using interaction user avatar if available
    avatar_url = interaction.user.display_avatar.url if interaction.user.display_avatar else None
    embed.set_author(name=interaction.user.display_name, icon_url=avatar_url)
    
    # To prevent discord expiring the attachment URL from the interaction,
    # we convert the attachment to a file and send it natively with the bot's message
    file = await image.to_file()
    embed.set_image(url=f"attachment://{file.filename}")
    
    embed.set_footer(text="❤️ 0 Likes | 💬 0 Comments")

    view = PostView()
    
    # Send message and wait=True to get the resulting message object
    message = await interaction.followup.send(embed=embed, file=file, view=view, wait=True)

    # Save initial post state to MongoDB
    post_doc = {
        "_id": message.id, # Using Discord message ID as MongoDB document ID
        "channel_id": interaction.channel_id,
        "author_id": interaction.user.id,
        "image_url": message.embeds[0].image.url if message.embeds[0].image else image.url,
        "caption": caption,
        "likes": [],
        "comments": [],
        "created_at": datetime.datetime.now(datetime.timezone.utc)
    }
    
    await posts_collection.insert_one(post_doc)

if __name__ == '__main__':
    try:
        bot.run(TOKEN)
    except discord.errors.LoginFailure:
        print("⚠️ Invalid Discord Token provided.")
    except Exception as e:
        print(f"⚠️ Error starting bot: {e}")
