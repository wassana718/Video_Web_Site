#!/usr/bin/env python
"""
Test script to debug Instagram image fetching through the API.
Run this while the Flask server is running.
"""
import requests
import json
import sys

# Instagram URL to test
INSTAGRAM_URL = "https://www.instagram.com/reel/DYCaX3Zhpc3/?utm_source=ig_web_copy_link"
API_BASE = "http://127.0.0.1:5000"

print("=" * 80)
print("SnapGrab Instagram API Test")
print("=" * 80)

# Test 1: Check if server is running
print("\n[TEST 1] Server Status Check")
try:
    r = requests.get(f"{API_BASE}/api/status", timeout=5)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print(f"Server: {data.get('server')}")
        print(f"FFmpeg: {data.get('ffmpeg')}")
        print(f"✓ Server is running!")
    else:
        print(f"✗ Server returned status {r.status_code}")
        sys.exit(1)
except Exception as e:
    print(f"✗ Failed to connect to server: {e}")
    print(f"   Make sure to run: python app.py")
    sys.exit(1)

# Test 2: Grab Instagram media info
print("\n[TEST 2] Fetch Instagram Media Info (/api/grab)")
print(f"URL: {INSTAGRAM_URL}")
try:
    r = requests.post(
        f"{API_BASE}/api/grab",
        json={"url": INSTAGRAM_URL, "platform": "instagram"},
        timeout=30
    )
    print(f"Status: {r.status_code}")
    
    if r.status_code == 200:
        data = r.json()
        print(f"\nResponse:")
        print(f"  Title: {data.get('title', 'N/A')}")
        print(f"  Platform: {data.get('platform', 'N/A')}")
        print(f"  Duration: {data.get('duration', 'N/A')}")
        
        thumbnail = data.get('thumbnail', '')
        thumbnail_original = data.get('thumbnail_original', '')
        
        print(f"\n  Thumbnail (proxied): {thumbnail[:100]}..." if len(thumbnail) > 100 else f"\n  Thumbnail (proxied): {thumbnail}")
        print(f"  Thumbnail Original: {thumbnail_original[:100]}..." if len(thumbnail_original) > 100 else f"  Thumbnail Original: {thumbnail_original}")
        
        if thumbnail:
            print(f"\n✓ Got thumbnail from backend!")
            
            # Test 3: Fetch the proxied image
            print("\n[TEST 3] Fetch Proxied Image (/api/preview)")
            print(f"Proxy URL: {thumbnail}")
            
            try:
                r2 = requests.get(thumbnail, timeout=10)
                print(f"Status: {r2.status_code}")
                print(f"Content-Type: {r2.headers.get('Content-Type', 'N/A')}")
                print(f"Content-Length: {len(r2.content)} bytes")
                
                if r2.status_code == 200:
                    print(f"✓ Image fetched successfully!")
                    
                    # Save test image
                    with open('test_instagram_image.jpg', 'wb') as f:
                        f.write(r2.content)
                    print(f"  Saved to: test_instagram_image.jpg")
                else:
                    print(f"✗ Failed to fetch image: Status {r2.status_code}")
                    print(f"  Response: {r2.text[:200]}")
            except Exception as e:
                print(f"✗ Failed to fetch proxied image: {e}")
        else:
            print(f"✗ No thumbnail returned from backend")
            if data.get('error'):
                print(f"  Error: {data.get('error')}")
    else:
        error = r.json().get('error', 'Unknown error')
        print(f"✗ Failed to grab media: {error}")
        
except requests.exceptions.Timeout:
    print(f"✗ Request timeout (Instagram server may be slow)")
except Exception as e:
    print(f"✗ Error: {e}")

print("\n" + "=" * 80)
print("Test Complete")
print("=" * 80)
