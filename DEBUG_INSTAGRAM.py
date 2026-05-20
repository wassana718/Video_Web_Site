#!/usr/bin/env python
"""
SnapGrab Instagram Debug Guide
This script helps you test the Instagram image fetching step-by-step.
"""

import os
import sys

print("""
╔════════════════════════════════════════════════════════════════╗
║         SnapGrab Instagram Image Debug Guide                  ║
╚════════════════════════════════════════════════════════════════╝

Follow these steps to debug Instagram image loading:

STEP 1: Start the Flask Server
─────────────────────────────────────────────────────────────────
Run in a terminal:
    python app.py
    
Look for output like:
    * Running on http://127.0.0.1:5000

Keep this terminal open while testing.


STEP 2: Test Server Status
─────────────────────────────────────────────────────────────────
Open your browser and visit:
    http://127.0.0.1:5000/api/status
    
You should see JSON:
    {
        "server": "running",
        "ffmpeg": true,
        "deno": false,
        "version": "2.1.0"
    }

If you see 404 or connection refused → server not running (go to STEP 1)


STEP 3: Test Instagram Image Fetching (CURL)
─────────────────────────────────────────────────────────────────
Open PowerShell/Terminal and run:

    # Test 1: Fetch Instagram media info
    curl -X POST http://127.0.0.1:5000/api/grab `
      -H "Content-Type: application/json" `
      -d '{
        "url": "https://www.instagram.com/reel/DYCaX3Zhpc3/?utm_source=ig_web_copy_link",
        "platform": "instagram"
      }'
    
Look for:
    - "thumbnail": "http://127.0.0.1:5000/api/preview?url=..." 
    - "thumbnail_original": "https://scontent-..."

If error → Instagram URL may be private or blocked


STEP 4: Test the Proxy Endpoint
─────────────────────────────────────────────────────────────────
If Step 3 worked and gave you a thumbnail URL like:
    http://127.0.0.1:5000/api/preview?url=...

Open it directly in your browser to see if the image loads.
If 404 → proxy endpoint issue (see STEP 5)


STEP 5: Check Server Logs
─────────────────────────────────────────────────────────────────
When you make requests, check the Flask terminal for logs:
    /api/preview called from 127.0.0.1 host=127.0.0.1:5000 
    url=https://scontent-... referer=https://www.instagram.com/

If you see EXCEPTION logs → the image fetch is failing
Copy those exception messages and share them.


STEP 6: Test in Browser
─────────────────────────────────────────────────────────────────
1. Open: http://127.0.0.1:5000
2. Paste Instagram URL: https://www.instagram.com/reel/DYCaX3Zhpc3/
3. Click "Grab"
4. Open DevTools (F12) → Network tab
5. Look for requests to:
   - /api/grab → should return 200 with thumbnail URL
   - /api/preview?url=... → should return 200 with image

If /api/preview returns 404:
   - Check the full URL in Network tab
   - Compare with backend logs
   - Report the exact error


TROUBLESHOOTING
═══════════════════════════════════════════════════════════════

Q: Server won't start
A: Make sure Flask and yt-dlp are installed:
   pip install flask flask-cors yt-dlp requests

Q: Instagram URL returns error
A: Try a different Instagram post:
   - Public posts work better than private
   - Try: https://www.instagram.com/p/ABC123/
   - Avoid: Direct links with utm_source

Q: Thumbnail URL looks correct but 404 on /api/preview
A: Add logging to check what's happening:
   Open terminal where Flask is running
   Look for lines like:
     /api/preview called from ... url=https://scontent-...
   
   If exception:
     requests failed fetching preview ...
   
   This means Instagram is blocking the fetch

Q: Image loads but doesn't show in preview
A: Check browser console (F12 → Console):
   - Are there CORS errors?
   - Is the image URL correct?
   - Try opening /public/cover/test.jpg to verify static files work


COMMANDS TO RUN
═══════════════════════════════════════════════════════════════
""")

# Check if server is running
print("\nChecking if server is running...")
import socket
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
result = sock.connect_ex(('127.0.0.1', 5000))
sock.close()

if result == 0:
    print("✓ Server is RUNNING at http://127.0.0.1:5000")
else:
    print("✗ Server NOT running - please run: python app.py")

# Check dependencies
print("\nChecking dependencies...")
try:
    import flask
    print("✓ Flask installed")
except:
    print("✗ Flask missing: pip install flask flask-cors")

try:
    import yt_dlp
    print("✓ yt-dlp installed")
except:
    print("✗ yt-dlp missing: pip install yt-dlp")

try:
    import requests
    print("✓ requests installed")
except:
    print("✗ requests missing: pip install requests")

print("\n" + "=" * 60)
