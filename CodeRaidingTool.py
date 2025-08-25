import tkinter as tk
import customtkinter as ctk
import random
import keyboard
import time
import threading
import sys
import os

# --- Configuration ---
COOLDOWN_SECONDS = 0.5

# --- Code Generation Logic (Unchanged) ---
class CodeGenerator:
    def __init__(self, allowed_starters=None):
        self.codes = self.generate_and_filter_codes(allowed_starters)
        self.current_code = "----"
        self.last_code = "----"

    def is_bad_code(self, code_str):
        if len(set(code_str)) == 1:
            return True
        return False

    def generate_and_filter_codes(self, allowed_starters):
        print("Generating and filtering code list...")
        all_codes = [f"{i:04d}" for i in range(10000)]
        good_codes = [code for code in all_codes if not self.is_bad_code(code)]
        if allowed_starters:
            final_codes = [code for code in good_codes if code.startswith(tuple(allowed_starters))]
            print(f"Applying filter for codes starting with: {', '.join(allowed_starters)}")
        else:
            final_codes = good_codes
        random.shuffle(final_codes)
        if not final_codes:
            print("Warning: No codes match the selected filter. The generator will be empty.")
        print(f"Generated {len(final_codes)} secure codes.")
        return final_codes

    def get_next_code(self):
        if not self.codes:
            self.current_code = "EMPTY"
            return
        self.last_code = self.current_code
        self.current_code = self.codes.pop(0)

# --- Overlay Window (Unchanged) ---
class OverlayWindow(tk.Toplevel):
    def __init__(self, root):
        super().__init__(root)
        self.overrideredirect(True)
        self.wm_attributes("-topmost", True)
        transparent_color = 'grey15'
        self.config(bg=transparent_color)
        self.wm_attributes("-transparentcolor", transparent_color)
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x_pos = (screen_width // 2) - 150
        y_pos = (screen_height // 2) + 200 
        self.geometry(f"300x150+{x_pos}+{y_pos}")
        font_style = ("Consolas", 32, "bold")
        self.main_label = tk.Label(self, text="----", font=font_style, bg=transparent_color, fg='white')
        self.last_code_label = tk.Label(self, text="Last Code: ----", font=("Consolas", 16), bg=transparent_color, fg='white')
        self.main_label.place(relx=0.5, rely=0.4, anchor='center')
        self.last_code_label.place(relx=0.5, rely=0.7, anchor='center')
        
    def update_codes(self, new_code, last_code):
        shadow_label = tk.Label(self, text=new_code, font=("Consolas", 32, "bold"), bg='grey15', fg='black')
        shadow_label.place(in_=self.main_label, x=2, y=2)
        self.main_label.config(text=new_code)
        self.last_code_label.config(text=f"Last Code: {last_code}")
        self.main_label.lift()

# --- Hotkey Setup Window (MODIFIED with corrected layout) ---
class HotkeySetupWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Hotkey and Filter Setup")
        # Adjusted height to perfectly fit the new layout
        self.geometry("350x420") 
        self.resizable(False, False)
        
        self.generate_hotkey = None
        self.quit_hotkey = None
        self.allowed_starters = []
        
        self.label_generate = ctk.CTkLabel(self, text="Press key to GENERATE codes:")
        self.label_generate.pack(pady=(10, 0))
        self.generate_entry = ctk.CTkEntry(self, placeholder_text="e.g., v or f8", width=200)
        self.generate_entry.pack(pady=5)
        self.generate_entry.bind("<KeyPress>", self.on_generate_press)
        
        self.label_quit = ctk.CTkLabel(self, text="Press key to QUIT application:")
        self.label_quit.pack(pady=(10, 0))
        self.quit_entry = ctk.CTkEntry(self, placeholder_text="e.g., end or f12", width=200)
        self.quit_entry.pack(pady=5)
        self.quit_entry.bind("<KeyPress>", self.on_quit_press)
        
        self.filter_label = ctk.CTkLabel(self, text="Only show codes beginning with (optional):")
        self.filter_label.pack(pady=(15, 5))
        
        self.checkbox_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.checkbox_frame.pack()
        
        self.checkbox_vars = []
        for i in range(10):
            var = ctk.IntVar()
            checkbox = ctk.CTkCheckBox(self.checkbox_frame, text=str(i), variable=var)
            
            # --- THIS IS THE FIX ---
            # Changed the grid layout from 2x5 to a 4x3 arrangement.
            # This ensures all 10 checkboxes fit and are visible.
            checkbox.grid(row=i//3, column=i%3, padx=15, pady=8)
            
            self.checkbox_vars.append(var)
            
        self.save_button = ctk.CTkButton(self, text="Set Hotkeys and Start", command=self.save_and_close)
        self.save_button.pack(pady=20)
        
    def on_generate_press(self, event):
        self.generate_hotkey = event.keysym.lower()
        self.generate_entry.delete(0, 'end')
        self.generate_entry.insert(0, self.generate_hotkey)
        return "break"

    def on_quit_press(self, event):
        self.quit_hotkey = event.keysym.lower()
        self.quit_entry.delete(0, 'end')
        self.quit_entry.insert(0, self.quit_hotkey)
        return "break"

    def save_and_close(self):
        if self.generate_hotkey and self.quit_hotkey:
            for i, var in enumerate(self.checkbox_vars):
                if var.get() == 1:
                    self.allowed_starters.append(str(i))
            self.destroy()

# --- Main Application Logic (Unchanged) ---
class App:
    def __init__(self):
        self.overlay = None
        self.last_press_time = 0
        setup_window = HotkeySetupWindow()
        setup_window.mainloop()
        self.generate_hotkey = setup_window.generate_hotkey
        self.quit_hotkey = setup_window.quit_hotkey
        self.allowed_starters = setup_window.allowed_starters
        if not self.generate_hotkey or not self.quit_hotkey:
            print("Both hotkeys must be set. Exiting.")
            sys.exit()
        print(f"Generate Hotkey: '{self.generate_hotkey}'")
        print(f"Quit Hotkey: '{self.quit_hotkey}'")
        self.code_gen = CodeGenerator(self.allowed_starters)
        self.hotkey_thread = threading.Thread(target=self.start_hotkey_listener, daemon=True)
        self.hotkey_thread.start()
        self.start_overlay()

    def on_hotkey_press(self):
        current_time = time.time()
        if current_time - self.last_press_time > COOLDOWN_SECONDS:
            self.last_press_time = current_time
            self.code_gen.get_next_code()
            print(f"New Code: {self.code_gen.current_code} | Last Code: {self.code_gen.last_code}")
            if self.overlay:
                self.overlay.after(0, self.overlay.update_codes, self.code_gen.current_code, self.code_gen.last_code)
        
    def on_quit_press(self):
        print("Quit hotkey pressed. Exiting.")
        os._exit(0)

    def check_key_event(self, event):
        key_name = event.name.lower()
        if key_name == self.generate_hotkey:
            self.on_hotkey_press()
        elif key_name == self.quit_hotkey:
            self.on_quit_press()

    def start_hotkey_listener(self):
        keyboard.on_press(self.check_key_event, suppress=False)
        keyboard.wait()

    def start_overlay(self):
        root = tk.Tk()
        root.withdraw() 
        self.overlay = OverlayWindow(root)
        root.mainloop()

if __name__ == "__main__":
    App()