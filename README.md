# Discord Instagram-Style Bot

A Discord bot that simulates an Instagram-like post system. Users can post images with captions, and other users can like and comment on them. All data is persistently stored in MongoDB.

## Features
- **`/post` command**: Upload an image with a caption. The bot displays it cleanly like an Instagram post.
- **Persistent Likes**: Users can like and unlike a post. The embed live-updates the like count.
- **Persistent Comments**: Users click "Comment" to open a modal, write a comment, and the bot displays it as a reply to the post.
- **No Data Loss**: Uses MongoDB to store post data. Buttons and counts work perfectly even after the bot restarts.

## Setup Instructions (Local)

1. **Clone/Download the repository**
2. **Install requirements:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure Environment Variables:**
   - Copy `.env.example` to `.env`
   - Edit `.env` and fill in your `DISCORD_TOKEN` and `MONGO_URI`.
4. **Run the bot:**
   ```bash
   python bot.py
   ```

## Setting up MongoDB Atlas
1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas/register) and create a free cluster.
2. Under **Database Access**, create a user with a username and password. Give them "Read and write to any database" privileges.
3. Under **Network Access**, add `0.0.0.0/0` to allow connections from anywhere (necessary for cloud deployment).
4. Go to **Database** -> **Connect** -> **Connect your application**.
5. Copy the connection string. Replace `<password>` with the database user's password. This is your `MONGO_URI`.

## Deployment Instructions

### Deploying to Render
1. Create a GitHub repository and push these files to it.
2. Go to [Render Dashboard](https://dashboard.render.com/).
3. Click **New +** -> **Background Worker**.
4. Connect your GitHub repository.
5. Setup the service:
   - **Environment:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python bot.py`
6. Under **Environment Variables**, add:
   - `DISCORD_TOKEN`: Your bot token
   - `MONGO_URI`: Your MongoDB connection string
7. Click **Create Background Worker**. Render will build and deploy your bot.

### Deploying to Railway
1. Create a GitHub repository and push these files to it.
2. Go to [Railway Dashboard](https://railway.app/).
3. Click **New Project** -> **Deploy from GitHub repo**.
4. Select your repository.
5. Once added, click on the deployed service card.
6. Go to the **Variables** tab and add:
   - `DISCORD_TOKEN`: Your bot token
   - `MONGO_URI`: Your MongoDB connection string
7. Railway will automatically detect Python and the `requirements.txt` file and deploy the bot.

## Note on Discord Bot Settings
Make sure you enable the **Message Content Intent** in your Discord Developer Portal (under the Bot tab) for this bot to function correctly, as it needs to listen to messages for context when replying to comments.
