import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import json
import cv2

class LeaderboardManager:
    """
    Handles displaying the Contest Leaderboard and scanning QR codes.
    """
    def __init__(self, parent_frame, db_connection):
        self.inner_frame = tk.Frame(parent_frame)
        self.inner_frame.pack(fill="both", expand=True)
        self.frame = self.inner_frame
        self.conn = db_connection
        self.setup_screen()

    def clear_frame(self):
        """Clears the current view inside the frame."""
        for widget in self.frame.winfo_children():
            widget.destroy()

    def setup_screen(self):
        """Builds the Leaderboard GUI."""
        self.clear_frame()
        tk.Label(self.frame, text="Contest Leaderboard", font=("Helvetica", 16, "bold")).pack(pady=20)

        # Create the Leaderboard Table
        columns = ("Rank", "Player", "Score", "Total Items")
        self.tree = ttk.Treeview(self.frame, columns=columns, show="headings", height=10)
        
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="center")
        
        self.tree.pack(pady=10)
        
        # Load the data into the table
        self.load_leaderboard()

        btn_frame = tk.Frame(self.frame)
        btn_frame.pack(pady=15)

        tk.Button(btn_frame, text="Scan QR Code", command=self.scan_qr, bg="lightgreen", font=("Helvetica", 12, "bold")).pack(side="left", padx=10)

    def load_leaderboard(self):
        """Fetches the scores from the database and sorts them by highest score."""
        # Clear existing items in the table
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        cursor = self.conn.cursor()
        # Sort by score descending to rank the best players at the top
        cursor.execute("SELECT player_name, score, total_items FROM leaderboard ORDER BY score DESC")
        records = cursor.fetchall()

        for index, record in enumerate(records):
            self.tree.insert("", tk.END, values=(index + 1, record[0], record[1], record[2]))

    def scan_qr(self):
        """Opens the webcam, detects a QR code, and extracts the JSON data."""
        messagebox.showinfo("Scanner Starting", "The camera will now open.\nHold a TOONTA QR code up to the camera.\nPress 'q' on your keyboard to cancel.")
        
        # Initialize the webcam and OpenCV's built-in QR detector
        cap = cv2.VideoCapture(0)
        detector = cv2.QRCodeDetector()
        scanned_data = None
        
        while True:
            ret, img = cap.read()
            if not ret:
                break
            
            # Detect and decode the QR code in the current frame
            data, bbox, _ = detector.detectAndDecode(img)
            if data:
                scanned_data = data
                break
            
            # Show the live camera feed
            cv2.imshow("TOONTA QR Scanner (Press 'q' to exit)", img)
            
            # Break the loop if the user presses 'q'
            if cv2.waitKey(1) == ord('q'):
                break
                
        cap.release()
        cv2.destroyAllWindows()

        # If data was successfully scanned, process it
        if scanned_data:
            try:
                # Convert the JSON string back into a Python dictionary
                contest_data = json.loads(scanned_data)
                player = contest_data.get("player", "Unknown")
                score = contest_data.get("score", 0)
                total_items = contest_data.get("total_items", 0)
                
                # Save the scanned result to the database
                cursor = self.conn.cursor()
                cursor.execute("INSERT INTO leaderboard (player_name, score, total_items) VALUES (?, ?, ?)", (player, score, total_items))
                self.conn.commit()
                
                messagebox.showinfo("Success", f"Successfully scanned and added {player}'s score of {score}/{total_items}!")
                self.load_leaderboard() # Refresh the table
            except Exception:
                messagebox.showerror("Error", "Failed to read QR code data. Please ensure it is a valid TOONTA QR code.")