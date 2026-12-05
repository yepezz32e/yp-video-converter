import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess, shutil, pathlib, threading, queue, sys, os, webbrowser

BASE = pathlib.Path(getattr(sys, '_MEIPASS', pathlib.Path(__file__).parent))
EXE_DIR = pathlib.Path(sys.executable).parent if getattr(sys, 'frozen', False) else BASE
ASSETS = BASE / 'assets'
DONATION_URL = 'https://yp-soluciones.com/descargas'


def binary(name):
    for folder in (EXE_DIR, BASE, EXE_DIR / 'bin', BASE / 'bin', BASE / 'vendor', pathlib.Path('/opt/homebrew/bin'), pathlib.Path('/usr/local/bin')):
        for suffix in ('.exe', ''):
            p = folder / (name + suffix)
            if p.is_file():
                return str(p)
    return shutil.which(name)


def command(src, dst, fmt, resolution, fps, quality, start='', duration='', hw='CPU'):
    args = ['-hide_banner', '-nostdin', '-n']
    if start:
        args += ['-ss', start]
    args += ['-i', str(src)]
    if duration:
        args += ['-t', duration]
    if fmt == 'MP3':
        args += ['-vn', '-c:a', 'libmp3lame', '-b:a', '192k']
    elif fmt == 'WAV':
        args += ['-vn', '-c:a', 'pcm_s16le']
    else:
        if resolution != 'Original':
            args += ['-vf', f'scale=-2:{resolution}']
        if fps != 'Original':
            args += ['-r', fps]
        crf = {'Alta': '18', 'Equilibrada': '23', 'Compacta': '29'}[quality]
        if fmt == 'WEBM':
            args += ['-c:v', 'libvpx-vp9', '-crf', crf, '-b:v', '0', '-c:a', 'libopus']
        elif fmt == 'AVI':
            args += ['-c:v', 'mpeg4', '-q:v', {'Alta': '2', 'Equilibrada': '5', 'Compacta': '9'}[quality], '-c:a', 'libmp3lame']
        elif fmt == 'WMV':
            args += ['-c:v', 'wmv2', '-b:v', {'Alta': '5000k', 'Equilibrada': '2500k', 'Compacta': '1000k'}[quality], '-c:a', 'wmav2']
        else:
            enc = {'CPU': 'libx264', 'NVIDIA': 'h264_nvenc', 'Intel': 'h264_qsv', 'AMD': 'h264_amf', 'Apple': 'h264_videotoolbox'}[hw]
            args += ['-c:v', enc]
            if hw == 'CPU':
                args += ['-preset', 'medium', '-crf', crf]
            else:
                args += ['-b:v', {'Alta': '8000k', 'Equilibrada': '4000k', 'Compacta': '1500k'}[quality]]
            args += ['-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k']
            if fmt in ('MP4', 'MOV'):
                args += ['-movflags', '+faststart']
    return args + ['-progress', 'pipe:1', '-nostats', str(dst)]


def unique(folder, stem, ext):
    p = pathlib.Path(folder) / (stem + '.' + ext.lower())
    n = 1
    while p.exists():
        p = pathlib.Path(folder) / (f'{stem}_{n}.' + ext.lower())
        n += 1
    return p


class App:
    def __init__(self, root):
        self.root = root
        self.files = []
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.process = None
        self.running = False
        self.logo_image = None
        self._icon_ref = None

        root.title('YP Soluciones | Video Converter')
        root.geometry('980x720')
        root.minsize(860, 650)
        root.configure(bg='#eef2f6')
        self.apply_icon()

        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TFrame', background='#eef2f6')
        style.configure('TLabel', background='#eef2f6', foreground='#14263b', font=('Segoe UI', 10))
        style.configure('TButton', font=('Segoe UI', 10), padding=7)
        style.configure('Accent.TButton', background='#007e88', foreground='white', font=('Segoe UI', 11, 'bold'), padding=10)
        style.map('Accent.TButton', background=[('active', '#00616a'), ('disabled', '#9aa9b2')])
        style.configure('Treeview', rowheight=30, font=('Segoe UI', 10))
        style.configure('Treeview.Heading', font=('Segoe UI', 10, 'bold'))
        style.configure('Horizontal.TProgressbar', background='#007e88')

        header = tk.Frame(root, bg='#10263e', height=112)
        header.pack(fill='x')
        header.pack_propagate(False)

        left = tk.Frame(header, bg='#10263e')
        left.pack(side='left', fill='y', padx=18, pady=10)
        self.load_logo(left)

        title = tk.Frame(header, bg='#10263e')
        title.pack(side='left', pady=16, padx=(10, 0))
        tk.Label(title, text='SOLUCIONES TECNOLÓGICAS', font=('Segoe UI', 11, 'bold'), fg='#9fc1d3', bg='#10263e').pack(anchor='w')
        tk.Label(title, text='YP Video Converter', font=('Segoe UI', 23, 'bold'), fg='white', bg='#10263e').pack(anchor='w')
        tk.Label(title, text='Conversión libre, sin activación y sin marcas de agua', font=('Segoe UI', 9), fg='#c8e5e6', bg='#10263e').pack(anchor='w', pady=(2, 0))

        right = tk.Frame(header, bg='#10263e')
        right.pack(side='right', fill='y', padx=20, pady=16)
        tk.Label(right, text='EDICIÓN YP  •  v1.5', font=('Segoe UI', 10), fg='#c8e5e6', bg='#10263e').pack(anchor='e')
        tk.Button(right, text='💖 Donación / apoyar', command=self.open_donation, bg='#c91c3a', fg='white', activebackground='#a4122d', activeforeground='white', relief='flat', font=('Segoe UI', 10, 'bold'), cursor='hand2', padx=14, pady=8).pack(anchor='e', pady=(12, 0))

        body = ttk.Frame(root, padding=18)
        body.pack(fill='both', expand=True)

        toolbar = ttk.Frame(body)
        toolbar.pack(fill='x', pady=(0, 8))
        self.controls = []
        for label, fn in [('＋ Agregar archivos', self.add), ('Quitar selección', self.remove), ('Limpiar lista', self.clear)]:
            b = ttk.Button(toolbar, text=label, command=fn)
            b.pack(side='left', padx=(0, 8))
            self.controls.append(b)

        self.tree = ttk.Treeview(body, columns=('file', 'size', 'status'), show='headings', height=6, selectmode='extended')
        self.tree.heading('file', text='Archivo de origen')
        self.tree.heading('size', text='Tamaño')
        self.tree.heading('status', text='Estado')
        self.tree.column('file', width=470)
        self.tree.column('size', width=100, anchor='center')
        self.tree.column('status', width=160)
        self.tree.pack(fill='both', expand=True)

        settings = ttk.Frame(body)
        settings.pack(fill='x', pady=12)
        self.fmt = tk.StringVar(value='MP4')
        self.res = tk.StringVar(value='Original')
        self.fps = tk.StringVar(value='Original')
        self.quality = tk.StringVar(value='Equilibrada')
        self.hw = tk.StringVar(value='CPU')
        self.mode = tk.StringVar(value='Convertir archivos')
        options = [
            ('Formato', self.fmt, ['MP4', 'MKV', 'MOV', 'AVI', 'WMV', 'WEBM', 'MP3', 'WAV']),
            ('Altura (px)', self.res, ['Original', '2160', '1080', '720', '480', '360']),
            ('FPS', self.fps, ['Original', '24', '25', '30', '60']),
            ('Calidad', self.quality, ['Alta', 'Equilibrada', 'Compacta']),
            ('Codificador H.264', self.hw, (['CPU', 'Apple'] if sys.platform == 'darwin' else ['CPU', 'NVIDIA', 'Intel', 'AMD']))
        ]
        for i, (label, var, vals) in enumerate(options):
            settings.columnconfigure(i, weight=1)
            ttk.Label(settings, text=label).grid(row=0, column=i, sticky='w', padx=4)
            c = ttk.Combobox(settings, textvariable=var, values=vals, state='readonly', width=13)
            c.grid(row=1, column=i, sticky='ew', padx=4, pady=4)
            self.controls.append(c)

        edit = ttk.Frame(body)
        edit.pack(fill='x', pady=(0, 10))
        ttk.Label(edit, text='Modo').pack(side='left')
        c = ttk.Combobox(edit, textvariable=self.mode, values=['Convertir archivos', 'Unir archivos (compatibles)'], state='readonly', width=27)
        c.pack(side='left', padx=8)
        self.controls.append(c)

        self.start = tk.StringVar()
        self.duration = tk.StringVar()
        for label, var in [('Inicio (s)', self.start), ('Duración (s)', self.duration)]:
            ttk.Label(edit, text=label).pack(side='left', padx=(12, 4))
            e = ttk.Entry(edit, textvariable=var, width=9)
            e.pack(side='left')
            self.controls.append(e)

        out = ttk.Frame(body)
        out.pack(fill='x')
        self.folder = tk.StringVar(value=str(pathlib.Path.home() / ('Movies' if sys.platform == 'darwin' else 'Videos') / 'YP Converter'))
        ttk.Label(out, text='Destino').pack(side='left')
        e = ttk.Entry(out, textvariable=self.folder)
        e.pack(side='left', fill='x', expand=True, padx=8)
        self.controls.append(e)
        b = ttk.Button(out, text='Examinar', command=self.choose)
        b.pack(side='left')
        self.controls.append(b)

        note = tk.Label(body, text='El botón de donación/apoyo abre la página de descargas de YP en tu navegador.', bg='#eef2f6', fg='#667d91', font=('Segoe UI', 9))
        note.pack(anchor='w', pady=(10, 0))

        self.progress = ttk.Progressbar(body, maximum=100)
        self.progress.pack(fill='x', pady=(15, 5))
        self.status = tk.StringVar(value='Listo • Software YP sin activación, sin marcas de agua')
        ttk.Label(body, textvariable=self.status).pack(anchor='w')

        bottom = ttk.Frame(body)
        bottom.pack(fill='x', pady=(10, 0))
        self.go = ttk.Button(bottom, text='▶ Iniciar conversión', style='Accent.TButton', command=self.run)
        self.go.pack(side='left')
        self.cancel = ttk.Button(bottom, text='Cancelar', command=self.abort, state='disabled')
        self.cancel.pack(side='left', padx=8)
        ttk.Button(bottom, text='Abrir destino', command=self.open_folder).pack(side='right')

        footer = tk.Frame(root, bg='#dce5ed', height=26)
        footer.pack(fill='x', side='bottom')
        footer.pack_propagate(False)
        tk.Label(footer, text='Marca: YP Soluciones Tecnológicas', bg='#dce5ed', fg='#42586f', font=('Segoe UI', 9)).pack(side='left', padx=14)

        root.after(100, self.poll)
        root.protocol('WM_DELETE_WINDOW', self.close)

    def apply_icon(self):
        ico = ASSETS / 'yp_logo.ico'
        png = ASSETS / 'yp_logo.png'
        try:
            if ico.exists() and os.name == 'nt':
                self.root.iconbitmap(default=str(ico))
        except Exception:
            pass
        try:
            if png.exists():
                icon_png = tk.PhotoImage(file=str(png))
                self.root.iconphoto(True, icon_png)
                self._icon_ref = icon_png
        except Exception:
            pass

    def load_logo(self, parent):
        holder = tk.Frame(parent, bg='#f7f9fb', highlightthickness=1, highlightbackground='#d8e0e7', bd=0)
        holder.pack(side='left', padx=(0, 4), pady=2)
        png = ASSETS / 'yp_logo_transparente.png'
        if not png.exists():
            png = ASSETS / 'yp_logo.png'
        if png.exists():
            try:
                self.logo_image = tk.PhotoImage(file=str(png))
                tk.Label(holder, image=self.logo_image, bg='#f7f9fb').pack(side='left', padx=8, pady=6)
                return
            except Exception:
                pass
        tk.Label(holder, text='YP', font=('Segoe UI', 26, 'bold'), bg='#f7f9fb', fg='#10263e').pack(side='left', padx=12, pady=12)

    def open_donation(self):
        try:
            webbrowser.open(DONATION_URL)
            self.status.set('Abriendo página de apoyo/donación de YP...')
        except Exception:
            messagebox.showerror('Navegador', f'No se pudo abrir la página:\n{DONATION_URL}')

    def add(self):
        filetypes = [('Multimedia', '*.mp4 *.mkv *.avi *.mov *.wmv *.webm *.mpeg *.mpg *.m4v *.mp3 *.wav *.flac *.m4a *.ts *.3gp'), ('Todos', '*.*')]
        for f in filedialog.askopenfilenames(title='Seleccionar archivos multimedia', filetypes=filetypes):
            if f not in self.files:
                self.files.append(f)
                size = f'{pathlib.Path(f).stat().st_size / 1048576:.1f} MB'
                self.tree.insert('', 'end', iid=f, values=(pathlib.Path(f).name, size, 'Pendiente'))

    def remove(self):
        for f in self.tree.selection():
            self.files.remove(f)
            self.tree.delete(f)

    def clear(self):
        self.files.clear()
        self.tree.delete(*self.tree.get_children())

    def choose(self):
        f = filedialog.askdirectory()
        if f:
            self.folder.set(f)

    def open_folder(self):
        p = pathlib.Path(self.folder.get())
        p.mkdir(parents=True, exist_ok=True)
        if os.name == 'nt':
            os.startfile(p)
        else:
            subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', str(p)])

    def run(self):
        ff = binary('ffmpeg')
        probe = binary('ffprobe')
        if not ff:
            messagebox.showerror('FFmpeg', 'No se encontró FFmpeg. En Mac instala FFmpeg con brew install ffmpeg. En Windows ejecuta Instalar_FFmpeg.bat.')
            return
        if not self.files:
            messagebox.showinfo('Archivos', 'Agrega al menos un archivo.')
            return
        try:
            for v in (self.start.get(), self.duration.get()):
                if v and (not float(v) >= 0 or not float(v) < 1e9):
                    raise ValueError()
            if self.duration.get() and float(self.duration.get()) <= 0:
                raise ValueError()
            folder = pathlib.Path(self.folder.get())
            folder.mkdir(parents=True, exist_ok=True)
        except Exception:
            messagebox.showerror('Configuración', 'Verifica el destino y los tiempos en segundos.')
            return
        cfg = (list(self.files), folder, self.fmt.get(), self.res.get(), self.fps.get(), self.quality.get(), self.start.get(), self.duration.get(), self.hw.get(), self.mode.get())
        if cfg[-1].startswith('Unir') and len(self.files) < 2:
            messagebox.showinfo('Unir', 'Agrega al menos dos archivos.')
            return
        self.running = True
        self.stop.clear()
        self.go.configure(state='disabled')
        self.cancel.configure(state='normal')
        self.progress['value'] = 0
        for c in self.controls:
            c.configure(state='disabled')
        threading.Thread(target=self.worker, args=(ff, probe, cfg), daemon=True).start()

    def worker(self, ff, probe, cfg):
        files, folder, fmt, res, fps, q, start, duration, hw, mode = cfg
        errors = []
        temp = None
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        try:
            jobs = [([f], f) for f in files]
            if mode.startswith('Unir'):
                import tempfile
                fd, temp = tempfile.mkstemp(suffix='.txt')
                os.close(fd)
                with open(temp, 'w', encoding='utf-8') as h:
                    for f in files:
                        h.write("file '" + str(pathlib.Path(f).resolve()).replace('\\', '/').replace("'", "'\\''") + "'\n")
                jobs = [(files, temp)]
            for i, (members, src) in enumerate(jobs):
                if self.stop.is_set():
                    break
                for f in members:
                    self.events.put(('row', f, 'Convirtiendo'))
                dst = unique(folder, 'YP_Unido' if temp else pathlib.Path(src).stem, fmt)
                total = 0
                if probe:
                    for f in members:
                        try:
                            total += float(subprocess.check_output([probe, '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', f], creationflags=flags, timeout=20).decode().strip())
                        except Exception:
                            pass
                if start:
                    total = max(0, total - float(start))
                if duration:
                    total = min(total, float(duration)) if total else float(duration)
                args = command(src, dst, fmt, res, fps, q, start, duration, hw)
                if temp:
                    idx = args.index('-i')
                    args[idx:idx] = ['-f', 'concat', '-safe', '0']
                import tempfile
                with tempfile.TemporaryFile() as err:
                    self.process = subprocess.Popen([ff] + args, stdout=subprocess.PIPE, stderr=err, text=True, encoding='utf-8', errors='replace', creationflags=flags)
                    if self.stop.is_set():
                        self.process.terminate()
                    for line in self.process.stdout:
                        if line.startswith('out_time_us=') and total:
                            try:
                                frac = min(1, max(0, int(line.split('=')[1]) / 1e6 / total))
                                self.events.put(('progress', 100 * (i + frac) / len(jobs)))
                            except ValueError:
                                pass
                    code = self.process.wait()
                    self.process = None
                    err.seek(0)
                    detail = err.read().decode('utf-8', 'replace')[-2500:]
                if code or self.stop.is_set():
                    if dst.exists():
                        dst.unlink()
                    if not self.stop.is_set():
                        errors.append(pathlib.Path(src).name + ': ' + detail)
                    for f in members:
                        self.events.put(('row', f, 'Cancelado' if self.stop.is_set() else 'Error'))
                else:
                    for f in members:
                        self.events.put(('row', f, 'Completado'))
                    self.events.put(('progress', 100 * (i + 1) / len(jobs)))
        except Exception as e:
            errors.append(str(e))
        finally:
            if temp:
                pathlib.Path(temp).unlink(missing_ok=True)
            self.events.put(('done', errors, self.stop.is_set()))

    def abort(self):
        self.stop.set()
        p = self.process
        if p and p.poll() is None:
            try:
                p.terminate()
            except OSError:
                pass
        self.status.set('Cancelando…')

    def poll(self):
        try:
            while True:
                e = self.events.get_nowait()
                if e[0] == 'row':
                    self.tree.set(e[1], 'status', e[2])
                    self.status.set(e[2] + ' • ' + pathlib.Path(e[1]).name)
                elif e[0] == 'progress':
                    self.progress['value'] = e[1]
                elif e[0] == 'done':
                    self.running = False
                    self.go.configure(state='normal')
                    self.cancel.configure(state='disabled')
                    for c in self.controls:
                        c.configure(state='readonly' if isinstance(c, ttk.Combobox) else 'normal')
                    self.status.set('Cancelado' if e[2] else 'Finalizado con errores' if e[1] else 'Conversión completada')
                    if e[1]:
                        messagebox.showerror('Detalle de errores', '\n\n'.join(e[1])[:4000])
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def close(self):
        if self.running:
            self.abort()
            self.root.after(200, self.close)
            return
        self.root.destroy()


if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
