# Application assets

## App icon

**Put your Windows icon here:**

```
assets/icon.ico
```

Full path:

```
C:\Users\Fritz\Desktop\code-projects\scrubber-designer\assets\icon.ico
```

### Requirements

| Item | Recommendation |
|------|----------------|
| Format | Windows `.ico` |
| Filename | **`icon.ico`** (exact name) |
| Sizes inside ICO | 16, 32, 48, 64, 128, 256 px (multi-resolution) |
| Color | 32-bit RGBA preferred |

A temporary placeholder is already present so the EXE builds. **Overwrite `icon.ico` with your final artwork** — no code changes needed.

### Where it is used

1. **Standalone EXE** — embedded into `dist\ScrubberDesigner.exe` (Explorer / taskbar icon)
2. **Window title bar** — loaded at runtime from the bundled copy

After replacing the icon, rebuild:

```powershell
.\build_exe.ps1
```
