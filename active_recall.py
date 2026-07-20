import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class ActiveRecall:
    """
    Handles the Active Recall mode using spaced repetition.
    Applies Algorithm Design (CTT3) and Database Programming (CTT5).
    """
    def __init__(self, parent_frame, db_connection):
        # --- FIX: Create an inner frame to protect the Back Button ---
        self.inner_frame = tk.Frame(parent_frame)
        self.inner_frame.pack(fill="both", expand=True)
        self.frame = self.inner_frame # All widgets now go inside this safe container
        
        self.conn = db_connection
        self.due_cards = []
        self.current_card_index = 0
        
        self.setup_screen()

    def clear_frame(self):
        """Clears the current view inside the inner frame."""
        for widget in self.frame.winfo_children():
            widget.destroy()

    def setup_screen(self):
        """Builds the configuration screen for Active Recall."""
        self.clear_frame()
        tk.Label(self.frame, text="Active Recall Setup", font=("Helvetica", 16, "bold")).pack(pady=20)
        
        tk.Label(self.frame, text="Select Category to Review:").pack(pady=5)
        
        # Fetch unique categories
        cursor = self.conn.cursor()
        cursor.execute("SELECT DISTINCT main_category, sub_category FROM cards")
        categories = cursor.fetchall()
        
        combo_values = [f"{row[0]} - {row[1]}" for row in categories]
        self.cat_combobox = ttk.Combobox(self.frame, values=combo_values, state="readonly", width=40)
        
        if combo_values:
            self.cat_combobox.current(0)  
        else:
            self.cat_combobox.set("No categories found")
            
        self.cat_combobox.pack(pady=15)

        tk.Button(self.frame, text="Start Review Session", bg="lightgreen", command=self.start_review, font=("Helvetica", 12)).pack(pady=20)

    def start_review(self):
        """Fetches only cards that are DUE for review today or earlier."""
        selected_cat = self.cat_combobox.get().strip()
        
        if not selected_cat or selected_cat == "No categories found":
            messagebox.showwarning("Selection Error", "Please select a valid category.")
            return
            
        main_cat, sub_cat = selected_cat.split(" - ", 1)
        
        # Get today's date
        today = datetime.date.today().isoformat()

        cursor = self.conn.cursor()
        # Fetch cards where review date is NULL (never studied) OR due today/past
        cursor.execute('''
            SELECT card_id, front_content, back_content, mastery_level 
            FROM cards 
            WHERE main_category=? AND sub_category=? 
            AND (next_review_date IS NULL OR next_review_date <= ?)
        ''', (main_cat, sub_cat, today))
        
        self.due_cards = cursor.fetchall()

        if not self.due_cards:
            messagebox.showinfo("All Caught Up!", f"No cards due for review in {selected_cat} today. Great job!")
            return

        self.current_card_index = 0
        self.show_question()

    def show_question(self):
        """Displays the current due card."""
        self.clear_frame()
        
        if self.current_card_index >= len(self.due_cards):
            self.show_results()
            return

        card = self.due_cards[self.current_card_index]
        self.current_card_id = card[0]
        front_text = card[1]
        self.back_text = card[2]
        current_mastery = card[3]

        tk.Label(self.frame, text=f"Card {self.current_card_index + 1} of {len(self.due_cards)} | Mastery Level: {current_mastery}", font=("Helvetica", 12)).pack(pady=10)
        
        # Display using Matplotlib to support MathJax
        fig_q, ax_q = plt.subplots(figsize=(7, 2))
        ax_q.set_xlim(0, 1)
        ax_q.set_ylim(0, 1)
        ax_q.text(0.5, 0.5, front_text, size=14, ha='center', va='center', wrap=True)
        ax_q.axis('off')
        
        self.canvas_q = FigureCanvasTkAgg(fig_q, master=self.frame)
        self.canvas_q_widget = self.canvas_q.get_tk_widget()
        self.canvas_q_widget.pack(pady=10)

        self.show_ans_btn = tk.Button(self.frame, text="Show Answer", font=("Helvetica", 12), bg="lightblue", command=self.show_answer)
        self.show_ans_btn.pack(pady=10)

    def show_answer(self):
        """Reveals the back and provides Anki-style difficulty buttons."""
        self.show_ans_btn.pack_forget()

        fig_a, ax_a = plt.subplots(figsize=(7, 2))
        ax_a.set_xlim(0, 1)
        ax_a.set_ylim(0, 1)
        ax_a.text(0.5, 0.5, self.back_text, size=14, ha='center', va='center', wrap=True, color="darkblue")
        ax_a.axis('off')
        
        self.canvas_a = FigureCanvasTkAgg(fig_a, master=self.frame)
        self.canvas_a_widget = self.canvas_a.get_tk_widget()
        self.canvas_a_widget.pack(pady=10)

        tk.Label(self.frame, text="How difficult was this?", font=("Helvetica", 12, "bold")).pack(pady=10)
        
        btn_frame = tk.Frame(self.frame)
        btn_frame.pack()
        
        # Anki / Gizmo rating system
        tk.Button(btn_frame, text="Again\n(< 1m)", bg="salmon", width=10, command=lambda: self.process_rating("again")).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Hard\n(1 Day)", bg="orange", width=10, command=lambda: self.process_rating("hard")).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Good\n(3 Days)", bg="lightgreen", width=10, command=lambda: self.process_rating("good")).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Easy\n(7 Days)", bg="lightblue", width=10, command=lambda: self.process_rating("easy")).pack(side="left", padx=5)

    def process_rating(self, rating):
        """Calculates spaced repetition intervals and updates the database."""
        today = datetime.date.today()
        
        # Simple algorithm mimicking Anki and Gizmo decay
        if rating == "again":
            days_to_add = 0
            mastery_change = -1 # Decay mastery
        elif rating == "hard":
            days_to_add = 1
            mastery_change = 0
        elif rating == "good":
            days_to_add = 3
            mastery_change = 1
        elif rating == "easy":
            days_to_add = 7
            mastery_change = 2 # Boost mastery

        next_date = (today + datetime.timedelta(days=days_to_add)).isoformat()

        cursor = self.conn.cursor()
        # Fetch current mastery to adjust it
        cursor.execute("SELECT mastery_level FROM cards WHERE card_id=?", (self.current_card_id,))
        current_mastery = cursor.fetchone()[0]
        
        new_mastery = max(0, current_mastery + mastery_change) # Don't let mastery drop below 0

        # Update database with new review date and mastery
        cursor.execute("UPDATE cards SET next_review_date=?, mastery_level=? WHERE card_id=?", 
                       (next_date, new_mastery, self.current_card_id))
        self.conn.commit()

        plt.close('all') 
        self.current_card_index += 1
        self.show_question()

    def show_results(self):
        """Displays completion screen."""
        self.clear_frame()
        tk.Label(self.frame, text="Session Complete!", font=("Helvetica", 20, "bold")).pack(pady=30)
        tk.Label(self.frame, text="You have reviewed all due cards for this category.", font=("Helvetica", 12)).pack(pady=20)
        tk.Button(self.frame, text="Return to Setup", command=self.setup_screen).pack(pady=10)