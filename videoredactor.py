import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import sys
import threading
import time
import multiprocessing

# Критично для стабильной работы threading в PyInstaller
multiprocessing.freeze_support()

from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips

# Настройка FFmpeg для frozen-сборки
if getattr(sys, 'frozen', False):
    application_path = sys._MEIPASS
    ffmpeg_path = os.path.join(application_path, 'ffmpeg-win-x86_64-v7.1.exe')
    if os.path.exists(ffmpeg_path):
        os.environ['IMAGEIO_FFMPEG_EXE'] = ffmpeg_path
        print(f"[DEBUG] FFmpeg путь установлен: {ffmpeg_path}")
    else:
        print(f"[WARNING] FFmpeg не найден в папке сборки: {ffmpeg_path}")

class VideoEditorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ВИДЕОРЕДАКТОР PRO")
        self.root.geometry("1000x750")
        self.root.configure(bg="#1e1e1e")
        
        self.video_path = None
        self.audio_path = None
        self.video_list = []
        self.video_duration = 0
        self.audio_duration = 0
        self.extract_video_path = None
        
        self.create_widgets()
        
    def create_widgets(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TNotebook.Tab', padding=[10, 5])
        
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.create_cut_video_tab()
        self.create_merge_tab()
        self.create_cut_audio_tab()
        self.create_overlay_tab()
        self.create_extract_audio_from_video_tab()
        
        self.log = scrolledtext.ScrolledText(self.root, height=8, bg="#0a0a0a", fg="#0f0", font=("Consolas", 9))
        self.log.pack(fill='x', padx=10, pady=5)
        
    def create_cut_video_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="✂️ ВЫРЕЗАТЬ ВИДЕО")
        
        tk.Label(tab, text="ШАГ 1: ВЫБЕРИТЕ ВИДЕОФАЙЛ", bg="#1e1e1e", fg="white", font=("Arial", 10, "bold")).pack(pady=10)
        tk.Button(tab, text="📁 ВЫБРАТЬ ВИДЕО", command=self.select_video_cut, bg="#3c3c3c", fg="white", padx=20, pady=5).pack(pady=5)
        
        self.video_label = tk.Label(tab, text="Файл не выбран", bg="#1e1e1e", fg="yellow")
        self.video_label.pack(pady=5)
        
        tk.Label(tab, text="ШАГ 2: ВЫБЕРИТЕ ОТРЕЗОК", bg="#1e1e1e", fg="white").pack(pady=10)
        
        frame_sliders = tk.Frame(tab, bg="#1e1e1e")
        frame_sliders.pack(pady=10, padx=20, fill='x')
        
        tk.Label(frame_sliders, text="НАЧАЛО (сек):", bg="#1e1e1e", fg="cyan").pack(side=tk.LEFT, padx=5)
        self.start_scale = tk.Scale(frame_sliders, from_=0, to=100, orient=tk.HORIZONTAL, length=300, bg="#2b2b2b", fg="white")
        self.start_scale.pack(side=tk.LEFT, padx=10)
        self.start_label = tk.Label(frame_sliders, text="0.0 сек", bg="#1e1e1e", fg="cyan", width=10)
        self.start_label.pack(side=tk.LEFT, padx=5)
        
        frame_sliders2 = tk.Frame(tab, bg="#1e1e1e")
        frame_sliders2.pack(pady=5, padx=20, fill='x')
        
        tk.Label(frame_sliders2, text="КОНЕЦ   (сек):", bg="#1e1e1e", fg="red").pack(side=tk.LEFT, padx=5)
        self.end_scale = tk.Scale(frame_sliders2, from_=0, to=100, orient=tk.HORIZONTAL, length=300, bg="#2b2b2b", fg="white")
        self.end_scale.pack(side=tk.LEFT, padx=10)
        self.end_label = tk.Label(frame_sliders2, text="10.0 сек", bg="#1e1e1e", fg="red", width=10)
        self.end_label.pack(side=tk.LEFT, padx=5)
        
        self.start_scale.config(command=self.update_start_label)
        self.end_scale.config(command=self.update_end_label)
        
        frame_manual = tk.Frame(tab, bg="#1e1e1e")
        frame_manual.pack(pady=10)
        
        tk.Label(frame_manual, text="Или введите вручную (сек):", bg="#1e1e1e", fg="white").pack(side=tk.LEFT, padx=5)
        self.start_entry = tk.Entry(frame_manual, width=8)
        self.start_entry.pack(side=tk.LEFT, padx=5)
        self.start_entry.insert(0, "0")
        tk.Label(frame_manual, text="-", bg="#1e1e1e", fg="white").pack(side=tk.LEFT)
        self.end_entry = tk.Entry(frame_manual, width=8)
        self.end_entry.pack(side=tk.LEFT, padx=5)
        self.end_entry.insert(0, "10")
        tk.Button(frame_manual, text="Применить", command=self.apply_manual, bg="#3c3c3c", fg="white").pack(side=tk.LEFT, padx=10)
        
        tk.Label(tab, text="ШАГ 3: ФОРМАТ СОХРАНЕНИЯ", bg="#1e1e1e", fg="white", font=("Arial", 10, "bold")).pack(pady=10)
        self.video_format = ttk.Combobox(tab, values=['mp4', 'avi', 'mov', 'mkv'], state='readonly', width=10)
        self.video_format.pack(pady=5)
        self.video_format.set('mp4')
        
        tk.Button(tab, text="🔥 ВЫРЕЗАТЬ ВИДЕО 🔥", command=self.cut_video_thread, bg="green", fg="white", font=("Arial", 12, "bold"), padx=30, pady=10).pack(pady=20)
        
    def create_merge_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="🔗 ОБЪЕДИНИТЬ ВИДЕО")
        
        tk.Label(tab, text="СПИСОК ВИДЕО ДЛЯ ОБЪЕДИНЕНИЯ", bg="#1e1e1e", fg="white", font=("Arial", 10, "bold")).pack(pady=10)
        
        self.merge_listbox = tk.Listbox(tab, height=8, bg="#3c3c3c", fg="white", width=80)
        self.merge_listbox.pack(pady=10, padx=20, fill='x')
        
        btn_frame = tk.Frame(tab, bg="#1e1e1e")
        btn_frame.pack(pady=5)
        
        tk.Button(btn_frame, text="➕ ДОБАВИТЬ ВИДЕО", command=self.add_to_merge, bg="#3c3c3c", fg="white", padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="➖ УДАЛИТЬ ВЫБРАННОЕ", command=self.remove_from_merge, bg="#3c3c3c", fg="white", padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="⬆️ ВВЕРХ", command=self.move_up, bg="#3c3c3c", fg="white", padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="⬇️ ВНИЗ", command=self.move_down, bg="#3c3c3c", fg="white", padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="🗑️ ОЧИСТИТЬ ВСЕ", command=self.clear_merge_list, bg="#3c3c3c", fg="white", padx=10).pack(side=tk.LEFT, padx=5)
        
        tk.Label(tab, text="ФОРМАТ СОХРАНЕНИЯ", bg="#1e1e1e", fg="white").pack(pady=10)
        self.merge_format = ttk.Combobox(tab, values=['mp4', 'avi', 'mov', 'mkv'], state='readonly', width=10)
        self.merge_format.pack(pady=5)
        self.merge_format.set('mp4')
        
        tk.Button(tab, text="🔗 ОБЪЕДИНИТЬ ВИДЕО 🔗", command=self.merge_videos_thread, bg="orange", fg="white", font=("Arial", 12, "bold"), padx=30, pady=10).pack(pady=20)
        
    def create_cut_audio_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="🎵 ВЫРЕЗАТЬ АУДИО")
        
        tk.Label(tab, text="ШАГ 1: ВЫБЕРИТЕ АУДИОФАЙЛ", bg="#1e1e1e", fg="white", font=("Arial", 10, "bold")).pack(pady=10)
        tk.Button(tab, text="📁 ВЫБРАТЬ АУДИО", command=self.select_audio_cut, bg="#3c3c3c", fg="white", padx=20, pady=5).pack(pady=5)
        
        self.audio_label = tk.Label(tab, text="Файл не выбран", bg="#1e1e1e", fg="yellow")
        self.audio_label.pack(pady=5)
        
        tk.Label(tab, text="ШАГ 2: ВЫБЕРИТЕ ОТРЕЗОК", bg="#1e1e1e", fg="white").pack(pady=10)
        
        frame_audio_sliders = tk.Frame(tab, bg="#1e1e1e")
        frame_audio_sliders.pack(pady=10, padx=20, fill='x')
        
        tk.Label(frame_audio_sliders, text="НАЧАЛО (сек):", bg="#1e1e1e", fg="cyan").pack(side=tk.LEFT, padx=5)
        self.audio_start_scale = tk.Scale(frame_audio_sliders, from_=0, to=100, orient=tk.HORIZONTAL, length=300, bg="#2b2b2b", fg="white")
        self.audio_start_scale.pack(side=tk.LEFT, padx=10)
        self.audio_start_label = tk.Label(frame_audio_sliders, text="0.0 сек", bg="#1e1e1e", fg="cyan", width=10)
        self.audio_start_label.pack(side=tk.LEFT, padx=5)
        
        frame_audio_sliders2 = tk.Frame(tab, bg="#1e1e1e")
        frame_audio_sliders2.pack(pady=5, padx=20, fill='x')
        
        tk.Label(frame_audio_sliders2, text="КОНЕЦ   (сек):", bg="#1e1e1e", fg="red").pack(side=tk.LEFT, padx=5)
        self.audio_end_scale = tk.Scale(frame_audio_sliders2, from_=0, to=100, orient=tk.HORIZONTAL, length=300, bg="#2b2b2b", fg="white")
        self.audio_end_scale.pack(side=tk.LEFT, padx=10)
        self.audio_end_label = tk.Label(frame_audio_sliders2, text="10.0 сек", bg="#1e1e1e", fg="red", width=10)
        self.audio_end_label.pack(side=tk.LEFT, padx=5)
        
        self.audio_start_scale.config(command=self.update_audio_start_label)
        self.audio_end_scale.config(command=self.update_audio_end_label)
        
        tk.Label(tab, text="ШАГ 3: ФОРМАТ АУДИО", bg="#1e1e1e", fg="white").pack(pady=10)
        self.audio_format = ttk.Combobox(tab, values=['mp3', 'wav', 'ogg', 'm4a'], state='readonly', width=10)
        self.audio_format.pack(pady=5)
        self.audio_format.set('mp3')
        
        tk.Button(tab, text="✂️ ВЫРЕЗАТЬ АУДИО ✂️", command=self.cut_audio_thread, bg="purple", fg="white", font=("Arial", 12, "bold"), padx=30, pady=10).pack(pady=20)
        
    def create_overlay_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="🎧 НАЛОЖИТЬ АУДИО")
        
        tk.Label(tab, text="ШАГ 1: ВЫБЕРИТЕ ВИДЕО", bg="#1e1e1e", fg="white", font=("Arial", 10, "bold")).pack(pady=5)
        tk.Button(tab, text="🎬 ВЫБРАТЬ ВИДЕО", command=self.select_video_overlay, bg="#3c3c3c", fg="white", padx=20).pack(pady=5)
        
        tk.Label(tab, text="ШАГ 2: ВЫБЕРИТЕ АУДИО", bg="#1e1e1e", fg="white", font=("Arial", 10, "bold")).pack(pady=5)
        tk.Button(tab, text="🎵 ВЫБРАТЬ АУДИО", command=self.select_audio_overlay, bg="#3c3c3c", fg="white", padx=20).pack(pady=5)
        
        tk.Label(tab, text="РЕЖИМ ПОДГОНКИ ДЛИТЕЛЬНОСТИ", bg="#1e1e1e", fg="white", font=("Arial", 10, "bold")).pack(pady=10)
        self.sync_mode = tk.StringVar(value="audio_to_video")
        
        mode_frame = tk.Frame(tab, bg="#1e1e1e")
        mode_frame.pack(pady=5)
        
        tk.Radiobutton(mode_frame, text="Обрезать аудио под видео", variable=self.sync_mode, value="audio_to_video", bg="#1e1e1e", fg="white", selectcolor="#2b2b2b").pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(mode_frame, text="Изменить скорость видео под аудио", variable=self.sync_mode, value="video_to_audio", bg="#1e1e1e", fg="white", selectcolor="#2b2b2b").pack(side=tk.LEFT, padx=10)
        
        tk.Label(tab, text="ГРОМКОСТЬ НАКЛАДЫВАЕМОГО АУДИО", bg="#1e1e1e", fg="white").pack(pady=10)
        self.volume_scale = tk.Scale(tab, from_=0.0, to=2.0, resolution=0.1, orient=tk.HORIZONTAL, length=300, bg="#2b2b2b", fg="white")
        self.volume_scale.set(1.0)
        self.volume_scale.pack(pady=5)
        
        tk.Label(tab, text="ФОРМАТ СОХРАНЕНИЯ", bg="#1e1e1e", fg="white").pack(pady=10)
        self.overlay_format = ttk.Combobox(tab, values=['mp4', 'avi', 'mov', 'mkv'], state='readonly', width=10)
        self.overlay_format.pack(pady=5)
        self.overlay_format.set('mp4')
        
        tk.Button(tab, text="🎧 НАЛОЖИТЬ АУДИО 🎧", command=self.overlay_audio_thread, bg="blue", fg="white", font=("Arial", 12, "bold"), padx=30, pady=10).pack(pady=20)
        
    def create_extract_audio_from_video_tab(self):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="🎙️ АУДИО ИЗ ВИДЕО")
        
        tk.Label(tab, text="ВЫБЕРИТЕ ВИДЕО ДЛЯ ИЗВЛЕЧЕНИЯ АУДИО", bg="#1e1e1e", fg="white", font=("Arial", 10, "bold")).pack(pady=10)
        tk.Button(tab, text="📁 ВЫБРАТЬ ВИДЕО", command=self.select_video_for_extract, bg="#3c3c3c", fg="white", padx=20, pady=5).pack(pady=5)
        
        self.extract_video_label = tk.Label(tab, text="Файл не выбран", bg="#1e1e1e", fg="yellow")
        self.extract_video_label.pack(pady=5)
        
        tk.Label(tab, text="ВЫРЕЗАТЬ ОТРЕЗОК АУДИО (опционально)", bg="#1e1e1e", fg="white").pack(pady=10)
        
        frame_extract = tk.Frame(tab, bg="#1e1e1e")
        frame_extract.pack(pady=10, padx=20, fill='x')
        
        tk.Label(frame_extract, text="НАЧАЛО (сек):", bg="#1e1e1e", fg="cyan").pack(side=tk.LEFT, padx=5)
        self.extract_start_scale = tk.Scale(frame_extract, from_=0, to=100, orient=tk.HORIZONTAL, length=300, bg="#2b2b2b", fg="white")
        self.extract_start_scale.pack(side=tk.LEFT, padx=10)
        self.extract_start_label = tk.Label(frame_extract, text="0.0 сек", bg="#1e1e1e", fg="cyan", width=10)
        self.extract_start_label.pack(side=tk.LEFT, padx=5)
        
        frame_extract2 = tk.Frame(tab, bg="#1e1e1e")
        frame_extract2.pack(pady=5, padx=20, fill='x')
        
        tk.Label(frame_extract2, text="КОНЕЦ   (сек):", bg="#1e1e1e", fg="red").pack(side=tk.LEFT, padx=5)
        self.extract_end_scale = tk.Scale(frame_extract2, from_=0, to=100, orient=tk.HORIZONTAL, length=300, bg="#2b2b2b", fg="white")
        self.extract_end_scale.pack(side=tk.LEFT, padx=10)
        self.extract_end_label = tk.Label(frame_extract2, text="10.0 сек", bg="#1e1e1e", fg="red", width=10)
        self.extract_end_label.pack(side=tk.LEFT, padx=5)
        
        self.extract_start_scale.config(command=self.update_extract_start_label)
        self.extract_end_scale.config(command=self.update_extract_end_label)
        
        tk.Label(tab, text="ФОРМАТ АУДИО", bg="#1e1e1e", fg="white").pack(pady=10)
        self.extract_audio_format = ttk.Combobox(tab, values=['mp3', 'wav', 'ogg', 'm4a'], state='readonly', width=10)
        self.extract_audio_format.pack(pady=5)
        self.extract_audio_format.set('mp3')
        
        tk.Label(tab, text="ГАЛКА: вырезать весь отрезок или всё аудио", bg="#1e1e1e", fg="yellow").pack(pady=5)
        self.extract_full_audio = tk.BooleanVar(value=True)
        tk.Checkbutton(tab, text="Извлечь всё аудио (игнорировать отрезок)", variable=self.extract_full_audio, bg="#1e1e1e", fg="white", selectcolor="#2b2b2b").pack(pady=5)
        
        tk.Button(tab, text="🎙️ ИЗВЛЕЧЬ АУДИО 🎙️", command=self.extract_audio_thread, bg="teal", fg="white", font=("Arial", 12, "bold"), padx=30, pady=10).pack(pady=20)
        
    # ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========
    
    def update_start_label(self, val):
        self.start_label.config(text=f"{float(val):.1f} сек")
        
    def update_end_label(self, val):
        self.end_label.config(text=f"{float(val):.1f} сек")
        
    def update_audio_start_label(self, val):
        self.audio_start_label.config(text=f"{float(val):.1f} сек")
        
    def update_audio_end_label(self, val):
        self.audio_end_label.config(text=f"{float(val):.1f} сек")
        
    def update_extract_start_label(self, val):
        self.extract_start_label.config(text=f"{float(val):.1f} сек")
        
    def update_extract_end_label(self, val):
        self.extract_end_label.config(text=f"{float(val):.1f} сек")
        
    def apply_manual(self):
        try:
            start = float(self.start_entry.get())
            end = float(self.end_entry.get())
            self.start_scale.set(start)
            self.end_scale.set(end)
            self.log_message(f"Установлены отрезки: {start} - {end} сек")
        except:
            self.log_message("Ошибка ввода чисел")
            
    def generate_output_name(self, input_path, operation):
        base = os.path.basename(input_path)
        name_without_ext = os.path.splitext(base)[0]
        prefix = name_without_ext[:3] if len(name_without_ext) >= 3 else name_without_ext
        return f"{prefix}_{operation}"
        
    def log_message(self, msg):
        self.log.insert(tk.END, f"{time.strftime('%H:%M:%S')} - {msg}\n")
        self.log.see(tk.END)
        self.root.update()
        
    # ========== ВЫРЕЗАТЬ ВИДЕО ==========
    
    def select_video_cut(self):
        file = filedialog.askopenfilename(filetypes=[("Video", "*.mp4 *.avi *.mov *.mkv *.flv")])
        if file:
            self.video_path = file
            self.video_label.config(text=os.path.basename(file))
            self.log_message(f"Выбрано видео: {os.path.basename(file)}")
            try:
                clip = VideoFileClip(file)
                self.video_duration = clip.duration
                clip.close()
                self.start_scale.config(to=self.video_duration)
                self.end_scale.config(to=self.video_duration)
                self.end_scale.set(min(10, self.video_duration))
                self.log_message(f"Длительность видео: {self.video_duration:.1f} сек")
            except:
                pass
                
    def cut_video_thread(self):
        if not self.video_path:
            messagebox.showerror("Ошибка", "Выберите видео!")
            return
        thread = threading.Thread(target=self.cut_video)
        thread.start()
        
    def cut_video(self):
        try:
            start = self.start_scale.get()
            end = self.end_scale.get()
            if start >= end:
                messagebox.showerror("Ошибка", "Начало должно быть меньше конца!")
                return
            fmt = self.video_format.get()
            
            suggested_name = self.generate_output_name(self.video_path, "cut")
            output = filedialog.asksaveasfilename(
                defaultextension=f".{fmt}", 
                filetypes=[(f"{fmt.upper()}", f"*.{fmt}")],
                initialfile=f"{suggested_name}.{fmt}"
            )
            if not output:
                return
                
            self.log_message(f"Вырезаем видео с {start} по {end} сек...")
            clip = VideoFileClip(self.video_path)
            cut = clip.subclipped(start, end)
            # ИСПРАВЛЕНО: logger=None отключает tqdm, который ломается в --windowed
            cut.write_videofile(output, codec='libx264', audio_codec='aac', logger=None)
            clip.close()
            cut.close()
            self.log_message(f"✅ Готово: {output}")
            messagebox.showinfo("Успех", f"Видео вырезано!\n{output}")
        except Exception as e:
            self.log_message(f"❌ Ошибка: {e}")
            messagebox.showerror("Ошибка", str(e))
            
    # ========== ОБЪЕДИНИТЬ ВИДЕО ==========
    
    def add_to_merge(self):
        file = filedialog.askopenfilename(filetypes=[("Video", "*.mp4 *.avi *.mov *.mkv")])
        if file:
            self.video_list.append(file)
            self.merge_listbox.insert(tk.END, os.path.basename(file))
            self.log_message(f"Добавлено: {os.path.basename(file)}")
            
    def remove_from_merge(self):
        sel = self.merge_listbox.curselection()
        if sel:
            idx = sel[0]
            self.video_list.pop(idx)
            self.merge_listbox.delete(idx)
            self.log_message("Удалено из списка")
            
    def clear_merge_list(self):
        self.video_list.clear()
        self.merge_listbox.delete(0, tk.END)
        self.log_message("Список очищен")
        
    def move_up(self):
        sel = self.merge_listbox.curselection()
        if sel and sel[0] > 0:
            idx = sel[0]
            self.video_list[idx], self.video_list[idx-1] = self.video_list[idx-1], self.video_list[idx]
            self.refresh_merge_listbox()
            self.merge_listbox.selection_set(idx-1)
            
    def move_down(self):
        sel = self.merge_listbox.curselection()
        if sel and sel[0] < len(self.video_list)-1:
            idx = sel[0]
            self.video_list[idx], self.video_list[idx+1] = self.video_list[idx+1], self.video_list[idx]
            self.refresh_merge_listbox()
            self.merge_listbox.selection_set(idx+1)
            
    def refresh_merge_listbox(self):
        self.merge_listbox.delete(0, tk.END)
        for item in self.video_list:
            self.merge_listbox.insert(tk.END, os.path.basename(item))
            
    def merge_videos_thread(self):
        if len(self.video_list) < 2:
            messagebox.showerror("Ошибка", "Добавьте минимум 2 видео!")
            return
        thread = threading.Thread(target=self.merge_videos)
        thread.start()
        
    def merge_videos(self):
        try:
            fmt = self.merge_format.get()
            suggested_name = self.generate_output_name(self.video_list[0], "merge")
            output = filedialog.asksaveasfilename(
                defaultextension=f".{fmt}", 
                filetypes=[(f"{fmt.upper()}", f"*.{fmt}")],
                initialfile=f"{suggested_name}.{fmt}"
            )
            if not output:
                return
            self.log_message("Объединяем видео...")
            clips = [VideoFileClip(v) for v in self.video_list]
            final = concatenate_videoclips(clips)
            # ИСПРАВЛЕНО
            final.write_videofile(output, codec='libx264', audio_codec='aac', logger=None)
            for c in clips:
                c.close()
            final.close()
            self.log_message(f"✅ Готово: {output}")
            messagebox.showinfo("Успех", f"Видео объединены!\n{output}")
        except Exception as e:
            self.log_message(f"❌ Ошибка: {e}")
            
    # ========== ВЫРЕЗАТЬ АУДИО ==========
    
    def select_audio_cut(self):
        file = filedialog.askopenfilename(filetypes=[("Audio", "*.mp3 *.wav *.ogg *.m4a *.flac")])
        if file:
            self.audio_path = file
            self.audio_label.config(text=os.path.basename(file))
            self.log_message(f"Выбрано аудио: {os.path.basename(file)}")
            try:
                audio = AudioFileClip(file)
                self.audio_duration = audio.duration
                audio.close()
                self.audio_start_scale.config(to=self.audio_duration)
                self.audio_end_scale.config(to=self.audio_duration)
                self.audio_end_scale.set(min(10, self.audio_duration))
                self.log_message(f"Длительность аудио: {self.audio_duration:.1f} сек")
            except:
                pass
                
    def cut_audio_thread(self):
        if not self.audio_path:
            messagebox.showerror("Ошибка", "Выберите аудио!")
            return
        thread = threading.Thread(target=self.cut_audio)
        thread.start()
        
    def cut_audio(self):
        try:
            start = self.audio_start_scale.get()
            end = self.audio_end_scale.get()
            if start >= end:
                messagebox.showerror("Ошибка", "Начало должно быть меньше конца!")
                return
            fmt = self.audio_format.get()
            
            suggested_name = self.generate_output_name(self.audio_path, "cut")
            output = filedialog.asksaveasfilename(
                defaultextension=f".{fmt}", 
                filetypes=[(f"{fmt.upper()}", f"*.{fmt}")],
                initialfile=f"{suggested_name}.{fmt}"
            )
            if not output:
                return
            self.log_message(f"Вырезаем аудио с {start} по {end} сек...")
            audio = AudioFileClip(self.audio_path)
            cut = audio.subclipped(start, end)
            # ИСПРАВЛЕНО
            cut.write_audiofile(output, logger=None)
            audio.close()
            cut.close()
            self.log_message(f"✅ Готово: {output}")
            messagebox.showinfo("Успех", f"Аудио вырезано!\n{output}")
        except Exception as e:
            self.log_message(f"❌ Ошибка: {e}")
            
    # ========== НАЛОЖИТЬ АУДИО ==========
    
    def select_video_overlay(self):
        file = filedialog.askopenfilename(filetypes=[("Video", "*.mp4 *.avi *.mov *.mkv")])
        if file:
            self.video_path = file
            self.log_message(f"Видео для наложения: {os.path.basename(file)}")
            
    def select_audio_overlay(self):
        file = filedialog.askopenfilename(filetypes=[("Audio", "*.mp3 *.wav *.ogg *.m4a")])
        if file:
            self.audio_path = file
            self.log_message(f"Аудио для наложения: {os.path.basename(file)}")
            
    def overlay_audio_thread(self):
        if not self.video_path or not self.audio_path:
            messagebox.showerror("Ошибка", "Выберите видео и аудио!")
            return
        thread = threading.Thread(target=self.overlay_audio)
        thread.start()
        
    def overlay_audio(self):
        try:
            fmt = self.overlay_format.get()
            volume = self.volume_scale.get()
            mode = self.sync_mode.get()
            
            suggested_name = self.generate_output_name(self.video_path, "overlay")
            output = filedialog.asksaveasfilename(
                defaultextension=f".{fmt}", 
                filetypes=[(f"{fmt.upper()}", f"*.{fmt}")],
                initialfile=f"{suggested_name}.{fmt}"
            )
            if not output:
                return
            self.log_message("Накладываем аудио на видео...")
            
            video = VideoFileClip(self.video_path)
            audio = AudioFileClip(self.audio_path)
            
            if mode == "audio_to_video":
                self.log_message(f"Режим: обрезаем аудио ({audio.duration:.1f}с) под видео ({video.duration:.1f}с)")
                if audio.duration > video.duration:
                    audio = audio.subclipped(0, video.duration)
                else:
                    audio = audio.with_effects([audio.loop(duration=video.duration)])
            else:
                from moviepy.video.fx import MultiplySpeed
                self.log_message(f"Режим: изменяем скорость видео ({video.duration:.1f}с) под аудио ({audio.duration:.1f}с)")
                speed_factor = video.duration / audio.duration
                video = video.with_effects([MultiplySpeed(speed_factor)])
            
            audio = audio.with_volume_scaled(volume)
            final = video.with_audio(audio)
            # ИСПРАВЛЕНО
            final.write_videofile(output, codec='libx264', audio_codec='aac', logger=None)
            
            video.close()
            audio.close()
            final.close()
            self.log_message(f"✅ Готово: {output}")
            messagebox.showinfo("Успех", f"Аудио наложено!\n{output}")
        except Exception as e:
            self.log_message(f"❌ Ошибка: {e}")
            
    # ========== ИЗВЛЕЧЬ АУДИО ИЗ ВИДЕО ==========
    
    def select_video_for_extract(self):
        file = filedialog.askopenfilename(filetypes=[("Video", "*.mp4 *.avi *.mov *.mkv *.flv")])
        if file:
            self.extract_video_path = file
            self.extract_video_label.config(text=os.path.basename(file))
            self.log_message(f"Выбрано видео для извлечения аудио: {os.path.basename(file)}")
            try:
                clip = VideoFileClip(file)
                duration = clip.duration
                clip.close()
                self.extract_start_scale.config(to=duration)
                self.extract_end_scale.config(to=duration)
                self.extract_end_scale.set(min(10, duration))
                self.log_message(f"Длительность видео: {duration:.1f} сек")
            except:
                pass
                
    def extract_audio_thread(self):
        if not self.extract_video_path:
            messagebox.showerror("Ошибка", "Выберите видео!")
            return
        thread = threading.Thread(target=self.extract_audio_from_video)
        thread.start()
        
    def extract_audio_from_video(self):
        try:
            fmt = self.extract_audio_format.get()
            full_audio = self.extract_full_audio.get()
            
            suggested_name = self.generate_output_name(self.extract_video_path, "audio")
            output = filedialog.asksaveasfilename(
                defaultextension=f".{fmt}", 
                filetypes=[(f"{fmt.upper()}", f"*.{fmt}")],
                initialfile=f"{suggested_name}.{fmt}"
            )
            if not output:
                return
            
            self.log_message("Извлекаем аудио из видео...")
            video = VideoFileClip(self.extract_video_path)
            
            if video.audio is None:
                self.log_message("❌ В видео нет аудиодорожки!")
                messagebox.showerror("Ошибка", "В этом видео нет аудио!")
                video.close()
                return
            
            if full_audio:
                self.log_message("Извлекаем всё аудио целиком")
                audio = video.audio
            else:
                start = self.extract_start_scale.get()
                end = self.extract_end_scale.get()
                if start >= end:
                    messagebox.showerror("Ошибка", "Начало должно быть меньше конца!")
                    video.close()
                    return
                self.log_message(f"Извлекаем аудио с {start} по {end} сек")
                audio = video.audio.subclipped(start, end)
            
            if audio is None:
                self.log_message("❌ Не удалось извлечь аудио!")
                video.close()
                return
                
            # ИСПРАВЛЕНО
            audio.write_audiofile(output, logger=None)
            video.close()
            audio.close()
            
            self.log_message(f"✅ Аудио сохранено: {output}")
            messagebox.showinfo("Успех", f"Аудио извлечено!\n{output}")
        except Exception as e:
            self.log_message(f"❌ Ошибка: {e}")
            messagebox.showerror("Ошибка", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoEditorApp(root)
    root.mainloop()