"""Root launch entrypoint for JARVIS."""

from components.core.jarvis import JarvisWindow

import tkinter as tk


if __name__ == "__main__":
    root = tk.Tk()
    app = JarvisWindow(root)
    root.mainloop()




# Root: jarvis.py — startup entrypoint
# components/assistant/ — voice/commands
# components/avatar/ — hologram
# components/data/ — JSON helpers
# components/system/ — system metrics
# components/theme/ — UI colors/theme
# components/core/ — main app code
# components/camera_feature/ — camera helper
# assets/Jarvis_Task/ — jarvis_conversation.json
# assets/json/ — task/workspace JSON files
# features/windows/ — all window modules
# Full compile successful aur app running hai.