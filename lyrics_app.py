import tkinter as tk
from tkinter import filedialog, scrolledtext
import sounddevice as sd
import soundfile as sf
import numpy as np
from datetime import datetime
import os
import threading
import time
from pykakasi import kakasi


# ===== CLASS 1: VoiceRecorder =====
# This class handles all audio operations: recording, saving, playing back
class VoiceRecorder:
    """Handles audio recording, playback, and file management."""
    
    def __init__(self, sample_rate=44100):
        # __init__ sets up the recorder when it's created
        # sample_rate = how many audio samples per second (44100 is CD quality)
        self.sample_rate = sample_rate
        
        # audio_data = will store the recorded audio (initially None/empty)
        self.audio_data = None
        
        # recording = flag to track if we're currently recording (True) or not (False)
        self.recording = False
        
        # recording_thread = will hold the background thread that does recording
        self.recording_thread = None
        
        # chunk_size = how many samples to record at a time (100ms chunks)
        # This lets us check frequently if the user clicked stop
        self.chunk_size = int(sample_rate * 0.1)  # 100ms chunks
        
        # Create the "recordings" folder if it doesn't exist
        os.makedirs("recordings", exist_ok=True)
    
    def record_audio(self):
        """Record audio in background thread."""
        try:
            # Create an audio input stream (like opening a microphone)
            stream = sd.InputStream(samplerate=self.sample_rate, channels=1, dtype='float32')
            # Start the stream (begin recording)
            stream.start()
            
            # audio_chunks = list to store all the small pieces of audio
            audio_chunks = []
            
            # Keep recording while self.recording is True
            while self.recording:
                # Read one chunk of audio data (100ms worth)
                chunk = stream.read(self.chunk_size)
                # chunk[0] = the actual audio data
                if chunk[0] is not None:
                    # Add this chunk to our list
                    audio_chunks.append(chunk[0])
            
            # Stop and close the stream (we're done recording)
            stream.stop()
            stream.close()
            
            # If we got any audio chunks, combine them all
            if audio_chunks:
                # np.concatenate joins all the chunks into one array
                self.audio_data = np.concatenate(audio_chunks)
                
                # Normalize the audio to use the full dynamic range
                # Find the maximum absolute value in the recording
                max_val = np.max(np.abs(self.audio_data))
                if max_val > 0:
                    # Scale so the loudest part reaches 0.8 (80% of max to prevent clipping)
                    self.audio_data = self.audio_data * (0.8 / max_val)
                
                return True
            return False
        except Exception as e:
            # If something goes wrong, print the error
            print(f"Recording error: {e}")
            return False
    
    def start_recording(self):
        """Start recording in a separate thread."""
        # Set the flag to True (we're recording now)
        self.recording = True
        # Reset audio_data to empty (start fresh)
        self.audio_data = None
        
        # Create a new thread for recording
        # target=self.record_audio = run the record_audio method
        # daemon=True = close this thread when the app closes
        self.recording_thread = threading.Thread(target=self.record_audio, daemon=True)
        
        # Start the thread (it runs in the background)
        self.recording_thread.start()
    
    def stop_recording(self):
        """Stop the current recording."""
        # Set the flag to False
        # The record_audio method checks this flag, so it will stop
        self.recording = False
    
    def save_recording(self, filename=None):
        """Save the current recording to a file."""
        # If we don't have any audio, return None (nothing to save)
        if self.audio_data is None:
            return None
        
        try:
            # If no filename was given, create one with a timestamp
            if filename is None:
                # Get current date and time
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                # Format: recordings/recording_20260127_145030.wav
                filename = f"recordings/recording_{timestamp}.wav"
            
            # Write the audio data to a WAV file
            # sf.write = soundfile library's write function
            sf.write(filename, self.audio_data, self.sample_rate)
            # Return the filename so we can tell the user where it was saved
            return filename
        except Exception as e:
            print(f"Save error: {e}")
            return None
    
    def play_recording(self):
        """Play the current recording."""
        # If we don't have audio, can't play anything
        if self.audio_data is None:
            return False
        
        try:
            # Play the audio through the speakers (already normalized during recording)
            # sd.play = sounddevice's play function
            sd.play(self.audio_data, self.sample_rate)
            return True
        except Exception as e:
            print(f"Playback error: {e}")
            return False


# ===== CLASS 3: LyricsMemorizerApp =====
# This is the main app that brings everything together
class LyricsMemorizerApp:
    """Main application GUI."""
    
    def __init__(self, root):
        # root = the main window (passed in from main())
        self.root = root
        # Set the window title
        self.root.title("Japanese Lyrics Learning")
        # Set the window size (800x600)
        self.root.geometry("800x600")
        
        # Create a VoiceRecorder object (stores it in self.recorder)
        self.recorder = VoiceRecorder()
        
        # Store imported song data
        self.imported_song_data = None
        self.imported_song_rate = None
        self.imported_song_name = None
        
        # Lyrics data: list of (timestamp_in_seconds, lyric_line) tuples
        self.lyrics_data = []
        
        # Playback tracking
        self.is_playing = False
        self.playback_start_time = None
        self.highlight_thread = None
        self.verse_playback_mode = False  # Track if playing a single verse
        self.verse_end_time = None  # When to stop verse playback
        
        # Build the user interface
        self.setup_song_section()
        self.setup_lyrics_section()
        self.setup_recorder_section()
    
    def setup_song_section(self):
        """Create the song import section."""
        # Create a frame for the song section
        self.song_frame = tk.Frame(self.root, relief=tk.RIDGE, borderwidth=2)
        self.song_frame.pack(pady=15, padx=10, fill=tk.BOTH, expand=True)
        
        # Add a title
        tk.Label(
            self.song_frame,
            text="Song Player",
            font=("Arial", 12, "bold")
        ).pack(pady=5)
        
        # Create a frame for the buttons
        button_frame = tk.Frame(self.song_frame)
        button_frame.pack(pady=10)
        
        # Import song button
        self.import_button = tk.Button(
            button_frame,
            text="📁 Import Song",
            command=self.on_import_song,
            width=15,
            bg="lightgreen"
        )
        self.import_button.grid(row=0, column=0, padx=5)
        
        # Play song button (disabled until a song is imported)
        self.play_song_button = tk.Button(
            button_frame,
            text="🎵 Play Song",
            command=self.on_play_song,
            width=15,
            state=tk.DISABLED,
            bg="lightblue"
        )
        self.play_song_button.grid(row=0, column=1, padx=5)
        
        # Stop song button (disabled until playing)
        self.stop_song_button = tk.Button(
            button_frame,
            text="⏹ Stop Song",
            command=self.on_stop_song,
            width=15,
            state=tk.DISABLED,
            bg="lightcoral"
        )
        self.stop_song_button.grid(row=0, column=2, padx=5)
        
        # Song info label
        self.song_info_label = tk.Label(
            self.song_frame,
            text="No song loaded",
            fg="gray"
        )
        self.song_info_label.pack(pady=5)
    
    def setup_lyrics_section(self):
        """Create the lyrics display section."""
        # Create a frame for the lyrics
        self.lyrics_frame = tk.Frame(self.root, relief=tk.RIDGE, borderwidth=2)
        self.lyrics_frame.pack(pady=15, padx=10, fill=tk.BOTH, expand=True)
        
        # Add a title
        tk.Label(
            self.lyrics_frame,
            text="Lyrics (Format: [MM:SS] lyric text)",
            font=("Arial", 12, "bold")
        ).pack(pady=5)
        
        # Buttons for lyrics management
        lyrics_button_frame = tk.Frame(self.lyrics_frame)
        lyrics_button_frame.pack(pady=5)
        
        # Load lyrics from file button
        tk.Button(
            lyrics_button_frame,
            text="📄 Load Lyrics File",
            command=self.on_load_lyrics,
            width=15,
            bg="lightyellow"
        ).grid(row=0, column=0, padx=5)
        
        # Parse/update lyrics button
        tk.Button(
            lyrics_button_frame,
            text="✓ Update Lyrics",
            command=self.on_update_lyrics,
            width=15,
            bg="lightgreen"
        ).grid(row=0, column=1, padx=5)
        
        # Clear lyrics button
        tk.Button(
            lyrics_button_frame,
            text="✗ Clear",
            command=self.on_clear_lyrics,
            width=10,
            bg="lightcoral"
        ).grid(row=0, column=2, padx=5)
        
        # Add Furigana button
        tk.Button(
            lyrics_button_frame,
            text="あ Add Furigana",
            command=self.on_add_furigana,
            width=15,
            bg="lavender"
        ).grid(row=0, column=3, padx=5)
        
        # Scrolled text widget for lyrics display/editing
        self.lyrics_text = scrolledtext.ScrolledText(
            self.lyrics_frame,
            height=10,
            width=60,
            font=("Arial", 14),  # Increased from 11 to 14
            wrap=tk.WORD,
            cursor="hand2"  # Show hand cursor to indicate clickability
        )
        self.lyrics_text.pack(pady=5, padx=10, fill=tk.BOTH, expand=True)
        
        # Bind click event to lyrics text
        self.lyrics_text.bind("<Button-1>", self.on_lyric_click)
        
        # Add a tag for highlighting
        self.lyrics_text.tag_config("highlight", background="yellow", foreground="black", font=("Arial", 14, "bold"))
        # Add a tag for clickable lyrics (visual feedback)
        self.lyrics_text.tag_config("clickable", foreground="blue", underline=True)
        
        # Set tag priority so highlight appears over clickable
        self.lyrics_text.tag_raise("highlight")
    
    def setup_recorder_section(self):
        """Create the voice recorder section."""
        # Create a frame (a container) to hold all recorder widgets
        self.recorder_frame = tk.Frame(self.root, relief=tk.RIDGE, borderwidth=2)
        self.recorder_frame.pack(pady=15, padx=10, fill=tk.BOTH, expand=True)
        
        # Add a title to the recorder section
        tk.Label(
            self.recorder_frame,
            text="Voice Recorder",
            font=("Arial", 12, "bold")
        ).pack(pady=5)
        
        # Create a frame for the buttons (so they're organized in a row)
        button_frame = tk.Frame(self.recorder_frame)
        button_frame.pack(pady=10)
        
        # Record button - starts recording when clicked
        self.record_button = tk.Button(
            button_frame,
            text="▶ Record",
            command=self.on_record,
            width=12,
            bg="lightgreen"
        )
        self.record_button.grid(row=0, column=0, padx=5)
        
        # Stop button - stops recording when clicked (disabled at start)
        self.stop_button = tk.Button(
            button_frame,
            text="⏹ Stop",
            command=self.on_stop,
            width=12,
            state=tk.DISABLED,  # Grayed out initially
            bg="lightcoral"
        )
        self.stop_button.grid(row=0, column=1, padx=5)
        
        # Play button - plays the recording
        self.play_button = tk.Button(
            button_frame,
            text="🔊 Play",
            command=self.on_play,
            width=12,
            bg="lightblue"
        )
        self.play_button.grid(row=0, column=2, padx=5)
        
        # Save button - saves recording to file (disabled at start)
        self.save_button = tk.Button(
            button_frame,
            text="💾 Save",
            command=self.on_save,
            width=12,
            state=tk.DISABLED,  # Grayed out initially
            bg="lightyellow"
        )
        self.save_button.grid(row=0, column=3, padx=5)
        
        # Status label - shows current state ("Recording...", "Ready to save", etc)
        self.status_label = tk.Label(
            self.recorder_frame,
            text="Ready to record",
            fg="black"
        )
        self.status_label.pack(pady=5)
    
    # ===== EVENT HANDLERS =====
    # These methods are called when the user clicks buttons
    
    def parse_lyrics(self, text):
        """Parse lyrics text into timed lines.
        Expected format: [MM:SS] lyric text or [MM:SS.ms] lyric text
        """
        lyrics_list = []
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if line starts with timestamp [MM:SS] or [MM:SS.ms]
            if line.startswith('[') and ']' in line:
                try:
                    # Extract timestamp and lyric
                    bracket_end = line.index(']')
                    timestamp_str = line[1:bracket_end]
                    lyric = line[bracket_end+1:].strip()
                    
                    # Parse timestamp to seconds
                    # Format can be MM:SS or MM:SS.ms
                    if '.' in timestamp_str:
                        time_part, ms_part = timestamp_str.split('.')
                        ms = float('0.' + ms_part)
                    else:
                        time_part = timestamp_str
                        ms = 0.0
                    
                    parts = time_part.split(':')
                    if len(parts) == 2:
                        minutes, seconds = parts
                        total_seconds = int(minutes) * 60 + int(seconds) + ms
                        lyrics_list.append((total_seconds, lyric))
                except (ValueError, IndexError):
                    # Skip malformed lines
                    continue
        
        return lyrics_list
    
    def on_load_lyrics(self):
        """Load lyrics from a text file."""
        filename = filedialog.askopenfilename(
            title="Select lyrics file",
            filetypes=[("Text Files", "*.txt *.lrc"), ("All Files", "*.*")]
        )
        
        if not filename:
            return
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                lyrics_content = f.read()
            
            # Display in text widget
            self.lyrics_text.delete(1.0, tk.END)
            self.lyrics_text.insert(1.0, lyrics_content)
            
            # Parse the lyrics
            self.on_update_lyrics()
            
        except Exception as e:
            self.song_info_label.config(text=f"Error loading lyrics: {e}", fg="red")
    
    def on_update_lyrics(self):
        """Parse and update lyrics from the text widget."""
        lyrics_text = self.lyrics_text.get(1.0, tk.END)
        self.lyrics_data = self.parse_lyrics(lyrics_text)
        
        if self.lyrics_data:
            self.song_info_label.config(text=f"Loaded {len(self.lyrics_data)} lyric lines (click any line to practice!)", fg="green")
            
            # Mark all lines as clickable efficiently by just tagging all text
            # (We'll filter clicks in on_lyric_click instead)
            self.lyrics_text.tag_remove("clickable", 1.0, tk.END)
            self.lyrics_text.tag_remove("highlight", 1.0, tk.END)
            self.lyrics_text.tag_add("clickable", "1.0", "end-1c")  # end-1c excludes the final newline
            self.lyrics_text.update_idletasks()  # Force UI refresh
        else:
            self.song_info_label.config(text="No valid lyrics found. Use format: [MM:SS] text", fg="orange")
    
    def on_clear_lyrics(self):
        """Clear the lyrics text area."""
        self.lyrics_text.delete(1.0, tk.END)
        self.lyrics_data = []
    
    def on_add_furigana(self):
        """Add furigana readings next to kanji in the lyrics."""
        # Get current lyrics text
        lyrics_text = self.lyrics_text.get(1.0, tk.END).strip()
        
        if not lyrics_text:
            self.song_info_label.config(text="No lyrics to convert!", fg="red")
            return
        
        try:
            # Initialize kakasi converter
            kks = kakasi()
            
            # Process line by line to preserve timestamps
            lines = lyrics_text.split('\n')
            converted_lines = []
            
            for line in lines:
                # Skip completely empty lines
                if not line.strip():
                    continue
                
                # Check if line has timestamp format [MM:SS]
                if line.startswith('[') and ']' in line:
                    bracket_end = line.index(']')
                    timestamp = line[:bracket_end+1]
                    lyric_part = line[bracket_end+1:].strip()
                    
                    # Convert the lyric part
                    result = kks.convert(lyric_part)
                    converted_lyric = ''
                    for item in result:
                        orig = item['orig']
                        hira = item['hira']
                        # Only add furigana if original differs from hiragana (i.e., it has kanji)
                        if orig != hira and not orig.isascii():
                            converted_lyric += f"{orig}({hira})"
                        else:
                            converted_lyric += orig
                    
                    converted_lines.append(f"{timestamp} {converted_lyric}")
                else:
                    # No timestamp, just convert the whole line
                    result = kks.convert(line)
                    converted_lyric = ''
                    for item in result:
                        orig = item['orig']
                        hira = item['hira']
                        if orig != hira and not orig.isascii():
                            converted_lyric += f"{orig}({hira})"
                        else:
                            converted_lyric += orig
                    converted_lines.append(converted_lyric)
            
            # Update the text widget with furigana
            self.lyrics_text.delete(1.0, tk.END)
            self.lyrics_text.insert(1.0, '\n'.join(converted_lines))
            
            # Automatically re-parse the lyrics with furigana
            self.on_update_lyrics()
            
            self.song_info_label.config(text="Furigana added and lyrics updated!", fg="green")
            
        except Exception as e:
            self.song_info_label.config(text=f"Furigana error: {e}", fg="red")
    
    def on_lyric_click(self, event):
        """Handle click on a lyric line - play that verse and prepare for recording."""
        # Check if we have a song and lyrics loaded
        if self.imported_song_data is None:
            self.song_info_label.config(text="Please import a song first!", fg="red")
            return
        
        if not self.lyrics_data:
            self.song_info_label.config(text="Please load lyrics first!", fg="red")
            return
        
        # Get the clicked position
        click_index = self.lyrics_text.index("@%s,%s" % (event.x, event.y))
        
        # Get the text at the clicked position (the whole line)
        line_start = self.lyrics_text.index(f"{click_index} linestart")
        line_end = self.lyrics_text.index(f"{click_index} lineend")
        clicked_line = self.lyrics_text.get(line_start, line_end).strip()
        
        # Parse the timestamp from the clicked line
        # Expected format: [MM:SS] lyric text or [MM:SS.ms] lyric text
        if not clicked_line.startswith('[') or ']' not in clicked_line:
            return  # Not a lyric line
        
        try:
            # Extract timestamp from the line
            bracket_end = clicked_line.index(']')
            timestamp_str = clicked_line[1:bracket_end]
            
            # Parse timestamp to seconds
            if '.' in timestamp_str:
                time_part, ms_part = timestamp_str.split('.')
                ms = float('0.' + ms_part)
            else:
                time_part = timestamp_str
                ms = 0.0
            
            parts = time_part.split(':')
            if len(parts) == 2:
                minutes, seconds = parts
                clicked_timestamp = int(minutes) * 60 + int(seconds) + ms
            else:
                return  # Invalid format
            
            # Find the lyric with this exact timestamp
            clicked_lyric_index = None
            for i, (timestamp, lyric) in enumerate(self.lyrics_data):
                if abs(timestamp - clicked_timestamp) < 0.01:  # Match within 10ms
                    clicked_lyric_index = i
                    break
            
            if clicked_lyric_index is None:
                return  # Timestamp not found in parsed lyrics
            
            # Get the timestamp for this lyric and the next one (for duration)
            start_time = self.lyrics_data[clicked_lyric_index][0]
            
            # Calculate end time (next lyric's timestamp, or add duration if it's the last line)
            if clicked_lyric_index + 1 < len(self.lyrics_data):
                end_time = self.lyrics_data[clicked_lyric_index + 1][0]
                # Ensure minimum 2 second duration per verse
                if end_time - start_time < 2.0:
                    end_time = start_time + 2.0
            else:
                end_time = start_time + 5.0  # Play last line for 5 seconds
            
            # Play this verse
            self.play_verse(start_time, end_time, clicked_lyric_index)
            
        except (ValueError, IndexError):
            return  # Malformed line
    
    def play_verse(self, start_time, end_time, lyric_index):
        """Play a specific verse from start_time to end_time."""
        try:
            # Stop any current playback
            sd.stop()
            self.is_playing = False
            time.sleep(0.1)  # Brief pause
            
            # Calculate sample positions
            start_sample = int(start_time * self.imported_song_rate)
            end_sample = int(end_time * self.imported_song_rate)
            
            # Extract the audio segment
            audio_segment = self.imported_song_data[start_sample:end_sample]
            
            # Play the segment
            sd.play(audio_segment, self.imported_song_rate)
            
            # Set up verse playback mode
            self.verse_playback_mode = True
            self.is_playing = True
            self.playback_start_time = time.time() - start_time  # Adjust for offset
            self.verse_end_time = end_time
            
            # Start highlighting thread
            if self.highlight_thread is None or not self.highlight_thread.is_alive():
                self.highlight_thread = threading.Thread(target=self.highlight_lyrics, daemon=True)
                self.highlight_thread.start()
            
            # Start a thread to stop playback at the end and ready recording
            stop_thread = threading.Thread(target=self.stop_verse_and_ready_record, args=(end_time - start_time,), daemon=True)
            stop_thread.start()
            
            # Update UI
            self.song_info_label.config(text=f"Playing verse - Get ready to record!", fg="blue")
            self.stop_song_button.config(state=tk.NORMAL)
            
        except Exception as e:
            self.song_info_label.config(text=f"Verse playback error: {e}", fg="red")
    
    def stop_verse_and_ready_record(self, duration):
        """Stop verse playback after duration and prepare for recording."""
        # Wait for the verse to finish
        time.sleep(duration)
        
        # Stop playback
        sd.stop()
        self.is_playing = False
        self.verse_playback_mode = False
        
        # Update UI on main thread
        self.root.after(0, self.ready_for_recording)
    
    def ready_for_recording(self):
        """Prepare the UI for recording after verse playback."""
        self.song_info_label.config(text="Verse finished - Click Record to practice!", fg="green")
        self.stop_song_button.config(state=tk.DISABLED)
        
        # Flash the record button to draw attention
        original_bg = self.record_button.cget("bg")
        self.record_button.config(bg="orange")
        self.root.after(500, lambda: self.record_button.config(bg=original_bg))
    
    def highlight_lyrics(self):
        """Background thread to highlight lyrics during playback."""
        while self.is_playing:
            # Calculate current playback position
            elapsed_time = time.time() - self.playback_start_time
            
            # In verse mode, check if we've reached the end
            if self.verse_playback_mode and self.verse_end_time and elapsed_time >= self.verse_end_time:
                break
            
            # Find the current lyric line based on elapsed time
            current_line = None
            line_index = 0
            
            for i, (timestamp, lyric) in enumerate(self.lyrics_data):
                if elapsed_time >= timestamp:
                    current_line = lyric
                    line_index = i
                else:
                    break
            
            # Update highlighting in the text widget
            if current_line is not None:
                # Remove previous highlighting
                self.lyrics_text.tag_remove("highlight", 1.0, tk.END)
                
                # Find and highlight the current line
                # Search for the lyric text in the widget
                start_pos = "1.0"
                for i in range(line_index + 1):
                    # Find the nth occurrence
                    pos = self.lyrics_text.search(self.lyrics_data[line_index][1], start_pos, tk.END)
                    if pos:
                        line_length = len(self.lyrics_data[line_index][1])
                        end_pos = f"{pos}+{line_length}c"
                        self.lyrics_text.tag_add("highlight", pos, end_pos)
                        
                        # Scroll to show the highlighted line
                        self.lyrics_text.see(pos)
                        break
            
            # Sleep briefly before next check
            time.sleep(0.1)
    
    def on_import_song(self):
        """Handle import song button click."""
        # Open a file dialog to select an audio file
        # filetypes limits what files can be selected
        filename = filedialog.askopenfilename(
            title="Select a song",
            filetypes=[("Audio Files", "*.wav *.mp3 *.flac *.ogg *.m4a"), ("All Files", "*.*")]
        )
        
        # If user cancelled, filename will be empty
        if not filename:
            return
        
        try:
            # Load the audio file
            # sf.read returns (audio_data, sample_rate)
            self.imported_song_data, self.imported_song_rate = sf.read(filename)
            
            # Store just the filename (without the full path) for display
            self.imported_song_name = os.path.basename(filename)
            
            # Update the UI
            self.song_info_label.config(text=f"Loaded: {self.imported_song_name}", fg="green")
            self.play_song_button.config(state=tk.NORMAL)
            
        except Exception as e:
            # Show error if loading failed
            self.song_info_label.config(text=f"Error loading file: {e}", fg="red")
    
    def on_play_song(self):
        """Handle play song button click."""
        # Check if we have a song loaded
        if self.imported_song_data is None:
            self.song_info_label.config(text="No song loaded!", fg="red")
            return
        
        try:
            # Play the song
            # sd.play plays audio through speakers
            sd.play(self.imported_song_data, self.imported_song_rate)
            
            # Start playback tracking
            self.is_playing = True
            self.playback_start_time = time.time()
            
            # Start lyrics highlighting thread if we have lyrics
            if self.lyrics_data:
                self.highlight_thread = threading.Thread(target=self.highlight_lyrics, daemon=True)
                self.highlight_thread.start()
            
            # Update UI
            self.song_info_label.config(text=f"Playing: {self.imported_song_name}", fg="blue")
            self.stop_song_button.config(state=tk.NORMAL)
            
        except Exception as e:
            self.song_info_label.config(text=f"Playback error: {e}", fg="red")
    
    def on_stop_song(self):
        """Handle stop song button click."""
        # Stop all audio playback
        sd.stop()
        
        # Stop lyrics highlighting
        self.is_playing = False
        
        # Remove any highlighting
        self.lyrics_text.tag_remove("highlight", 1.0, tk.END)
        
        # Update UI
        self.song_info_label.config(text=f"Stopped: {self.imported_song_name}", fg="green")
        self.stop_song_button.config(state=tk.DISABLED)
    
    def on_record(self):
        """Handle record button click."""
        # Disable the record button (can't click it while recording)
        self.record_button.config(state=tk.DISABLED)
        # Enable the stop button (so user can stop recording)
        self.stop_button.config(state=tk.NORMAL)
        # Disable save button (can't save until recording stops)
        self.save_button.config(state=tk.DISABLED)
        # Update status message and color
        self.status_label.config(text="Recording...", fg="red")
        
        # Tell the recorder to start recording (in background)
        self.recorder.start_recording()
    
    def on_stop(self):
        """Handle stop button click."""
        # Tell the recorder to stop recording
        self.recorder.stop_recording()
        # Re-enable the record button
        self.record_button.config(state=tk.NORMAL)
        # Disable the stop button (can't stop if not recording)
        self.stop_button.config(state=tk.DISABLED)
        # Enable the save button (now we have audio to save)
        self.save_button.config(state=tk.NORMAL)
        # Update status
        self.status_label.config(text="Recording complete - Ready to save", fg="green")
    
    def on_play(self):
        """Handle play button click."""
        # If no audio has been recorded, show error
        if self.recorder.audio_data is None:
            self.status_label.config(text="No recording to play!", fg="red")
            return
        
        # Try to play the recording
        if self.recorder.play_recording():
            self.status_label.config(text="Playing...", fg="blue")
        else:
            self.status_label.config(text="Playback error", fg="red")
    
    def on_save(self):
        """Handle save button click."""
        # Tell recorder to save the audio file
        filename = self.recorder.save_recording()
        
        # Check if save was successful
        if filename:
            # Show success message with filename
            self.status_label.config(text=f"Saved: {filename}", fg="green")
            # Disable save button (already saved)
            self.save_button.config(state=tk.DISABLED)
        else:
            # Show error message
            self.status_label.config(text="No recording to save!", fg="red")
    
    def run(self):
        """Start the application."""
        # This starts the GUI and waits for user interactions
        # The app keeps running until the user closes the window
        self.root.mainloop()


# ===== MAIN ENTRY POINT =====
def main():
    """Application entry point."""
    # Create the main window
    root = tk.Tk()
    # Create the app (pass it the window)
    app = LyricsMemorizerApp(root)
    # Start the app
    app.run()


# This runs the main() function when you run the script
if __name__ == "__main__":
    main()