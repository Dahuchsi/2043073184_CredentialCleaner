import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import subprocess
import re
import threading

class CredentialCleaner:
    def __init__(self, root):
        self.root = root
        self.root.title("Windows Credential Manager Cleaner")
        self.root.geometry("600x500")
        
        # Main frame
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Search pattern input
        ttk.Label(main_frame, text="Search Pattern:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.pattern_var = tk.StringVar(value="Xbl|2043073184")
        pattern_entry = ttk.Entry(main_frame, textvariable=self.pattern_var, width=30)
        pattern_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Buttons frame
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=1, column=0, columnspan=2, pady=(5, 10), sticky=(tk.W, tk.E))
        
        ttk.Button(button_frame, text="Scan for Credentials", command=self.scan_credentials).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Delete Selected", command=self.delete_selected).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Select All", command=self.select_all).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(button_frame, text="Clear Selection", command=self.clear_selection).pack(side=tk.LEFT)
        
        # Results area with checkboxes
        results_frame = ttk.LabelFrame(main_frame, text="Found Credentials", padding="5")
        results_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        # Scrollable frame for checkboxes
        self.canvas = tk.Canvas(results_frame)
        scrollbar = ttk.Scrollbar(results_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Status/Log area
        log_frame = ttk.LabelFrame(main_frame, text="Status Log", padding="5")
        log_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, width=70)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure main frame row weights
        main_frame.rowconfigure(3, weight=1)
        
        self.credentials = []
        self.credential_vars = []
        
        self.log("Ready. Enter a search pattern and click 'Scan for Credentials'.")
        self.log("Warning: This will modify Windows Credential Manager. Use at your own risk!")
    
    def log(self, message):
        """Add message to log area"""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def scan_credentials(self):
        """Scan for credentials matching the pattern"""
        self.log("Scanning for credentials...")
        
        # Clear previous results
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.credentials.clear()
        self.credential_vars.clear()
        
        def scan_thread():
            try:
                # Run cmdkey /list to get all credentials
                result = subprocess.run(['cmdkey', '/list'], 
                                      capture_output=True, text=True, shell=False)
                
                if result.returncode != 0:
                    self.log(f"Error running cmdkey: {result.stderr}")
                    return
                
                # Parse the output to find matching credentials
                pattern = self.pattern_var.get()
                lines = result.stdout.split('\n')
                
                current_target = None
                for line in lines:
                    line = line.strip()
                    if line.startswith('Target:'):
                        current_target = line.replace('Target:', '').strip()
                        if pattern in current_target:
                            self.credentials.append(current_target)
                
                # Update UI in main thread
                self.root.after(0, self.update_results_ui)
                
            except Exception as e:
                self.root.after(0, lambda: self.log(f"Error scanning credentials: {str(e)}"))
        
        threading.Thread(target=scan_thread, daemon=True).start()
    
    def update_results_ui(self):
        """Update the UI with found credentials"""
        if not self.credentials:
            self.log("No matching credentials found.")
            return
        
        self.log(f"Found {len(self.credentials)} matching credentials:")
        
        # Create checkboxes for each credential
        for i, cred in enumerate(self.credentials):
            var = tk.BooleanVar()
            self.credential_vars.append(var)
            
            cb = ttk.Checkbutton(self.scrollable_frame, text=cred, variable=var)
            cb.grid(row=i, column=0, sticky=tk.W, padx=5, pady=2)
            
            self.log(f"  - {cred}")
        
        # Update scroll region
        self.scrollable_frame.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def select_all(self):
        """Select all checkboxes"""
        for var in self.credential_vars:
            var.set(True)
    
    def clear_selection(self):
        """Clear all checkboxes"""
        for var in self.credential_vars:
            var.set(False)
    
    def delete_selected(self):
        """Delete selected credentials"""
        selected_creds = []
        for i, var in enumerate(self.credential_vars):
            if var.get():
                selected_creds.append(self.credentials[i])
        
        if not selected_creds:
            messagebox.showwarning("No Selection", "Please select at least one credential to delete.")
            return
        
        # Confirm deletion
        if not messagebox.askyesno("Confirm Deletion", 
                                  f"Are you sure you want to delete {len(selected_creds)} credential(s)?\n\n"
                                  "This action cannot be undone!"):
            return
        
        self.log(f"Starting deletion of {len(selected_creds)} credentials...")
        
        def delete_thread():
            success_count = 0
            error_count = 0
            
            for cred in selected_creds:
                try:
                    # Use cmdkey /delete to remove the credential
                    # Don't use shell=True to avoid command line parsing issues with special characters
                    result = subprocess.run(['cmdkey', '/delete', cred], 
                                          capture_output=True, text=True, shell=False)
                    
                    if result.returncode == 0:
                        self.root.after(0, lambda c=cred: self.log(f"✓ Deleted: {c}"))
                        success_count += 1
                    else:
                        self.root.after(0, lambda c=cred, e=result.stderr: 
                                       self.log(f"✗ Failed to delete {c}: {e}"))
                        error_count += 1
                        
                except Exception as e:
                    self.root.after(0, lambda c=cred, e=str(e): 
                                   self.log(f"✗ Error deleting {c}: {e}"))
                    error_count += 1
            
            # Final summary
            self.root.after(0, lambda: self.log(f"\nDeletion complete: {success_count} successful, {error_count} failed"))
            self.root.after(0, lambda: messagebox.showinfo("Deletion Complete", 
                                                           f"Deleted {success_count} credentials.\n"
                                                           f"{error_count} failed."))
        
        threading.Thread(target=delete_thread, daemon=True).start()

def main():
    root = tk.Tk()
    app = CredentialCleaner(root)
    root.mainloop()

if __name__ == "__main__":
    main()