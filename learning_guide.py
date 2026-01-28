"""
LYRICS MEMORIZER - LEARNING GUIDE
===================================

This script demonstrates how each component of the app works.
Run this to understand the fundamentals before expanding the app.

Structure:
1. FuriganaConverter - converts Japanese text to furigana
2. VoiceRecorder - handles audio recording/playback
3. LyricsMemorizerApp - combines both into a GUI
"""

print("=" * 60)
print("PART 1: FURIGANA CONVERTER")
print("=" * 60)

# Let's understand what FuriganaConverter does
from pykakasi import kakasi

converter_obj = kakasi()

# Example 1: Simple word
print("\n📖 Example 1: Converting a simple word")
text1 = "学ぶ"  # "to learn"
result1 = converter_obj.convert(text1)
print(f"Input: {text1}")
print("Output:")
for word in result1:
    print(f"  Original: {word['orig']}")
    print(f"  Hiragana: {word['hira']}")

# Example 2: A phrase
print("\n📖 Example 2: Converting a phrase")
text2 = "私は日本語を勉強します"  # "I study Japanese"
result2 = converter_obj.convert(text2)
print(f"Input: {text2}")
print("Output:")
for word in result2:
    print(f"  {word['orig']}({word['hira']})", end="  ")
print("\n")

# What the FuriganaConverter class does is format this nicely
print("💡 KEY INSIGHT:")
print("   FuriganaConverter takes kakasi's output and formats it as:")
print("   kanji(hiragana)")
print("   on separate lines for readability")

print("\n" + "=" * 60)
print("PART 2: VOICE RECORDER")
print("=" * 60)

print("""
📢 The VoiceRecorder class has these key methods:

1. start_recording()
   - Runs record_audio() in a background thread
   - Allows UI to stay responsive while recording
   - Sets self.recording = True

2. record_audio()
   - Captures audio in small chunks (100ms each)
   - Checks self.recording flag frequently
   - Stops when flag becomes False
   - Combines chunks into self.audio_data

3. stop_recording()
   - Sets self.recording = False
   - The background thread detects this and stops
   - (Doesn't immediately stop - waits for next check)

4. play_recording()
   - Uses sounddevice to play self.audio_data
   - Only works if audio_data exists

5. save_recording(filename)
   - Writes self.audio_data to a .wav file
   - Uses soundfile library
   - Creates timestamped filename if none provided

💡 KEY INSIGHT:
   Threading allows the app to record audio WITHOUT freezing the GUI.
   The main thread runs the GUI, the recording thread runs in background.
""")

print("\n" + "=" * 60)
print("PART 3: GUI ARCHITECTURE")
print("=" * 60)

print("""
📐 The LyricsMemorizerApp uses Tkinter for the GUI

Structure:
┌─────────────────────────────────────┐
│   Main Window (self.root)           │
├─────────────────────────────────────┤
│                                     │
│  Furigana Section:                  │
│  ├─ Label: "Enter Japanese lyric"   │
│  ├─ Entry: Input box                │
│  ├─ Button: "Display Furigana"      │
│  └─ Label: Results                  │
│                                     │
│  Recorder Section (Frame):          │
│  ├─ Label: "Voice Recorder"         │
│  ├─ Button Row:                     │
│  │  ├─ Record (enabled)             │
│  │  ├─ Stop (disabled until recording)
│  │  ├─ Play (enabled)               │
│  │  └─ Save (disabled until recording)
│  └─ Status Label                    │
│                                     │
└─────────────────────────────────────┘

💡 KEY INSIGHT:
   The GUI state changes based on what's happening:
   - Recording? Disable Record button, enable Stop
   - Stopped? Enable Record, disable Stop, enable Save
   - Played? Status shows "Playing..."
   This prevents confusing or broken user interactions
""")

print("\n" + "=" * 60)
print("PART 4: DATA FLOW")
print("=" * 60)

print("""
USER FLOW: Furigana Conversion
───────────────────────────────
1. User types in Entry widget
2. User clicks "Display Furigana" button
3. Button triggers on_convert_furigana()
4. on_convert_furigana() gets text from Entry
5. Passes to self.converter.convert()
6. FuriganaConverter formats the output
7. Result displayed in result_label

USER FLOW: Voice Recording
──────────────────────────
1. User clicks "Record" button
2. Button triggers on_record()
3. on_record() changes button states and status
4. Calls self.recorder.start_recording()
5. start_recording() starts background thread
6. Thread runs record_audio() (captures microphone input)
7. User clicks "Stop"
8. on_stop() sets self.recording = False
9. Background thread detects this and stops
10. Audio is now in self.recorder.audio_data
11. User can click "Play" to hear it or "Save" to save it

💡 KEY INSIGHT:
   The converter is stateless (no memory between uses)
   The recorder is stateful (remembers audio_data until save/delete)
""")

print("\n" + "=" * 60)
print("PART 5: OBJECT RELATIONSHIPS")
print("=" * 60)

print("""
When you create LyricsMemorizerApp(root):

LyricsMemorizerApp
├─ self.root (the Tkinter window)
├─ self.converter (a FuriganaConverter instance)
│  └─ self.converter.kakasi_obj (the pykakasi tool)
├─ self.recorder (a VoiceRecorder instance)
│  ├─ self.recorder.sample_rate (44100)
│  ├─ self.recorder.audio_data (None until recording)
│  ├─ self.recorder.recording (True/False flag)
│  └─ self.recorder.recording_thread (background thread)
└─ GUI Widgets (Entry, Labels, Buttons, etc.)

💡 KEY INSIGHT:
   The app "owns" the converter and recorder.
   When the app closes, they close too.
   This is called "composition" - the app is composed of smaller objects.
""")

print("\n" + "=" * 60)
print("PART 6: WHY IT'S STRUCTURED THIS WAY")
print("=" * 60)

print("""
Three separate classes = Three separate jobs:

1. FuriganaConverter
   - Job: Convert text to furigana
   - Responsibility: Japanese text processing
   - Could be used in other apps (CLI, web, etc.)
   - Easy to test independently

2. VoiceRecorder
   - Job: Handle all audio operations
   - Responsibility: Recording, playback, file saving
   - Could be used in other apps (note-taking, voice memos, etc.)
   - Easy to test independently

3. LyricsMemorizerApp
   - Job: Combine converter + recorder into a GUI
   - Responsibility: User interface and user interactions
   - This is the "glue" that ties everything together
   - Specific to this app

Benefits:
✓ Each class is simple and focused
✓ Easy to test each class independently
✓ Easy to replace one part without breaking others
✓ Easy to reuse in other projects
✓ Clear separation of concerns

This is called "Single Responsibility Principle" - a core concept in software design.
""")

print("\n" + "=" * 60)
print("NEXT STEPS")
print("=" * 60)

print("""
Now that you understand the structure, you can:

1. Add a QUIZ MODE
   - Store lyrics in a data structure (list or file)
   - Ask user to sing or recite them
   - Compare recordings or text to original

2. Add a DATABASE
   - Save/load lyrics with metadata (artist, key, difficulty)
   - Organize lyrics into playlists

3. Add PROGRESS TRACKING
   - Remember which lyrics user has practiced
   - Show statistics (time spent, attempts, success rate)

4. Add SPACED REPETITION
   - Show harder items more frequently
   - Use algorithms to optimize learning

All of these expand the app while keeping the core structure!
""")

print("\n✅ Learning guide complete!")
