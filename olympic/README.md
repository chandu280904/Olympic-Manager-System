# Olympic Manager System

A Python-based system for managing Olympic events, ticket bookings, and fan engagement, featuring a modern graphical user interface.

## Features

1. **Event Organizer Module (`organizer.py`)**
   - Create and manage Olympic events through a user-friendly GUI
   - View booking details in a sortable table view
   - Validate tickets using QR code scanning
   - Secure organizer credentials storage

2. **User Booking Module (`user.py`)**
   - View available events and seats in a clean table interface
   - Book tickets with an intuitive form interface
   - Email verification with OTP (One-Time Password)
   - Generate and email PDF tickets with QR codes
   - Interactive fan engagement features

3. **Fan Engagement Features**
   - Virtual flag overlay on cheeks
   - Virtual medal overlay
   - Real-time face detection and tracking
   - Interactive camera feed with overlay effects

4. **Ticket System**
   - Secure email verification with OTP
   - Unique ticket IDs using UUID
   - PDF ticket generation with event details
   - QR code integration for ticket validation
   - Automatic email delivery of tickets
   - One-time use validation system

## Requirements

- Python 3.8 or higher
- Webcam for QR code scanning and fan engagement features
- SMTP server access for email functionality
- Required Python packages (install using `pip install -r requirements.txt`):
  - opencv-python
  - mediapipe
  - qrcode[pil]
  - pyzbar
  - numpy
  - Pillow
  - tk (usually comes pre-installed with Python)
  - fpdf2
  - uuid
  - secure-smtplib

## Setup

1. Clone the repository
2. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure email settings:
   - Open `user.py`
   - Update the EmailManager class with your SMTP server details:
     ```python
     self.smtp_server = "smtp.gmail.com"
     self.smtp_port = 587
     self.sender_email = "your-email@gmail.com"
     self.sender_password = "your-app-password"
     ```
4. Prepare the overlay images:
   - Place a transparent PNG file named `flag.png` for the cheek overlay
   - Place a transparent PNG file named `medal.png` for the neck overlay

## Usage

### For Event Organizers

1. Run the organizer module:
   ```bash
   python organizer.py
   ```
2. Use the GUI to:
   - Create new events using the form interface
   - View bookings in a sortable table
   - Scan and validate QR codes

### For Users/Audience

1. Run the user module:
   ```bash
   python user.py
   ```
2. Use the GUI to:
   - Browse available events in a table view
   - Book tickets through a user-friendly form
   - Verify email with OTP
   - Receive PDF tickets via email
   - Try the interactive fan experience

## File Structure

- `organizer.py` - Event organizer module with GUI
- `user.py` - User booking and fan engagement module with GUI
- `organizer.json` - Stores event and organizer data
- `user.json` - Stores user booking data
- `flag.png` - Overlay image for virtual flag
- `medal.png` - Overlay image for virtual medal
- `requirements.txt` - Python package dependencies

## GUI Features

- Modern and clean interface using tkinter and ttk widgets
- Responsive window layouts
- Form validation and error handling
- Table views for data display
- Pop-up messages for user feedback
- Modal windows for forms and data entry
- Real-time camera feed integration
- Email verification workflow
- PDF ticket preview

## Ticket Features

- Unique ticket IDs using UUID
- QR codes containing ticket and booking information
- Professional PDF layout including:
  - Event name
  - User details
  - Ticket ID
  - QR code
  - Usage instructions
- Automatic email delivery
- One-time use validation

## Security Considerations

- Email verification with OTP for booking confirmation
- Unique ticket IDs using UUID
- QR codes contain encrypted booking information
- One-time use ticket validation
- Secure email delivery of tickets
- Form validation prevents invalid data entry
- Organizer credentials are stored in JSON format (in production, implement proper encryption)

## Notes

- QR codes are one-time use only
- The fan engagement feature requires good lighting conditions
- Keep the overlay images (flag.png and medal.png) in the same directory as the Python files
- Ensure your webcam is working properly for QR scanning and fan engagement features
- The GUI is responsive and works on various screen sizes 