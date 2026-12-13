import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from collections import deque
from contextlib import closing
from pathlib import Path
import sqlite3
import json

ROWS, COLS, CELL = 12, 20, 30
BG, BLUE, INK = '#eef5fc', '#1769c2', '#183b60'
PRESETS = ('Mê cung', 'Kho hàng', 'Bản đồ trống', 'Không có lối đi')
SPEEDS = {'Chậm': 400, 'Vừa': 220, 'Nhanh': 80}
DB = Path(__file__).with_name('smartpath_compact.db')


def bfs(grid, start, goal):
    if not grid or not grid[0] or any(len(row) != len(grid[0]) for row in grid):
        raise ValueError('Bản đồ không hợp lệ')
    for r, c in (start, goal):
        if not (0 <= r < len(grid) and 0 <= c < len(grid[0])) or grid[r][c] != 1:
            raise ValueError('Điểm đầu hoặc đích không hợp lệ')
    queue, parent, visited = deque([start]), {start: None}, []
    while queue:
        r, c = current = queue.popleft()  # FIFO: vào trước, ra trước.
        visited.append(current)
        if current == goal:
            break
        for nr, nc in ((r, c+1), (r+1, c), (r, c-1), (r-1, c)):
            neighbor = (nr, nc)
            if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]):
                if grid[nr][nc] == 1 and neighbor not in parent:
                    parent[neighbor] = current  # Đánh dấu khi thêm vào hàng đợi.
                    queue.append(neighbor)
    path = []
    if goal in parent:
        current = goal
        while current is not None:  # Truy ngược từ đích về điểm đầu.
            path.append(current)
            current = parent[current]
    return visited, path[::-1]


def sample(name):
    # 1: đường trống; 0: vật cản. Tất cả bản đồ có cùng kích thước.
    grid = [[1]*COLS for _ in range(ROWS)]
    start, goal = (5, 2), (5, 17)
    if name == 'Mê cung':
        for c, gap in ((5, 9), (10, 2), (15, 8)):
            for r in range(ROWS):
                grid[r][c] = int(r == gap)
    elif name == 'Kho hàng':
        for r in (2, 3, 7, 8):
            for c in (4, 5, 6, 9, 10, 11, 14, 15, 16):
                grid[r][c] = 0
        goal = (9, 17)
    elif name == 'Không có lối đi':
        for row in grid:
            row[10] = 0
    return grid, start, goal


def sql(path, query, args=()):
    # Tham số ? giúp truyền dữ liệu an toàn; đóng kết nối sau mỗi thao tác.
    with closing(sqlite3.connect(path)) as db, db:
        return db.execute(query, args).fetchall()


def init_db(path):
    sql(path, '''CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY, name TEXT NOT NULL,
        time TEXT DEFAULT (datetime('now','localtime')),
        steps INTEGER, visited INTEGER, data TEXT NOT NULL)''')


class App(tk.Tk):
    def __init__(self, db_path=DB):
        super().__init__()
        self.title('Bài Tập Lớn| Robot tìm đường ngắn nhất')
        self.configure(bg=BG, padx=14, pady=12)
        self.resizable(False, False)
        self.db_path = db_path
        init_db(db_path)
        self.job, self.running, self.paused = None, False, False
        self.name = tk.StringVar(value=PRESETS[0])
        self.tool = tk.StringVar(value='Vật cản')
        self.speed = tk.StringVar(value='Vừa')
        self.status, self.stats = tk.StringVar(), tk.StringVar()
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('TButton', padding=5, foreground=INK)
        style.configure('Blue.TButton', background=BLUE, foreground='white')
        style.map('Blue.TButton', background=[('disabled', '#a6bdd6'), ('active', '#1055a2')])
        style.configure('TRadiobutton', background='white', foreground=INK)
        style.configure('Horizontal.TProgressbar', background=BLUE)
        tk.Label(self, text='SMARTPATH', font=('Arial', 23, 'bold'), bg=BG, fg=BLUE).pack(anchor='w')
        tk.Label(self, text='Bài Tập Lớn| Trần Khánh Duy T26CQKH01-B', bg=BG, fg=INK).pack(anchor='w', pady=(0, 10))
        body = tk.Frame(self, bg=BG)
        body.pack()
        left = tk.Frame(body, bg='white', padx=12, pady=10)
        left.pack(side='left', fill='y', padx=(0, 12))
        right = tk.Frame(body, bg=BG)
        right.pack(side='left')
        for title, variable, values in [('BẢN ĐỒ MẪU', self.name, PRESETS), ('TỐC ĐỘ ROBOT', self.speed, tuple(SPEEDS))]:
            tk.Label(left, text=title, bg='white', fg=BLUE, font=('Arial', 10, 'bold')).pack(anchor='w', pady=(4, 3))
            combo = ttk.Combobox(left, textvariable=variable, values=values, state='readonly', width=19)
            combo.pack(fill='x', pady=(0, 5))
            if variable is self.name:
                self.combo = combo
                combo.bind('<<ComboboxSelected>>', lambda e: self.load_sample())
        tk.Label(left, text='CHỈNH SỬA BẢN ĐỒ', bg='white', fg=BLUE, font=('Arial', 10, 'bold')).pack(anchor='w', pady=(5, 3))
        for tool in ('Vật cản', 'Xóa ô', 'Điểm đầu', 'Điểm đích'):
            ttk.Radiobutton(left, text=tool, variable=self.tool, value=tool).pack(anchor='w')
        self.run_button = ttk.Button(left, text='Tìm đường', command=self.run, style='Blue.TButton')
        self.run_button.pack(fill='x', pady=(12, 3))
        self.pause_button = ttk.Button(left, text='Tạm dừng', command=self.pause)
        self.pause_button.pack(fill='x', pady=3)
        ttk.Button(left, text='Làm lại / Dừng', command=self.reset).pack(fill='x', pady=3)
        self.history_button = ttk.Button(left, text='Lịch sử & bản đồ', command=self.history)
        self.history_button.pack(fill='x', pady=(10, 3))
        tk.Label(right, textvariable=self.name, bg=BG, fg=INK, font=('Arial', 13, 'bold')).pack(anchor='w')
        self.canvas = tk.Canvas(right, width=COLS*CELL, height=ROWS*CELL, bg='white', highlightthickness=0)
        self.canvas.pack(pady=5)
        self.canvas.bind('<Button-1>', self.edit)
        self.canvas.bind('<B1-Motion>', self.edit)
        legend = tk.Frame(right, bg=BG); legend.pack(anchor='w')
        for text, color in [('Điểm đầu', '#b7eacb'), ('Đích', '#ffc9ce'), ('Vật cản', '#64748b'), ('Đã duyệt', '#b9defb'), ('Đường đi', '#ffda62')]:
            tk.Label(legend, bg=color, width=2).pack(side='left', padx=(0, 3))
            tk.Label(legend, text=text, bg=BG, fg=INK).pack(side='left', padx=(0, 8))
        tk.Label(right, textvariable=self.stats, bg=BG, fg=BLUE, font=('Arial', 12, 'bold')).pack(anchor='w', pady=(10, 3))
        self.progress = ttk.Progressbar(right, mode='determinate')
        self.progress.pack(fill='x')
        tk.Label(right, textvariable=self.status, bg=BG, fg=INK, wraplength=600, justify='left').pack(anchor='w', pady=5)
        self.load_sample()

    def load_sample(self):
        self.grid_data, self.start, self.goal = sample(self.name.get())
        self.reset()

    def controls(self):
        self.run_button.configure(state='disabled' if self.running else 'normal')
        self.history_button.configure(state='disabled' if self.running else 'normal')
        self.combo.configure(state='disabled' if self.running else 'readonly')
        self.pause_button.configure(state='normal' if self.running else 'disabled', text='Tiếp tục' if self.paused else 'Tạm dừng')

    def reset(self):
        if self.job is not None:
            self.after_cancel(self.job)
        self.job, self.running, self.paused = None, False, False
        self.seen, self.trail, self.agent = set(), set(), self.start
        self.stats.set('Đã duyệt: 0 ô     |     Di chuyển: 0 bước')
        self.status.set('Chọn công cụ, chỉnh bản đồ rồi bấm Tìm đường.')
        self.progress.configure(value=0)
        self.controls()
        self.draw()

    def draw(self):
        self.canvas.delete('all')
        for r in range(ROWS):
            for c in range(COLS):
                p, x, y = (r, c), c*CELL, r*CELL
                color = '#64748b' if not self.grid_data[r][c] else '#f8fbff'
                if p in self.seen: color = '#b9defb'
                if p in self.trail: color = '#ffda62'
                if p == self.start: color = '#b7eacb'
                if p == self.goal: color = '#ffc9ce'
                self.canvas.create_rectangle(x+1, y+1, x+CELL-1, y+CELL-1, fill=color, outline='#dbe6f2')
                if p in (self.start, self.goal) and p != self.agent:
                    self.canvas.create_text(x+15, y+15, text='S' if p == self.start else 'E', fill=INK, font=('Arial', 11, 'bold'))
        r, c = self.agent
        x, y = c*CELL, r*CELL
        # Robot vẽ bằng các hình đơn giản, không cần ảnh hay thư viện ngoài.
        self.canvas.create_rectangle(x+5, y+8, x+25, y+25, fill=BLUE, outline='white', width=2)
        self.canvas.create_line(x+15, y+8, x+15, y+3, fill=BLUE, width=2)
        for dx in (10, 18):
            self.canvas.create_oval(x+dx, y+12, x+dx+3, y+15, fill='white', outline='white')
        self.canvas.create_line(x+11, y+20, x+19, y+20, fill='white', width=2)

    def edit(self, event):
        r, c = event.y//CELL, event.x//CELL
        p, tool = (r, c), self.tool.get()
        if self.running or not (0 <= r < ROWS and 0 <= c < COLS) or p in (self.start, self.goal):
            return
        if tool == 'Điểm đầu': self.start = p
        if tool == 'Điểm đích': self.goal = p
        self.grid_data[r][c] = int(tool != 'Vật cản')
        self.name.set('Bản đồ tự thiết kế')
        self.reset()

    def run(self):
        if self.running:
            return
        self.reset()
        visited, path = bfs(self.grid_data, self.start, self.goal)
        self.total = len(path)-1 if path else None
        # Hai giai đoạn: tô ô BFS đã duyệt, rồi robot đi theo đường ngắn nhất.
        self.events = [('duyệt', p) for p in visited] + [('đi', p) for p in path[1:]]
        self.index, self.moved, self.running = 0, 0, True
        self.progress.configure(maximum=len(self.events))
        self.controls()
        self.animate()

    def animate(self):
        self.job = None
        kind, p = self.events[self.index]
        self.index += 1
        delay = SPEEDS[self.speed.get()]
        if kind == 'duyệt':
            self.seen.add(p)
            self.status.set('BFS đang duyệt các ô...')
            delay = max(5, delay//15)
        else:
            self.agent = p
            self.trail.add(p)
            self.moved += 1
            self.status.set('Robot đang di chuyển...')
        self.stats.set(f'Đã duyệt: {len(self.seen)} ô     |     Di chuyển: {self.moved}/{self.total if self.total is not None else "—"} bước')
        self.progress.configure(value=self.index)
        self.draw()
        if self.index < len(self.events):
            self.job = self.after(delay, self.animate)  # Không làm treo giao diện.
        else:
            self.running = False
            self.controls()
            self.status.set('Đã đến đích bằng đường ngắn nhất!' if self.total is not None else 'Không có đường đi. Hãy chỉnh vật cản.')
            data = json.dumps([self.grid_data, self.start, self.goal])
            if self.db('INSERT INTO runs(name,steps,visited,data) VALUES (?,?,?,?)', (self.name.get(), self.total, len(self.seen), data)) is None:
                self.status.set(self.status.get() + ' Chưa lưu được lịch sử.')

    def pause(self):
        if not self.running:
            return
        if self.paused:
            self.paused = False
            self.animate()
        else:
            self.after_cancel(self.job)
            self.job, self.paused = None, True
            self.status.set('Đã tạm dừng.')
        self.controls()

    def db(self, query, args=()):
        try:
            return sql(self.db_path, query, args)
        except sqlite3.Error as error:
            messagebox.showerror('Lỗi SQLite', str(error), parent=self)
            return None

    def history(self):
        win = tk.Toplevel(self)
        win.title('Lịch sử & bản đồ đã lưu'); win.transient(self); win.grab_set()
        columns = ('ID', 'Tên bản đồ', 'Thời gian', 'Số bước', 'Ô duyệt')
        frame = ttk.Frame(win); frame.pack(padx=12, pady=12)
        tree = ttk.Treeview(frame, columns=columns, show='headings', height=10, selectmode='browse')
        for col, width in zip(columns, (45, 190, 160, 100, 85)):
            tree.heading(col, text=col); tree.column(col, width=width, anchor='center')
        scroll = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right', fill='y')
        tree.pack(side='left')
        def refresh():
            tree.delete(*tree.get_children())
            for row in self.db('SELECT id,name,time,steps,visited FROM runs ORDER BY id DESC') or []:
                tree.insert('', 'end', values=['Không có lối' if v is None else v for v in row])
        def action(kind):
            if not tree.selection():
                messagebox.showinfo('Lịch sử', 'Hãy chọn một dòng.', parent=win); return
            key = tree.item(tree.selection()[0], 'values')[0]
            if kind == 'open':
                rows = self.db('SELECT name,data FROM runs WHERE id=?', (key,))
                if rows:
                    name, data = rows[0]
                    try:
                        grid, start, goal = json.loads(data)
                        start, goal = tuple(start), tuple(goal)
                        if len(grid) != ROWS or any(len(row) != COLS or any(v not in (0, 1) for v in row) for row in grid) or start == goal:
                            raise ValueError('Bản đồ không hợp lệ')
                        bfs(grid, start, goal)  # Kiểm tra điểm đầu và đích.
                    except (ValueError, TypeError, IndexError, KeyError):
                        messagebox.showerror('Lỗi dữ liệu', 'Không thể mở bản đồ này.', parent=win)
                        return
                    self.grid_data, self.start, self.goal = grid, start, goal
                    self.name.set(name); self.reset(); win.destroy()
            elif kind == 'rename':
                name = simpledialog.askstring('Đổi tên', 'Tên mới:', parent=win)
                if name and name.strip():
                    self.db('UPDATE runs SET name=? WHERE id=?', (name.strip()[:60], key)); refresh()
            elif messagebox.askyesno('Xóa', 'Xóa bản ghi đã chọn?', parent=win):
                self.db('DELETE FROM runs WHERE id=?', (key,)); refresh()
        bar = ttk.Frame(win); bar.pack(pady=(0, 12))
        for text, kind in [('Mở bản đồ', 'open'), ('Đổi tên', 'rename'), ('Xóa', 'delete')]:
            ttk.Button(bar, text=text, command=lambda k=kind: action(k)).pack(side='left', padx=4)
        tree.bind('<Double-1>', lambda e: action('open'))
        refresh()


if __name__ == '__main__':
    try:
        App().mainloop()
    except sqlite3.Error as error:
        messagebox.showerror('Lỗi SQLite', str(error))
