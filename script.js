/* ============================
   SnapGrab Frontend — BUG-FIXED
   ============================ */

// Use the same origin when the page is served; fall back to localhost for file:// opens
const API = (window.location.protocol === 'file:' ? 'http://localhost:5000' : window.location.origin);

// ===== TOAST SYSTEM =====
function toast(msg, type = "info") {
    const c = document.getElementById("toastContainer");
    const t = document.createElement("div");
    t.className = "toast " + type;
    t.textContent = msg;
    c.appendChild(t);
    setTimeout(() => { t.style.opacity = "0"; t.style.transition = "opacity .3s"; }, 3000);
    setTimeout(() => t.remove(), 3400);
}

// ===== BUG FIX #7: Mobile menu toggle — use data-open attribute =====
function toggleMenu() {
    const nav = document.getElementById("navLinks");
    // Instead of checking style.display (which is empty on first click),
    // use a data attribute to track state
    const isOpen = nav.getAttribute("data-open") === "true";
    if (isOpen) {
        nav.classList.remove("open");
        nav.setAttribute("data-open", "false");
    } else {
        nav.classList.add("open");
        nav.setAttribute("data-open", "true");
    }
}

// ===== PLATFORM DETECTION =====
const PLATFORMS = {
    youtube:   /(?:youtube\.com|youtu\.be)/i,
    instagram: /instagram\.com/i,
    tiktok:    /tiktok\.com/i,
    twitter:   /(?:twitter\.com|x\.com)/i,
    facebook:  /facebook\.com/i,
    pinterest: /pinterest\.com/i,
    reddit:    /reddit\.com/i
};

let currentPlatform = null;

function detectPlatform(url) {
    for (const [name, regex] of Object.entries(PLATFORMS)) {
        if (regex.test(url)) return name;
    }
    return null;
}

function highlightPlatform(name) {
    document.querySelectorAll(".platform-badge").forEach(b => b.classList.remove("detected"));
    if (name) {
        const badge = document.querySelector(`.platform-badge[data-platform="${name}"]`);
        if (badge) badge.classList.add("detected");
    }
}

// Listen for URL input changes
document.getElementById("urlInput").addEventListener("input", function () {
    currentPlatform = detectPlatform(this.value);
    highlightPlatform(currentPlatform);

    // BUG FIX #6: If URL looks like audio intent, auto-switch
    // (optional smart detection — not a bug, but a UX improvement)
});

// ===== BUG FIX #6: Sync audio mode — lock format to MP3 when "Audio Only" selected =====
const qualitySelect = document.getElementById("qualitySelect");
const formatSelect = document.getElementById("formatSelect");
const audioOption = document.getElementById("audioOption");

function syncAudioMode() {
    const isAudio = qualitySelect.value === "audio";
    const dlIcon = document.getElementById("dlIcon");
    if (isAudio) {
        formatSelect.value = "mp3";
        formatSelect.disabled = true;
        if (dlIcon) dlIcon.className = "fas fa-music";
    } else {
        formatSelect.disabled = false;
        if (formatSelect.value === "mp3") {
            formatSelect.value = "mp4";
        }
        if (dlIcon) dlIcon.className = "fas fa-download";
    }
}

qualitySelect.addEventListener("change", syncAudioMode);
formatSelect.addEventListener("change", function () {
    if (this.value === "mp3") {
        qualitySelect.value = "audio";
        syncAudioMode();
    }
});
// Run once on load to keep format/quality state consistent.
syncAudioMode();

// ===== GRAB VIDEO INFO =====
async function grabInfo() {
    const url = document.getElementById("urlInput").value.trim();
    if (!url) return toast("Please paste a video URL first.", "error");

    currentPlatform = detectPlatform(url);
    highlightPlatform(currentPlatform);

    const grabBtn = document.getElementById("grabBtn");
    grabBtn.disabled = true;
    grabBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Fetching…';

    try {
        const res = await fetch(API + "/api/grab", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url, platform: currentPlatform || "auto" })
        });

        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Failed to grab video info.");

        const mediaItem = (data.media && data.media[0]) || {};
        const thumbnail = data.thumbnail || mediaItem.thumbnail || mediaItem.download_url || "";
        const duration = data.duration || mediaItem.duration || "";
        const title = data.title || mediaItem.title || "Untitled Media";
        const platformText = data.platform || currentPlatform || "Unknown";
        const typeLabel = mediaItem.type ? mediaItem.type.charAt(0).toUpperCase() + mediaItem.type.slice(1) : "Media";

        const thumbEl = document.getElementById("thumbImg");
        // Ensure thumbnails from other origins are loaded through our proxy to avoid browser blocks
        let thumbSrc = thumbnail || '';
        if (thumbSrc) {
            // Make relative URLs absolute
            if (thumbSrc.startsWith('/')) {
                thumbSrc = window.location.origin + thumbSrc;
            } else if (thumbSrc.startsWith('api/preview') || thumbSrc.startsWith('preview')) {
                // handle missing leading slash
                thumbSrc = window.location.origin + '/' + thumbSrc;
            }

            // Detect if already proxied or already on our API origin
            const alreadyProxied = thumbSrc.startsWith(API) || thumbSrc.includes('/api/preview') || thumbSrc.includes('api/preview');

            try {
                const parsed = new URL(thumbSrc);
                const isCrossOrigin = parsed.origin !== window.location.origin;

                // Proxy when cross-origin OR when the page is opened from file://, but avoid double-proxying
                if (!alreadyProxied && (isCrossOrigin || window.location.protocol === 'file:')) {
                    const referer = parsed.hostname.includes('instagram') ? 'https://www.instagram.com/' : '';
                    thumbSrc = API + '/api/preview?url=' + encodeURIComponent(thumbSrc) + (referer ? '&referer=' + encodeURIComponent(referer) : '');
                }
            } catch (e) {
                // not a full URL — leave as-is (e.g., data: URI)
            }
        }
        thumbEl.src = thumbSrc;
        if (thumbSrc) {
            thumbEl.style.cursor = 'pointer';
            thumbEl.onclick = () => window.open(thumbSrc, '_blank');
            // show original link for debugging
            const orig = data.thumbnail_original || mediaItem.thumbnail_original || '';
            let link = document.getElementById('thumbLink');
            if (!link) {
                link = document.createElement('a');
                link.id = 'thumbLink';
                link.style.display = 'block';
                link.style.marginTop = '8px';
                link.style.color = '#a29bfe';
                link.style.fontSize = '.85rem';
                document.querySelector('.preview-info').appendChild(link);
            }
            if (orig) {
                link.href = orig;
                link.target = '_blank';
                link.textContent = 'Open original image';
                link.style.display = 'inline-block';
            } else {
                link.style.display = 'none';
            }
        } else {
            thumbEl.style.cursor = '';
            thumbEl.onclick = null;
        }
        document.getElementById("videoTitle").textContent = title;
        document.getElementById("videoDuration").innerHTML = '<i class="fas fa-clock"></i> ' + (duration || "--:--");
        document.getElementById("videoPlatform").innerHTML = '<i class="fas fa-globe"></i> ' + platformText + ' · ' + typeLabel;
        document.getElementById("previewArea").classList.add("show");

        toast("Video found! Select quality and hit Download.", "success");
    } catch (err) {
        toast(err.message, "error");
    } finally {
        grabBtn.disabled = false;
        grabBtn.innerHTML = '<i class="fas fa-search"></i> Grab';
    }
}

// ===== DOWNLOAD FILE =====
async function dlFile() {
    const url = document.getElementById("urlInput").value.trim();
    if (!url) return toast("No URL — paste a link first.", "error");

    const quality = qualitySelect.value;
    const format = formatSelect.value;
    const isAudio = quality === "audio";

    const downloadBtn = document.getElementById("downloadBtn");
    downloadBtn.disabled = true;
    downloadBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Preparing…';

    const progressBar = document.getElementById("progressBar");
    const progressFill = document.getElementById("progressFill");
    progressBar.classList.add("show");
    progressFill.style.width = "15%";

    try {
        // BUG FIX #2 & #5: Send platform and use clear variable names
        const res = await fetch(API + "/api/download", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                url,
                quality: isAudio ? "best" : quality,
                format: isAudio ? "mp3" : format,
                audio_only: isAudio,
                platform: currentPlatform || "auto"
            })
        });

        progressFill.style.width = "60%";

        if (!res.ok) {
            const errData = await res.json();
            throw new Error(errData.error || "Download failed on server.");
        }

        // BUG FIX #5: Renamed shadowed variable 'h' to 'dispHeader'
        const dispHeader = res.headers.get("Content-Disposition");
        let filename = "download." + (isAudio ? "mp3" : format);
        if (dispHeader) {
            const match = dispHeader.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
            if (match && match[1]) {
                filename = match[1].replace(/['"]/g, "");
            }
        }

        const blob = await res.blob();
        progressFill.style.width = "100%";

        // Trigger browser download
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(a.href);

        toast("Download complete! Check your files.", "success");
    } catch (err) {
        toast(err.message, "error");
    } finally {
        downloadBtn.disabled = false;
        downloadBtn.innerHTML = '<i class="fas fa-download" id="dlIcon"></i> Download Now';
        syncAudioMode(); // restore correct icon
        setTimeout(() => {
            progressBar.classList.remove("show");
            progressFill.style.width = "0%";
        }, 1200);
    }
}

// ===== PARTICLE ANIMATION =====
(function () {
    const canvas = document.getElementById("particleCanvas");
    const ctx = canvas.getContext("2d");
    let particles = [];
    const PARTICLE_COUNT = 60;

    function resize() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }
    window.addEventListener("resize", resize);
    resize();

    class Particle {
        constructor() {
            this.reset();
        }
        reset() {
            this.x = Math.random() * canvas.width;
            this.y = Math.random() * canvas.height;
            this.r = Math.random() * 2 + 0.5;
            this.dx = (Math.random() - 0.5) * 0.6;
            this.dy = (Math.random() - 0.5) * 0.6;
            this.alpha = Math.random() * 0.5 + 0.1;
        }
        update() {
            this.x += this.dx;
            this.y += this.dy;
            if (this.x < 0 || this.x > canvas.width) this.dx *= -1;
            if (this.y < 0 || this.y > canvas.height) this.dy *= -1;
        }
        draw() {
            ctx.beginPath();
            ctx.arc(this.x, this.y, this.r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(0, 206, 201, ${this.alpha})`;
            ctx.fill();
        }
    }

    for (let i = 0; i < PARTICLE_COUNT; i++) particles.push(new Particle());

    function animate() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        particles.forEach(p => { p.update(); p.draw(); });

        // Draw lines between close particles
        for (let i = 0; i < particles.length; i++) {
            for (let j = i + 1; j < particles.length; j++) {
                const dx = particles[i].x - particles[j].x;
                const dy = particles[i].y - particles[j].y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < 140) {
                    ctx.beginPath();
                    ctx.moveTo(particles[i].x, particles[i].y);
                    ctx.lineTo(particles[j].x, particles[j].y);
                    ctx.strokeStyle = `rgba(108, 92, 231, ${0.15 * (1 - dist / 140)})`;
                    ctx.lineWidth = 0.5;
                    ctx.stroke();
                }
            }
        }
        requestAnimationFrame(animate);
    }
    animate();
})();