import datetime
from rewards_manager import RewardsManager
from leaderboard_manager import LeaderboardManager
from play_manager import MockExam
from active_recall import ActiveRecall
from contest_manager import ContestMode # ADDED THIS
import tkinter as tk
import database
from user_manager import UserProfile
from question_manager import QuestionManager

class ToontaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("TOONTA - Interactive Study App")
        self.root.geometry("900x700")
        
        self.conn = database.setup_database()
        self.main_frame = tk.Frame(self.root)
        self.main_frame.pack(expand=True, fill="both")
        
        self.current_user = None # ADDED THIS to track who is logged in
        
        self.show_profile_screen()

    def clear_frame(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()

    def show_profile_screen(self):
        self.clear_frame()
        # Pass a wrapper function so we can capture the logged-in username
        UserProfile(self.main_frame, self.conn, self.on_login_success)

    def on_login_success(self, username):
        """Saves the username, calculates the streak, and moves to the dashboard."""
        self.current_user = username
        self.update_streak()
        self.create_dashboard()

    def update_streak(self):
        """Calculates if the user's streak continues or resets based on the date."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT last_study_date, current_streak FROM users WHERE name=?", (self.current_user,))
        result = cursor.fetchone()
        
        today = datetime.date.today().isoformat()
        yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        
        self.streak = 0
        
        if result:
            last_date, current_streak = result
            if not current_streak: 
                current_streak = 0
                
            if last_date == today:
                # They already logged in today, keep the same streak
                self.streak = current_streak
            elif last_date == yesterday:
                # They logged in yesterday, streak continues!
                self.streak = current_streak + 1
            else:
                # They missed a day, streak resets to 1
                self.streak = 1
                
            # Save the updated streak and today's date back to the database
            cursor.execute("UPDATE users SET last_study_date=?, current_streak=? WHERE name=?", (today, self.streak, self.current_user))
            self.conn.commit()

    def create_dashboard(self):
        """Builds the main navigation hub."""
        self.clear_frame()
            
        tk.Label(self.main_frame, text=f"TOONTA Dashboard - {self.current_user}", font=("Helvetica", 18, "bold")).pack(pady=(30, 5))
        
        # Display the fiery streak counter
        if self.streak > 0:
            tk.Label(self.main_frame, text=f"🔥 {self.streak} Day Study Streak! 🔥", font=("Helvetica", 12, "bold"), fg="darkorange").pack(pady=(0, 20))
        else:
            tk.Label(self.main_frame, text="Start your first study streak today!", font=("Helvetica", 10, "italic"), fg="gray").pack(pady=(0, 20))
        
        tk.Button(self.main_frame, text="1. Add / Edit Question Bank", width=35, command=self.open_question_manager).pack(pady=10)
        tk.Button(self.main_frame, text="2. Play: Active Recall Mode", width=35, command=self.open_active_recall).pack(pady=10)
        tk.Button(self.main_frame, text="3. Play: Mock Exam Mode", width=35, command=self.open_mock_exam).pack(pady=10)
        tk.Button(self.main_frame, text="4. Contest Mode (QR Leaderboard)", width=35, command=self.open_contest_mode).pack(pady=10)
        tk.Button(self.main_frame, text="5. My Badges & Certificates", width=35, command=self.open_rewards).pack(pady=10)
        
        # --- NEW: Switch Profile / Back Button ---
        tk.Button(self.main_frame, text="<- Switch Profile", command=self.show_profile_screen, bg="lightcoral", fg="white", font=("Helvetica", 10, "bold")).pack(pady=20)
    
    def open_question_manager(self):
        self.clear_frame()
        tk.Button(self.main_frame, text="<- Back to Dashboard", command=self.create_dashboard).pack(anchor="nw", padx=10, pady=10)
        QuestionManager(self.main_frame, self.conn)

    def open_active_recall(self):
        self.clear_frame()
        tk.Button(self.main_frame, text="<- Back to Dashboard", command=self.create_dashboard).pack(anchor="nw", padx=10, pady=10)
        ActiveRecall(self.main_frame, self.conn)

    def open_mock_exam(self):
        self.clear_frame()
        tk.Button(self.main_frame, text="<- Back to Dashboard", command=self.create_dashboard).pack(anchor="nw", padx=10, pady=10)
        MockExam(self.main_frame, self.conn)
        
    def open_contest_mode(self):
        """Loads the Contest Mode GUI."""
        self.clear_frame()
        tk.Button(self.main_frame, text="<- Back to Dashboard", command=self.create_dashboard).pack(anchor="nw", padx=10, pady=10)
        # Pass the current user so the QR code knows who played!
        ContestMode(self.main_frame, self.conn, self.current_user)

    def open_leaderboard(self):
     """Loads the Leaderboard & Scanner GUI."""
     self.clear_frame()
     tk.Button(self.main_frame, text="<- Back to Dashboard", command=self.create_dashboard).pack(anchor="nw", padx=10, pady=10)
     LeaderboardManager(self.main_frame, self.conn)

    def open_rewards(self):
     """Loads the Rewards and Badges GUI."""
     self.clear_frame()
     tk.Button(self.main_frame, text="<- Back to Dashboard", command=self.create_dashboard).pack(anchor="nw", padx=10, pady=10)
     RewardsManager(self.main_frame, self.conn, self.current_user)

if __name__ == "__main__":
    root = tk.Tk()
    app = ToontaApp(root)
    root.mainloop()