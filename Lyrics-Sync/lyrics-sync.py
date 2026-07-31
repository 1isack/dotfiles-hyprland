#!/usr/bin/env python3
"""
lyrics-sync.py — Real-time ASCII block-font lyric synchronizer.
Interfaces with playerctl (Spotify / local players) and renders
the current lyric line as giant ANSI art in the terminal.

Signal files:
  /tmp/lyrics_force_reload   — mysong-fix  : re-fetch lyrics non-destructively
  /tmp/lyrics_force_retry    — mysong-retry: evict cache + force re-scrape
"""

import subprocess
import time
import os
import shutil
import re
import sys
import signal
import json
import unicodedata

try:
    import syncedlyrics
except ImportError:
    print("ERROR: syncedlyrics not installed. Run: pip install syncedlyrics")
    sys.exit(1)

# ── FONT MAP (5-row block glyphs) ────────────────────────────────────────────

FONT = {
    'A': ["  ███  ", " ██ ██ ", "███████", "██   ██", "██   ██"],
    'B': ["██████ ", "██   ██", "██████ ", "██   ██", "██████ "],
    'C': [" █████ ", "██   ██", "██     ", "██   ██", " █████ "],
    'D': ["██████ ", "██   ██", "██   ██", "██   ██", "██████ "],
    'E': ["███████", "██     ", "█████  ", "██     ", "███████"],
    'F': ["███████", "██     ", "█████  ", "██     ", "██     "],
    'G': [" █████ ", "██     ", "██  ███", "██   ██", " █████ "],
    'H': ["██   ██", "██   ██", "███████", "██   ██", "██   ██"],
    'I': ["███████", "  ██   ", "  ██   ", "  ██   ", "███████"],
    'J': ["     ██", "     ██", "     ██", "██   ██", " █████ "],
    'K': ["██   ██", "██  ██ ", "█████  ", "██  ██ ", "██   ██"],
    'L': ["██     ", "██     ", "██     ", "██     ", "███████"],
    'M': ["██   ██", "███ ███", "███████", "██ █ ██", "██   ██"],
    'N': ["██   ██", "███  ██", "████ ██", "██ ████", "██   ██"],
    'O': [" █████ ", "██   ██", "██   ██", "██   ██", " █████ "],
    'P': ["██████ ", "██   ██", "██████ ", "██     ", "██     "],
    'Q': [" █████ ", "██   ██", "██   ██", "██  ███", " ██████"],
    'R': ["██████ ", "██   ██", "██████ ", "██  ██ ", "██   ██"],
    'S': [" █████ ", "██     ", " █████ ", "     ██", " █████ "],
    'T': ["███████", "  ██   ", "  ██   ", "  ██   ", "  ██   "],
    'U': ["██   ██", "██   ██", "██   ██", "██   ██", " █████ "],
    'V': ["██   ██", "██   ██", "██   ██", " ██ ██ ", "  ███  "],
    'W': ["██   ██", "██   ██", "██ █ ██", "███████", "███ ███"],
    'X': ["██   ██", " ██ ██ ", "  ███  ", " ██ ██ ", "██   ██"],
    'Y': ["██   ██", " ██ ██ ", "  ███  ", "  ██   ", "  ██   "],
    'Z': ["███████", "     ██", "  ███  ", " ██    ", "███████"],
    ' ': ["       ", "       ", "       ", "       ", "       "],
    '0': [" █████ ", "██   ██", "██   ██", "██   ██", " █████ "],
    '1': ["  ██   ", " ███   ", "  ██   ", "  ██   ", "███████"],
    '2': [" █████ ", "██   ██", "   ███ ", " ██    ", "███████"],
    '3': [" █████ ", "██   ██", "  ████ ", "██   ██", " █████ "],
    '4': ["██   ██", "██   ██", "███████", "     ██", "     ██"],
    '5': ["███████", "██     ", "██████ ", "     ██", "██████ "],
    '6': [" █████ ", "██     ", "██████ ", "██   ██", " █████ "],
    '7': ["███████", "     ██", "    ██ ", "   ██  ", "  ██   "],
    '8': [" █████ ", "██   ██", " █████ ", "██   ██", " █████ "],
    '9': [" █████ ", "██   ██", " ██████", "     ██", " █████ "],
    '.': ["  ", "  ", "  ", "  ", "██"],
    '!': ["██", "██", "██", "  ", "██"],
    '?': [" ███ ", "█   █", "   █ ", "     ", "  █  "],
    '-': ["      ", "      ", "██████", "      ", "      "],
    '(': ["  ██ ", " ██  ", " ██  ", " ██  ", "  ██ "],
    ')': [" ██  ", "  ██ ", "  ██ ", "  ██ ", " ██  "],
    "'": [" ██ ", " ██ ", " █  ", "    ", "    "],
    '"': [" █ █ ", " █ █ ", "     ", "     ", "     "],
    ',': ["    ", "    ", "    ", " ██ ", " ██ "],
}

# ── CYRILLIC BLOCK GLYPHS (best-effort; a few paired letters like И/Й and
#    Ъ/Ь share a simplified shape since the 5-row height can't fit diacritics
#    or long tails cleanly -- flag any that look off and I'll redraw them) ──

CYRILLIC_FONT = {
    'А': FONT['A'], 'В': FONT['B'], 'Е': FONT['E'], 'К': FONT['K'],
    'М': FONT['M'], 'Н': FONT['H'], 'О': FONT['O'], 'Р': FONT['P'],
    'С': FONT['C'], 'Т': FONT['T'], 'Х': FONT['X'],
    'Б': ["██████ ", "██     ", "█████  ", "██   ██", "██████ "],
    'Г': ["███████", "██     ", "██     ", "██     ", "██     "],
    'Д': [" ██████", "██  ██ ", "██  ██ ", "██  ██ ", "███████"],
    'Ё': ["███████", "██     ", "█████  ", "██     ", "███████"],
    'Ж': ["██ █ ██", " ██ ██ ", "  ███  ", " ██ ██ ", "██ █ ██"],
    'З': [" █████ ", "     ██", "  ████ ", "     ██", " █████ "],
    'И': ["██   ██", "██  ███", "██ █ ██", "███  ██", "██   ██"],
    'Й': ["██   ██", "██  ███", "██ █ ██", "███  ██", "██   ██"],
    'Л': ["  ██   ", " ████  ", " ██ ██ ", "██   ██", "██   ██"],
    'П': ["███████", "██   ██", "██   ██", "██   ██", "██   ██"],
    'У': ["██   ██", " ██ ██ ", "  ███  ", "  ██   ", "  ██   "],
    'Ф': ["  ███  ", "██ █ ██", "██ █ ██", "██ █ ██", "  ███  "],
    'Ц': ["██   ██", "██   ██", "██   ██", "███████", "     ██"],
    'Ч': ["██   ██", "██   ██", " ██████", "     ██", "     ██"],
    'Ш': ["██ ██ ██", "██ ██ ██", "██ ██ ██", "██ ██ ██", "████████"],
    'Щ': ["██ ██ ██", "██ ██ ██", "██ ██ ██", "██ ██ ██", "████████"],
    'Ъ': ["██     ", "██     ", "██████ ", "██   ██", "██████ "],
    'Ы': ["██  ██ ", "██  ██ ", "████ ██", "██  ██ ", "████ ██"],
    'Ь': ["██     ", "██     ", "██████ ", "██   ██", "██████ "],
    'Э': [" █████ ", "     ██", "  █████", "     ██", " █████ "],
    'Ю': ["██  ██ ", "██ █ ██", "████ ██", "██ █ ██", "██  ██ "],
    'Я': [" ██████", " ██   █", " ██████", " ██  █ ", " ██   █"],
}
FONT.update(CYRILLIC_FONT)

FONT_HEIGHT = 5
GLYPH_GAP   = 2

def _display_width(s):
    """Terminal column width, counting East Asian Wide/Fullwidth chars as 2
    (kanji, hangul, etc.) so plain-mode centering lines up correctly."""
    width = 0
    for ch in s:
        width += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return width

# ── CONFIG ───────────────────────────────────────────────────────────────────

LYRICS_DIR        = os.path.expanduser("~/Lyrics-Sync")
SIGNAL_RELOAD     = "/tmp/lyrics_force_reload"   # mysong-fix  : non-destructive re-fetch
SIGNAL_RETRY      = "/tmp/lyrics_force_retry"    # mysong-retry: evict cache + re-scrape
MIN_BLOCK_COLS    = 12                           # below this, skip block font entirely

# Full provider stack — tried in order, first synced result wins
PROVIDERS = ["LrcLib", "NetEase", "Megalobiz", "Musixmatch", "Lyricsify", "Genius"]

# ── ANSI HELPERS ─────────────────────────────────────────────────────────────

ANSI_DIM    = "\033[2m"
ANSI_BRIGHT = "\033[1m"
ANSI_RESET  = "\033[0m"
CLEAR       = "\033[H\033[2J"

# ── PYWAL COLOR (live-reloaded) ──────────────────────────────────────────────

PYWAL_COLORS_PATH = os.path.expanduser("~/.cache/wal/colors.json")
PYWAL_ACCENT_KEY  = "color4"   # which pywal color to paint the lyrics with
_pywal_cache = {"mtime": None, "fg": "\033[38;2;137;180;250m"}  # fallback: catppuccin blue

def _hex_to_ansi_fg(hex_color):
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return f"\033[38;2;{r};{g};{b}m"

def get_pywal_fg():
    """Re-reads colors.json only when it changes on disk, so a `wal -i` while
    this is running updates the lyric color live without a restart."""
    try:
        mtime = os.path.getmtime(PYWAL_COLORS_PATH)
    except OSError:
        return _pywal_cache["fg"]

    if mtime == _pywal_cache["mtime"]:
        return _pywal_cache["fg"]

    try:
        with open(PYWAL_COLORS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        hex_color = data["colors"][PYWAL_ACCENT_KEY]
        _pywal_cache["fg"] = _hex_to_ansi_fg(hex_color)
        _pywal_cache["mtime"] = mtime
    except (OSError, KeyError, ValueError, json.JSONDecodeError):
        pass

    return _pywal_cache["fg"]

# ── PLAYER ───────────────────────────────────────────────────────────────────

def _playerctl(*args, player=None):
    cmd = ["playerctl"]
    if player:
        cmd += ["-p", player]
    cmd += list(args)
    return subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode().strip()

def get_player_data():
    """Return (title, artist, position_seconds) or (None, None, 0.0)."""
    for player in ("spotify", None):
        try:
            title  = _playerctl("metadata", "--format", "{{title}}",  player=player)
            artist = _playerctl("metadata", "--format", "{{artist}}", player=player)
            pos    = float(_playerctl("position", player=player))
            if title:
                return title, artist, pos
        except (subprocess.CalledProcessError, ValueError):
            continue
    return None, None, 0.0

# ── LYRICS ───────────────────────────────────────────────────────────────────

def parse_lrc_time(time_str):
    minutes, seconds = time_str.split(':')
    return int(minutes) * 60 + float(seconds)

def clean_title(title):
    title = re.sub(r'\s[-–]\s.*',    '',  title)
    title = re.sub(r'\(feat\..*?\)', '',  title, flags=re.IGNORECASE)
    title = re.sub(r'\(with.*?\)',   '',  title, flags=re.IGNORECASE)
    return title.strip()

def _safe_filename(name):
    return re.sub(r'[<>:"/\\|?*]', '_', name)

def _lrc_path(title):
    return os.path.join(LYRICS_DIR, f"{_safe_filename(clean_title(title))}.lrc")

def _scrape_lyrics(title, artist):
    query = f"{clean_title(title)} {artist}"
    try:
        return syncedlyrics.search(query, providers=PROVIDERS) or ""
    except Exception:
        return ""

def fetch_and_parse_lyrics(title, artist, force_retry=False):
    path     = _lrc_path(title)
    lrc_text = ""

    if force_retry and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass

    if not force_retry and os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                lrc_text = f.read()
        except OSError:
            pass

    if not lrc_text:
        lrc_text = _scrape_lyrics(title, artist)
        if lrc_text:
            os.makedirs(LYRICS_DIR, exist_ok=True)
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(lrc_text)
            except OSError:
                pass

    # ── GUARANTEED CALESTIA SYNC ─────────────────────────────────────────────
    # Sync to Caelestia cache regardless of whether it came from cache or web
    if lrc_text:
        caelestia_dir = os.path.expanduser("~/.cache/caelestia/lyrics/LRCLIB")
        if os.path.exists(caelestia_dir):
            try:
                caelestia_filename = f"{artist.lower().strip()} - {clean_title(title).lower().strip()}.lrc"
                caelestia_path = os.path.join(caelestia_dir, caelestia_filename)
                with open(caelestia_path, 'w', encoding='utf-8') as cf:
                    cf.write(lrc_text)
            except OSError:
                pass
    # ─────────────────────────────────────────────────────────────────────────

    if not lrc_text:
        return []

    parsed = []
    for line in lrc_text.splitlines():
        m = re.match(r'\[(\d+:\d+\.\d+)\](.*)', line)
        if m:
            parsed.append((parse_lrc_time(m.group(1)), m.group(2).strip()))
    return sorted(parsed, key=lambda x: x[0])

def get_current_and_next(parsed_lyrics, position):
    current = ""
    next_   = ""
    for i, (ts, text) in enumerate(parsed_lyrics):
        if position >= ts:
            current = text
            if i + 1 < len(parsed_lyrics):
                next_ = parsed_lyrics[i + 1][1]
        else:
            break
    return current, next_

# ── GLYPH METRICS ────────────────────────────────────────────────────────────

def glyph_width(char):
    g = FONT.get(char.upper())
    return (len(g[0]) + GLYPH_GAP) if g else 0

def word_block_width(word):
    return sum(glyph_width(c) for c in word.upper() if c in FONT)

def line_block_width(text):
    space_w = glyph_width(' ')
    words   = [w for w in text.upper().split(' ') if w]
    if not words:
        return 0
    return sum(word_block_width(w) for w in words) + space_w * (len(words) - 1)

# ── RENDER MODES ─────────────────────────────────────────────────────────────

BLOCK_MODE = "block"
PLAIN_MODE = "plain"

def segments_for_line(text, cols):
    if not text:
        return [(PLAIN_MODE, "")]

    usable = max(cols - 2, 1)

    if cols < MIN_BLOCK_COLS or _has_unmappable_chars(text):
        return _plain_wrap(text, usable)

    segments      = []
    current_words = []
    current_w     = 0
    space_w       = glyph_width(' ')

    def flush():
        nonlocal current_words, current_w
        if current_words:
            segments.append(_classify(" ".join(current_words), usable))
            current_words = []
            current_w     = 0

    for word in text.split(' '):
        if not word:
            continue
        ww  = word_block_width(word)
        gap = space_w if current_words else 0

        if current_w + gap + ww <= usable:
            current_words.append(word)
            current_w += gap + ww
        elif current_words:
            flush()
            if ww <= usable:
                current_words = [word]
                current_w     = ww
            else:
                for seg in _hard_wrap_word(word, usable):
                    segments.append(_classify(seg, usable))
        else:
            for seg in _hard_wrap_word(word, usable):
                segments.append(_classify(seg, usable))

    flush()
    return segments or [(PLAIN_MODE, text)]

def _classify(text, usable):
    return (BLOCK_MODE, text) if line_block_width(text) <= usable else (PLAIN_MODE, text)

def _has_unmappable_chars(text):
    """True if the line contains any non-space character with no block glyph
    (CJK, Hangul, unmapped punctuation, etc.) -- those lines render as plain
    text instead of silently dropping the unmapped characters."""
    for ch in text.upper():
        if ch == ' ':
            continue
        if ch not in FONT:
            return True
    return False

def _hard_wrap_word(word, usable):
    result, buf, buf_w = [], [], 0
    for ch in word.upper():
        cw = glyph_width(ch)
        if not cw:
            continue
        if buf_w + cw > usable and buf:
            result.append(''.join(buf))
            buf, buf_w = [], 0
        buf.append(ch)
        buf_w += cw
    if buf:
        result.append(''.join(buf))
    return result or [word.upper()]

def _plain_wrap(text, usable):
    words, lines, cur, cur_w = text.split(), [], [], 0
    for w in words:
        w_width = _display_width(w)
        needed  = w_width + (1 if cur else 0)
        if cur_w + needed <= usable:
            cur.append(w)
            cur_w += needed
        else:
            if cur:
                lines.append(' '.join(cur))
            cur, cur_w = [w], w_width
    if cur:
        lines.append(' '.join(cur))
    return [(PLAIN_MODE, l) for l in lines] if lines else [(PLAIN_MODE, text)]

# ── BLOCK RENDERER ───────────────────────────────────────────────────────────

def render_block_rows(text):
    rows = [""] * FONT_HEIGHT
    pad  = " " * GLYPH_GAP
    for ch in text.upper():
        glyph = FONT.get(ch)
        if glyph is None:
            continue
        for i in range(FONT_HEIGHT):
            rows[i] += glyph[i] + pad
    return rows

# ── FRAME BUILDER ────────────────────────────────────────────────────────────

def build_frame(lyric_line, cols, rows):
    display  = lyric_line if lyric_line else "..."
    segments = segments_for_line(display, cols)

    render_lines = []
    for mode, seg in segments:
        if mode == BLOCK_MODE:
            for prow in render_block_rows(seg):
                render_lines.append(("block", prow))
            render_lines.append(("blank", ""))
        else:
            render_lines.append(("plain", seg))
            render_lines.append(("blank", ""))

    while render_lines and render_lines[-1][0] == "blank":
        render_lines.pop()

    top_pad = max((rows - len(render_lines)) // 2, 0)
    out     = [""] * top_pad
    fg      = get_pywal_fg()

    for kind, content in render_lines:
        if kind == "block":
            out.append(f"{fg}{content.center(cols)}{ANSI_RESET}")
        elif kind == "plain":
            pad    = max((cols - _display_width(content)) // 2, 0)
            styled = f"{fg}{ANSI_BRIGHT}{content}{ANSI_RESET}"
            out.append(" " * pad + styled)
        else:
            out.append("")

    return out

# ── DISPLAY ──────────────────────────────────────────────────────────────────

def draw_frame(lines, cols, rows):
    buf = [CLEAR]
    buf.extend(lines[:rows])
    buf.extend([""] * max(rows - len(lines), 0))
    sys.stdout.write("\n".join(buf))
    sys.stdout.flush()

def draw_message(msg, cols, rows):
    pad = max((cols - len(msg)) // 2, 0)
    buf = [CLEAR] + [""] * (rows // 2)
    buf.append(" " * pad + ANSI_DIM + msg + ANSI_RESET)
    sys.stdout.write("\n".join(buf))
    sys.stdout.flush()

# ── SIGNAL HELPERS ───────────────────────────────────────────────────────────

def _consume_signal(path):
    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass
        return True
    return False

# ── MAIN LOOP ────────────────────────────────────────────────────────────────

def main():
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()

    def _restore(sig=None, frame=None):
        sys.stdout.write("\033[?25h\033[0m\n")
        sys.stdout.flush()
        sys.exit(0)

    signal.signal(signal.SIGINT,  _restore)
    signal.signal(signal.SIGTERM, _restore)

    _consume_signal(SIGNAL_RELOAD)
    _consume_signal(SIGNAL_RETRY)

    last_song     = ""
    last_line     = None
    last_cols     = 0
    last_fg       = None
    parsed_lyrics = []

    while True:
        cols, rows = shutil.get_terminal_size()

        if _consume_signal(SIGNAL_RELOAD):
            last_song = ""
            last_line = None

        force_retry = _consume_signal(SIGNAL_RETRY)
        if force_retry:
            last_song = ""
            last_line = None

        title, artist, pos = get_player_data()

        if not title:
            draw_message("[ no player detected ]", cols, rows)
            time.sleep(1.0)
            continue

        if title != last_song or force_retry:
            draw_message(f"[ loading: {title} ]", cols, rows)
            parsed_lyrics = fetch_and_parse_lyrics(
                title, artist, force_retry=force_retry
            )
            last_song   = title
            last_line = None
            last_cols = 0
            force_retry = False

        current, _ = get_current_and_next(parsed_lyrics, pos)
        fg = get_pywal_fg()

        if current != last_line or cols != last_cols or fg != last_fg:
            draw_frame(build_frame(current, cols, rows), cols, rows)
            last_line = current
            last_cols = cols
            last_fg   = fg

        time.sleep(0.1)


if __name__ == "__main__":
    main()
