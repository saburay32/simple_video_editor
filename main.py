import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips
import threading
import time

class VideoEditorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Видеоредактор Pro")
        self.root.geometry("900x700")
        self.root.configure(bg="#2b2b2b")
        
        self.video_path = None
        self.audio_path = None
        
        self.create_widgets()
        
    def create_widgets(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Вкладка 1: Вырезать видео
        tab1 = ttk.Frame(notebook)
        notebook.add(tab1, text="Вырезать видео")
        
        ttk.Label(tab1, text="Выберите видео:").pack(pady=5)
        ttk.Button(tab1, text="Выбрать видео", command=self.select_video).pack(pady=5)
        
        ttk.Label(tab1, text="Начало (сек):").pack(pady=2)
        self.start_time = tk.Entry(tab1, width=15)
        self.start_time.pack(pady=2)
        self.start_time.insert(0, "0")
        
        ttk.Label(tab1, text="Конец (сек):").pack(pady=2)
        self.end_time = tk.Entry(tab1, width=15)
        self.end_time.pack(pady=2)
        self.end_time.insert(0, "10")
        
        ttk.Label(tab1, text="Формат:").pack(pady=2)
        self.video_format = ttk.Combobox(tab1, values=['mp4', 'avi', 'mov', 'mkv'], state='readonly')
        self.video_format.pack(pady=2)
        self.video_format.set('mp4')
        
        ttk.Button(tab1, text="ВЫРЕЗАТЬ", command=self.cut_video_thread).pack(pady=20)
        
        # Вкладка 2: Наложить аудио
        tab2 = ttk.Frame(notebook)
        notebook.add(tab2, text="Наложить аудио")
        
        ttk.Label(tab2, text="Видео:").pack(pady=5)
        ttk.Button(tab2, text="Выбрать видео", command=self.select_video).pack(pady=2)
        
        ttk.Label(tab2, text="Аудио:").pack(pady=5)
        ttk.Button(tab2, text="Выбрать аудио", command=self.select_audio).pack(pady=2)
        
        ttk.Label(tab2, text="Громкость (0.5-2.0):").pack(pady=2)
        self.volume = tk.Scale(tab2, from_=0.5, to=2.0, resolution=0.1, orient=tk.HORIZONTAL)
        self.volume.set(1.0)
        self.volume.pack(pady=5)
        
        ttk.Label(tab2, text="Формат:").pack(pady=2)
        self.overlay_format = ttk.Combobox(tab2, values=['mp4', 'avi', 'mov', 'mkv'], state='readonly')
        self.overlay_format.pack(pady=2)
        self.overlay_format.set('mp4')
        
        ttk.Button(tab2, text="НАЛОЖИТЬ", command=self.overlay_audio_thread).pack(pady=20)
        
        # Лог
        self.log = scrolledtext.ScrolledText(self.root, height=8, bg="black", fg="green")
        self.log.pack(fill='x', padx=10, pady=10)
        
    def log_message(self, msg):
        self.log.insert(tk.END, f"{time.strftime('%H:%M:%S')} - {msg}\n")
        self.log.see(tk.END)
        self.root.update()
        
    def select_video(self):
        file = filedialog.askopenfilename(filetypes=[("Video", "*.mp4 *.avi *.mov *.mkv")])
        if file:
            self.video_path = file
            self.log_message(f"Видео: {os.path.basename(file)}")
            
    def select_audio(self):
        file = filedialog.askopenfilename(filetypes=[("Audio", "*.mp3 *.wav *.ogg *.m4a")])
        if file:
            self.audio_path = file
            self.log_message(f"Аудио: {os.path.basename(file)}")
            
    def cut_video_thread(self):
        if not self.video_path:
            messagebox.showerror("Ошибка", "Выберите видео")
            return
        threading.Thread(target=self.cut_video).start()
        
    def cut_video(self):
        try:
            start = float(self.start_time.get())
            end = float(self.end_time.get())
            fmt = self.video_format.get()
            
            output = filedialog.asksaveasfilename(defaultextension=f".{fmt}")
            if not output:
                return
                
            self.log_message("Вырезаем видео...")
            clip = VideoFileClip(self.video_path)
            clip = clip.subclip(start, end)
            clip.write_videofile(output, codec='libx264', audio_codec='aac')
            clip.close()
            self.log_message(f"Готово: {output}")
            messagebox.showinfo("Успех", "Видео вырезано!")
        except Exception as e:
            self.log_message(f"Ошибка: {e}")
            messagebox.showerror("Ошибка", str(e))
            
    def overlay_audio_thread(self):
        if not self.video_path or not self.audio_path:
            messagebox.showerror("Ошибка", "Выберите видео и аудио")
            return
        threading.Thread(target=self.overlay_audio).start()
        
    def overlay_audio(self):
        try:
            fmt = self.overlay_format.get()
            vol = float(self.volume.get())
            
            output = filedialog.asksaveasfilename(defaultextension=f".{fmt}")
            if not output:
                return
                
            self.log_message("Накладываем аудио...")
            video = VideoFileClip(self.video_path)
            audio = AudioFileClip(self.audio_path)
            
            if audio.duration > video.duration:
                audio = audio.subclip(0, video.duration)
            else:
                audio = audio.loop(duration=video.duration)
            
            audio = audio.volumex(vol)
            final = video.set_audio(audio)
            final.write_videofile(output, codec='libx264', audio_codec='aac')
            
            video.close()
            audio.close()
            final.close()
            self.log_message(f"Готово: {output}")
            messagebox.showinfo("Успех", "Аудио наложено!")
        except Exception as e:
            self.log_message(f"Ошибка: {e}")
            messagebox.showerror("Ошибка", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoEditorApp(root)
    root.mainloop()