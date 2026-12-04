import calendar
import json
import os
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

DATA_FILE = 'final_events.txt'


BG_MAIN = '#f3f3f3'
BG_SURFACE = '#ffffff'
BG_HOVER = '#eaeff5'
BORDER_SUBTLE = '#d9d9d9'
TEXT_PRIMARY = '#1e1e1e'
TEXT_SECONDARY = '#5c636a'
ACCENT_BLUE = '#0067c0'
ACCENT_BLUE_HOVER = '#005a9e'
CUE_NEARING_BG = '#fff4e5'
CUE_NEARING_BORDER = '#d97706'
CUE_NEARING_BADGE_BG = '#fde68a'
CUE_NEARING_BADGE_FG = '#92400e'
CUE_FUTURE_BG = '#ffffff'
CUE_FUTURE_BORDER = '#0067c0'
CUE_FUTURE_BADGE_BG = '#e0f2fe'
CUE_FUTURE_BADGE_FG = '#075985'
CUE_PAST_BG = '#f8f9fa'
CUE_PAST_BORDER = '#adb5bd'
CUE_PAST_BADGE_BG = '#e9ecef'
CUE_PAST_BADGE_FG = '#6c757d'

MONTH_OPTIONS = [f"{m:02d} - {calendar.month_name[m]}" for m in range(1, 13)]


def format_readable_date(date_str):
    dt = datetime.strptime(date_str, '%Y-%m-%d').date()
    return f"{dt.day} {dt.strftime('%B %Y')}"


def month_label_for(month_num):
    return f"{month_num:02d} - {calendar.month_name[month_num]}"


def parse_month_num(label_str):
    return int(label_str.split(" - ", 1)[0])


class ReminderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("UpNext")
        self.root.geometry("880x580")
        self.root.minsize(720, 460)
        self.root.configure(bg=BG_MAIN)

        self.configure_styles()
        self.events = []
        self.load_events()

        # Header / Toolbar
        header = tk.Frame(root, bg=BG_SURFACE, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        header.pack(fill='x')

        header_inner = tk.Frame(header, bg=BG_SURFACE)
        header_inner.pack(fill='x', padx=24, pady=14)

        tk.Label(
            header_inner, text="UpNext", bg=BG_SURFACE, fg=TEXT_PRIMARY,
            font=('Segoe UI', 18, 'bold')
        ).pack(side='left')

        self.filter_var = tk.StringVar(value="Show all events")
        filter_options = ["Show all events", "Show only future events", "Show only past events"]
        self.filter_dropdown = ttk.Combobox(
            header_inner, textvariable=self.filter_var, values=filter_options,
            state="readonly", width=22, font=('Segoe UI', 10)
        )
        self.filter_dropdown.pack(side='right', padx=(10, 0))
        self.filter_dropdown.bind("<<ComboboxSelected>>", lambda e: self.render_events())

        add_btn = tk.Button(
            header_inner, text="+ New Event", bg=ACCENT_BLUE, fg='#ffffff',
            activebackground=ACCENT_BLUE_HOVER, activeforeground='#ffffff',
            relief='flat', bd=0, padx=14, pady=6, cursor="hand2",
            font=('Segoe UI', 10, 'bold'),
            command=lambda: self.open_event_form()
        )
        add_btn.pack(side='right')

        content_frame = tk.Frame(root, bg=BG_MAIN)
        content_frame.pack(fill='both', expand=True, padx=24, pady=(12, 8))

        self.list_canvas = tk.Canvas(content_frame, bg=BG_MAIN, highlightthickness=0)
        scrollbar = ttk.Scrollbar(content_frame, orient="vertical", command=self.list_canvas.yview)
        self.cards_container = tk.Frame(self.list_canvas, bg=BG_MAIN)

        self.cards_window_id = self.list_canvas.create_window((0, 0), window=self.cards_container, anchor='nw')
        self.list_canvas.configure(yscrollcommand=scrollbar.set)

        self.cards_container.bind("<Configure>", self.on_cards_configure)
        self.list_canvas.bind("<Configure>", self.on_canvas_configure)
        self.list_canvas.bind_all("<MouseWheel>", self.on_mousewheel)

        self.list_canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        footer = tk.Frame(root, bg=BG_SURFACE, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        footer.pack(fill='x', side='bottom')

        self.clock_label = tk.Label(
            footer, text="", bg=BG_SURFACE, fg=TEXT_SECONDARY,
            font=('Segoe UI', 9)
        )
        self.clock_label.pack(side='right', padx=24, pady=8)

        tk.Label(
            footer, text="Click any event card to view details, edit, or delete",
            bg=BG_SURFACE, fg=TEXT_SECONDARY, font=('Segoe UI', 9)
        ).pack(side='left', padx=24, pady=8)

        self.render_events()
        self.update_clock()

    def configure_styles(self):
        style = ttk.Style()
        try:
            style.theme_use('vista')
        except tk.TclError:
            style.theme_use('clam')
        style.configure("TCombobox", font=('Segoe UI', 10))

    def add_legend_item(self, parent, color_hex, label_text):
        item = tk.Frame(parent, bg=BG_MAIN)
        item.pack(side='left', padx=(0, 18))
        swatch = tk.Canvas(item, width=12, height=12, bg=BG_MAIN, highlightthickness=0)
        swatch.create_rectangle(0, 0, 12, 12, fill=color_hex, outline=color_hex)
        swatch.pack(side='left', padx=(0, 6))
        tk.Label(item, text=label_text, bg=BG_MAIN, fg=TEXT_SECONDARY, font=('Segoe UI', 9)).pack(side='left')

    def on_cards_configure(self, event):
        self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all"))

    def on_canvas_configure(self, event):
        self.list_canvas.itemconfig(self.cards_window_id, width=event.width)

    def on_mousewheel(self, event):
        if self.list_canvas.winfo_exists():
            self.list_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def load_events(self):
        self.events = []
        if not os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                pass
            return

        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if not content:
                return
            try:
                self.events = json.loads(content)
            except json.JSONDecodeError:
                for line in content.splitlines():
                    parts = line.split(',')
                    if len(parts) >= 2:
                        try:
                            dt = datetime.strptime(parts[1].strip(), '%d/%m/%y').strftime('%Y-%m-%d')
                            self.events.append({
                                "name": parts[0].strip(),
                                "date": dt,
                                "time": "",
                                "description": ""
                            })
                        except ValueError:
                            continue
                self.save_events()

    def save_events(self):
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.events, f, indent=2)

    def update_clock(self):
        now = datetime.now()
        readable_now = f"{now.day} {now.strftime('%B %Y')}"
        current_time = now.strftime('%H:%M:%S')
        self.clock_label.config(text=f"{readable_now}  •  {current_time}")
        self.root.after(1000, self.update_clock)

    def classify_event(self, event, now):
        today = now.date()
        ev_date = datetime.strptime(event['date'], '%Y-%m-%d').date()
        ev_time_str = event.get('time', '')
        delta_days = (ev_date - today).days

        is_past = False
        if ev_date < today:
            is_past = True
        elif ev_date == today and ev_time_str:
            ev_time = datetime.strptime(ev_time_str, '%H:%M').time()
            if ev_time < now.time():
                is_past = True

        time_suffix = f" at {ev_time_str}" if ev_time_str else ""
        readable_date = format_readable_date(event['date'])

        if is_past:
            if delta_days < 0:
                past_days = abs(delta_days)
                day_word = "day" if past_days == 1 else "days"
                summary = f"Past ({past_days} {day_word} ago)"
            else:
                summary = "Past (Earlier today)"
            return {
                "category": "past",
                "badge": "PAST",
                "summary": summary,
                "full_date_str": f"{readable_date}{time_suffix}",
                "card_bg": CUE_PAST_BG,
                "accent": CUE_PAST_BORDER,
                "badge_bg": CUE_PAST_BADGE_BG,
                "badge_fg": CUE_PAST_BADGE_FG,
                "title_fg": TEXT_SECONDARY,
            }

        if delta_days <= 7:
            if delta_days == 0:
                summary = f"Due Today{time_suffix}"
            elif delta_days == 1:
                summary = f"Due Tomorrow{time_suffix}"
            else:
                summary = f"Nearing ({delta_days} days left)"
            return {
                "category": "nearing",
                "badge": "NEARING",
                "summary": summary,
                "full_date_str": f"{readable_date}{time_suffix}",
                "card_bg": CUE_NEARING_BG,
                "accent": CUE_NEARING_BORDER,
                "badge_bg": CUE_NEARING_BADGE_BG,
                "badge_fg": CUE_NEARING_BADGE_FG,
                "title_fg": TEXT_PRIMARY,
            }

        day_word = "day" if delta_days == 1 else "days"
        return {
            "category": "future",
            "badge": "UPCOMING",
            "summary": f"In {delta_days} {day_word}",
            "full_date_str": f"{readable_date}{time_suffix}",
            "card_bg": CUE_FUTURE_BG,
            "accent": CUE_FUTURE_BORDER,
            "badge_bg": CUE_FUTURE_BADGE_BG,
            "badge_fg": CUE_FUTURE_BADGE_FG,
            "title_fg": TEXT_PRIMARY,
        }

    def render_events(self):
        for widget in self.cards_container.winfo_children():
            widget.destroy()

        now = datetime.now()
        filter_choice = self.filter_var.get()
        self.events.sort(key=lambda x: (x['date'], x.get('time', '')))

        visible_count = 0
        for event in self.events:
            info = self.classify_event(event, now)
            is_past = (info["category"] == "past")

            if filter_choice == "Show only future events" and is_past:
                continue
            if filter_choice == "Show only past events" and not is_past:
                continue

            visible_count += 1
            self.create_event_card(event, info)

        if visible_count == 0:
            empty_box = tk.Frame(
                self.cards_container, bg=BG_SURFACE,
                highlightbackground=BORDER_SUBTLE, highlightthickness=1
            )
            empty_box.pack(fill='x', pady=8)
            tk.Label(
                empty_box, text="No reminders match the selected filter.",
                bg=BG_SURFACE, fg=TEXT_SECONDARY, font=('Segoe UI', 10)
            ).pack(pady=24)

    def create_event_card(self, event, info):
        card = tk.Frame(
            self.cards_container, bg=info["card_bg"],
            highlightbackground=BORDER_SUBTLE, highlightthickness=1,
            cursor="hand2"
        )
        card.pack(fill='x', pady=5)

        stripe = tk.Frame(card, bg=info["accent"], width=5)
        stripe.pack(side='left', fill='y')

        body = tk.Frame(card, bg=info["card_bg"])
        body.pack(side='left', fill='both', expand=True, padx=14, pady=10)

        top_row = tk.Frame(body, bg=info["card_bg"])
        top_row.pack(fill='x')

        badge = tk.Label(
            top_row, text=info["badge"], bg=info["badge_bg"], fg=info["badge_fg"],
            font=('Segoe UI', 8, 'bold'), padx=6, pady=2
        )
        badge.pack(side='left', padx=(0, 8))

        title_lbl = tk.Label(
            top_row, text=event['name'], bg=info["card_bg"], fg=info["title_fg"],
            font=('Segoe UI', 11, 'bold'), anchor='w'
        )
        title_lbl.pack(side='left', fill='x', expand=True)

        right_meta = tk.Label(
            top_row, text=f"{info['full_date_str']}  •  {info['summary']}",
            bg=info["card_bg"], fg=TEXT_SECONDARY, font=('Segoe UI', 9)
        )
        right_meta.pack(side='right')

        desc_preview = (event.get('description') or "").strip().replace('\n', ' ')
        desc_lbl = None
        if desc_preview:
            if len(desc_preview) > 105:
                desc_preview = desc_preview[:102] + "..."
            desc_lbl = tk.Label(
                body, text=desc_preview, bg=info["card_bg"], fg=TEXT_SECONDARY,
                font=('Segoe UI', 9), anchor='w', justify='left'
            )
            desc_lbl.pack(fill='x', pady=(4, 0))

        clickable_widgets = [card, stripe, body, top_row, badge, title_lbl, right_meta]
        if desc_lbl:
            clickable_widgets.append(desc_lbl)

        def on_enter(e):
            for w in clickable_widgets:
                w.configure(bg=BG_HOVER)
            badge.configure(bg=info["badge_bg"])
            stripe.configure(bg=info["accent"])

        def on_leave(e):
            for w in clickable_widgets:
                w.configure(bg=info["card_bg"])
            badge.configure(bg=info["badge_bg"])
            stripe.configure(bg=info["accent"])

        for w in clickable_widgets:
            w.bind("<Button-1>", lambda e, ev=event: self.open_detail_window(ev))
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

    def open_event_form(self, existing_event=None):
        form_win = tk.Toplevel(self.root)
        form_win.title("Edit Event" if existing_event else "New Event")
        form_win.geometry("460x430")
        form_win.resizable(False, False)
        form_win.configure(bg=BG_MAIN)
        form_win.grab_set()

        panel = tk.Frame(form_win, bg=BG_SURFACE, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        panel.pack(fill='both', expand=True, padx=16, pady=16)

        inner = tk.Frame(panel, bg=BG_SURFACE)
        inner.pack(fill='both', expand=True, padx=18, pady=14)

        tk.Label(inner, text="Event Name", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        name_entry = tk.Entry(inner, font=('Segoe UI', 10), relief='solid', bd=1)
        name_entry.pack(fill='x', pady=(4, 12), ipady=3)
        if existing_event:
            name_entry.insert(0, existing_event['name'])

        tk.Label(inner, text="Date", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        date_frame = tk.Frame(inner, bg=BG_SURFACE)
        date_frame.pack(anchor='w', pady=(4, 12))

        init_date = (
            datetime.strptime(existing_event['date'], '%Y-%m-%d').date()
            if existing_event else datetime.now().date()
        )
        year_var = tk.StringVar(value=str(init_date.year))
        month_var = tk.StringVar(value=month_label_for(init_date.month))
        day_var = tk.StringVar(value=f"{init_date.day:02d}")

        year_spin = ttk.Spinbox(date_frame, from_=1970, to=2100, textvariable=year_var, width=6)
        month_combo = ttk.Combobox(
            date_frame, textvariable=month_var,
            values=MONTH_OPTIONS,
            state="readonly", width=15
        )
        day_combo = ttk.Combobox(date_frame, textvariable=day_var, state="readonly", width=4)

        def refresh_days(*args):
            try:
                y = int(year_var.get())
                m = parse_month_num(month_var.get())
                max_day = calendar.monthrange(y, m)[1]
            except (ValueError, IndexError):
                max_day = 31
            valid_days = [f"{d:02d}" for d in range(1, max_day + 1)]
            day_combo['values'] = valid_days
            if day_var.get() not in valid_days:
                day_var.set(valid_days[-1])

        refresh_days()
        year_var.trace_add("write", refresh_days)
        month_combo.bind("<<ComboboxSelected>>", refresh_days)

        year_spin.pack(side='left')
        tk.Label(date_frame, text="-", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=('Segoe UI', 10, 'bold')).pack(side='left', padx=4)
        month_combo.pack(side='left')
        tk.Label(date_frame, text="-", bg=BG_SURFACE, fg=TEXT_SECONDARY, font=('Segoe UI', 10, 'bold')).pack(side='left', padx=4)
        day_combo.pack(side='left')

        tk.Label(inner, text="Time (Optional)", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        time_frame = tk.Frame(inner, bg=BG_SURFACE)
        time_frame.pack(anchor='w', pady=(4, 12))

        include_time_var = tk.BooleanVar(value=bool(existing_event and existing_event.get('time')))
        hour_var = tk.StringVar(value="12")
        min_var = tk.StringVar(value="00")

        if existing_event and existing_event.get('time'):
            h, m = existing_event['time'].split(':')
            hour_var.set(h)
            min_var.set(m)

        hour_spin = ttk.Spinbox(time_frame, from_=0, to=23, wrap=True, textvariable=hour_var, width=4, format="%02.0f")
        min_spin = ttk.Spinbox(time_frame, from_=0, to=59, wrap=True, textvariable=min_var, width=4, format="%02.0f")

        def toggle_time_inputs():
            state = 'normal' if include_time_var.get() else 'disabled'
            hour_spin.config(state=state)
            min_spin.config(state=state)

        time_check = tk.Checkbutton(
            time_frame, text="Set specific time", variable=include_time_var,
            command=toggle_time_inputs, bg=BG_SURFACE, fg=TEXT_PRIMARY,
            activebackground=BG_SURFACE, font=('Segoe UI', 9)
        )
        time_check.pack(side='left', padx=(0, 10))
        hour_spin.pack(side='left')
        tk.Label(time_frame, text=":", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=('Segoe UI', 10, 'bold')).pack(side='left', padx=3)
        min_spin.pack(side='left')
        toggle_time_inputs()

        tk.Label(inner, text="Short Description", bg=BG_SURFACE, fg=TEXT_PRIMARY, font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        desc_text = tk.Text(inner, height=4, font=('Segoe UI', 10), relief='solid', bd=1, wrap='word')
        desc_text.pack(fill='x', pady=(4, 14))
        if existing_event and existing_event.get('description'):
            desc_text.insert('1.0', existing_event['description'])

        def save_action():
            name = name_entry.get().strip()
            if not name:
                messagebox.showwarning("Missing Info", "Please enter an event name.", parent=form_win)
                return

            try:
                y = int(year_var.get())
                m = parse_month_num(month_var.get())
                d = int(day_var.get())
                selected_date = datetime(y, m, d).strftime('%Y-%m-%d')
            except (ValueError, IndexError):
                messagebox.showwarning("Invalid Date", "Please enter a valid year, month, and day.", parent=form_win)
                return

            selected_time = ""
            if include_time_var.get():
                try:
                    h = int(hour_var.get())
                    mn = int(min_var.get())
                    if not (0 <= h <= 23 and 0 <= mn <= 59):
                        raise ValueError
                    selected_time = f"{h:02d}:{mn:02d}"
                except ValueError:
                    messagebox.showwarning("Invalid Time", "Hour must be 00-23 and minute 00-59.", parent=form_win)
                    return

            description = desc_text.get("1.0", "end").strip()
            event_data = {
                "name": name,
                "date": selected_date,
                "time": selected_time,
                "description": description
            }

            if existing_event:
                idx = self.events.index(existing_event)
                self.events[idx] = event_data
            else:
                self.events.append(event_data)

            self.save_events()
            self.render_events()
            form_win.destroy()

        btn_row = tk.Frame(inner, bg=BG_SURFACE)
        btn_row.pack(fill='x')

        tk.Button(
            btn_row, text="Save Event", bg=ACCENT_BLUE, fg='#ffffff',
            activebackground=ACCENT_BLUE_HOVER, activeforeground='#ffffff',
            relief='flat', bd=0, padx=16, pady=6, cursor="hand2",
            font=('Segoe UI', 10, 'bold'), command=save_action
        ).pack(side='right')

        tk.Button(
            btn_row, text="Cancel", bg='#e5e7eb', fg=TEXT_PRIMARY,
            relief='flat', bd=0, padx=14, pady=6, cursor="hand2",
            font=('Segoe UI', 10), command=form_win.destroy
        ).pack(side='right', padx=(0, 8))

    def open_detail_window(self, event):
        info = self.classify_event(event, datetime.now())

        detail_win = tk.Toplevel(self.root)
        detail_win.title("Event Details")
        detail_win.geometry("450x410")
        detail_win.minsize(380, 320)
        detail_win.resizable(True, True)
        detail_win.configure(bg=BG_MAIN)
        detail_win.grab_set()

        panel = tk.Frame(detail_win, bg=BG_SURFACE, highlightbackground=BORDER_SUBTLE, highlightthickness=1)
        panel.pack(fill='both', expand=True, padx=16, pady=16)

        inner = tk.Frame(panel, bg=BG_SURFACE)
        inner.pack(fill='both', expand=True, padx=18, pady=14)

        badge_row = tk.Frame(inner, bg=BG_SURFACE)
        badge_row.pack(fill='x', pady=(0, 6))
        tk.Label(
            badge_row, text=info["badge"], bg=info["badge_bg"], fg=info["badge_fg"],
            font=('Segoe UI', 8, 'bold'), padx=6, pady=2
        ).pack(side='left', padx=(0, 8))
        tk.Label(
            badge_row, text=info["summary"], bg=BG_SURFACE, fg=TEXT_SECONDARY,
            font=('Segoe UI', 9, 'bold')
        ).pack(side='left')

        tk.Label(
            inner, text=event['name'], bg=BG_SURFACE, fg=TEXT_PRIMARY,
            font=('Segoe UI', 14, 'bold'), wraplength=380, justify='left'
        ).pack(anchor='w', pady=(0, 8))

        time_display = event['time'] if event.get('time') else "No specific time"
        readable_date = format_readable_date(event['date'])

        tk.Label(
            inner, text=f"Date: {readable_date}", bg=BG_SURFACE, fg=TEXT_PRIMARY,
            font=('Segoe UI', 10)
        ).pack(anchor='w', pady=1)
        tk.Label(
            inner, text=f"Time: {time_display}", bg=BG_SURFACE, fg=TEXT_PRIMARY,
            font=('Segoe UI', 10)
        ).pack(anchor='w', pady=(1, 10))

        tk.Label(
            inner, text="Description", bg=BG_SURFACE, fg=TEXT_SECONDARY,
            font=('Segoe UI', 9, 'bold')
        ).pack(anchor='w', pady=(0, 4))

        btn_frame = tk.Frame(inner, bg=BG_SURFACE)
        btn_frame.pack(side='bottom', fill='x', pady=(12, 0))

        desc_box_frame = tk.Frame(
            inner, bg=BG_SURFACE, highlightbackground=BORDER_SUBTLE, highlightthickness=1
        )
        desc_box_frame.pack(fill='both', expand=True)

        desc_scrollbar = ttk.Scrollbar(desc_box_frame, orient="vertical")
        desc_widget = tk.Text(
            desc_box_frame, bg=BG_SURFACE, fg=TEXT_PRIMARY,
            font=('Segoe UI', 10), relief='flat', bd=0,
            padx=8, pady=6, wrap='word', yscrollcommand=desc_scrollbar.set
        )
        desc_scrollbar.config(command=desc_widget.yview)

        desc_content = (event.get('description') or "").strip() or "No description provided."
        desc_widget.insert('1.0', desc_content)
        desc_widget.config(state='disabled')

        def on_desc_wheel(e):
            desc_widget.yview_scroll(int(-1 * (e.delta / 120)), "units")
            return "break"

        desc_widget.bind("<MouseWheel>", on_desc_wheel)
        desc_scrollbar.pack(side='right', fill='y')
        desc_widget.pack(side='left', fill='both', expand=True)

        def handle_edit():
            detail_win.destroy()
            self.open_event_form(existing_event=event)

        def handle_delete():
            if messagebox.askyesno("Confirm Delete", f"Delete '{event['name']}'?", parent=detail_win):
                self.events.remove(event)
                self.save_events()
                self.render_events()
                detail_win.destroy()

        tk.Button(
            btn_frame, text="Delete", bg='#dc2626', fg='#ffffff',
            activebackground='#b91c1c', activeforeground='#ffffff',
            relief='flat', bd=0, padx=14, pady=6, cursor="hand2",
            font=('Segoe UI', 10, 'bold'), command=handle_delete
        ).pack(side='right', padx=(8, 0))

        tk.Button(
            btn_frame, text="Edit", bg='#e5e7eb', fg=TEXT_PRIMARY,
            activebackground='#d1d5db', activeforeground=TEXT_PRIMARY,
            relief='flat', bd=0, padx=16, pady=6, cursor="hand2",
            font=('Segoe UI', 10, 'bold'), command=handle_edit
        ).pack(side='right')


if __name__ == "__main__":
    root = tk.Tk()
    icon = tk.PhotoImage(file="altilunium.png")
    root.iconphoto(True, icon)
    app = ReminderApp(root)
    root.mainloop()
