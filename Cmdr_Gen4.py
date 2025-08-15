import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import webbrowser
import os
import threading
import google.generativeai as genai
import json

# --- STYLE CONFIGURATION ---
# Inspired by MTG Arena and Wizards' website themes
COLOR_BG = "#2B2B2B"  # Dark charcoal background
COLOR_FRAME_BG = "#3C3F41" # Slightly lighter charcoal for frames/entries
COLOR_TEXT = "#EAEAEA"  # Off-white/light gray for text
COLOR_ACCENT = "#D4AF37"  # Gold accent for headers and important elements
COLOR_BUTTON = "#C89B3C" # A slightly different gold for buttons
FONT_HEADER = ("Segoe UI", 11, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_OUTPUT = ("Courier New", 9)

# --- APP CONFIGURATION ---
API_KEY_FILE = "gemini_api_key.txt"
DEV_MODE_SKIP_API_PROMPT = False # Set to False for normal use

def setup_styles():
    """Creates and configures the ttk styles for the app."""
    style = ttk.Style()
    style.theme_use("clam")

    # --- Global Style Configuration ---
    style.configure(".",
                    background=COLOR_BG,
                    foreground=COLOR_TEXT,
                    font=FONT_BODY,
                    fieldbackground=COLOR_FRAME_BG,
                    troughcolor=COLOR_FRAME_BG,
                    borderwidth=0,
                    lightcolor=COLOR_FRAME_BG,
                    darkcolor=COLOR_FRAME_BG)

    # --- Widget-Specific Styles ---
    style.configure("TFrame", background=COLOR_BG)
    style.configure("TLabel", background=COLOR_BG, foreground=COLOR_TEXT, font=FONT_BODY)
    style.configure("TLabelframe", background=COLOR_BG, borderwidth=1, relief="solid")
    style.configure("TLabelframe.Label",
                    background=COLOR_BG,
                    foreground=COLOR_ACCENT,
                    font=FONT_HEADER)

    # --- Button Styles ---
    style.configure("TButton",
                    background=COLOR_BUTTON,
                    foreground="#000000", # Black text on gold buttons
                    font=FONT_HEADER,
                    padding=(10, 5),
                    borderwidth=0,
                    relief="flat")
    style.map("TButton",
              background=[("active", COLOR_ACCENT), ("disabled", COLOR_FRAME_BG)],
              foreground=[("disabled", "#777777")])

    # --- Checkbutton and Radiobutton Styles ---
    style.configure("TCheckbutton", indicatorrelief='flat', indicatormargin=5, indicatordiameter=15)
    style.map("TCheckbutton",
              indicatorbackground=[("selected", COLOR_ACCENT), ("!selected", COLOR_FRAME_BG)],
              indicatorforeground=[("selected", COLOR_ACCENT)])
    style.configure("TRadiobutton", indicatorrelief='flat', indicatormargin=5, indicatordiameter=15)
    style.map("TRadiobutton",
              indicatorbackground=[("selected", COLOR_ACCENT), ("!selected", COLOR_FRAME_BG)])


    # --- Entry and Combobox Styles ---
    style.configure("TEntry",
                    foreground=COLOR_TEXT,
                    insertcolor=COLOR_TEXT) # Cursor color
    style.map("TCombobox",
              fieldbackground=[("readonly", COLOR_FRAME_BG)],
              foreground=[("readonly", COLOR_TEXT)],
              selectbackground=[("readonly", COLOR_FRAME_BG)],
              selectforeground=[("readonly", COLOR_TEXT)])
    # This part is for the dropdown list styling
    main_window.option_add("*TCombobox*Listbox*Background", COLOR_FRAME_BG)
    main_window.option_add("*TCombobox*Listbox*Foreground", COLOR_TEXT)
    main_window.option_add("*TCombobox*Listbox*selectBackground", COLOR_ACCENT)
    main_window.option_add("*TCombobox*Listbox*selectForeground", COLOR_BG)

    # --- Scale Style ---
    style.configure("Horizontal.TScale", background=COLOR_BG)

    return style

class DeckBuilderApp:
    def __init__(self, main_window):
        self.main_window = main_window
        self.api_key = None
        
        self.main_window.withdraw()
        self.main_window.configure(bg=COLOR_BG)

        if DEV_MODE_SKIP_API_PROMPT:
            print("DEV MODE: Bypassing API Key prompt.")
            self.api_key = "DEV_MODE_KEY"
            self.initialize_main_app()
        else:
            self.api_key_prompt()

    def api_key_prompt(self):
        """Checks for an API key and prompts the user if it's not found."""
        if os.path.exists(API_KEY_FILE):
            with open(API_KEY_FILE, "r") as f:
                self.api_key = f.read().strip()
            if self.api_key:
                self.initialize_main_app()
                return

        self.key_dialog = tk.Toplevel(self.main_window)
        self.key_dialog.title("API Key Required")
        self.key_dialog.geometry("450x200")
        self.key_dialog.resizable(False, False)
        self.key_dialog.configure(bg=COLOR_BG) # Style the dialog

        self.key_dialog.transient(self.main_window)
        self.key_dialog.grab_set()
        self.key_dialog.protocol("WM_DELETE_WINDOW", self.main_window.destroy)

        # Style dialog widgets directly since they are standard tk
        tk.Label(self.key_dialog, text="Please enter your Google Gemini API Key.",
                 wraplength=400, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT_BODY).pack(pady=10)
        link = tk.Label(self.key_dialog, text="Get your key from Google AI Studio",
                        fg=COLOR_ACCENT, bg=COLOR_BG, cursor="hand2", font=FONT_BODY)
        link.pack()
        link.bind("<Button-1>", lambda e: webbrowser.open("https://aistudio.google.com/app/apikey"))
        tk.Label(self.key_dialog, text="Paste Key Below:", bg=COLOR_BG, fg=COLOR_TEXT).pack(pady=(10, 2))

        self.key_entry = tk.Entry(self.key_dialog, width=50, show="*", bg=COLOR_FRAME_BG,
                                  fg=COLOR_TEXT, insertbackground=COLOR_TEXT, borderwidth=0)
        self.key_entry.pack(padx=15)
        self.key_entry.focus()
        ttk.Button(self.key_dialog, text="Save and Continue",
                   command=self.save_key_and_start).pack(pady=15)

    def save_key_and_start(self):
        entered_key = self.key_entry.get().strip()
        if not entered_key:
            messagebox.showerror("Error", "API Key cannot be empty.", parent=self.key_dialog)
            return
        self.api_key = entered_key
        try:
            with open(API_KEY_FILE, "w") as f: f.write(self.api_key)
        except IOError as e:
            messagebox.showerror("Save Error", f"Could not save API key file:\n{e}", parent=self.key_dialog)
        self.key_dialog.destroy()
        self.initialize_main_app()

    def initialize_main_app(self):
        """Builds the main GUI for the deck builder."""
        self.main_window.deiconify()
        self.main_window.title("MTG Commander Deck Builder")
        self.main_window.geometry("950x850")

        main_frame = ttk.Frame(self.main_window, padding="15")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        input_grid = ttk.Frame(main_frame)
        input_grid.pack(fill=tk.X, expand=False, pady=(0, 15))
        input_grid.columnconfigure(0, weight=0)
        input_grid.columnconfigure(1, weight=1)
        
        left_input_frame = ttk.Labelframe(input_grid, text="Deck Parameters", padding="10")
        left_input_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_input_frame.columnconfigure(0, minsize=120) # Forces the label column to be at least 120px wide

        right_input_frame = ttk.Frame(input_grid)
        right_input_frame.grid(row=0, column=1, sticky="new", padx=(10, 0))
        right_input_frame.columnconfigure(0, minsize=120)

        # --- LEFT COLUMN ---
        p_v = 5 # Vertical padding
        p_h = 5 # Horizontal padding
        left_input_frame.columnconfigure(1, weight=1)
        
        ttk.Label(left_input_frame, text="Commander:").grid(row=0, column=0, sticky="w", padx=p_h, pady=p_v)
        self.commander_entry = ttk.Entry(left_input_frame)
        self.commander_entry.grid(row=0, column=1, sticky="ew")
        self.suggest_commander_var = tk.BooleanVar()
        ttk.Checkbutton(left_input_frame, text="Suggest?", variable=self.suggest_commander_var).grid(row=0, column=2, sticky="w", padx=p_h)
        
        ttk.Label(left_input_frame, text="Secret Commander:").grid(row=1, column=0, sticky="w", padx=p_h, pady=p_v)
        self.secret_commander_entry = ttk.Entry(left_input_frame)
        self.secret_commander_entry.grid(row=1, column=1, columnspan=2, sticky="ew")

        ttk.Label(left_input_frame, text="Colors:").grid(row=2, column=0, sticky="w", padx=p_h, pady=p_v)
        self.colors = {c: tk.BooleanVar() for c in ["W", "U", "B", "R", "G", "C"]}
        color_frame = ttk.Frame(left_input_frame)
        color_frame.grid(row=2, column=1, columnspan=2, sticky="w")
        for color, var in self.colors.items(): ttk.Checkbutton(color_frame, text=f"{color}", variable=var).pack(side=tk.LEFT, padx=3)
        
        ttk.Label(left_input_frame, text="Strategy:").grid(row=3, column=0, sticky="w", padx=p_h, pady=p_v)
        theme_frame = ttk.Frame(left_input_frame)
        theme_frame.grid(row=3, column=1, columnspan=2, sticky="ew")
        self.strategy_var = tk.StringVar()
        self.strategy_combo = ttk.Combobox(theme_frame, textvariable=self.strategy_var, state="readonly",
                                           values=["", "Aggro", "Control", "Combo", "Midrange", "Voltron", "Stax", "Group Hug", "Spellslinger", "Aristocrats", "Reanimator", "Tokens"])
        self.strategy_combo.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.is_tribal_var = tk.BooleanVar()
        ttk.Checkbutton(theme_frame, text="Tribal:", variable=self.is_tribal_var).pack(side=tk.LEFT, padx=(10, 2))
        self.tribal_entry = ttk.Entry(theme_frame, width=15)
        self.tribal_entry.pack(side=tk.LEFT)

        ttk.Label(left_input_frame, text="Budget:").grid(row=4, column=0, sticky="w", padx=p_h, pady=p_v)
        self.budget_var = tk.IntVar(value=250)
        self.budget_scale = ttk.Scale(left_input_frame, from_=50, to=1001, variable=self.budget_var, orient=tk.HORIZONTAL, command=self.update_budget_label)
        self.budget_scale.grid(row=4, column=1, sticky="ew")
        self.budget_label = ttk.Label(left_input_frame, text="$250", width=10)
        self.budget_label.grid(row=4, column=2, sticky="w", padx=p_h)

        ttk.Label(left_input_frame, text="Power (1-10):").grid(row=5, column=0, sticky="w", padx=p_h, pady=p_v)
        self.power_level_var = tk.IntVar(value=7)
        self.power_scale = ttk.Scale(left_input_frame, from_=1, to=10, variable=self.power_level_var, orient=tk.HORIZONTAL)
        self.power_scale.grid(row=5, column=1, columnspan=2, sticky="ew")
        
        ttk.Label(left_input_frame, text="Mana Base:").grid(row=6, column=0, sticky="w", padx=p_h, pady=p_v)
        self.mana_base_var = tk.StringVar(value="Optimized")
        mb_frame = ttk.Frame(left_input_frame)
        mb_frame.grid(row=6, column=1, columnspan=2, sticky="w")
        ttk.Radiobutton(mb_frame, text="Optimized", variable=self.mana_base_var, value="Optimized").pack(side=tk.LEFT)
        ttk.Radiobutton(mb_frame, text="Budget", variable=self.mana_base_var, value="Budget").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mb_frame, text="Basics Only", variable=self.mana_base_var, value="Basic Lands Only").pack(side=tk.LEFT)

        ttk.Label(left_input_frame, text="Output Type:").grid(row=7, column=0, sticky="w", padx=p_h, pady=p_v)
        self.output_type_var = tk.StringVar(value="100 Card Decklist")
        ot_frame = ttk.Frame(left_input_frame)
        ot_frame.grid(row=7, column=1, columnspan=2, sticky="w")
        ttk.Radiobutton(ot_frame, text="Decklist", variable=self.output_type_var, value="100 Card Decklist").pack(side=tk.LEFT)
        ttk.Radiobutton(ot_frame, text="Card Ideas", variable=self.output_type_var, value="Card Recommendations").pack(side=tk.LEFT, padx=10)

        # --- RIGHT COLUMN ---
        include_frame = ttk.Labelframe(right_input_frame, text="Must-Include Cards", padding="10")
        include_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.include_text = scrolledtext.ScrolledText(include_frame, wrap=tk.WORD, height=6, font=FONT_BODY,
                                                      bg=COLOR_FRAME_BG, fg=COLOR_TEXT, insertbackground=COLOR_TEXT,
                                                      borderwidth=0, relief="flat")
        self.include_text.pack(fill=tk.BOTH, expand=True)

        wincon_frame = ttk.Labelframe(right_input_frame, text="Preferred Win Conditions", padding="10")
        wincon_frame.pack(fill=tk.BOTH, expand=True)
        self.win_conditions = {"Combat Damage": tk.BooleanVar(), "Infinite Combo": tk.BooleanVar(),
                               "Commander Damage": tk.BooleanVar(), "Poison/Infect": tk.BooleanVar(), "Mill": tk.BooleanVar()}
        for i, (p, var) in enumerate(self.win_conditions.items()): ttk.Checkbutton(wincon_frame, text=p, variable=var).grid(row=i, column=0, sticky='w')
        alt_win_frame = ttk.Frame(wincon_frame)
        alt_win_frame.grid(row=len(self.win_conditions), column=0, sticky='w', pady=(5,0))
        self.alt_wincon_var = tk.BooleanVar()
        ttk.Checkbutton(alt_win_frame, text="Alternate:", variable=self.alt_wincon_var).pack(side=tk.LEFT)
        self.alt_wincon_entry = ttk.Entry(alt_win_frame, width=25)
        self.alt_wincon_entry.pack(side=tk.LEFT, padx=(2,0))

        # --- CONTROLS and OUTPUT ---
        self.generate_button = ttk.Button(main_frame, text="Brew My Deck! 🧙‍♂️", command=self.start_generation_thread)
        self.generate_button.pack(fill=tk.X, expand=False, pady=(0, 15))
        
        output_frame = ttk.Labelframe(main_frame, text="Generated Decklist / Recommendations", padding="10")
        output_frame.pack(fill=tk.BOTH, expand=True)
        self.output_text = scrolledtext.ScrolledText(output_frame, wrap=tk.WORD, state="disabled", font=FONT_OUTPUT,
                                                     bg=COLOR_FRAME_BG, fg=COLOR_TEXT, insertbackground=COLOR_TEXT,
                                                     borderwidth=0, relief="flat")
        self.output_text.pack(fill=tk.BOTH, expand=True)

    def update_budget_label(self, value):
        val = int(float(value))
        if val > 1000: self.budget_label.config(text="Unlimited")
        else: self.budget_label.config(text=f"${val}")

    def gather_inputs(self):
        """Collects all data from the GUI widgets into a dictionary."""
        theme = self.strategy_var.get()
        if self.is_tribal_var.get() and self.tribal_entry.get():
            theme = f"Tribal {self.tribal_entry.get().strip()}"
        win_cons = [p for p, v in self.win_conditions.items() if v.get()]
        if self.alt_wincon_var.get() and self.alt_wincon_entry.get().strip():
            win_cons.append(f"Alternate Win-Con: {self.alt_wincon_entry.get().strip()}")
        return {"commander": self.commander_entry.get().strip(),
                "secret_commander": self.secret_commander_entry.get().strip(),
                "suggest_commander": self.suggest_commander_var.get(),
                "colors": [c for c, v in self.colors.items() if v.get()],
                "strategy": theme,
                "must_include": [card.strip() for card in self.include_text.get("1.0", tk.END).strip().splitlines() if card.strip()],
                "win_conditions": win_cons,
                "budget": "Unlimited" if self.budget_var.get() > 1000 else self.budget_var.get(),
                "power_level": self.power_level_var.get(),
                "mana_base_option": self.mana_base_var.get(),
                "output_type": self.output_type_var.get()}

    def build_prompt(self, user_inputs):
        """Builds a detailed, structured prompt for the Gemini API."""
        if user_inputs["output_type"] == "100 Card Decklist":
            output_format = """
# OUTPUT FORMAT
Your entire response MUST be in a valid JSON format. The JSON object should have two top-level keys: "summary" and "decklist".
- The "summary" key should contain a string with a brief (2-4 sentence) description of the deck's strategy, strengths, and primary win conditions.
- The "decklist" key should contain an object with the commander and card categories as keys (e.g., "commander", "creatures", "sorceries", "instants", "artifacts", "enchantments", "planeswalkers", "lands"). The value for each key should be an array of card name strings.
Example: {"summary": "...", "decklist": {"commander": ["Card Name"], "creatures": ["Card 1", "Card 2"], ...}}
"""
        else: # Card Recommendations
            output_format = """
# OUTPUT FORMAT
Your entire response MUST be in a valid JSON format. The JSON object should have a single top-level key: "recommendations".
- The value of "recommendations" should be an object.
- Each key in this object should be a functional category (e.g., "Ramp", "Card Draw", "Targeted Removal", "Board Wipes", "Theme-Specific Cards").
- The value for each category key should be an array of objects, where each object has two keys: "card" (the card name) and "reason" (a brief string explaining why it fits the deck).
Example: {"recommendations": {"Ramp": [{"card": "Sol Ring", "reason": "It's the most efficient mana rock."}], ...}}
"""
        prompt = f"""
# ROLE
You are an expert Magic: The Gathering Commander (EDH) deck-building assistant.

# TASK
Generate a Commander decklist or card recommendations based on the user's detailed specifications. Adhere strictly to all rules and constraints.

# RULES
1.  The generated decklist must be exactly 100 cards (1 commander + 99 other cards).
2.  All cards must adhere to the Commander's color identity. If suggesting a commander, determine the color identity from your choice.
3.  The deck must be singleton (no duplicates except for basic lands).
4.  Include a functional mana base with a reasonable number of lands (typically 36-40).

{output_format}
# USER SPECIFICATIONS
"""
        specs = []
        if user_inputs["suggest_commander"] and not user_inputs["commander"]:
            specs.append("- Commander: Please suggest a suitable commander based on the other criteria. Then, build the deck around your choice.")
        else: specs.append(f"- Commander: {user_inputs['commander']}")
        if user_inputs["secret_commander"]: specs.append(f"- Secret Commander: Build to maximize synergy with **{user_inputs['secret_commander']}** as a core piece.")
        specs.append(f"- Color Identity: {''.join(user_inputs['colors']) if user_inputs['colors'] else 'To be determined by the commander.'}")
        specs.append(f"- Strategy/Theme: {user_inputs['strategy'] if user_inputs['strategy'] else 'General good stuff'}")
        specs.append(f"- Budget: Approximately ${user_inputs['budget']} USD" if user_inputs['budget'] != 'Unlimited' else "- Budget: Unlimited. Prioritize the most effective cards regardless of cost.")
        specs.append(f"- Power Level: {user_inputs['power_level']}/10.")
        if user_inputs["must_include"]: specs.append(f"- Must-Include Cards: {', '.join(user_inputs['must_include'])}")
        if user_inputs["win_conditions"]: specs.append(f"- Preferred Win Conditions: {', '.join(user_inputs['win_conditions'])}")
        specs.append(f"- Mana Base Preference: {user_inputs['mana_base_option']}")
        specs.append(f"- Output Type: {user_inputs['output_type']}")
        prompt += "\n".join(specs)
        return prompt

    def start_generation_thread(self):
        """Starts the API call in a new thread to avoid freezing the GUI."""
        if not self.commander_entry.get() and not self.suggest_commander_var.get():
            messagebox.showwarning("Input Missing", "Please enter a commander name or check the 'Suggest?' box.", parent=self.main_window)
            return
        self.generate_button.config(state="disabled")
        self.update_output_text("Brewing your deck... Please wait, this may take a moment. 🧙‍♂️")
        threading.Thread(target=self.run_generation, daemon=True).start()

    def run_generation(self):
        """The function that runs in a separate thread, handles API call and parsing."""
        raw_response_text = ""
        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel("gemini-1.5-flash-latest")
            user_inputs = self.gather_inputs()
            prompt = self.build_prompt(user_inputs)
            response = model.generate_content(prompt)
            raw_response_text = response.text
            cleaned_json = raw_response_text.strip().replace('```json', '').replace('```', '').strip()
            data = json.loads(cleaned_json)
            output_string = self.format_and_validate_output(data, user_inputs)
            self.main_window.after(0, self.update_output_text, output_string)
        except json.JSONDecodeError:
            error_msg = "Error: The AI returned an invalid format. This can happen with complex requests. Please try again.\n\n--- RAW AI RESPONSE ---\n" + raw_response_text
            self.main_window.after(0, self.update_output_text, error_msg)
        except Exception as e:
            result_text = f"An unexpected error occurred:\n{type(e).__name__}: {e}\n\nPlease check your API key and internet connection."
            self.main_window.after(0, self.update_output_text, result_text)
        finally:
            self.main_window.after(0, lambda: self.generate_button.config(state="normal"))

    def format_and_validate_output(self, data, inputs):
        """Takes the parsed JSON data and formats it into a nice string for display."""
        output = []
        if inputs["output_type"] == "100 Card Decklist":
            summary = data.get("summary", "No summary provided.")
            decklist = data.get("decklist", {})
            output.append("--- DECK SUMMARY ---")
            output.append(summary)
            output.append("\n" + "="*50 + "\n")
            total_cards = 0
            if decklist:
                for category, cards in decklist.items():
                    if cards:
                        count = len(cards)
                        total_cards += count
                        output.append(f"\n{category.title()} ({count}):")
                        for card in sorted(cards): output.append(f"  1 {card}")
            output.append("\n" + "="*50)
            output.append("\n--- VALIDATION ---")
            output.append(f"Total Cards: {total_cards}")
            if total_cards == 100: output.append("✅ Card count is correct (100).")
            else: output.append(f"❌ WARNING: Card count is {total_cards}, not 100.")
            if inputs['must_include']:
                output.append("\nChecking for Must-Include Cards:")
                flat_decklist = [card.lower() for sublist in decklist.values() for card in sublist]
                for requested_card in inputs['must_include']:
                    found = any(requested_card.lower() in card for card in flat_decklist)
                    if found: output.append(f"  ✅ Found: {requested_card}")
                    else: output.append(f"  ❌ MISSING: {requested_card}")
        else: # Card Recommendations
            recommendations = data.get("recommendations", {})
            output.append("--- CARD RECOMMENDATIONS ---")
            if recommendations:
                for category, cards in recommendations.items():
                    output.append(f"\n{category.title()}:")
                    for item in cards: output.append(f"  - {item.get('card', 'N/A')}: {item.get('reason', 'No reason given.')}")
            else: output.append("No recommendations were generated.")
        return "\n".join(output)

    def update_output_text(self, text):
        """Updates the output text box with any string."""
        self.output_text.config(state="normal")
        self.output_text.delete("1.0", tk.END)
        self.output_text.insert(tk.END, text)
        self.output_text.config(state="disabled")

if __name__ == "__main__":
    main_window = tk.Tk()
    style = setup_styles() # Run the new style setup function
    app = DeckBuilderApp(main_window)
    main_window.mainloop()