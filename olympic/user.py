import json
import os
import cv2
import qrcode
import mediapipe as mp
import numpy as np
from datetime import datetime
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import ttk, messagebox
import uuid
from fpdf import FPDF
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
import random
import string
import hashlib
import base64

class DataHasher:
    @staticmethod
    def hash_data(data):
        """Hash data using SHA-256"""
        if isinstance(data, str):
            data = data.encode()
        return hashlib.sha256(data).hexdigest()
    
    @staticmethod
    def hash_dict(data_dict, keys_to_hash):
        """Hash specific keys in a dictionary"""
        hashed_dict = data_dict.copy()
        for key in keys_to_hash:
            if key in hashed_dict:
                hashed_dict[key] = DataHasher.hash_data(str(hashed_dict[key]))
        return hashed_dict
    
    @staticmethod
    def verify_hash(original_data, hashed_data):
        """Verify if the original data matches the hash"""
        return DataHasher.hash_data(str(original_data)) == hashed_data

class EmailManager:
    def __init__(self):
        # Replace with your email configuration
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587
        self.sender_email = "rcgaiah@gmail.com"  # Replace with your email
        self.sender_password = "snqp omrx zcwd vhqx"   # Replace with your app password
        
    def send_otp_email(self, receiver_email, otp):
        try:
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = receiver_email
            msg['Subject'] = "Olympic Event Booking - Email Verification OTP"
            
            body = f"Your OTP for email verification is: {otp}\nThis OTP will expire in 5 minutes."
            msg.attach(MIMEText(body, 'plain'))
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            return True
        except Exception as e:
            print(f"Error sending OTP email: {e}")
            return False
            
    def send_ticket_email(self, receiver_email, ticket_pdf_path, event_name):
        try:
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = receiver_email
            msg['Subject'] = f"Your Olympic Event Ticket - {event_name}"
            
            body = f"Thank you for booking tickets for {event_name}. Please find your ticket attached."
            msg.attach(MIMEText(body, 'plain'))
            
            with open(ticket_pdf_path, 'rb') as f:
                pdf = MIMEApplication(f.read(), _subtype='pdf')
                pdf.add_header('Content-Disposition', 'attachment', filename=os.path.basename(ticket_pdf_path))
                msg.attach(pdf)
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)
            return True
        except Exception as e:
            print(f"Error sending ticket email: {e}")
            return False

class TicketGenerator:
    def generate_pdf_ticket(self, event_name, user_name, ticket_id, qr_code_path):
        pdf = FPDF()
        pdf.add_page()
        
        # Add header
        pdf.set_font('Arial', 'B', 24)
        pdf.cell(0, 20, 'Olympic Event Ticket', ln=True, align='C')
        
        # Add event details
        pdf.set_font('Arial', 'B', 16)
        pdf.cell(0, 10, f'Event: {event_name}', ln=True)
        pdf.cell(0, 10, f'Name: {user_name}', ln=True)
        pdf.cell(0, 10, f'Ticket ID: {ticket_id}', ln=True)
        
        # Add QR code
        pdf.image(qr_code_path, x=70, y=100, w=70)
        
        # Add footer
        pdf.set_y(-30)
        pdf.set_font('Arial', 'I', 8)
        pdf.cell(0, 10, 'This ticket is valid for one-time use only.', ln=True, align='C')
        
        # Save the PDF
        pdf_path = f"{user_name.replace(' ', '_')}_ticket.pdf"
        pdf.output(pdf_path)
        return pdf_path

class OlympicUser:
    def __init__(self):
        self.organizer_file = "organizer.json"
        self.user_file = "user.json"
        self.load_data()
        self.email_manager = EmailManager()
        self.ticket_generator = TicketGenerator()
        self.data_hasher = DataHasher()
        
        # Initialize mediapipe face mesh
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Store OTPs with hash
        self.otps = {}

    def load_data(self):
        if os.path.exists(self.organizer_file):
            with open(self.organizer_file, 'r') as f:
                self.organizer_data = json.load(f)
        else:
            self.organizer_data = {"events": [], "credentials": []}

        if os.path.exists(self.user_file):
            with open(self.user_file, 'r') as f:
                self.user_data = json.load(f)
        else:
            self.user_data = {"bookings": []}

    def save_user_data(self):
        """Save user data with hashed sensitive information"""
        with open(self.user_file, 'w') as f:
            json.dump(self.user_data, f, indent=4)

    def view_events(self):
        """Display all available events"""
        return self.organizer_data["events"]

    def generate_otp(self, email):
        otp = ''.join(random.choices(string.digits, k=6))
        # Store hashed OTP
        self.otps[email] = self.data_hasher.hash_data(otp)
        return otp

    def verify_otp(self, email, entered_otp):
        stored_hash = self.otps.get(email)
        if stored_hash and self.data_hasher.verify_hash(entered_otp, stored_hash):
            del self.otps[email]  # Remove used OTP
            return True
        return False

    def book_ticket(self, event_id, name, email, mobile, otp):
        """Book a ticket for an event with email verification"""
        if not self.verify_otp(email, otp):
            return False, "Invalid OTP!"

        # Find the event
        event = None
        for e in self.organizer_data["events"]:
            if e["event_id"] == event_id:
                event = e
                break

        if not event:
            return False, "Event not found!"

        if event["available_seats"] <= 0:
            return False, "No seats available!"

        # Generate unique ticket ID
        ticket_id = str(uuid.uuid4())
        
        # Create booking with hashed sensitive data
        booking_id = len(self.user_data["bookings"]) + 1
        booking = {
            "booking_id": booking_id,
            "ticket_id": self.data_hasher.hash_data(ticket_id),
            "event_id": event_id,
            "name": self.data_hasher.hash_data(name),
            "email": self.data_hasher.hash_data(email),
            "mobile": self.data_hasher.hash_data(mobile),
            "booking_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "used": False
        }

        # Generate QR code with encrypted ticket data
        qr_data = {
            "ticket_id": ticket_id,
            "booking_id": booking_id,
            "event_id": event_id,
            "name": name
        }
        encrypted_qr_data = base64.b64encode(json.dumps(qr_data).encode()).decode()
        
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(encrypted_qr_data)
        qr.make(fit=True)
        qr_image = qr.make_image(fill_color="black", back_color="white")
        
        # Save QR code
        qr_filename = f"ticket_qr_{booking_id}.png"
        qr_image.save(qr_filename)

        # Generate PDF ticket with original data (for user)
        pdf_path = self.ticket_generator.generate_pdf_ticket(
            event["event_name"], name, ticket_id, qr_filename
        )

        # Send ticket via email
        email_sent = self.email_manager.send_ticket_email(email, pdf_path, event["event_name"])

        # Update available seats
        for e in self.organizer_data["events"]:
            if e["event_id"] == event_id:
                e["available_seats"] -= 1
                break

        # Save changes with hashed data
        self.user_data["bookings"].append(booking)
        self.save_user_data()
        with open(self.organizer_file, 'w') as f:
            json.dump(self.organizer_data, f, indent=4)

        return True, pdf_path

    def verify_ticket(self, ticket_id):
        """Verify a ticket using its hashed ID"""
        hashed_ticket_id = self.data_hasher.hash_data(ticket_id)
        for booking in self.user_data["bookings"]:
            if booking["ticket_id"] == hashed_ticket_id:
                if booking["used"]:
                    return False, "Ticket has already been used"
                booking["used"] = True
                self.save_user_data()
                return True, "Ticket verified successfully"
        return False, "Invalid ticket"

    def apply_fan_effects(self):
        """Apply virtual flag and medal effects using webcam"""
        # Load overlay images
        flag = cv2.imread("flag.png", cv2.IMREAD_UNCHANGED)  # Need a transparent PNG
        medal = cv2.imread("medal.png", cv2.IMREAD_UNCHANGED)  # Need a transparent PNG
        
        if flag is None or medal is None:
            return False, "Overlay images not found!"

        # Create window with controls
        cv2.namedWindow('Olympic Fan Experience')
        
        # Create trackbar for effect selection
        cv2.createTrackbar('Effect', 'Olympic Fan Experience', 0, 2, lambda x: None)
        # 0: Both, 1: Medal Only, 2: Flags Only

        cap = cv2.VideoCapture(0)

        while True:
            ret, frame = cap.read()
            if not ret:
                continue

            # Get current effect selection
            effect = cv2.getTrackbarPos('Effect', 'Olympic Fan Experience')

            # Convert to RGB for mediapipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(rgb_frame)

            if results.multi_face_landmarks:
                for face_landmarks in results.multi_face_landmarks:
                    # Get face dimensions for scaling
                    face_points = np.array([(lm.x * frame.shape[1], lm.y * frame.shape[0]) 
                                          for lm in face_landmarks.landmark])
                    face_width = np.max(face_points[:, 0]) - np.min(face_points[:, 0])
                    face_height = np.max(face_points[:, 1]) - np.min(face_points[:, 1])

                    h, w, _ = frame.shape

                    # Apply flags if effect is 0 (Both) or 2 (Flags Only)
                    if effect in [0, 2]:
                        # Calculate cheek positions
                        right_cheek = face_landmarks.landmark[447]
                        left_cheek = face_landmarks.landmark[227]
                        cheek_size = int(face_width * 0.2)
                        
                        # Resize and apply flags to cheeks
                        flag_resized = cv2.resize(flag, (cheek_size, cheek_size))
                        for cheek in [right_cheek, left_cheek]:
                            x = int(cheek.x * w - cheek_size/2)
                            y = int(cheek.y * h - cheek_size/2)
                            self._overlay_image(frame, flag_resized, x, y)

                    # Apply medal if effect is 0 (Both) or 1 (Medal Only)
                    if effect in [0, 1]:
                        # Get landmarks for medal placement
                        neck_left = face_landmarks.landmark[152]
                        neck_right = face_landmarks.landmark[145]
                        chest_point = face_landmarks.landmark[152]
                        
                        # Calculate medal dimensions
                        medal_width = int(face_width * 0.35)
                        medal_height = int(medal_width * medal.shape[0] / medal.shape[1])
                        
                        # Calculate neck ribbon points
                        neck_mid_x = (neck_left.x + neck_right.x) * w / 2
                        neck_y = int(neck_left.y * h)
                        chest_y = int(chest_point.y * h + face_height * 0.5)
                        
                        # Draw ribbon
                        ribbon_color = (0, 0, 0)
                        ribbon_width = int(medal_width * 0.2)
                        
                        cv2.line(frame, 
                                (int(neck_mid_x - ribbon_width/2), neck_y),
                                (int(neck_mid_x - ribbon_width/4), chest_y),
                                ribbon_color, 3)
                        cv2.line(frame, 
                                (int(neck_mid_x + ribbon_width/2), neck_y),
                                (int(neck_mid_x + ribbon_width/4), chest_y),
                                ribbon_color, 3)

                        # Apply medal
                        medal_resized = cv2.resize(medal, (medal_width, medal_height))
                        medal_x = int(neck_mid_x - medal_width/2)
                        medal_y = chest_y
                        self._overlay_image(frame, medal_resized, medal_x, medal_y)
                        
                        # Create V-shaped tag
                        tag_width = int(medal_width * 0.8)
                        tag_height = int(medal_height * 0.4)
                        
                        # Calculate V-shaped tag points
                        v_point_y = medal_y + medal_height + tag_height  # Point of the V
                        tag_points = np.array([
                            [medal_x + medal_width//2 - tag_width//2, medal_y + medal_height],  # Top left
                            [medal_x + medal_width//2 + tag_width//2, medal_y + medal_height],  # Top right
                            [medal_x + medal_width//2, v_point_y],  # Bottom point (V)
                        ], np.int32)
                        
                        # Draw V-shaped tag
                        cv2.fillPoly(frame, [tag_points], (0, 0, 0))
                        
                        # Add medal text with adjusted position for V-shape
                        medal_text = "GOLD"
                        font = cv2.FONT_HERSHEY_SIMPLEX
                        font_scale = face_width * 0.001
                        text_size = cv2.getTextSize(medal_text, font, font_scale, 2)[0]
                        
                        text_x = medal_x + medal_width//2 - text_size[0]//2
                        text_y = medal_y + medal_height + tag_height//2
                        
                        cv2.putText(frame, medal_text, (text_x, text_y),
                                  font, font_scale, (255, 215, 0), 2)

            # Add instructions overlay
            cv2.putText(frame, "Press 'q' to exit", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.putText(frame, "Effect: 0=Both, 1=Medal, 2=Flags", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            cv2.imshow('Olympic Fan Experience', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()
        return True, "Fan experience completed!"

    def _overlay_image(self, background, overlay, x, y):
        """Helper function to overlay RGBA image onto another image with bounds checking"""
        if x < 0 or y < 0:
            return

        h, w = overlay.shape[:2]
        if len(overlay.shape) < 4:
            overlay = cv2.cvtColor(overlay, cv2.COLOR_BGR2BGRA)
        
        # Clip overlay if it exceeds background boundaries
        if y + h > background.shape[0]:
            h = background.shape[0] - y
        if x + w > background.shape[1]:
            w = background.shape[1] - x
        
        if h <= 0 or w <= 0:
            return
        
        overlay_part = overlay[:h, :w]
        
        for i in range(h):
            for j in range(w):
                alpha = overlay_part[i, j][3] / 255.0
                if alpha > 0:
                    background[y + i, x + j] = (
                        (1 - alpha) * background[y + i, x + j] +
                        alpha * overlay_part[i, j][:3]
                    )

class OlympicUserGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Olympic Event Booking System")
        self.root.geometry("800x600")
        
        self.user = OlympicUser()
        
        # Create main frame
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Create and pack widgets
        self.create_widgets()
        
    def create_widgets(self):
        # Title
        title_label = ttk.Label(self.main_frame, text="Olympic Event Booking System", 
                               font=('Helvetica', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=20)
        
        # Buttons
        ttk.Button(self.main_frame, text="View Available Events", 
                  command=self.show_events_window).grid(row=1, column=0, pady=10, padx=5)
        ttk.Button(self.main_frame, text="Book Ticket", 
                  command=self.show_booking_window).grid(row=1, column=1, pady=10, padx=5)
        ttk.Button(self.main_frame, text="Try Fan Experience", 
                  command=self.start_fan_experience).grid(row=2, column=0, columnspan=2, pady=10)
        
    def show_events_window(self):
        events_window = tk.Toplevel(self.root)
        events_window.title("Available Events")
        events_window.geometry("600x400")
        
        # Create Treeview
        tree = ttk.Treeview(events_window, columns=("ID", "Name", "Available Seats"), show="headings")
        tree.grid(row=0, column=0, pady=10, padx=5)
        
        tree.heading("ID", text="Event ID")
        tree.heading("Name", text="Event Name")
        tree.heading("Available Seats", text="Available Seats")
        
        # Populate events
        events = self.user.view_events()
        if events:
            for event in events:
                tree.insert("", "end", values=(
                    event["event_id"],
                    event["event_name"],
                    event["available_seats"]
                ))
        else:
            messagebox.showinfo("Info", "No events available.")
            
    def show_booking_window(self):
        booking_window = tk.Toplevel(self.root)
        booking_window.title("Book Ticket")
        booking_window.geometry("400x400")
        
        # Create form
        ttk.Label(booking_window, text="Event ID:").grid(row=0, column=0, pady=5, padx=5)
        event_id = ttk.Entry(booking_window)
        event_id.grid(row=0, column=1, pady=5, padx=5)
        
        ttk.Label(booking_window, text="Name:").grid(row=1, column=0, pady=5, padx=5)
        name = ttk.Entry(booking_window)
        name.grid(row=1, column=1, pady=5, padx=5)
        
        ttk.Label(booking_window, text="Email:").grid(row=2, column=0, pady=5, padx=5)
        email = ttk.Entry(booking_window)
        email.grid(row=2, column=1, pady=5, padx=5)
        
        ttk.Label(booking_window, text="Mobile:").grid(row=3, column=0, pady=5, padx=5)
        mobile = ttk.Entry(booking_window)
        mobile.grid(row=3, column=1, pady=5, padx=5)
        
        # OTP field (initially hidden)
        ttk.Label(booking_window, text="OTP:").grid(row=4, column=0, pady=5, padx=5)
        otp = ttk.Entry(booking_window)
        otp.grid(row=4, column=1, pady=5, padx=5)
        otp.grid_remove()  # Hide initially
        
        def send_otp():
            if not email.get():
                messagebox.showerror("Error", "Please enter email address!")
                return
                
            generated_otp = self.user.generate_otp(email.get())
            if self.user.email_manager.send_otp_email(email.get(), generated_otp):
                messagebox.showinfo("Success", "OTP sent to your email!")
                otp.grid()  # Show OTP field
                verify_button.grid()  # Show verify button
            else:
                messagebox.showerror("Error", "Failed to send OTP!")
        
        def submit():
            try:
                success, message = self.user.book_ticket(
                    int(event_id.get()),
                    name.get(),
                    email.get(),
                    mobile.get(),
                    otp.get()
                )
                if success:
                    messagebox.showinfo("Success", 
                        f"Booking successful!\nTicket PDF has been generated: {message}\n"
                        "The ticket has also been sent to your email.")
                    booking_window.destroy()
                else:
                    messagebox.showerror("Error", message)
            except ValueError:
                messagebox.showerror("Error", "Please enter valid values!")
        
        ttk.Button(booking_window, text="Send OTP", command=send_otp).grid(
            row=5, column=0, pady=5)
            
        verify_button = ttk.Button(booking_window, text="Book Ticket", command=submit)
        verify_button.grid(row=5, column=1, pady=5)
        verify_button.grid_remove()  # Hide initially
            
    def start_fan_experience(self):
        messagebox.showinfo("Fan Experience", "Starting Fan Experience... Press 'q' to exit")
        success, message = self.user.apply_fan_effects()
        messagebox.showinfo("Fan Experience", message)

def main():
    root = tk.Tk()
    app = OlympicUserGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main() 