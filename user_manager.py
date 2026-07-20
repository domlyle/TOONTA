import tkinter as tk
from tkinter import messagebox
import sqlite3

class UserProfile:
    """Handles the user registration and profile selection GUI."""
    def __init__(self, parent_frame, db_connection, on_complete_callback):
        self.inner_frame = tk.Frame(parent_frame)
        self.inner_frame.pack(fill="both", expand=True)
        self.frame = self.inner_frame
        self.conn = db_connection
        self.on_complete = on_complete_callback
        
        self.setup_ui()

    def clear_frame(self):
        """Clears the current view inside the frame."""
        for widget in self.frame.winfo_children():
            widget.destroy()

    def setup_ui(self):
        self.clear_frame()
        
        tk.Label(self.frame, text="Choose or Create Your TOONTA Profile", font=("Helvetica", 16, "bold")).pack(pady=20)
        
        # --- Section 1: Load Existing Profiles ---
        tk.Label(self.frame, text="Select Existing Profile:", font=("Helvetica", 12, "bold")).pack(pady=5)
        
        # Fetch users from the database
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM users")
        users = cursor.fetchall()
        
        if users:
            # Generate a button for every user found in the database
            for user in users:
                name = user[0]
                tk.Button(self.frame, text=name, width=30, bg="lightblue", font=("Helvetica", 10),
                          command=lambda n=name: self.select_user(n)).pack(pady=2)
        else:
            tk.Label(self.frame, text="No profiles found. Please create one below.", font=("Helvetica", 10, "italic")).pack(pady=5)
            
        tk.Label(self.frame, text="-"*60).pack(pady=20)
        
        # --- Section 2: Create New Profile ---
        tk.Label(self.frame, text="Or Create a New Profile:", font=("Helvetica", 12, "bold")).pack(pady=5)
        
        tk.Label(self.frame, text="Full Name:").pack(pady=2)
        self.name_entry = tk.Entry(self.frame, width=35)
        self.name_entry.pack(pady=2)
        
        tk.Label(self.frame, text="Course:").pack(pady=2)
        self.course_entry = tk.Entry(self.frame, width=35)
        self.course_entry.pack(pady=2)
        
        tk.Button(self.frame, text="Save & Proceed", command=self.save_user, bg="lightgreen", font=("Helvetica", 10, "bold")).pack(pady=15)

    def select_user(self, name):
        """Action when an existing profile is clicked."""
        messagebox.showinfo("Welcome Back", f"Welcome back, {name}!")
        # We added 'name' inside the parentheses here!
        self.on_complete(name)

    def save_user(self):
        """Action when creating a new profile."""
        name = self.name_entry.get().strip()
        course = self.course_entry.get().strip()
        
        if not name or not course:
            messagebox.showwarning("Missing Data", "Please fill out all fields.")
            return
            
        # Save the new user to the database
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO users (name, course) VALUES (?, ?)", (name, course))
        self.conn.commit()
        
        messagebox.showinfo("Success", f"Profile created for {name}!")
        # We added 'name' inside the parentheses here!
        self.on_complete(name)