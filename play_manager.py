import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import random
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class MockExam:
    """
    Handles the setup and execution of the Mock Exam mode.
    Applies GUI Development (CTT8) and Database Programming (CTT5).
    """
    def __init__(self, parent_frame, db_connection):
        self.inner_frame = tk.Frame(parent_frame)
        self.inner_frame.pack(fill="both", expand=True)
        self.frame = self.inner_frame
        self.conn = db_connection
        self.cards = []
        self.current_card_index = 0
        self.score = 0
        
        self.setup_screen()

    def clear_frame(self):
        """Clears the current view inside the frame."""
        for widget in self.frame.winfo_children():
            widget.destroy()

    def setup_screen(self):
        """Builds the configuration screen for the Mock Exam."""
        self.clear_frame()
        tk.Label(self.frame, text="Mock Exam Setup", font=("Helvetica", 16, "bold")).pack(pady=20)

        # --- FIX: Replaced Entry with Dropdown (Combobox) ---
        tk.Label(self.frame, text="Select Category to Study:").pack(pady=5)
        
        # Fetch unique main and sub-categories from the database
        cursor = self.conn.cursor()
        cursor.execute("SELECT DISTINCT main_category, sub_category FROM cards")
        categories = cursor.fetchall()
        
        # Format them for the dropdown as "Main Category - Sub Category"
        combo_values = [f"{row[0]} - {row[1]}" for row in categories]
        
        # Create the dropdown menu
        self.cat_combobox = ttk.Combobox(self.frame, values=combo_values, state="readonly", width=40)
        
        # Select the first item by default if categories exist
        if combo_values:
            self.cat_combobox.current(0)  
        else:
            self.cat_combobox.set("No categories found")
            
        self.cat_combobox.pack(pady=5)

        # Number of Items
        tk.Label(self.frame, text="Number of Items:").pack(pady=5)
        self.num_items_entry = ttk.Entry(self.frame, width=10)
        self.num_items_entry.insert(0, "10") # Default to 10
        self.num_items_entry.pack(pady=5)

        # Time Limit Placeholder
        tk.Label(self.frame, text="Time Limit per item (seconds):").pack(pady=5)
        self.time_entry = ttk.Entry(self.frame, width=10)
        self.time_entry.insert(0, "30") # Default to 30 seconds
        self.time_entry.pack(pady=5)

        tk.Button(self.frame, text="Start Exam", bg="lightgreen", command=self.start_exam, font=("Helvetica", 12)).pack(pady=20)

    def start_exam(self):
        """Fetches the questions from the database and starts the quiz."""
        selected_cat = self.cat_combobox.get().strip()
        
        # Prevent starting if no category is selected or none exist
        if not selected_cat or selected_cat == "No categories found":
            messagebox.showwarning("Selection Error", "Please select a valid category to study.")
            return
            
        # Parse main and sub categories back into separate variables
        main_cat, sub_cat = selected_cat.split(" - ", 1)
        
        try:
            num_items = int(self.num_items_entry.get().strip())
        except ValueError:
            messagebox.showwarning("Input Error", "Please enter valid numbers for items and time.")
            return

        # Fetch questions from database that match BOTH main and sub category
        cursor = self.conn.cursor()
        cursor.execute("SELECT front_content, back_content FROM cards WHERE main_category=? AND sub_category=?", (main_cat, sub_cat))
        all_cards = cursor.fetchall()

        if not all_cards:
            messagebox.showinfo("No Cards", f"No questions found for category: {selected_cat}")
            return

        # Shuffle and limit the cards based on user input
        random.shuffle(all_cards)
        self.cards = all_cards[:num_items]
        self.current_card_index = 0
        self.score = 0
        
        self.show_question()

    def show_question(self):
        """Displays the current question."""
        self.clear_frame()
        
        if self.current_card_index >= len(self.cards):
            self.show_results()
            return

        card = self.cards[self.current_card_index]
        front_text = card[0]
        self.back_text = card[1]

        tk.Label(self.frame, text=f"Question {self.current_card_index + 1} of {len(self.cards)}", font=("Helvetica", 12)).pack(pady=10)
        
        # Using Matplotlib canvas instead of tk.Label for the Question
        fig_q, ax_q = plt.subplots(figsize=(7, 2))
        ax_q.set_xlim(0, 1)
        ax_q.set_ylim(0, 1)
        ax_q.text(0.5, 0.5, front_text, size=14, ha='center', va='center', wrap=True)
        ax_q.axis('off')
        
        self.canvas_q = FigureCanvasTkAgg(fig_q, master=self.frame)
        self.canvas_q_widget = self.canvas_q.get_tk_widget()
        self.canvas_q_widget.pack(pady=10)

        # Button to reveal answer
        self.show_ans_btn = tk.Button(self.frame, text="Show Answer", font=("Helvetica", 12), bg="lightblue", command=self.show_answer)
        self.show_ans_btn.pack(pady=10)

    def show_answer(self):
        """Reveals the back of the card and asks the user to grade themselves."""
        # Hide the "Show Answer" button so it disappears after clicking
        self.show_ans_btn.pack_forget()

        # Using Matplotlib canvas instead of tk.Label for the Answer
        fig_a, ax_a = plt.subplots(figsize=(7, 2))
        ax_a.set_xlim(0, 1)
        ax_a.set_ylim(0, 1)
        ax_a.text(0.5, 0.5, self.back_text, size=14, ha='center', va='center', wrap=True, color="darkblue")
        ax_a.axis('off')
        
        self.canvas_a = FigureCanvasTkAgg(fig_a, master=self.frame)
        self.canvas_a_widget = self.canvas_a.get_tk_widget()
        self.canvas_a_widget.pack(pady=10)

        # Grading Buttons
        tk.Label(self.frame, text="Did you get it right?", font=("Helvetica", 12)).pack(pady=10)
        
        btn_frame = tk.Frame(self.frame)
        btn_frame.pack()
        
        tk.Button(btn_frame, text="Correct", bg="lightgreen", width=15, command=lambda: self.next_question(True)).pack(side="left", padx=10)
        tk.Button(btn_frame, text="Wrong", bg="salmon", width=15, command=lambda: self.next_question(False)).pack(side="left", padx=10)

    def next_question(self, is_correct):
        """Records the score and moves to the next card."""
        if is_correct:
            self.score += 1
        
        # Free up memory from matplotlib figures before moving to the next question
        plt.close('all') 
        
        self.current_card_index += 1
        self.show_question()

    def show_results(self):
        """Displays the final score when the exam is finished."""
        self.clear_frame()
        tk.Label(self.frame, text="Exam Finished!", font=("Helvetica", 20, "bold")).pack(pady=30)
        tk.Label(self.frame, text=f"Your Score: {self.score} / {len(self.cards)}", font=("Helvetica", 16)).pack(pady=20)
        
        tk.Button(self.frame, text="Return to Setup", command=self.setup_screen).pack(pady=10)