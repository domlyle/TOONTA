import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3

class RewardsManager:
    """
    Handles the calculation and display of user achievements, badges, and certificates.
    """
    def __init__(self, parent_frame, db_connection, current_user):
        self.inner_frame = tk.Frame(parent_frame)
        self.inner_frame.pack(fill="both", expand=True)
        self.frame = self.inner_frame
        self.conn = db_connection
        self.current_user = current_user
        
        # Dictionary to hold the dynamically calculated user stats
        self.user_stats = {
            "exams_taken": 0, 
            "perfect_scores": 0, 
            "total_correct": 0
        }
        
        self.setup_screen()

    def clear_frame(self):
        """Clears the current view inside the frame."""
        for widget in self.frame.winfo_children():
            widget.destroy()

    def calculate_stats(self):
        """Queries the database to calculate total achievements for the current user."""
        cursor = self.conn.cursor()
        # Fetch all leaderboard entries for the current user
        cursor.execute("SELECT score, total_items FROM leaderboard WHERE player_name=?", (self.current_user,))
        records = cursor.fetchall()

        self.user_stats["exams_taken"] = len(records)
        
        for record in records:
            score = record[0]
            total_items = record[1]
            self.user_stats["total_correct"] += score
            
            # Check if they got a perfect score (100%)
            if score == total_items and total_items > 0:
                self.user_stats["perfect_scores"] += 1

    def setup_screen(self):
        """Builds the GUI for the badges and rewards."""
        self.clear_frame()
        self.calculate_stats()

        tk.Label(self.frame, text=f"{self.current_user}'s Rewards Hub", font=("Helvetica", 16, "bold")).pack(pady=20)

        # --- Section 1: Stats Summary ---
        stats_text = (f"Exams Taken: {self.user_stats['exams_taken']}   |   "
                      f"Perfect Scores: {self.user_stats['perfect_scores']}   |   "
                      f"Total Correct: {self.user_stats['total_correct']}")
        tk.Label(self.frame, text=stats_text, font=("Helvetica", 12, "italic"), bg="lightyellow", relief="ridge", padx=10, pady=5).pack(pady=10)

        # --- Section 2: Badges Grid ---
        badge_frame = tk.Frame(self.frame)
        badge_frame.pack(pady=10)

        # Define the unlock criteria for each badge
        badges = [
            {"name": "The Initiate", "desc": "Take 1 Mock Exam", "unlocked": self.user_stats["exams_taken"] >= 1},
            {"name": "Patintero Master", "desc": "Take 3 Mock Exams", "unlocked": self.user_stats["exams_taken"] >= 3},
            {"name": "Empire Leader", "desc": "Get 1 Perfect Score", "unlocked": self.user_stats["perfect_scores"] >= 1},
            {"name": "ECE Wizard", "desc": "20 Total Correct Answers", "unlocked": self.user_stats["total_correct"] >= 20}
        ]

        row_num, col_num = 0, 0
        all_unlocked = True
        
        # Generate the badge squares dynamically
        for b in badges:
            color = "gold" if b["unlocked"] else "lightgray"
            status = "UNLOCKED" if b["unlocked"] else "LOCKED"
            if not b["unlocked"]: 
                all_unlocked = False

            # Create a fixed-size square for the badge
            f = tk.Frame(badge_frame, bd=3, relief="raised", bg=color, width=160, height=110)
            f.grid(row=row_num, column=col_num, padx=15, pady=15)
            f.pack_propagate(False) # Prevents the frame from shrinking around the text

            tk.Label(f, text=b["name"], font=("Helvetica", 11, "bold"), bg=color).pack(pady=(10, 5))
            tk.Label(f, text=b["desc"], font=("Helvetica", 9), bg=color).pack(pady=2)
            tk.Label(f, text=status, font=("Helvetica", 8, "italic"), bg=color).pack(pady=2)

            col_num += 1
            if col_num > 1: # Move to the next row after 2 columns
                col_num = 0
                row_num += 1

        # --- Section 3: Certificate Unlock ---
        if all_unlocked:
            tk.Button(self.frame, text="Claim Certificate of Mastery", bg="cyan", font=("Helvetica", 12, "bold"), command=self.show_certificate).pack(pady=20)
        else:
            tk.Label(self.frame, text="Unlock all badges to earn your Certificate!", font=("Helvetica", 10)).pack(pady=20)

    def show_certificate(self):
        """Pops up a congratulatory certificate if all badges are earned."""
        cert_win = tk.Toplevel(self.frame)
        cert_win.title("Certificate of Mastery")
        cert_win.geometry("550x400")
        cert_win.configure(bg="white")
        
        # Add a decorative border frame
        border = tk.Frame(cert_win, bg="white", bd=10, relief="double")
        border.pack(expand=True, fill="both", padx=20, pady=20)

        tk.Label(border, text="CERTIFICATE OF MASTERY", font=("Times New Roman", 22, "bold"), bg="white", fg="darkblue").pack(pady=(30, 10))
        tk.Label(border, text="This proudly certifies that", font=("Times New Roman", 14), bg="white").pack(pady=10)
        
        # Display the user's name prominently
        tk.Label(border, text=self.current_user, font=("Times New Roman", 20, "bold", "italic"), bg="white", fg="black").pack(pady=10)
        
        tk.Label(border, text="has unlocked all TOONTA achievements and reached", font=("Times New Roman", 14), bg="white").pack(pady=10)
        tk.Label(border, text="Ultimate Wizard Status!", font=("Times New Roman", 16, "bold"), bg="white", fg="goldenrod").pack(pady=10)