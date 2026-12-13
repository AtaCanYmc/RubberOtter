# Accessibility Profiles & Assistive Automation

RubberOtter provides built-in accessibility profiles (`rubberotter.accessibility`) for alternative input hardware and user-approved assistive workflows.

![RubberOtter Assistive Workflow Pipeline](assets/accessibility-flow.svg)

## Built-in Profiles

| Profile | Target Use Case | Key Hold | Dwell | Haptic Feedback |
| :--- | :--- | :---: | :---: | :---: |
| `switch_access` | Single/dual-switch navigation (`next_item`, `select`, `back`, `scroll_up`, `scroll_down`) | 150 ms | 500 ms | 50 ms pulse |
| `low_motor_effort` | One-tap desktop shortcuts (`copy`, `paste`, `undo`, `left_click`, `right_click`) | 120 ms | 300 ms | 35 ms pulse |
| `screen_reader_assist` | Keyboard-first screen reader helpers (`next_focus`, `activate`, `media_toggle`) | 100 ms | 250 ms | 30 ms pulse |

## Usage

```python
from rubberotter import AssistiveWorkflowRunner, VirtualRubberOtter, get_profile

profile = get_profile("switch_access")
with VirtualRubberOtter(safe_mode_default=False) as device:
    runner = AssistiveWorkflowRunner(
        client=device,
        profile=profile,
        approval_callback=lambda name, steps: True,
    )
    runner.run_shortcut("select")
```

All built-in profiles default to `require_confirmation=True` so no assistive HID sequence executes without explicit user approval.
