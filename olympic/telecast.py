import cv2
import tkinter as tk
from PIL import Image, ImageTk

class IPWebcamViewer:
    def __init__(self, master, ip_address):
        self.master = master
        self.ip_address = ip_address
        self.url = f"http://{self.ip_address}/video"
        self.cap = cv2.VideoCapture(self.url)

        self.master.title("Live IP Webcam Stream")
        self.master.protocol("WM_DELETE_WINDOW", self.on_close)

        self.label = tk.Label(self.master)
        self.label.pack()

        self.update_frame()

    def update_frame(self):
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame)
            imgtk = ImageTk.PhotoImage(image=img)
            self.label.imgtk = imgtk
            self.label.configure(image=imgtk)
        self.master.after(10, self.update_frame)

    def on_close(self):
        self.cap.release()
        self.master.destroy()

# Replace this with your actual IP webcam address
IP_ADDRESS = "192.168.121.21:8080"


if __name__ == "__main__":
    root = tk.Tk()
    app = IPWebcamViewer(root, IP_ADDRESS)
    root.mainloop()
