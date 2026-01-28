# Lyrics Memorizer

A Python application to help you memorize song lyrics through interactive practice and voice recording.

## Features

- **Interactive Lyrics Practice**: Display lyrics with the ability to hide/show words for memorization
- **Voice Recording**: Record yourself singing or reciting lyrics
- **Playback**: Listen to your recordings
- **Japanese Support**: Romaji conversion for Japanese lyrics using pykakasi
- **User-friendly GUI**: Built with Tkinter for easy use

## Requirements

- Python 3.7+
- tkinter
- sounddevice
- soundfile
- numpy
- pykakasi

## Installation

1. Clone this repository:
```bash
git clone https://github.com/yourusername/LyricsMemorizer.git
cd LyricsMemorizer
```

2. Create a virtual environment (recommended):
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install sounddevice soundfile numpy pykakasi
```

## Usage

Run the application:
```bash
python lyrics_app.py
```

### How to Use:
1. Paste or type your lyrics into the text area
2. Use the recording controls to record yourself
3. Play back your recordings to check your performance
4. For Japanese lyrics, romaji conversion is available

## Files

- `lyrics_app.py` - Main application with GUI and recording functionality
- `learning_guide.py` - Additional learning guide/reference
- `recordings/` - Directory where audio recordings are saved (not tracked by git)

## License

This project is open source and available under the MIT License.
