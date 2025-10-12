# 🎵 Spotify Gesture Control

Control your Spotify playback using hand gestures! This application uses computer vision to recognize hand gestures and translate them into Spotify commands.

## 🌟 Features

- **Hand Gesture Recognition**: Uses MediaPipe for accurate hand tracking
- **Spotify Integration**: Direct control of Spotify playback via Web API
- **Anti-Accidental System**: Requires gestures to be held in center zone for confirmation
- **Visual Feedback**: Real-time gesture recognition display
- **Multiple Controls**: Play/pause, next/previous track, volume control

## 📋 Prerequisites

1. **Spotify Developer Account** (free)
2. **Python 3.7+**
3. **Webcam**

## 🔧 Installation

### Step 1: Install Required Packages

```bash
pip install spotipy mediapipe opencv-python
```

### Step 2: Create Spotify Developer App

1. **Go to Spotify Developer Dashboard**

   - Visit: https://developer.spotify.com/dashboard
   - Log in with your Spotify account

2. **Create New App**

   - Click "Create app"
   - Fill in the details:
     - **App name**: "Gesture Control" (or any name)
     - **App description**: "Control Spotify with hand gestures"
     - **Redirect URI**: `http://127.0.0.1:8888/callback`
     - **APIs used**: Web API
   - Accept terms and create

3. **Get Your Credentials**
   - Click on your newly created app
   - Click "Settings"
   - Note down:
     - **Client ID** (shown publicly)
     - **Client Secret** (click "View client secret")

### Step 3: Configure Your Credentials

1. **Open `spotify_gesture_controller.py`**
2. **Find the `setup_spotify()` method** (around line 56)
3. **Replace the placeholder credentials**:
   ```python
   CLIENT_ID = "your_actual_client_id_here"
   CLIENT_SECRET = "your_actual_client_secret_here"
   REDIRECT_URI = "http://127.0.0.1:8888/callback"
   ```

## 🚀 Usage

### First Run & Authentication

1. **Run the program**:

   ```bash
   python spotify_gesture_controller.py
   ```

2. **Browser Authentication**

   - Your browser will open automatically
   - Log in to Spotify and authorize the app
   - You'll be redirected to `127.0.0.1:8888/callback`
   - The page might show an error - **this is normal!**

3. **Copy the Callback URL**

   - Copy the entire URL from your browser address bar
   - It should look like: `http://127.0.0.1:8888/callback?code=...`

4. **Paste in Terminal**

   - Return to your terminal and paste the URL when prompted
   - Press Enter

5. **Success!**
   - You should see: "✅ Connected to Spotify as: [Your Name]"

### Make Sure Spotify is Active

- **Start Spotify** on any device (phone, computer, etc.)
- **Play any song** to make the device "active"
- The program will show: "🎵 Active device: [Device Name]"

## 🎮 Gesture Controls

Position your hand in the **gray rectangle** (gesture zone) and hold the gesture for **0.5 seconds** to activate:

| Gesture          | Action         | Description                |
| ---------------- | -------------- | -------------------------- |
| ✊ **Fist**      | Play/Pause     | Close all fingers          |
| 👉 **Point**     | Next Track     | Only index finger extended |
| ✌️ **Peace**     | Previous Track | Index + middle fingers     |
| 🤘 **Rock On**   | Volume Up      | Index + pinky fingers      |
| 🖐️ **Open Hand** | Volume Down    | 4+ fingers extended        |

### Anti-Accidental Features

- **Gesture Zone**: Only gestures in the center zone are recognized
- **Confirmation Time**: Must hold gesture for 0.5 seconds
- **Hand Size**: Hand must be close enough to camera
- **Cooldown**: 2-second delay between actions

## 🔍 Troubleshooting

### "No active Spotify device found"

**Solutions:**

- Open Spotify on any device
- Start playing music
- Ensure device is not in private/offline mode

### "Spotify connection failed"

**Solutions:**

1. **Check credentials** - Verify Client ID and Secret are correct
2. **Check redirect URI** - Must be exactly `http://127.0.0.1:8888/callback`
3. **Re-authenticate** - Delete the `.cache` file and run again

### "Invalid client" error

**Solutions:**

1. **Double-check Client ID and Secret**
2. **Verify redirect URI matches** in both code and Spotify dashboard
3. **Check app status** in Spotify Developer Dashboard

### Gestures not working

**Solutions:**

1. **Position hand in gesture zone** (gray rectangle)
2. **Hold gestures steady** for 0.5+ seconds
3. **Ensure good lighting** on your hands
4. **Clear background** behind your hand
5. **Adjust camera angle** for better hand visibility

## 🔒 Security Notes

- **Keep Client Secret private** - Don't share or commit to version control
- **Use environment variables** for production:
  ```python
  import os
  CLIENT_ID = os.getenv('SPOTIFY_CLIENT_ID')
  CLIENT_SECRET = os.getenv('SPOTIFY_CLIENT_SECRET')
  ```

## 📱 Multiple Device Control

The program controls whichever Spotify device is currently **active**:

- **Phone**: Start music on phone → gestures control phone
- **Computer**: Start music on computer → gestures control computer
- **Smart Speaker**: Start music on speaker → gestures control speaker

## ⚙️ Customization

### Adjust Volume Steps

In `spotify_volume_up()` and `spotify_volume_down()`:

```python
new_volume = min(100, current_volume + 10)  # Change 10 to desired step
```

### Modify Gesture Confirmation Time

In `__init__()`:

```python
self.CONFIRMATION_TIME = 0.5  # Change to desired seconds
```

### Add New Gestures

1. Add gesture detection in `classify_gesture()`
2. Add corresponding action in `process_gesture_action()`
3. Add visual indicator in `draw_gesture_indicator()`

## 📞 Support

If you encounter issues:

1. **Check Spotify Developer Dashboard** for app status
2. **Verify Premium account** - API control requires Spotify Premium
3. **Test basic Spotify playback** first
4. **Check firewall/antivirus** - May block localhost connections
5. **Ensure camera permissions** are granted

## 🎉 Enjoy!

Once set up, control your Spotify from across the room with simple hand gestures!

---

**Note**: This project requires a Spotify Premium subscription for full functionality.
