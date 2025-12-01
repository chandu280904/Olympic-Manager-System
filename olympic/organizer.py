import json
import os
import cv2
from pyzbar.pyzbar import decode
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
from tkcalendar import DateEntry
import base64
import pandas as pd

class EventOrganizer:
    def __init__(self):
        self.organizer_file = "organizer.json"
        self.user_file = "user.json"
        self.load_data()

    def load_data(self):
        # Load organizer data
        if os.path.exists(self.organizer_file):
            with open(self.organizer_file, 'r') as f:
                self.organizer_data = json.load(f)
        else:
            self.organizer_data = {"events": [], "credentials": []}

        # Load user data
        if os.path.exists(self.user_file):
            with open(self.user_file, 'r') as f:
                self.user_data = json.load(f)
        else:
            self.user_data = {"bookings": []}

    def save_organizer_data(self):
        with open(self.organizer_file, 'w') as f:
            json.dump(self.organizer_data, f, indent=4)

    def check_venue_availability(self, venue, start_time, duration_hours):
        """Check if venue is available at the specified time with 2-hour buffer"""
        event_start = datetime.strptime(start_time, "%Y-%m-%d %H:%M")
        event_end = event_start + timedelta(hours=duration_hours)
        buffer_before = event_start - timedelta(hours=2)
        buffer_after = event_end + timedelta(hours=2)

        for event in self.organizer_data["events"]:
            if event["venue"] == venue:
                existing_start = datetime.strptime(event["start_time"], "%Y-%m-%d %H:%M")
                existing_end = existing_start + timedelta(hours=float(event["duration_hours"]))
                
                # Check if there's any overlap including buffer time
                if (buffer_before <= existing_end and buffer_after >= existing_start):
                    return False, f"Venue is occupied from {existing_start} to {existing_end}"
        return True, "Venue is available"

    def create_event(self, event_name, venue, start_time, duration_hours, total_seats, username, password):
        """Create a new event with organizer credentials and timing details"""
        # Check venue availability
        is_available, message = self.check_venue_availability(venue, start_time, float(duration_hours))
        if not is_available:
            return False, message

        event = {
            "event_id": len(self.organizer_data["events"]) + 1,
            "event_name": event_name,
            "venue": venue,
            "start_time": start_time,
            "duration_hours": duration_hours,
            "total_seats": total_seats,
            "available_seats": total_seats,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        credentials = {
            "username": username,
            "password": password,  # In production, use proper password hashing
            "event_id": event["event_id"]
        }

        self.organizer_data["events"].append(event)
        self.organizer_data["credentials"].append(credentials)
        self.save_organizer_data()
        return True, event["event_id"]

    def view_bookings(self, event_id):
        """View all bookings for a specific event"""
        bookings = []
        event = next((e for e in self.organizer_data["events"] if e["event_id"] == event_id), None)
        if not event:
            return [], None
            
        total_seats = event["total_seats"]
        occupied_seats = 0
        attended_count = 0  # Track number of scanned/used tickets
        
        for booking in self.user_data["bookings"]:
            if booking["event_id"] == event_id:
                # Decode hashed values if they exist
                booking_data = {}
                try:
                    # Handle both hashed and non-hashed data formats
                    if "name_hash" in booking:
                        booking_data["name"] = base64.b64decode(booking["name_hash"]).decode('utf-8')
                        booking_data["email"] = base64.b64decode(booking["email_hash"]).decode('utf-8')
                        booking_data["mobile"] = base64.b64decode(booking["mobile_hash"]).decode('utf-8')
                    else:
                        booking_data["name"] = booking.get("name", "N/A")
                        booking_data["email"] = booking.get("email", "N/A")
                        booking_data["mobile"] = booking.get("mobile", "N/A")
                    
                    # Add other booking details
                    booking_data["booking_id"] = booking["booking_id"]
                    booking_data["booking_time"] = booking["booking_time"]
                    booking_data["used"] = booking.get("used", False)
                    
                    # Count attended (scanned tickets)
                    if booking_data["used"]:
                        attended_count += 1
                    
                    bookings.append(booking_data)
                    occupied_seats += 1
                except Exception as e:
                    print(f"Error decoding booking data: {str(e)}")
                    continue
                
        return bookings, {
            "total": total_seats,
            "occupied": occupied_seats,
            "available": total_seats - occupied_seats,
            "attended": attended_count
        }

    def export_bookings_to_excel(self, event_id, filepath):
        """Export bookings for a specific event to Excel"""
        bookings, seats_info = self.view_bookings(event_id)
        if not bookings:
            return False, "No bookings found for this event"
            
        # Create DataFrame with decoded data
        df = pd.DataFrame([{
            'Name': b.get('name', 'N/A'),
            'Email': b.get('email', 'N/A'),
            'Mobile': b.get('mobile', 'N/A'),
            'Booking ID': b.get('booking_id', 'N/A'),
            'Booking Time': b.get('booking_time', 'N/A'),
            'Used': b.get('used', False)
        } for b in bookings])
        
        # Export to Excel
        try:
            df.to_excel(filepath, index=False)
            return True, "Export successful"
        except Exception as e:
            return False, f"Export failed: {str(e)}"

    def validate_qr_code(self):
        """Scan and validate QR code using webcam"""
        cap = cv2.VideoCapture(0)
        
        while True:
            ret, frame = cap.read()
            if not ret:
                continue

            # Find QR codes in frame
            decoded_objects = decode(frame)
            
            for obj in decoded_objects:
                try:
                    # Decode base64 and parse JSON
                    qr_data = json.loads(base64.b64decode(obj.data).decode('utf-8'))
                    
                    # Check if QR code is valid for any event
                    for booking in self.user_data["bookings"]:
                        if (booking["booking_id"] == qr_data["booking_id"]):
                            if not booking.get("used", False):
                                # Find event details
                                event = next((e for e in self.organizer_data["events"] 
                                           if e["event_id"] == booking["event_id"]), None)
                                if not event:
                                    continue
                                
                                booking["used"] = True
                                # Save updated user data
                                with open(self.user_file, 'w') as f:
                                    json.dump(self.user_data, f, indent=4)
                                cap.release()
                                cv2.destroyAllWindows()
                                return True, f"Ticket validated successfully for event: {event['event_name']}"
                            else:
                                cap.release()
                                cv2.destroyAllWindows()
                                return False, "Ticket has already been used!"
                except:
                    continue

            # Display the frame
            cv2.imshow('QR Code Scanner (Press q to quit)', frame)
            
            # Break loop with 'q' key
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()
        return False, "QR code scanning cancelled"

class EventOrganizerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Olympic Event Organizer System")
        self.root.geometry("800x600")
        
        self.organizer = EventOrganizer()
        
        # Create main frame
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Create and pack widgets
        self.create_widgets()
        
    def create_widgets(self):
        # Title
        title_label = ttk.Label(self.main_frame, text="Olympic Event Organizer System", 
                               font=('Helvetica', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=20)
        
        # Buttons
        ttk.Button(self.main_frame, text="Create New Event", 
                  command=self.show_create_event_window).grid(row=1, column=0, pady=10, padx=5)
        ttk.Button(self.main_frame, text="View Bookings", 
                  command=self.show_view_bookings_window).grid(row=1, column=1, pady=10, padx=5)
        ttk.Button(self.main_frame, text="Scan QR Code", 
                  command=self.start_qr_scanning).grid(row=2, column=0, columnspan=2, pady=10)
        
    def show_create_event_window(self):
        create_window = tk.Toplevel(self.root)
        create_window.title("Create New Event")
        create_window.geometry("500x500")
        
        # Create form
        ttk.Label(create_window, text="Event Name:").grid(row=0, column=0, pady=5, padx=5)
        event_name = ttk.Entry(create_window)
        event_name.grid(row=0, column=1, pady=5, padx=5)
        
        ttk.Label(create_window, text="Venue:").grid(row=1, column=0, pady=5, padx=5)
        venue = ttk.Entry(create_window)
        venue.grid(row=1, column=1, pady=5, padx=5)
        
        ttk.Label(create_window, text="Date:").grid(row=2, column=0, pady=5, padx=5)
        date_picker = DateEntry(create_window, width=12, background='darkblue',
                              foreground='white', borderwidth=2)
        date_picker.grid(row=2, column=1, pady=5, padx=5)
        
        ttk.Label(create_window, text="Time (HH:MM):").grid(row=3, column=0, pady=5, padx=5)
        time_entry = ttk.Entry(create_window)
        time_entry.grid(row=3, column=1, pady=5, padx=5)
        
        ttk.Label(create_window, text="Duration (hours):").grid(row=4, column=0, pady=5, padx=5)
        duration = ttk.Entry(create_window)
        duration.grid(row=4, column=1, pady=5, padx=5)
        
        ttk.Label(create_window, text="Total Seats:").grid(row=5, column=0, pady=5, padx=5)
        total_seats = ttk.Entry(create_window)
        total_seats.grid(row=5, column=1, pady=5, padx=5)
        
        ttk.Label(create_window, text="Username:").grid(row=6, column=0, pady=5, padx=5)
        username = ttk.Entry(create_window)
        username.grid(row=6, column=1, pady=5, padx=5)
        
        ttk.Label(create_window, text="Password:").grid(row=7, column=0, pady=5, padx=5)
        password = ttk.Entry(create_window, show="*")
        password.grid(row=7, column=1, pady=5, padx=5)
        
        def submit():
            try:
                # Combine date and time
                date = date_picker.get_date()
                time_str = time_entry.get()
                try:
                    hour, minute = map(int, time_str.split(':'))
                    start_time = datetime(date.year, date.month, date.day, hour, minute).strftime("%Y-%m-%d %H:%M")
                except:
                    messagebox.showerror("Error", "Please enter time in HH:MM format!")
                    return

                success, result = self.organizer.create_event(
                    event_name.get(),
                    venue.get(),
                    start_time,
                    float(duration.get()),
                    int(total_seats.get()),
                    username.get(),
                    password.get()
                )
                
                if success:
                    messagebox.showinfo("Success", f"Event created successfully! Event ID: {result}")
                    create_window.destroy()
                else:
                    messagebox.showerror("Error", result)
            except ValueError as e:
                messagebox.showerror("Error", "Please enter valid values!")
        
        ttk.Button(create_window, text="Create Event", command=submit).grid(
            row=8, column=0, columnspan=2, pady=20)
        
    def show_view_bookings_window(self):
        view_window = tk.Toplevel(self.root)
        view_window.title("View Bookings")
        view_window.geometry("800x600")
        
        # Create frame for event selection
        selection_frame = ttk.Frame(view_window)
        selection_frame.grid(row=0, column=0, columnspan=4, pady=10, padx=10, sticky='ew')
        
        # Event selection dropdown
        ttk.Label(selection_frame, text="Select Event:").grid(row=0, column=0, pady=5, padx=5)
        
        # Create a dictionary of events for the dropdown
        events_dict = {}
        for event in self.organizer.organizer_data["events"]:
            event_text = f"{event['event_name']} (ID: {event['event_id']}) - {event['venue']}"
            events_dict[event_text] = event['event_id']
        
        # Create the Combobox
        event_combobox = ttk.Combobox(selection_frame, width=50)
        event_combobox['values'] = list(events_dict.keys())
        event_combobox.grid(row=0, column=1, pady=5, padx=5)
        
        # Create info frame for statistics
        info_frame = ttk.Frame(view_window)
        info_frame.grid(row=1, column=0, columnspan=4, pady=5, padx=10, sticky='ew')
        
        # Create labels for statistics
        seats_info_label = ttk.Label(info_frame, text="")
        seats_info_label.pack(side=tk.LEFT, padx=5)
        
        attendance_info_label = ttk.Label(info_frame, text="", foreground='dark green')
        attendance_info_label.pack(side=tk.LEFT, padx=5)
        
        # Create Treeview for bookings
        tree = ttk.Treeview(view_window, columns=('Name', 'Email', 'Mobile', 'Booking ID', 'Time', 'Used'),
                           show='headings')
        
        # Set column headings
        for col in tree['columns']:
            tree.heading(col, text=col)
            tree.column(col, width=100)
        
        tree.grid(row=2, column=0, columnspan=4, pady=10, padx=10)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(view_window, orient=tk.VERTICAL, command=tree.yview)
        scrollbar.grid(row=2, column=4, sticky='ns')
        tree.configure(yscrollcommand=scrollbar.set)
        
        def export_to_excel():
            if not event_combobox.get():
                messagebox.showerror("Error", "Please select an event first!")
                return
                
            try:
                event_id = events_dict[event_combobox.get()]
                filepath = filedialog.asksaveasfilename(
                    defaultextension='.xlsx',
                    filetypes=[("Excel files", "*.xlsx")],
                    title="Save Bookings Export"
                )
                if filepath:
                    success, message = self.organizer.export_bookings_to_excel(event_id, filepath)
                    if success:
                        messagebox.showinfo("Success", "Bookings exported successfully!")
                    else:
                        messagebox.showerror("Error", message)
            except Exception as e:
                messagebox.showerror("Error", f"Export failed: {str(e)}")
        
        def view_bookings():
            if not event_combobox.get():
                messagebox.showerror("Error", "Please select an event first!")
                return
                
            try:
                event_id = events_dict[event_combobox.get()]
                bookings, seats_info = self.organizer.view_bookings(event_id)
                
                # Clear existing items
                for item in tree.get_children():
                    tree.delete(item)
                
                if seats_info:
                    # Update seats information
                    seats_info_label.config(
                        text=f"Seats - Total: {seats_info['total']}, Booked: {seats_info['occupied']}, Available: {seats_info['available']}"
                    )
                    # Update attendance information
                    attendance_percentage = (seats_info['attended'] / seats_info['occupied'] * 100) if seats_info['occupied'] > 0 else 0
                    attendance_info_label.config(
                        text=f"Attendance: {seats_info['attended']} checked in ({attendance_percentage:.1f}%)"
                    )
                else:
                    seats_info_label.config(text="Event not found")
                    attendance_info_label.config(text="")
                    return
                
                # Add bookings to treeview
                for booking in bookings:
                    tree.insert('', 'end', values=(
                        booking.get('name', 'N/A'),
                        booking.get('email', 'N/A'),
                        booking.get('mobile', 'N/A'),
                        booking.get('booking_id', 'N/A'),
                        booking.get('booking_time', 'N/A'),
                        'Checked In' if booking.get('used', False) else 'Not Checked In'
                    ))
            except Exception as e:
                messagebox.showerror("Error", f"Failed to view bookings: {str(e)}")
        
        # Buttons
        button_frame = ttk.Frame(selection_frame)
        button_frame.grid(row=0, column=2, pady=5, padx=5)
        
        ttk.Button(button_frame, text="View Bookings", command=view_bookings).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Export to Excel", command=export_to_excel).pack(side=tk.LEFT, padx=5)
        
        # Bind the combobox selection to automatically view bookings
        def on_select(event):
            view_bookings()
        
        event_combobox.bind('<<ComboboxSelected>>', on_select)
        
    def start_qr_scanning(self):
        success, message = self.organizer.validate_qr_code()
        messagebox.showinfo("Scan Result", message)

def main():
    root = tk.Tk()
    app = EventOrganizerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main() 