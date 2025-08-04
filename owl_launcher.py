import tkinter as tk
from tkinter import messagebox, scrolledtext
import subprocess
import threading

# === DARK THEME COLORS ===
BG_COLOR = "#1e1e1e"
FG_COLOR = "#ffffff"
BUTTON_BG = "#333333"
BUTTON_FG = "#ffffff"
BUTTON_ACTIVE_BG = "#555555"
FONT_FAMILY = ("Inter", 11, "bold")  # Bolder font

# Global flags
auto_scroll_enabled = True
current_process = None

def run_script(script_name):
    def target():
        global current_process
        try:
            current_process = subprocess.Popen(
                ['python', script_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                encoding='utf-8',
                errors='replace'
            )
            log_area.insert(tk.END, f"▶ Running {script_name}...\n", "info")
            while True:
                output = current_process.stdout.readline()
                if output == '' and current_process.poll() is not None:
                    break
                if output:
                    log_area.insert(tk.END, output)
                    if auto_scroll_enabled:
                        log_area.see(tk.END)
            log_area.insert(tk.END, f"\n✅ Done: {script_name}\n\n", "success")
        except Exception as e:
            messagebox.showerror("Error", str(e))
        finally:
            current_process = None

    threading.Thread(target=target).start()

def stop_script():
    global current_process
    if current_process and current_process.poll() is None:
        current_process.terminate()
        log_area.insert(tk.END, "\n🛑 Script interrupted by user.\n\n", "info")
        current_process = None
    else:
        messagebox.showinfo("No Process", "There is no script currently running.")

def toggle_auto_scroll():
    global auto_scroll_enabled
    auto_scroll_enabled = not auto_scroll_enabled
    toggle_btn.config(text=f"Auto-Scroll: {'ON' if auto_scroll_enabled else 'OFF'}")

def clear_log():
    log_area.delete('1.0', tk.END)

# === UI SETUP ===
root = tk.Tk()
root.title("🦉 Owl Launcher")
root.configure(bg=BG_COLOR)
root.geometry("680x520")

# === BUTTONS ===
button_frame = tk.Frame(root, bg=BG_COLOR)
button_frame.pack(pady=20)

scripts = [
    ("🔽 Download & Merge CSV", "download_merge.py"),
    ("✉️ Ask for Approval", "approval_send.py"),
    ("📬 Send Reminders (Approved)", "reminder_dispatcher.py")
]

for label, script in scripts:
    btn = tk.Button(
        button_frame,
        text=label,
        command=lambda s=script: run_script(s),
        width=35,
        bg=BUTTON_BG,
        fg=BUTTON_FG,
        activebackground=BUTTON_ACTIVE_BG,
        activeforeground=FG_COLOR,
        relief="flat",
        font=FONT_FAMILY
    )
    btn.pack(pady=5)

# === TOOLS ===
tool_frame = tk.Frame(root, bg=BG_COLOR)
tool_frame.pack(pady=(0, 10))

toggle_btn = tk.Button(
    tool_frame,
    text="Auto-Scroll: ON",
    command=toggle_auto_scroll,
    width=15,
    bg=BUTTON_BG,
    fg=BUTTON_FG,
    activebackground=BUTTON_ACTIVE_BG,
    font=FONT_FAMILY
)
toggle_btn.pack(side=tk.LEFT, padx=10)

clear_btn = tk.Button(
    tool_frame,
    text="🧹 Clear Log",
    command=clear_log,
    width=15,
    bg=BUTTON_BG,
    fg=BUTTON_FG,
    activebackground=BUTTON_ACTIVE_BG,
    font=FONT_FAMILY
)
clear_btn.pack(side=tk.LEFT, padx=10)

stop_btn = tk.Button(
    tool_frame,
    text="🛑 Stop Script",
    command=stop_script,
    width=15,
    bg="#aa3333",
    fg=BUTTON_FG,
    activebackground="#cc4444",
    font=FONT_FAMILY
)
stop_btn.pack(side=tk.LEFT, padx=10)

# === LOG AREA ===
log_area = scrolledtext.ScrolledText(
    root,
    height=15,
    bg="#121212",
    fg=FG_COLOR,
    insertbackground=FG_COLOR,
    font=("Consolas", 10, "bold"),
    wrap=tk.WORD,
    borderwidth=0
)
log_area.tag_config("success", foreground="#00ff88")
log_area.tag_config("info", foreground="#00d0ff")
log_area.pack(padx=20, pady=(10, 20), fill=tk.BOTH, expand=True)

root.mainloop()
