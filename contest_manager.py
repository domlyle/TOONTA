import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import random
import time
import json
import qrcode
import cv2
from PIL import Image, ImageTk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class ContestMode:
    """
    Handles the Contest Mode, detailed statistics, QR generation, and live scanning.
    """
    def __init__(self, parent_frame, db_connection, current_user):
        # --- FIX: Create an inner frame to protect the Back Button ---
        self.inner_frame = tk.Frame(parent_frame)
        self.inner_frame.pack(fill="both", expand=True)
        self.frame = self.inner_frame # Now, all widgets go inside this safe container
        
        self.conn = db_connection
        self.current_user = current_user  
        self.cards = []
        self.current_card_index = 0
        
        # Statistics tracking
        self.start_time = 0
        self.exam_stats = [] 
        self.score = 0
        self.total_time = 0.0
        self.score_saved = False 
        
        self.setup_screen()

    def clear_frame(self):
        """Clears only the inner frame, leaving the main window's back button intact."""
        for widget in self.frame.winfo_children():
            widget.destroy()

    def setup_screen(self):
        self.clear_frame()
        tk.Label(self.frame, text="Contest Mode Setup", font=("Helvetica", 16, "bold")).pack(pady=20)

        tk.Label(self.frame, text="Select Category for the Contest:").pack(pady=5)
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT DISTINCT main_category, sub_category FROM cards")
        combo_values = [f"{row[0]} - {row[1]}" for row in cursor.fetchall()]
        
        self.cat_combobox = ttk.Combobox(self.frame, values=combo_values, state="readonly", width=40)
        if combo_values: self.cat_combobox.current(0)  
        self.cat_combobox.pack(pady=5)

        tk.Label(self.frame, text="Number of Items:").pack(pady=5)
        self.num_items_entry = ttk.Entry(self.frame, width=10)
        self.num_items_entry.insert(0, "5") 
        self.num_items_entry.pack(pady=5)

        tk.Button(self.frame, text="Start Contest!", bg="lightgreen", command=self.start_exam, font=("Helvetica", 12)).pack(pady=20)

    def start_exam(self):
        selected_cat = self.cat_combobox.get().strip()
        if not selected_cat: return
            
        main_cat, sub_cat = selected_cat.split(" - ", 1)
        
        try:
            num_items = int(self.num_items_entry.get().strip())
        except ValueError:
            messagebox.showwarning("Input Error", "Please enter a valid number.")
            return

        cursor = self.conn.cursor()
        cursor.execute("SELECT front_content, back_content FROM cards WHERE main_category=? AND sub_category=?", (main_cat, sub_cat))
        all_cards = cursor.fetchall()

        if not all_cards:
            messagebox.showinfo("No Cards", "No questions found for this category.")
            return

        random.shuffle(all_cards)
        self.cards = all_cards[:num_items]
        self.current_card_index = 0
        self.exam_stats = []
        self.score = 0
        self.total_time = 0.0
        self.score_saved = False
        
        self.show_question()

    def show_question(self):
        self.clear_frame()
        
        if self.current_card_index >= len(self.cards):
            self.show_results()
            return

        card = self.cards[self.current_card_index]
        front_text = card[0]
        self.back_text = card[1]

        tk.Label(self.frame, text=f"Contest Question {self.current_card_index + 1} of {len(self.cards)}", font=("Helvetica", 12, "bold")).pack(pady=10)
        
        fig_q, ax_q = plt.subplots(figsize=(7, 2))
        ax_q.set_xlim(0, 1)
        ax_q.set_ylim(0, 1)
        ax_q.text(0.5, 0.5, front_text, size=14, ha='center', va='center', wrap=True)
        ax_q.axis('off')
        
        self.canvas_q = FigureCanvasTkAgg(fig_q, master=self.frame)
        self.canvas_q.get_tk_widget().pack(pady=10)

        self.start_time = time.time()

        self.show_ans_btn = tk.Button(self.frame, text="Show Answer", font=("Helvetica", 12), bg="lightblue", command=self.show_answer)
        self.show_ans_btn.pack(pady=10)

    def show_answer(self):
        self.show_ans_btn.pack_forget()

        fig_a, ax_a = plt.subplots(figsize=(7, 2))
        ax_a.set_xlim(0, 1)
        ax_a.set_ylim(0, 1)
        ax_a.text(0.5, 0.5, self.back_text, size=14, ha='center', va='center', wrap=True, color="darkblue")
        ax_a.axis('off')
        
        self.canvas_a = FigureCanvasTkAgg(fig_a, master=self.frame)
        self.canvas_a.get_tk_widget().pack(pady=10)
        
        btn_frame = tk.Frame(self.frame)
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="Correct", bg="lightgreen", width=15, command=lambda: self.next_question(True)).pack(side="left", padx=10)
        tk.Button(btn_frame, text="Wrong", bg="salmon", width=15, command=lambda: self.next_question(False)).pack(side="left", padx=10)

    def next_question(self, is_correct):
        time_taken = round(time.time() - self.start_time, 2)
        
        if is_correct:
            self.score += 1
            
        self.exam_stats.append({
            "question": f"Q{self.current_card_index + 1}",
            "time_taken": time_taken,
            "correct": is_correct,
            "answer": self.back_text if not is_correct else "N/A (Correct)"
        })
        
        plt.close('all') 
        self.current_card_index += 1
        self.show_question()

    def save_own_score(self):
        if not self.score_saved:
            cursor = self.conn.cursor()
            cursor.execute("INSERT INTO leaderboard (player_name, score, total_items, total_time) VALUES (?, ?, ?, ?)", 
                           (self.current_user, self.score, len(self.cards), self.total_time))
            self.conn.commit()
            self.score_saved = True

    def show_results(self):
        self.clear_frame()
        
        self.total_time = round(sum(stat["time_taken"] for stat in self.exam_stats), 2)
        self.save_own_score()
        
        tk.Label(self.frame, text=f"Final Score: {self.score} / {len(self.cards)}", font=("Helvetica", 14, "bold")).pack(pady=(5, 0))
        tk.Label(self.frame, text=f"Total Time: {self.total_time} seconds", font=("Helvetica", 12, "italic")).pack(pady=(0, 10))
        
        tk.Label(self.frame, text="Your Detailed Statistics:", font=("Helvetica", 12, "bold")).pack(pady=2)
        stats_columns = ("Question", "Time (s)", "Result", "Correct Answer (if wrong)")
        stats_tree = ttk.Treeview(self.frame, columns=stats_columns, show="headings", height=4)
        
        for col in stats_columns:
            stats_tree.heading(col, text=col)
            
        stats_tree.column("Question", width=80, anchor="center")
        stats_tree.column("Time (s)", width=80, anchor="center")
        stats_tree.column("Result", width=80, anchor="center")
        stats_tree.column("Correct Answer (if wrong)", width=250)
        
        for stat in self.exam_stats:
            result_text = "Correct" if stat["correct"] else "Wrong"
            stats_tree.insert("", tk.END, values=(stat["question"], stat["time_taken"], result_text, stat["answer"]))
        stats_tree.pack(pady=5)
        
        tk.Label(self.frame, text="Live Leaderboard:", font=("Helvetica", 12, "bold")).pack(pady=2)
        
        lb_columns = ("Rank", "Player", "Score", "Total Items", "Total Time (s)")
        self.lb_tree = ttk.Treeview(self.frame, columns=lb_columns, show="headings", height=5)
        
        for col in lb_columns:
            self.lb_tree.heading(col, text=col)
            width = 130 if col == "Player" else 90
            self.lb_tree.column(col, width=width, anchor="center")
        self.lb_tree.pack(pady=5)
        
        self.load_leaderboard()
        
        btn_frame = tk.Frame(self.frame)
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="Generate My QR", command=self.generate_qr, bg="gold", width=15).grid(row=0, column=0, padx=5)
        tk.Button(btn_frame, text="Scan Friend's QR", command=self.scan_qr, bg="lightgreen", width=15).grid(row=0, column=1, padx=5)
        tk.Button(btn_frame, text="Return to Setup", command=self.setup_screen, width=15).grid(row=0, column=2, padx=5)

    def load_leaderboard(self):
        for item in self.lb_tree.get_children():
            self.lb_tree.delete(item)
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT player_name, score, total_items, total_time FROM leaderboard ORDER BY score DESC, total_time ASC")
        records = cursor.fetchall()

        for index, record in enumerate(records):
            self.lb_tree.insert("", tk.END, values=(index + 1, record[0], record[1], record[2], record[3]))

    def scan_qr(self):
        messagebox.showinfo("Scanner", "Camera opening. Hold a QR code to the camera. Press 'q' to cancel.")
        
        cap = cv2.VideoCapture(0)
        detector = cv2.QRCodeDetector()
        scanned_data = None
        
        while True:
            ret, img = cap.read()
            if not ret: break
            
            data, bbox, _ = detector.detectAndDecode(img)
            if data:
                scanned_data = data
                break
            
            cv2.imshow("TOONTA Scanner (Press 'q' to exit)", img)
            if cv2.waitKey(1) == ord('q'):
                break
                
        cap.release()
        cv2.destroyAllWindows()

        if scanned_data:
            try:
                contest_data = json.loads(scanned_data)
                player = contest_data.get("player", "Unknown")
                score = contest_data.get("score", 0)
                total_items = contest_data.get("total_items", 0)
                scan_total_time = contest_data.get("total_time", 0.0)
                
                cursor = self.conn.cursor()
                cursor.execute("INSERT INTO leaderboard (player_name, score, total_items, total_time) VALUES (?, ?, ?, ?)", 
                               (player, score, total_items, scan_total_time))
                self.conn.commit()
                
                messagebox.showinfo("Success", f"Added {player}'s score of {score}/{total_items} in {scan_total_time}s!")
                self.load_leaderboard() 
            except Exception:
                messagebox.showerror("Error", "Invalid QR code data.")

    def generate_qr(self):
        contest_data = {
            "player": self.current_user,
            "score": self.score,
            "total_items": len(self.cards),
            "total_time": self.total_time, 
            "stats": self.exam_stats
        }
        
        json_data = json.dumps(contest_data)
        
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(json_data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        img.save("latest_contest_qr.png")
        
        qr_win = tk.Toplevel(self.frame)
        qr_win.title("My Score QR Code")
        qr_win.geometry("400x450")
        
        tk.Label(qr_win, text="Show this to a friend to join the Leaderboard!", font=("Helvetica", 10, "bold")).pack(pady=10)
        
        photo = ImageTk.PhotoImage(Image.open("latest_contest_qr.png"))
        img_label = tk.Label(qr_win, image=photo)
        img_label.image = photo 
        img_label.pack()