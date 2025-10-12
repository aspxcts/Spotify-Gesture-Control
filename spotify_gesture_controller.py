import cv2
import mediapipe as mp
import math
import numpy as np
from collections import deque, Counter
import time
import spotipy
from spotipy.oauth2 import SpotifyOAuth

class SpotifyGestureController:
    def __init__(self):
        # Initialize Spotify API
        self.setup_spotify()
        
        # Initialize MediaPipe Hands
        mp_hands = mp.solutions.hands
        self.hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.draw = mp.solutions.drawing_utils
        self.mp_hands = mp_hands
        
        # Camera
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            print("Cannot open camera")
            exit()
        
        # Gesture detection parameters
        self.HISTORY_LENGTH = 8
        self.GESTURE_COOLDOWN = 2.0  # Cooldown between actions
        self.MIN_CONFIDENCE_FRAMES = 6
        
        # History buffers
        self.gesture_history = deque(maxlen=self.HISTORY_LENGTH)
        self.last_gesture_time = 0
        self.current_gesture_display = ""
        self.gesture_display_time = 0
        
        # Intentional gesture filtering system
        self.gesture_activation_mode = False
        self.activation_gesture_time = 0
        self.ACTIVATION_HOLD_TIME = 1.0  # Hold activation gesture for 1.0 seconds
        self.INTENTIONAL_ZONE_SIZE = 0.4  # Hand must be in center 40% of screen
        self.MIN_HAND_SIZE = 0.15  # Minimum hand size (close to camera)
        
        # Gesture confirmation system
        self.pending_gesture = None
        self.pending_gesture_time = 0
        self.CONFIRMATION_TIME = 0.5  # Hold gesture for confirmation

    def setup_spotify(self):
        """Initialize Spotify API connection"""
        # TODO: Replace with your actual Spotify credentials
        # Get these from https://developer.spotify.com/dashboard
        CLIENT_ID = "your_client_id_here"
        CLIENT_SECRET = "your_client_secret_here"
        REDIRECT_URI = "http://127.0.0.1:8888/callback"
        
        SCOPE = "user-modify-playback-state user-read-playback-state"
        
        try:
            self.sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
                client_id=CLIENT_ID,
                client_secret=CLIENT_SECRET,
                redirect_uri=REDIRECT_URI,
                scope=SCOPE
            ))
            
            user_info = self.sp.current_user()
            print(f"✅ Connected to Spotify as: {user_info['display_name']}")
            
            current_playback = self.sp.current_playback()
            if current_playback and current_playback['device']['is_active']:
                print(f"🎵 Active device: {current_playback['device']['name']}")
            else:
                print("⚠️ No active Spotify device found. Please start Spotify on a device.")
            
        except Exception as e:
            print(f"❌ Spotify connection failed: {e}")
            self.sp = None
    
    def spotify_play_pause(self):
        """Toggle play/pause on Spotify"""
        if not self.sp:
            return False
        try:
            current_playback = self.sp.current_playback()
            if current_playback and current_playback['is_playing']:
                self.sp.pause_playback()
                print("⏸️ Spotify: Paused")
            else:
                self.sp.start_playback()
                print("▶️ Spotify: Playing")
            return True
        except Exception as e:
            print(f"❌ Play/pause error: {e}")
            return False
    
    def spotify_next_track(self):
        """Skip to next track"""
        if not self.sp:
            return False
        try:
            self.sp.next_track()
            time.sleep(0.5)
            current_track = self.sp.current_user_playing_track()
            if current_track and current_track['item']:
                print(f"⏭️ Next: {current_track['item']['artists'][0]['name']} - {current_track['item']['name']}")
            else:
                print("⏭️ Next Track")
            return True
        except Exception as e:
            print(f"❌ Next track error: {e}")
            return False
    
    def spotify_previous_track(self):
        """Go to previous track"""
        if not self.sp:
            return False
        try:
            self.sp.previous_track()
            time.sleep(0.5)
            current_track = self.sp.current_user_playing_track()
            if current_track and current_track['item']:
                print(f"⏮️ Previous: {current_track['item']['artists'][0]['name']} - {current_track['item']['name']}")
            else:
                print("⏮️ Previous Track")
            return True
        except Exception as e:
            print(f"❌ Previous track error: {e}")
            return False
    
    def spotify_volume_up(self):
        """Increase volume"""
        if not self.sp:
            return False
        try:
            current_playback = self.sp.current_playback()
            if current_playback:
                current_volume = current_playback['device']['volume_percent']
                new_volume = min(100, current_volume + 10)  # Larger steps for easier control
                self.sp.volume(new_volume)
                print(f"🔊 Volume: {new_volume}%")
            return True
        except Exception as e:
            print(f"❌ Volume up error: {e}")
            return False
    
    def spotify_volume_down(self):
        """Decrease volume"""
        if not self.sp:
            return False
        try:
            current_playback = self.sp.current_playback()
            if current_playback:
                current_volume = current_playback['device']['volume_percent']
                new_volume = max(0, current_volume - 10)  # Larger steps
                self.sp.volume(new_volume)
                print(f"🔉 Volume: {new_volume}%")
            return True
        except Exception as e:
            print(f"❌ Volume down error: {e}")
            return False
    
    def get_finger_states(self, landmarks):
        """Get which fingers are extended"""
        fingers = []
        
        # Thumb (different logic)
        if landmarks[4].x > landmarks[3].x:
            fingers.append(1)
        else:
            fingers.append(0)
        
        # Other fingers (tip above pip)
        finger_tips = [8, 12, 16, 20]
        finger_pips = [6, 10, 14, 18]
        
        for tip, pip in zip(finger_tips, finger_pips):
            if landmarks[tip].y < landmarks[pip].y:
                fingers.append(1)
            else:
                fingers.append(0)
        
        return fingers
    
    def is_hand_in_intentional_zone(self, landmarks):
        """Check if hand is positioned intentionally (center of screen)"""
        # Get hand center (average of wrist and middle finger)
        wrist = landmarks[0]
        middle_finger = landmarks[12]
        
        hand_center_x = (wrist.x + middle_finger.x) / 2
        hand_center_y = (wrist.y + middle_finger.y) / 2
        
        # Check if hand is in center zone
        zone_margin = (1.0 - self.INTENTIONAL_ZONE_SIZE) / 2
        in_x_zone = zone_margin < hand_center_x < (1.0 - zone_margin)
        in_y_zone = zone_margin < hand_center_y < (1.0 - zone_margin)
        
        return in_x_zone and in_y_zone
    
    def get_hand_size(self, landmarks):
        """Calculate hand size (distance from wrist to middle finger tip)"""
        wrist = landmarks[0]
        middle_tip = landmarks[12]
        
        distance = math.sqrt(
            (middle_tip.x - wrist.x)**2 +
            (middle_tip.y - wrist.y)**2
        )
        
        return distance
    
    def is_intentional_gesture(self, landmarks):
        """Check if gesture appears intentional (not accidental)"""
        # Hand must be in intentional zone (center of screen)
        if not self.is_hand_in_intentional_zone(landmarks):
            return False
        
        # Hand must be reasonably close to camera (not far away/small)
        hand_size = self.get_hand_size(landmarks)
        if hand_size < self.MIN_HAND_SIZE:
            return False
        
        return True
    
    def classify_gesture(self, landmarks):
        """Classify hand gesture with intentional filtering"""
        # First check if gesture appears intentional
        if not self.is_intentional_gesture(landmarks):
            return "UNINTENTIONAL"
        
        fingers = self.get_finger_states(landmarks)
        
        # Simple, reliable gestures
        if sum(fingers) == 0:  # Closed fist
            return "FIST"
        elif fingers == [0, 1, 0, 0, 0]:  # Only index finger (pointing)
            return "POINT"
        elif fingers == [0, 1, 1, 0, 0]:  # Peace sign (index + middle)
            return "PEACE"
        elif fingers == [0, 1, 0, 0, 1]:  # Rock on! (index + pinky)
            return "ROCK"
        elif sum(fingers) >= 4:  # Open hand (4+ fingers)
            return "OPEN"
        else:
            return "UNKNOWN"
    
    def process_gesture_action(self, gesture):
        """Process confirmed gestures - SIMPLE MAPPINGS"""
        current_time = time.time()
        if current_time - self.last_gesture_time < self.GESTURE_COOLDOWN:
            return
        
        action_taken = False
        
        # Simple, reliable gesture mappings
        if gesture == "FIST":
            action_taken = self.spotify_play_pause()
        elif gesture == "POINT":
            action_taken = self.spotify_next_track()
        elif gesture == "PEACE":
            action_taken = self.spotify_previous_track()
        elif gesture == "ROCK":
            action_taken = self.spotify_volume_up()
        elif gesture == "OPEN":
            action_taken = self.spotify_volume_down()
        
        if action_taken:
            self.last_gesture_time = current_time
            self.current_gesture_display = gesture
            self.gesture_display_time = current_time
            self.gesture_history.clear()
    
    def process_gesture_with_confirmation(self, gesture):
        """Process gestures with confirmation system to prevent accidents"""
        current_time = time.time()
        
        # Ignore unintentional gestures
        if gesture == "UNINTENTIONAL":
            self.pending_gesture = None
            return
        
        # If this is the same gesture as pending, check if held long enough
        if self.pending_gesture == gesture:
            if current_time - self.pending_gesture_time >= self.CONFIRMATION_TIME:
                # Gesture confirmed! Execute action
                self.process_gesture_action(gesture)
                self.pending_gesture = None
        else:
            # New gesture - start confirmation timer
            if gesture in ["FIST", "POINT", "PEACE", "ROCK", "OPEN"]:
                self.pending_gesture = gesture
                self.pending_gesture_time = current_time
            else:
                self.pending_gesture = None
    
    def draw_info_overlay(self, frame, current_gesture, confidence):
        """Draw information overlay with intentional gesture indicators"""
        height, width = frame.shape[:2]
        
        # Draw intentional gesture zone (center rectangle)
        zone_margin = int((1.0 - self.INTENTIONAL_ZONE_SIZE) * width / 2)
        cv2.rectangle(frame,
                     (zone_margin, int(zone_margin * height / width)),
                     (width - zone_margin, height - int(zone_margin * height / width)),
                     (100, 100, 100), 2)
        cv2.putText(frame, "GESTURE ZONE", (zone_margin + 10, zone_margin + 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 2)
        
        # Spotify connection status
        status_color = (0, 255, 0) if self.sp else (0, 0, 255)
        status_text = "Spotify: Connected" if self.sp else "Spotify: Disconnected"
        cv2.putText(frame, status_text, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        
        # Current gesture
        gesture_color = (0, 255, 0) if current_gesture != "UNINTENTIONAL" else (0, 0, 255)
        cv2.putText(frame, f"Gesture: {current_gesture}", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, gesture_color, 2)
        
        # Confirmation progress
        if self.pending_gesture:
            progress = (time.time() - self.pending_gesture_time) / self.CONFIRMATION_TIME
            progress_text = f"Confirming {self.pending_gesture}: {progress:.1%}"
            progress_color = (0, 255, 255) if progress < 1.0 else (0, 255, 0)
            cv2.putText(frame, progress_text, (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, progress_color, 2)
            
            # Draw progress bar
            bar_width = 200
            bar_height = 10
            cv2.rectangle(frame, (10, 100), (10 + bar_width, 100 + bar_height), (50, 50, 50), -1)
            cv2.rectangle(frame, (10, 100), (10 + int(bar_width * min(progress, 1.0)), 100 + bar_height),
                         progress_color, -1)
        else:
            cv2.putText(frame, "Hold gesture in zone for 0.5s to activate", (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        
        # Recent action
        if time.time() - self.gesture_display_time < 3:
            cv2.putText(frame, f"Action: {self.current_gesture_display}", (10, height - 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        
        # Instructions
        instructions = [
            "SPOTIFY GESTURE CONTROLS:",
            "✊ Fist = Play/Pause",
            "👉 Point (Index) = Next Track",
            "✌️ Peace (Index+Middle) = Previous Track", 
            "🤘 Rock On (Index+Pinky) = Volume Up",
            "🖐️ Open Hand = Volume Down"
        ]
        
        y_start = height - 200
        for i, instruction in enumerate(instructions):
            y_pos = y_start + (i * 30)
            if y_pos > 0:
                color = (255, 255, 0) if i == 0 else (255, 255, 255)
                thickness = 2 if i == 0 else 1
                cv2.putText(frame, instruction, (width - 450, y_pos), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, thickness)
    
    def draw_gesture_indicator(self, frame, landmarks, gesture):
        """Draw visual indicator for recognized gesture"""
        if gesture == "UNKNOWN":
            return
        
        height, width = frame.shape[:2]
        
        # Get hand center for indicator placement
        wrist = landmarks[0]
        middle_finger = landmarks[12]
        
        center_x = int((wrist.x + middle_finger.x) * width / 2)
        center_y = int((wrist.y + middle_finger.y) * height / 2)
        
        # Draw gesture indicator
        color = (0, 255, 255)  # Yellow
        if gesture == "FIST":
            cv2.circle(frame, (center_x, center_y), 20, color, 3)
            cv2.putText(frame, "PLAY/PAUSE", (center_x - 50, center_y - 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        elif gesture == "POINT":
            cv2.arrowedLine(frame, (center_x - 30, center_y), (center_x + 30, center_y), color, 3)
            cv2.putText(frame, "NEXT", (center_x - 20, center_y - 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        elif gesture == "PEACE":
            cv2.putText(frame, "✌️ PREV", (center_x - 30, center_y - 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        elif gesture == "ROCK":
            cv2.putText(frame, "🤘 VOL+", (center_x - 30, center_y - 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        elif gesture == "OPEN":
            cv2.putText(frame, "🖐️ VOL-", (center_x - 30, center_y - 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    
    def run(self):
        """Main control loop"""
        print("🎵 Spotify Gesture Control!")
        print("=" * 50)
        print("🛡️ ANTI-ACCIDENTAL FEATURES:")
        print("• Gestures only work in CENTER ZONE of screen")
        print("• Must hold gesture for 0.5 seconds to confirm")
        print("• Hand must be close enough to camera")
        print("")
        print("🎮 GESTURES (in center zone only):")
        print("✊ Fist = Play/Pause")
        print("👉 Point = Next Track")
        print("✌️ Peace = Previous Track")
        print("🤘 Rock On (Index+Pinky) = Volume Up")
        print("🖐️ Open Hand = Volume Down")
        print("=" * 50)
        print("Position hand in gray rectangle and hold gesture")
        print("Press ESC to exit")
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
            
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = self.hands.process(rgb)
            
            current_gesture = "NONE"
            confidence = 0
            
            if result.multi_hand_landmarks:
                for hand_landmarks in result.multi_hand_landmarks:
                    self.draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                    
                    landmarks = hand_landmarks.landmark
                    gesture = self.classify_gesture(landmarks)
                    
                    # Add to history for stability
                    self.gesture_history.append(gesture)
                    
                    if len(self.gesture_history) == self.HISTORY_LENGTH:
                        # Count most common gesture
                        gesture_counts = Counter(self.gesture_history)
                        most_common_gesture = gesture_counts.most_common(1)[0]
                        current_gesture = most_common_gesture[0]
                        confidence = most_common_gesture[1]
                        
                        # Process if confident
                        if confidence >= self.MIN_CONFIDENCE_FRAMES:
                            self.process_gesture_with_confirmation(current_gesture)
                    
                    # Draw visual indicators
                    self.draw_gesture_indicator(frame, landmarks, current_gesture)
            else:
                self.gesture_history.clear()
            
            # Draw overlay
            self.draw_info_overlay(frame, current_gesture, confidence)
            
            cv2.imshow("Spotify Gesture Control", frame)
            if cv2.waitKey(1) & 0xFF == 27:  # ESC
                break
        
        self.cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    try:
        controller = SpotifyGestureController()
        controller.run()
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")