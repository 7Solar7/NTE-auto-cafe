# NTE Cafe Bot

Automates the NTE Cafe mini-game by retry-scumming red drink orders. The bot detects red orders, serves them, and loops continuously to farm rewards.

## Highlights

- **order detection**: identifies "Special Tomato Juice" orders
- **Automatic serving**: Clicks glass → carton positions to serve "Special Tomato Juice"
- **Retry-scumming**: Aborts non-"Special Tomato Juice" orders and rechallenges until "Special Tomato Juice" order appears
- **Continuous farming**: Loops back to the menu after claiming rewards
- **Terminal control**: Simple hotkey-based interface — no GUI required

## Requirements

- **Support Employees**: You must have `Lacrimosa`, `Daffodil`, and `Skia` as Support Employees in your cafe
- **Python**: 3.10+
- **OS**: Windows (uses Win32 API for input)

## Getting Started

### 1. Install Dependencies

**Run PowerShell as Administrator** — the bot uses `pydirectinput` which requires admin privileges to send input to the game.

```bash
pip install -r requirements.txt
```

### 2. Configure the Bot

If your screen resolution is **1920×1080**, you don't need to change anything — the default positions in `config.json` are already calibrated for this resolution.

For other resolutions, edit `config.json` to match your screen:

```json
{
  "glass_position": {"x": 0.928125, "y": 0.721296},
  "carton_position": {"x": 0.882812, "y": 0.582407}
}
```

Or use the position capture tool: `python record_pos.py`

### 3. Run the Bot

1. Open the owner's selection menu in the game
2. Run the bot:
   ```bash
   python start.py
   ```
3. Focus on the game window
4. Press `P` to start

## Controls

| Key | Action |
|-----|--------|
| `P` | Start / Stop |
| `F10` | Emergency stop |
| `F11` | Pause / Resume |
| `Ctrl+C` | Exit |

## How It Works

1. **Navigate Menu**: Scrolls to top, finds Challenge 1-1, clicks it
2. **Open Shop**: Clicks the Open Shop button
3. **Detect Order**: Uses template matching (`order_bubble.png`) and HSV red detection
4. **Serve "Special Tomato Juice"**: If order is "Special Tomato Juice", clicks glass → carton (2 clicks, auto-serve)
5. **Abort Non-"Special Tomato Juice"**: If order is not "Special Tomato Juice", presses ESC and rechallenges
6. **Claim Reward**: After 2 red drinks, ESC → claim button → reward
7. **Loop**: Returns to menu and repeats

## Project Structure

```
nte_cafe/
├── start.py              # Terminal entry point
├── main.py               # State machine and bot logic
├── config.py             # Configuration dataclass
├── config.json           # Runtime config overrides
├── terminal_bridge.py    # Terminal output bridge
├── record_pos.py         # Position capture utility
├── requirements.txt      # Python dependencies
├── modules/
│   ├── vision.py         # Template matching + HSV detection
│   ├── io_module.py      # Input (pydirectinput) + Capture (mss)
│   ├── logic.py          # GameState enum + StepExecutor
│   ├── utils.py          # Coordinate conversion helpers
│   ├── session_manager.py# Session logging
│   └── deps.py           # Dependency checker
├── templates/            # Template images for detection
│   ├── challenge_1_1.png
│   ├── open_shop.png
│   ├── claim_button.png
│   ├── rechallenge_button.png
│   ├── order_bubble.png
│   ├── red_carton.png
│   └── ...
├── screenshots/          # Debug screenshots (auto-saved)
└── sessions/             # Session logs (CSV)
```

## Configuration

Key settings in `config.json`:

| Setting | Default | Description |
|---------|---------|-------------|
| `glass_position` | `{"x": 0.928125, "y": 0.721296}` | Glass click position (ratio) |
| `carton_position` | `{"x": 0.882812, "y": 0.582407}` | Carton click position (ratio) |
| `hsv_ranges` | `[[0,120,70,10,255,255], [170,120,70,180,255,255]]` | HSV ranges for red detection |
| `template_threshold` | `0.7` | Template matching confidence threshold |
| `save_screenshots` | `true` | Save debug screenshots |

## Position Capture

To calibrate positions for your resolution:

```bash
python record_pos.py
```

Move your mouse to the desired position and press `Space` to capture. Positions are saved to `captured_positions.json`.

## Debugging

- Debug screenshots are saved to `screenshots/` when `save_screenshots` is enabled
- Screenshots include red mask overlays showing HSV detection regions
- Session logs are saved to `sessions/` as CSV files

## Notes

- **Run as Administrator** — required for `pydirectinput` to send input to the game
- Borderless window or windowed fullscreen gives the most reliable capture
- The bot uses HSV color ranges tuned for the red drink color — adjust in `config.json` if detection is unreliable
- Template images in `templates/` should match your game's UI elements

## Known Issues

- **HSV false positives**: Other red elements in the UI may occasionally trigger false detection
- **Resolution sensitivity**: Position ratios are calibrated for 1920×1080 — verify with `record_pos.py` for other resolutions
- **Animation timing**: Cooldown timers are tuned for standard game speed — may need adjustment on different hardware

---

Built for practical, low-friction automation.
