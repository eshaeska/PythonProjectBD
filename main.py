

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import psycopg2
import psycopg2.extras


DB_CONFIG = dict(
    host="localhost",
    port=5432,
    dbname="project",
    user="postgres",
    password="09032007",
)


def get_conn():
    return psycopg2.connect(**DB_CONFIG)



ACCENT   = "#1565C0"
BG       = "#F5F7FA"
CARD_BG  = "#FFFFFF"
BTN_FG   = "#FFFFFF"
SIDEBAR  = "#1A237E"
SB_FG    = "#FFFFFF"
SB_SEL   = "#3949AB"
FONT     = ("Segoe UI", 10)
FONT_B   = ("Segoe UI", 10, "bold")
FONT_H   = ("Segoe UI", 14, "bold")
FONT_T   = ("Segoe UI", 18, "bold")


def make_btn(parent, text, cmd, bg=ACCENT, **kw):
    b = tk.Button(parent, text=text, command=cmd,
                  bg=bg, fg=BTN_FG, font=FONT_B,
                  relief="flat", padx=10, pady=5,
                  activebackground=SB_SEL, activeforeground=BTN_FG,
                  cursor="hand2", **kw)
    return b


def make_treeview(parent, columns, show="headings"):
    tv = ttk.Treeview(parent, columns=columns, show=show)
    sb_y = ttk.Scrollbar(parent, orient="vertical",   command=tv.yview)
    sb_x = ttk.Scrollbar(parent, orient="horizontal", command=tv.xview)
    tv.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
    for col in columns:
        tv.heading(col, text=col)
        tv.column(col, width=140, anchor="w")
    tv.grid(row=0, column=0, sticky="nsew")
    sb_y.grid(row=0, column=1, sticky="ns")
    sb_x.grid(row=1, column=0, sticky="ew")
    parent.rowconfigure(0, weight=1)
    parent.columnconfigure(0, weight=1)
    return tv


def load_tree(tv, rows):
    tv.delete(*tv.get_children())
    for r in rows:
        tv.insert("", "end", values=[str(v) if v is not None else "" for v in r])


def db_fetch(sql, params=()):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall(), [d[0] for d in cur.description]


def db_exec(sql, params=()):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
        conn.commit()


def ask(title, prompt):
    return simpledialog.askstring(title, prompt)



class CrudFrame(tk.Frame):
    """
    Reusable CRUD panel for a single table.
    Subclasses override: TABLE, COLUMNS, PK, FK_COMBOS, build_form_fields.
    """
    TABLE   = ""
    COLUMNS = []   # list of (label, db_col)
    PK      = ""   # primary key col name (for delete/update lookup)

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build_ui()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Title
        tk.Label(self, text=f"Таблиця: {self.TABLE}",
                 bg=BG, font=FONT_H, fg=ACCENT).grid(
            row=0, column=0, sticky="w", padx=20, pady=(14, 4))

        paned = tk.PanedWindow(self, orient="horizontal", bg=BG, sashwidth=6)
        paned.grid(row=1, column=0, sticky="nsew", padx=10, pady=6)

        # LEFT — form
        form_card = tk.Frame(paned, bg=CARD_BG, bd=1, relief="solid")
        paned.add(form_card, minsize=280)
        tk.Label(form_card, text="Редагування", bg=CARD_BG,
                 font=FONT_B, fg=ACCENT).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=12, pady=8)
        self.entries = {}
        self._build_form(form_card)
        btn_row = len(self.COLUMNS) + 1
        make_btn(form_card, "➕ Додати",    self._add).grid(
            row=btn_row, column=0, padx=8, pady=8, sticky="ew")
        make_btn(form_card, "✏️ Оновити",  self._update,  bg="#2E7D32").grid(
            row=btn_row, column=1, padx=8, pady=8, sticky="ew")
        make_btn(form_card, "🗑 Видалити", self._delete,  bg="#B71C1C").grid(
            row=btn_row+1, column=0, columnspan=2, padx=8, pady=4, sticky="ew")
        make_btn(form_card, "🔄 Очистити", self._clear,   bg="#546E7A").grid(
            row=btn_row+2, column=0, columnspan=2, padx=8, pady=4, sticky="ew")
        form_card.columnconfigure(0, weight=1)
        form_card.columnconfigure(1, weight=1)

        # RIGHT — table
        tree_card = tk.Frame(paned, bg=CARD_BG, bd=1, relief="solid")
        paned.add(tree_card, minsize=400)
        tree_card.rowconfigure(0, weight=1)
        tree_card.columnconfigure(0, weight=1)
        cols = [c[0] for c in self.COLUMNS]
        self.tv = make_treeview(tree_card, cols)
        self.tv.bind("<<TreeviewSelect>>", self._on_select)
        make_btn(tree_card, "🔄 Оновити список", self._load,
                 bg=ACCENT).grid(row=2, column=0, sticky="ew", padx=4, pady=4)

        self._load()

    def _build_form(self, parent):
        for i, (label, col) in enumerate(self.COLUMNS, start=1):
            tk.Label(parent, text=label, bg=CARD_BG, font=FONT).grid(
                row=i, column=0, sticky="w", padx=12, pady=3)
            e = tk.Entry(parent, font=FONT, width=22)
            e.grid(row=i, column=1, sticky="ew", padx=8, pady=3)
            self.entries[col] = e

    def _get_select_sql(self):
        cols = ", ".join(f'"{c[1]}"' for c in self.COLUMNS)
        return f'SELECT {cols} FROM public."{self.TABLE}"'

    def _load(self):
        try:
            rows, _ = db_fetch(self._get_select_sql())
            load_tree(self.tv, rows)
        except Exception as ex:
            messagebox.showerror("DB Error", str(ex))

    def _form_values(self):
        return {
            col: self.entries[col].get().strip()
            for _, col in self.COLUMNS
        }

    def _clear(self):
        for e in self.entries.values():
            e.delete(0, "end")

    def _on_select(self, _):
        sel = self.tv.selection()
        if not sel:
            return
        vals = self.tv.item(sel[0])["values"]
        self._clear()
        for i, (_, col) in enumerate(self.COLUMNS):
            if i < len(vals):
                self.entries[col].insert(0, str(vals[i]))

    def _add(self):
        v = self._form_values()
        cols = ", ".join(f'"{k}"' for k in v)
        phs  = ", ".join(["%s"] * len(v))
        try:
            db_exec(f'INSERT INTO public."{self.TABLE}" ({cols}) VALUES ({phs})',
                    list(v.values()))
            self._load()
            self._clear()
        except Exception as ex:
            messagebox.showerror("Помилка додавання", str(ex))

    def _update(self):
        v   = self._form_values()
        pk  = self.PK or list(v.keys())[0]
        pk_val = v.get(pk)
        if not pk_val:
            messagebox.showwarning("Увага", "Введіть значення PK для оновлення")
            return
        sets = ", ".join(f'"{k}"=%s' for k in v if k != pk)
        vals = [val for k, val in v.items() if k != pk] + [pk_val]
        try:
            db_exec(f'UPDATE public."{self.TABLE}" SET {sets} WHERE "{pk}"=%s', vals)
            self._load()
        except Exception as ex:
            messagebox.showerror("Помилка оновлення", str(ex))

    def _delete(self):
        v      = self._form_values()
        pk     = self.PK or list(v.keys())[0]
        pk_val = v.get(pk)
        if not pk_val:
            messagebox.showwarning("Увага", "Введіть PK для видалення")
            return
        if not messagebox.askyesno("Підтвердження", f"Видалити запис {pk}={pk_val}?"):
            return
        try:
            db_exec(f'DELETE FROM public."{self.TABLE}" WHERE "{pk}"=%s', [pk_val])
            self._load()
            self._clear()
        except Exception as ex:
            messagebox.showerror("Помилка видалення", str(ex))



class ComboCrudFrame(CrudFrame):
    """
    Like CrudFrame but some fields are Comboboxes loaded from FK tables.
    FK_COMBOS = {col: (fk_table, fk_col)}
    """
    FK_COMBOS = {}

    def _build_form(self, parent):
        for i, (label, col) in enumerate(self.COLUMNS, start=1):
            tk.Label(parent, text=label, bg=CARD_BG, font=FONT).grid(
                row=i, column=0, sticky="w", padx=12, pady=3)
            if col in self.FK_COMBOS:
                cb = ttk.Combobox(parent, font=FONT, width=20, state="readonly")
                cb.grid(row=i, column=1, sticky="ew", padx=8, pady=3)
                self.entries[col] = cb
                self._load_combo(col, cb)
            else:
                e = tk.Entry(parent, font=FONT, width=22)
                e.grid(row=i, column=1, sticky="ew", padx=8, pady=3)
                self.entries[col] = e

    def _load_combo(self, col, cb):
        tbl, fld = self.FK_COMBOS[col]
        try:
            rows, _ = db_fetch(f'SELECT "{fld}" FROM public."{tbl}" ORDER BY 1')
            cb["values"] = [str(r[0]) for r in rows]
        except Exception:
            pass

    def _form_values(self):
        result = {}
        for _, col in self.COLUMNS:
            widget = self.entries[col]
            if isinstance(widget, ttk.Combobox):
                result[col] = widget.get()
            else:
                result[col] = widget.get().strip()
        return result

    def _clear(self):
        for _, col in self.COLUMNS:
            widget = self.entries[col]
            if isinstance(widget, ttk.Combobox):
                widget.set("")
                self._load_combo(col, widget)
            else:
                widget.delete(0, "end")

    def _on_select(self, _):
        sel = self.tv.selection()
        if not sel:
            return
        vals = self.tv.item(sel[0])["values"]
        self._clear()
        for i, (_, col) in enumerate(self.COLUMNS):
            widget = self.entries[col]
            v = str(vals[i]) if i < len(vals) else ""
            if isinstance(widget, ttk.Combobox):
                widget.set(v)
            else:
                widget.insert(0, v)



class RestaurantFrame(CrudFrame):
    TABLE   = "ресторан"
    PK      = "назва"
    COLUMNS = [
        ("Назва",          "назва"),
        ("Спеціалізація",  "спеціалізація"),
        ("Адреса",         "адреса"),
    ]
    def _update(self):
        v = self._form_values()
        try:
            db_exec(
                'UPDATE public."ресторан" SET "спеціалізація"=%s, "адреса"=%s WHERE "назва"=%s',
                [v["спеціалізація"], v["адреса"], v["назва"]])
            self._load()
        except Exception as ex:
            messagebox.showerror("Помилка", str(ex))


class SpivrobitnykFrame(CrudFrame):
    TABLE   = "співробітник"
    PK      = "id_карта"
    COLUMNS = [
        ("ID картки",  "id_карта"),
        ("ПІБ",        "піб"),
        ("Час праці",  "час_праці"),
    ]


class OfficiantFrame(ComboCrudFrame):
    TABLE   = "офіціант"
    PK      = "id_карта"
    COLUMNS = [
        ("ID картки",      "id_карта"),
        ("Кваліфікація",   "кваліфікація"),
    ]
    FK_COMBOS = {"id_карта": ("співробітник", "id_карта")}


class CookFrame(ComboCrudFrame):
    TABLE   = "повар"
    PK      = "id_карта"
    COLUMNS = [
        ("ID картки",      "id_карта"),
        ("Спеціалізація",  "спеціалізація"),
    ]
    FK_COMBOS = {"id_карта": ("співробітник", "id_карта")}


class ManagerFrame(CrudFrame):
    TABLE   = "керівник"
    PK      = "id_карта"
    COLUMNS = [
        ("ID картки",    "id_карта"),
        ("ПІБ",          "піб"),
        ("Роки досвіду", "роки_досвіду"),
    ]


class BrandChefFrame(CrudFrame):
    TABLE   = "бренд_шеф"
    PK      = "id_карта"
    COLUMNS = [
        ("ID картки", "id_карта"),
        ("ПІБ",       "піб"),
    ]


class DishFrame(CrudFrame):
    TABLE   = "страва"
    PK      = "номер_в_меню"
    COLUMNS = [
        ("Номер в меню", "номер_в_меню"),
        ("Калорії",      "калорії"),
        ("Ціна",         "ціна"),
    ]


class IngredientFrame(CrudFrame):
    TABLE   = "інгредієнт"
    PK      = "id"
    COLUMNS = [
        ("ID",                       "id"),
        ("Назва",                    "назва"),
        ("Номер в порядку приготування", "номер_в_порядку_приготування"),
    ]


class StageFrame(CrudFrame):
    TABLE   = "етап_виробництва"
    PK      = "id"
    COLUMNS = [
        ("ID",               "id"),
        ("Назва етапу",      "назва_етапу"),
        ("Порядковий номер", "порядковий_номер"),
        ("Час виконання",    "час_виконання"),
    ]



class WorksAtFrame(ComboCrudFrame):
    TABLE   = "працює"
    PK      = "співробітник_id"
    COLUMNS = [
        ("Співробітник ID",  "співробітник_id"),
        ("Ресторан",         "ресторан_назва"),
    ]
    FK_COMBOS = {
        "співробітник_id": ("співробітник", "id_карта"),
        "ресторан_назва":  ("ресторан",     "назва"),
    }
    def _add(self):
        v = self._form_values()
        try:
            db_exec('INSERT INTO public."працює" ("співробітник_id","ресторан_назва") VALUES (%s,%s)',
                    [v["співробітник_id"], v["ресторан_назва"]])
            self._load(); self._clear()
        except Exception as ex:
            messagebox.showerror("Помилка", str(ex))


class ManagesFrame(ComboCrudFrame):
    TABLE   = "керує"
    PK      = "керівник_id"
    COLUMNS = [
        ("Керівник ID", "керівник_id"),
        ("Ресторан",    "ресторан_назва"),
    ]
    FK_COMBOS = {
        "керівник_id":  ("керівник",  "id_карта"),
        "ресторан_назва": ("ресторан", "назва"),
    }


class SellsFrame(ComboCrudFrame):
    TABLE   = "продає"
    PK      = "ресторан_назва"
    COLUMNS = [
        ("Ресторан",    "ресторан_назва"),
        ("Страва ID",   "страва_id"),
    ]
    FK_COMBOS = {
        "ресторан_назва": ("ресторан", "назва"),
        "страва_id":      ("страва",   "номер_в_меню"),
    }


class ServesFrame(ComboCrudFrame):
    TABLE   = "подає"
    PK      = "офіціант_id"
    COLUMNS = [
        ("Офіціант ID", "офіціант_id"),
        ("Страва ID",   "страва_id"),
    ]
    FK_COMBOS = {
        "офіціант_id": ("офіціант", "id_карта"),
        "страва_id":   ("страва",   "номер_в_меню"),
    }


class HasIngredientFrame(ComboCrudFrame):
    TABLE   = "має"
    PK      = "страва_id"
    COLUMNS = [
        ("Страва ID",     "страва_id"),
        ("Інгредієнт ID", "інгредієнт_id"),
    ]
    FK_COMBOS = {
        "страва_id":      ("страва",      "номер_в_меню"),
        "інгредієнт_id":  ("інгредієнт",  "id"),
    }


class OwnsFrame(ComboCrudFrame):
    TABLE   = "володіє"
    PK      = "бренд_шеф_id"
    COLUMNS = [
        ("Бренд-шеф ID", "бренд_шеф_id"),
        ("Страва ID",    "страва_id"),
    ]
    FK_COMBOS = {
        "бренд_шеф_id": ("бренд_шеф", "id_карта"),
        "страва_id":    ("страва",     "номер_в_меню"),
    }


class CooksFrame(ComboCrudFrame):
    TABLE   = "готує"
    PK      = "повар_id"
    COLUMNS = [
        ("Повар ID",  "повар_id"),
        ("Етап ID",   "етап_id"),
        ("Страва ID", "страва_id"),
    ]
    FK_COMBOS = {
        "повар_id":  ("повар",             "id_карта"),
        "етап_id":   ("етап_виробництва",  "id"),
        "страва_id": ("страва",            "номер_в_меню"),
    }



QUERIES = [
    {
        "title": "Q1. Страви дорожче X грн у ресторані R",
        "params": [("Назва ресторану", str), ("Мін. ціна (грн)", float)],
        "sql": """
            SELECT с."номер_в_меню", с."калорії", с."ціна", p."ресторан_назва"
            FROM public."страва" с
            JOIN public."продає" p ON p."страва_id" = с."номер_в_меню"
            WHERE p."ресторан_назва" = %s AND с."ціна" > %s
            ORDER BY с."ціна"
        """,
    },
    {
        "title": "Q2. Офіціанти ресторану R з кваліфікацією K",
        "params": [("Назва ресторану", str), ("Кваліфікація (або %)", str)],
        "sql": """
            SELECT sp."піб", o."кваліфікація", pr."ресторан_назва"
            FROM public."офіціант" o
            JOIN public."співробітник" sp ON sp."id_карта" = o."id_карта"
            JOIN public."працює" pr ON pr."співробітник_id" = sp."id_карта"
            WHERE pr."ресторан_назва" = %s AND o."кваліфікація" ILIKE %s
        """,
    },
    {
        "title": "Q3. Страви з інгредієнтом №X (за ID)",
        "params": [("ID інгредієнта", int)],
        "sql": """
            SELECT с."номер_в_меню", с."калорії", с."ціна", i."назва" AS інгредієнт
            FROM public."страва" с
            JOIN public."має" m ON m."страва_id" = с."номер_в_меню"
            JOIN public."інгредієнт" i ON i."id" = m."інгредієнт_id"
            WHERE i."id" = %s
        """,
    },
    {
        "title": "Q4. Повари зі спеціалізацією S та їхні страви",
        "params": [("Спеціалізація (або %)", str)],
        "sql": """
            SELECT sp."піб", p."спеціалізація", с."номер_в_меню", с."ціна"
            FROM public."повар" p
            JOIN public."співробітник" sp ON sp."id_карта" = p."id_карта"
            JOIN public."готує" g ON g."повар_id" = p."id_карта"
            JOIN public."страва" с ON с."номер_в_меню" = g."страва_id"
            WHERE p."спеціалізація" ILIKE %s
            ORDER BY sp."піб"
        """,
    },
    {
        "title": "Q5. Ресторани, що продають страви калорійністю < X ккал",
        "params": [("Макс. калорійність", int)],
        "sql": """
            SELECT DISTINCT r."назва", r."адреса", с."калорії", с."номер_в_меню"
            FROM public."ресторан" r
            JOIN public."продає" pr ON pr."ресторан_назва" = r."назва"
            JOIN public."страва" с ON с."номер_в_меню" = pr."страва_id"
            WHERE с."калорії" < %s
            ORDER BY r."назва"
        """,
    },
    {
        "title": "Q6. Офіціанти, що подають ТОЧНО ті самі страви, що й офіціант №X",
        "params": [("ID офіціанта", int)],
        "sql": """
            SELECT o2."id_карта", sp."піб"
            FROM public."офіціант" o2
            JOIN public."співробітник" sp ON sp."id_карта" = o2."id_карта"
            WHERE o2."id_карта" <> %s
              AND NOT EXISTS (
                  SELECT "страва_id" FROM public."подає" WHERE "офіціант_id" = %s
                  EXCEPT
                  SELECT "страва_id" FROM public."подає" WHERE "офіціант_id" = o2."id_карта"
              )
              AND NOT EXISTS (
                  SELECT "страва_id" FROM public."подає" WHERE "офіціант_id" = o2."id_карта"
                  EXCEPT
                  SELECT "страва_id" FROM public."подає" WHERE "офіціант_id" = %s
              )
        """,
        "param_count": 3,
    },
    {
        "title": "Q7. Бренд-шефи, що володіють УСІМА стравами ресторану R",
        "params": [("Назва ресторану", str)],
        "sql": """
            SELECT bs."id_карта", bs."піб"
            FROM public."бренд_шеф" bs
            WHERE NOT EXISTS (
                SELECT p."страва_id"
                FROM public."продає" p
                WHERE p."ресторан_назва" = %s
                EXCEPT
                SELECT v."страва_id"
                FROM public."володіє" v
                WHERE v."бренд_шеф_id" = bs."id_карта"
            )
        """,
    },
]

REPORTS = [
    {
        "title": "R1. Зведення: ресторан — к-ть страв — середня ціна — сумарні калорії",
        "sql": """
            SELECT r."назва",
                   COUNT(DISTINCT pr."страва_id")             AS кількість_страв,
                   ROUND(AVG(с."ціна")::numeric, 2)           AS середня_ціна,
                   SUM(с."калорії")                           AS сумарні_калорії,
                   ROUND(AVG(с."калорії")::numeric, 1)        AS середні_калорії
            FROM public."ресторан" r
            LEFT JOIN public."продає" pr ON pr."ресторан_назва" = r."назва"
            LEFT JOIN public."страва" с  ON с."номер_в_меню" = pr."страва_id"
            GROUP BY r."назва"
            ORDER BY кількість_страв DESC
        """,
    },
    {
        "title": "R2. Повари: к-ть страв × сумарний час етапів",
        "sql": """
            SELECT sp."піб",
                   p."спеціалізація",
                   COUNT(DISTINCT g."страва_id")               AS кількість_страв,
                   SUM(e."час_виконання")                      AS сумарний_час_хв,
                   ROUND(AVG(e."час_виконання")::numeric, 1)   AS середній_час_хв
            FROM public."повар" p
            JOIN public."співробітник" sp ON sp."id_карта" = p."id_карта"
            LEFT JOIN public."готує" g ON g."повар_id" = p."id_карта"
            LEFT JOIN public."етап_виробництва" e ON e."id" = g."етап_id"
            GROUP BY sp."піб", p."спеціалізація"
            ORDER BY кількість_страв DESC
        """,
    },
    {
        "title": "R3. Інгредієнти: к-ть страв де використовуються",
        "sql": """
            SELECT i."назва",
                   i."номер_в_порядку_приготування",
                   COUNT(m."страва_id")  AS страв_використовує,
                   COUNT(DISTINCT bu."бренд_шеф_id") AS бренд_шефів_знають
            FROM public."інгредієнт" i
            LEFT JOIN public."має" m ON m."інгредієнт_id" = i."id"
            LEFT JOIN public."бере_участь" bu ON bu."інгредієнт_id" = i."id"
            GROUP BY i."id", i."назва", i."номер_в_порядку_приготування"
            ORDER BY страв_використовує DESC
        """,
    },
    {
        "title": "R4. Офіціанти: к-ть страв, що подають + ресторан",
        "sql": """
            SELECT sp."піб",
                   o."кваліфікація",
                   pr."ресторан_назва",
                   COUNT(pd."страва_id") AS подає_страв,
                   SUM(с."ціна")         AS сума_цін
            FROM public."офіціант" o
            JOIN public."співробітник" sp ON sp."id_карта" = o."id_карта"
            LEFT JOIN public."подає" pd ON pd."офіціант_id" = o."id_карта"
            LEFT JOIN public."страва" с   ON с."номер_в_меню" = pd."страва_id"
            LEFT JOIN public."працює" pr  ON pr."співробітник_id" = sp."id_карта"
            GROUP BY sp."піб", o."кваліфікація", pr."ресторан_назва"
            ORDER BY подає_страв DESC
        """,
    },
]


class QueriesFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        tk.Label(self, text="Запити", bg=BG, font=FONT_H, fg=ACCENT).grid(
            row=0, column=0, sticky="w", padx=20, pady=(14, 4))

        paned = tk.PanedWindow(self, orient="horizontal", bg=BG, sashwidth=6)
        paned.grid(row=1, column=0, sticky="nsew", padx=10, pady=6)

        # LEFT — list of queries
        left = tk.Frame(paned, bg=CARD_BG, bd=1, relief="solid")
        paned.add(left, minsize=260)
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)
        tk.Label(left, text="Оберіть запит:", bg=CARD_BG, font=FONT_B).grid(
            row=0, column=0, sticky="w", padx=8, pady=6)
        self.q_list = tk.Listbox(left, font=FONT, selectmode="single",
                                 activestyle="dotbox", bd=0, relief="flat",
                                 selectbackground=ACCENT, selectforeground="white")
        self.q_list.grid(row=1, column=0, sticky="nsew", padx=4)
        for q in QUERIES:
            self.q_list.insert("end", q["title"])
        make_btn(left, "▶ Виконати", self._run).grid(
            row=2, column=0, sticky="ew", padx=6, pady=6)

        # RIGHT — results
        right = tk.Frame(paned, bg=CARD_BG, bd=1, relief="solid")
        paned.add(right, minsize=500)
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)
        self.result_label = tk.Label(right, text="Результати", bg=CARD_BG,
                                     font=FONT_B, fg=ACCENT)
        self.result_label.grid(row=0, column=0, sticky="w", padx=10, pady=6)
        self.tree_frame = tk.Frame(right, bg=CARD_BG)
        self.tree_frame.grid(row=1, column=0, sticky="nsew", padx=6, pady=4)
        self.tree_frame.rowconfigure(0, weight=1)
        self.tree_frame.columnconfigure(0, weight=1)
        self.tv = ttk.Treeview(self.tree_frame, show="headings")
        sb_y = ttk.Scrollbar(self.tree_frame, orient="vertical",   command=self.tv.yview)
        sb_x = ttk.Scrollbar(self.tree_frame, orient="horizontal", command=self.tv.xview)
        self.tv.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
        self.tv.grid(row=0, column=0, sticky="nsew")
        sb_y.grid(row=0, column=1, sticky="ns")
        sb_x.grid(row=1, column=0, sticky="ew")

    def _run(self):
        sel = self.q_list.curselection()
        if not sel:
            messagebox.showwarning("Увага", "Оберіть запит зі списку")
            return
        q = QUERIES[sel[0]]
        params = []
        for (label, typ) in q.get("params", []):
            raw = ask(q["title"], f"{label}:")
            if raw is None:
                return
            try:
                params.append(typ(raw))
            except ValueError:
                messagebox.showerror("Помилка", f"Невірний тип для «{label}»")
                return
        if "param_count" in q:
            params = params * q["param_count"]
        try:
            rows, cols = db_fetch(q["sql"], params)
            self.result_label.config(text=f"{q['title']}  ({len(rows)} рядків)")
            self.tv.delete(*self.tv.get_children())
            self.tv["columns"] = cols
            for c in cols:
                self.tv.heading(c, text=c)
                self.tv.column(c, width=140, anchor="w")
            for r in rows:
                self.tv.insert("", "end", values=[str(v) if v is not None else "" for v in r])
        except Exception as ex:
            messagebox.showerror("DB Error", str(ex))


class ReportsFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        tk.Label(self, text="Звіти", bg=BG, font=FONT_H, fg=ACCENT).grid(
            row=0, column=0, sticky="w", padx=20, pady=(14, 4))

        paned = tk.PanedWindow(self, orient="horizontal", bg=BG, sashwidth=6)
        paned.grid(row=1, column=0, sticky="nsew", padx=10, pady=6)

        left = tk.Frame(paned, bg=CARD_BG, bd=1, relief="solid")
        paned.add(left, minsize=240)
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)
        tk.Label(left, text="Оберіть звіт:", bg=CARD_BG, font=FONT_B).grid(
            row=0, column=0, sticky="w", padx=8, pady=6)
        self.r_list = tk.Listbox(left, font=FONT, selectmode="single",
                                 activestyle="dotbox", bd=0, relief="flat",
                                 selectbackground=ACCENT, selectforeground="white")
        self.r_list.grid(row=1, column=0, sticky="nsew", padx=4)
        for r in REPORTS:
            self.r_list.insert("end", r["title"])
        make_btn(left, "▶ Показати", self._run).grid(
            row=2, column=0, sticky="ew", padx=6, pady=6)

        right = tk.Frame(paned, bg=CARD_BG, bd=1, relief="solid")
        paned.add(right, minsize=500)
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)
        self.lbl = tk.Label(right, text="Результат звіту", bg=CARD_BG,
                            font=FONT_B, fg=ACCENT)
        self.lbl.grid(row=0, column=0, sticky="w", padx=10, pady=6)
        f = tk.Frame(right, bg=CARD_BG)
        f.grid(row=1, column=0, sticky="nsew", padx=6, pady=4)
        f.rowconfigure(0, weight=1)
        f.columnconfigure(0, weight=1)
        self.tv = ttk.Treeview(f, show="headings")
        sb_y = ttk.Scrollbar(f, orient="vertical",   command=self.tv.yview)
        sb_x = ttk.Scrollbar(f, orient="horizontal", command=self.tv.xview)
        self.tv.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
        self.tv.grid(row=0, column=0, sticky="nsew")
        sb_y.grid(row=0, column=1, sticky="ns")
        sb_x.grid(row=1, column=0, sticky="ew")

    def _run(self):
        sel = self.r_list.curselection()
        if not sel:
            messagebox.showwarning("Увага", "Оберіть звіт")
            return
        r = REPORTS[sel[0]]
        try:
            rows, cols = db_fetch(r["sql"])
            self.lbl.config(text=f"{r['title']}  ({len(rows)} рядків)")
            self.tv.delete(*self.tv.get_children())
            self.tv["columns"] = cols
            for c in cols:
                self.tv.heading(c, text=c)
                self.tv.column(c, width=160, anchor="w")
            for row in rows:
                self.tv.insert("", "end",
                               values=[str(v) if v is not None else "" for v in row])
        except Exception as ex:
            messagebox.showerror("DB Error", str(ex))


MENU_ITEMS = [
    ("🏠  Головна",          "home"),
    ("─────────────────", None),
    ("🏪  Ресторани",        "ресторан"),
    ("👤  Співробітники",    "співробітник"),
    ("🍳  Кухарі",           "повар"),
    ("🍽️  Офіціанти",       "офіціант"),
    ("👔  Керівники",        "керівник"),
    ("⭐  Бренд-шефи",       "бренд_шеф"),
    ("─────────────────", None),
    ("🥘  Страви",           "страва"),
    ("🥕  Інгредієнти",      "інгредієнт"),
    ("⚙️  Етапи виробн.",   "етап_виробництва"),
    ("─────────────────", None),
    ("🔗  Працює в",         "працює"),
    ("🔗  Керує",            "керує"),
    ("🔗  Продає",           "продає"),
    ("🔗  Подає",            "подає"),
    ("🔗  Страва-інгредієнт","має"),
    ("🔗  Бренд-шеф-страва", "володіє"),
    ("🔗  Готує",            "готує"),
    ("─────────────────", None),
    ("🔍  Запити",           "queries"),
    ("📊  Звіти",            "reports"),
]

FRAME_MAP = {
    "ресторан":          RestaurantFrame,
    "співробітник":      SpivrobitnykFrame,
    "повар":             CookFrame,
    "офіціант":          OfficiantFrame,
    "керівник":          ManagerFrame,
    "бренд_шеф":         BrandChefFrame,
    "страва":            DishFrame,
    "інгредієнт":        IngredientFrame,
    "етап_виробництва":  StageFrame,
    "працює":            WorksAtFrame,
    "керує":             ManagesFrame,
    "продає":            SellsFrame,
    "подає":             ServesFrame,
    "має":               HasIngredientFrame,
    "володіє":           OwnsFrame,
    "готує":             CooksFrame,
    "queries":           QueriesFrame,
    "reports":           ReportsFrame,
}


class HomeFrame(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        center = tk.Frame(self, bg=BG)
        center.place(relx=0.5, rely=0.4, anchor="center")
        tk.Label(center, text="🍽️  Ресторанна БД",
                 bg=BG, font=("Segoe UI", 28, "bold"), fg=ACCENT).pack(pady=10)
        tk.Label(center,
                 text="Система управління базою даних ресторанної мережі\n"
                      "Оберіть розділ з меню зліва",
                 bg=BG, font=("Segoe UI", 12), fg="#555").pack(pady=6)
        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT version()")
                    ver = cur.fetchone()[0]
            status = f"✅ Підключено: {ver[:60]}…"
            color  = "#2E7D32"
        except Exception as ex:
            status = f"❌ Помилка підключення: {ex}"
            color  = "#B71C1C"
        tk.Label(center, text=status, bg=BG,
                 font=("Segoe UI", 9), fg=color, wraplength=520).pack(pady=14)
        stats_frame = tk.Frame(center, bg=BG)
        stats_frame.pack(pady=10)
        tables = [
            ("Ресторанів",   'SELECT COUNT(*) FROM public."ресторан"'),
            ("Страв",        'SELECT COUNT(*) FROM public."страва"'),
            ("Співробітн.",  'SELECT COUNT(*) FROM public."співробітник"'),
            ("Інгредієнтів", 'SELECT COUNT(*) FROM public."інгредієнт"'),
        ]
        for i, (label, sql) in enumerate(tables):
            card = tk.Frame(stats_frame, bg=CARD_BG, bd=1, relief="solid",
                            padx=18, pady=12)
            card.grid(row=0, column=i, padx=8)
            try:
                rows, _ = db_fetch(sql)
                val = str(rows[0][0])
            except Exception:
                val = "—"
            tk.Label(card, text=val, bg=CARD_BG,
                     font=("Segoe UI", 22, "bold"), fg=ACCENT).pack()
            tk.Label(card, text=label, bg=CARD_BG, font=FONT).pack()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Ресторанна БД")
        self.geometry("1200x700")
        self.configure(bg=BG)
        self.minsize(900, 550)
        self._frames = {}
        self._build()

    def _build(self):
        # Style
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview",
                        background=CARD_BG, foreground="#222",
                        rowheight=26, fieldbackground=CARD_BG, font=FONT)
        style.configure("Treeview.Heading",
                        background=ACCENT, foreground="white",
                        font=FONT_B, relief="flat")
        style.map("Treeview", background=[("selected", "#C5CAE9")])
        style.configure("TScrollbar", background=BG)

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        sidebar = tk.Frame(self, bg=SIDEBAR, width=210)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="🍴 Меню", bg=SIDEBAR, fg=SB_FG,
                 font=("Segoe UI", 13, "bold")).pack(pady=(18, 6), padx=14, anchor="w")

        canvas = tk.Canvas(sidebar, bg=SIDEBAR, bd=0, highlightthickness=0)
        sb = tk.Scrollbar(sidebar, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        inner = tk.Frame(canvas, bg=SIDEBAR)
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfig(win_id, width=canvas.winfo_width())
        inner.bind("<Configure>", _on_configure)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self._sb_btns = []
        for label, key in MENU_ITEMS:
            if key is None:
                tk.Label(inner, text=label, bg=SIDEBAR, fg="#7986CB",
                         font=("Segoe UI", 8)).pack(fill="x", padx=10, pady=(4, 0))
            else:
                btn = tk.Button(inner, text=label, bg=SIDEBAR, fg=SB_FG,
                                font=FONT, anchor="w", relief="flat", bd=0,
                                padx=14, pady=6, cursor="hand2",
                                activebackground=SB_SEL, activeforeground=SB_FG,
                                command=lambda k=key: self.show(k))
                btn.pack(fill="x")
                self._sb_btns.append((key, btn))

        self.content = tk.Frame(self, bg=BG)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.rowconfigure(0, weight=1)
        self.content.columnconfigure(0, weight=1)

        self.show("home")

    def show(self, key):
        for k, btn in self._sb_btns:
            btn.configure(bg=SB_SEL if k == key else SIDEBAR)

        if key not in self._frames:
            cls = FRAME_MAP.get(key)
            if cls is None:
                if key == "home":
                    cls = HomeFrame
                else:
                    return
            frame = cls(self.content, self)
            frame.grid(row=0, column=0, sticky="nsew")
            self._frames[key] = frame
        else:
            self._frames[key].tkraise()


if __name__ == "__main__":
    app = App()
    app.mainloop()