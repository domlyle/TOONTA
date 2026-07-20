import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class QuestionManager:
    """
    Handles the GUI for adding, importing, and previewing questions.
    Applies File Handling (CTT4) and GUI Development (CTT8).
    """
    def __init__(self, parent_frame, db_connection):
        self.inner_frame = tk.Frame(parent_frame)
        self.inner_frame.pack(fill="both", expand=True)
        self.frame = self.inner_frame
        self.conn = db_connection
        
        tk.Label(self.frame, text="Add / Edit Question Bank", font=("Helvetica", 16, "bold")).pack(pady=10)
        
        # --- FIX: Fetch existing categories for the dropdowns ---
        cursor = self.conn.cursor()
        
        cursor.execute("SELECT DISTINCT main_category FROM cards")
        existing_mains = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("SELECT DISTINCT sub_category FROM cards")
        existing_subs = [row[0] for row in cursor.fetchall()]
        
        # Category Inputs
        cat_frame = tk.Frame(self.frame)
        cat_frame.pack(pady=5)
        
        # --- FIX: Replaced ttk.Entry with ttk.Combobox ---
        tk.Label(cat_frame, text="Main Category:").grid(row=0, column=0, padx=5)
        self.main_cat = ttk.Combobox(cat_frame, values=existing_mains, width=20)
        self.main_cat.grid(row=0, column=1, padx=5)
        
        tk.Label(cat_frame, text="Sub Category:").grid(row=0, column=2, padx=5)
        self.sub_cat = ttk.Combobox(cat_frame, values=existing_subs, width=20)
        self.sub_cat.grid(row=0, column=3, padx=5)
        
        # Front Content (Question)
        tk.Label(self.frame, text="Front (Question / MathJax $...$):").pack(pady=5)
        self.front_text = tk.Text(self.frame, height=4, width=60)
        self.front_text.pack()
        
        # Back Content (Answer)
        tk.Label(self.frame, text="Back (Answer):").pack(pady=5)
        self.back_text = tk.Text(self.frame, height=4, width=60)
        self.back_text.pack()
        
        # Action Buttons
        btn_frame = tk.Frame(self.frame)
        btn_frame.pack(pady=15)
        
        tk.Button(btn_frame, text="Save Entry", command=self.save_manual_entry, bg="lightgreen").grid(row=0, column=0, padx=10)
        tk.Button(btn_frame, text="Preview Mode", command=self.preview_card, bg="lightblue").grid(row=0, column=1, padx=10)
        tk.Button(btn_frame, text="Import .txt File", command=self.import_txt_file, bg="lightyellow").grid(row=0, column=2, padx=10)

    def save_manual_entry(self):
        """Saves the manually encoded question into the SQLite database."""
        main_c = self.main_cat.get().strip()
        sub_c = self.sub_cat.get().strip()
        front = self.front_text.get("1.0", tk.END).strip()
        back = self.back_text.get("1.0", tk.END).strip()
        
        if not all([main_c, sub_c, front, back]):
            messagebox.showwarning("Missing Data", "Please fill in all fields.")
            return
            
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO cards (main_category, sub_category, front_content, back_content)
            VALUES (?, ?, ?, ?)
        ''', (main_c, sub_c, front, back))
        self.conn.commit()
        
        messagebox.showinfo("Success", "Question added successfully!")
        self.front_text.delete("1.0", tk.END)
        self.back_text.delete("1.0", tk.END)
        
        # Refresh the combobox values after a new entry is saved
        self.refresh_dropdowns()

    def refresh_dropdowns(self):
        """Updates the dropdown lists in case a brand new category was just saved."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT DISTINCT main_category FROM cards")
        self.main_cat['values'] = [row[0] for row in cursor.fetchall()]
        
        cursor.execute("SELECT DISTINCT sub_category FROM cards")
        self.sub_cat['values'] = [row[0] for row in cursor.fetchall()]

    def import_txt_file(self):
        """
        Imports a text file to bulk-add questions.
        Expected format per line: FrontContent|BackContent
        """
        filepath = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt")])
        if not filepath:
            return
            
        main_c = self.main_cat.get().strip()
        sub_c = self.sub_cat.get().strip()
        
        if not all([main_c, sub_c]):
            messagebox.showwarning("Category Required", "Please specify the Main and Sub category before importing.")
            return

        try:
            with open(filepath, 'r', encoding='utf-8') as file:
                cursor = self.conn.cursor()
                count = 0
                for line in file:
                    if '|' in line:
                        front, back = line.strip().split('|', 1)
                        cursor.execute('''
                            INSERT INTO cards (main_category, sub_category, front_content, back_content)
                            VALUES (?, ?, ?, ?)
                        ''', (main_c, sub_c, front, back))
                        count += 1
                self.conn.commit()
                messagebox.showinfo("Import Success", f"Successfully imported {count} questions!")
                self.refresh_dropdowns()
        except Exception as e:
            messagebox.showerror("Import Error", f"An error occurred: {e}")

    def preview_card(self):
        """
        Opens a pop-up to preview the card.
        Displays both Front and Back content and automatically renders 
        MathJax inline formats enclosed in dollar signs ($...$).
        """
        preview_win = tk.Toplevel(self.frame)
        preview_win.title("Card Preview")
        preview_win.geometry("600x400") 
        
        # Fetch the text from both input boxes
        front_content = self.front_text.get("1.0", tk.END).strip()
        back_content = self.back_text.get("1.0", tk.END).strip()
        
        tk.Label(preview_win, text="Card Preview", font=("Helvetica", 14, "bold")).pack(pady=10)
        
        # Using Matplotlib to render mathematical text alongside regular text
        fig, ax = plt.subplots(figsize=(6, 3))
        
        # Lock the boundaries so the text doesn't get cropped out
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        
        # Display Front Content
        ax.text(0.5, 0.7, f"Front (Question):\n{front_content}", 
                size=12, ha='center', va='center', wrap=True)
        
        # Add a visual dividing line between Front and Back
        ax.plot([0.1, 0.9], [0.5, 0.5], color='gray', linestyle='--')
        
        # Display Back Content
        ax.text(0.5, 0.3, f"Back (Answer):\n{back_content}", 
                size=12, ha='center', va='center', wrap=True, color="darkblue")
        
        # Hide the graph axes
        ax.axis('off')
        
        # Draw the canvas onto the Tkinter window
        canvas = FigureCanvasTkAgg(fig, master=preview_win)
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.pack(expand=True, fill="both")
        canvas.draw()