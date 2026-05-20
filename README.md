# SnapGrab - Video & Audio Downloader

A web application to download videos and audio from various platforms including YouTube, Instagram, TikTok, Twitter, Facebook, Pinterest, and Reddit.

## Project Structure

- `app.py` - Flask backend server
- `index.html` - Main HTML page
- `style.css` - CSS stylesheets
- `script.js` - JavaScript functionality
- `requirements.txt` - Python dependencies
- `README.md` - This documentation

## Features

- Download videos in multiple qualities (up to 4K)
- Extract audio as MP3
- Support for multiple platforms
- Web-based interface
- No ads, no tracking

## Requirements

- Python 3.7+
- FFmpeg (for audio extraction)
- Deno (recommended for YouTube)

## Installation

1. Clone or download the files
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Install FFmpeg from https://ffmpeg.org/download.html
4. (Optional) Install Deno from https://deno.com/

## Usage

1. Run the backend:
   ```bash
   python app.py
   ```
2. Open `index.html` in your web browser
3. Paste a video URL and click "Grab"
4. Select quality/format and click "Download"

## API Endpoints

- `GET /api/status` - Check server status
- `POST /api/grab` - Fetch video information
- `POST /api/download` - Download media file

## Bugs Fixed

- Corrected quality mapping between frontend and backend
- Fixed mimetype detection for different formats
- Disabled playlist support for single item handling
- Consolidated requirements files
- Improved error handling and cleanup
- Separated HTML, CSS, and JS into individual files

## License

Free for educational use only.