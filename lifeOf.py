"""
PULSE // FIT - offline fitness, nutrition, and calorie tracker.

Install dependencies with:
    pip install customtkinter matplotlib
"""

import random
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
from typing import Any

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.dates import DateFormatter
from matplotlib.figure import Figure


DB_PATH = Path(__file__).with_name("fitness_tracker.db")
BG = "#090f18"
SIDEBAR = "#0d1724"
CARD = "#121e2c"
BORDER = "#233448"
INPUT = "#0d1826"
SURFACE_HOVER = "#1b2b3d"
BLUE = "#4b5acb"
BLUE_HOVER = "#3e50c0"
BLUE_TEXT = "#91a3ff"
GREEN = "#39d6b0"
GREEN_HOVER = "#22b795"
RED = "#fb7185"
AMBER = "#fbbf63"
TEXT = "#f3f6fb"
MUTED = "#96a6ba"
FONT = "Segoe UI"
CORNER_RADIUS = 0

FOODS = {
    "roti": (110, 3.0), "chapati": (110, 3.0), "white rice": (205, 4.3),
    "rice": (205, 4.3), "brown rice": (215, 5.0), "boiled egg": (78, 6.3),
    "egg": (78, 6.3), "eggs": (156, 12.6), "omelette": (154, 11.0),
    "chicken breast": (165, 31.0), "chicken curry": (240, 24.0),
    "paneer": (265, 18.0), "dal": (180, 12.0), "lentils": (180, 12.0),
    "oats": (150, 5.0), "banana": (105, 1.3), "apple": (95, 0.5),
    "orange": (62, 1.2), "milk": (122, 8.0), "curd": (98, 5.0),
    "yogurt": (100, 5.0), "bread": (80, 3.0), "whole wheat bread": (90, 4.0),
    "peanut butter": (95, 4.0), "whey protein": (120, 24.0),
    "idli": (58, 2.0), "dosa": (168, 4.0), "poha": (250, 5.0),
    "upma": (220, 6.0), "salad": (60, 2.0), "almonds": (164, 6.0),
    "black coffee": (2, 0.3), "tea": (35, 1.0), "green tea": (2, 0.0),
    "potato": (130, 3.0), "sweet potato": (115, 2.0), "tofu": (144, 17.0),
    "fish": (180, 25.0), "salmon": (208, 22.0), "tuna": (132, 29.0),
    "beef": (250, 26.0), "turkey": (135, 29.0), "broccoli": (55, 4.0),
    "spinach": (23, 3.0), "avocado": (160, 2.0), "cheese": (113, 7.0),
    "cottage cheese": (98, 11.0), "hummus": (166, 8.0),
    "chickpeas": (164, 9.0), "kidney beans": (127, 9.0),
    "pasta": (221, 8.0), "noodles": (220, 7.0), "quinoa": (120, 4.4),
    "corn": (96, 3.4), "cucumber": (16, 0.7), "tomato": (22, 1.1),
    "strawberries": (49, 1.0), "peanuts": (161, 7.0), "protein bar": (200, 20.0),
    "pancakes": (227, 6.0), "cereal": (150, 4.0), "granola": (200, 5.0),
}
MEAL_SLOTS = ("Breakfast", "Morning Snack", "Lunch", "Evening Snack", "Dinner", "Late Night")
ACTIVITIES = ("Sedentary", "Light", "Moderate", "Active")
ACTIVITY_FACTORS = {"Sedentary": 1.2, "Light": 1.375, "Moderate": 1.55, "Active": 1.725}
EXERCISE_METS = {
    "Running": 9.8, "Brisk Walk": 4.3, "Cycling": 7.5, "Push-ups": 6.0,
    "Squats": 5.0, "Jump Rope": 11.8, "Weight Training": 5.0, "HIIT": 8.0,
    "Jogging": 7.0, "Burpees": 8.0, "Mountain Climbers": 8.0,
    "Jumping Jacks": 8.0, "Plank": 3.0, "Lunges": 4.5,
}


@contextmanager
def database() -> Any:
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    with database() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                age INTEGER NOT NULL, gender TEXT NOT NULL, height_cm REAL NOT NULL,
                weight_kg REAL NOT NULL, initial_weight REAL NOT NULL,
                activity TEXT NOT NULL, goal TEXT NOT NULL DEFAULT 'Maintain',
                created_at TEXT NOT NULL
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS meals (
                id INTEGER PRIMARY KEY AUTOINCREMENT, logged_at TEXT NOT NULL,
                slot TEXT NOT NULL, food TEXT NOT NULL, quantity REAL NOT NULL,
                calories REAL NOT NULL, protein REAL NOT NULL
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS workouts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, logged_at TEXT NOT NULL,
                exercise TEXT NOT NULL, duration REAL NOT NULL, calories REAL NOT NULL
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS weight_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT, logged_on TEXT NOT NULL UNIQUE,
                weight_kg REAL NOT NULL
            )"""
        )
        conn.execute(
            """INSERT OR IGNORE INTO profile
               (id, age, gender, height_cm, weight_kg, initial_weight, activity, goal, created_at)
               VALUES (1, 28, 'Male', 175, 75, 75, 'Moderate', 'Maintain', ?)""",
            (date.today().isoformat(),),
        )
        profile = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        conn.execute(
            "INSERT OR IGNORE INTO weight_history (logged_on, weight_kg) VALUES (?, ?)",
            (profile["created_at"][:10], profile["initial_weight"]),
        )


def profile_metrics(profile: sqlite3.Row) -> tuple[float, float, float]:
    height_m = float(profile["height_cm"]) / 100
    bmi = float(profile["weight_kg"]) / (height_m * height_m)
    if profile["gender"] == "Male":
        bmr = 10 * float(profile["weight_kg"]) + 6.25 * float(profile["height_cm"]) - 5 * int(profile["age"]) + 5
    else:
        bmr = 10 * float(profile["weight_kg"]) + 6.25 * float(profile["height_cm"]) - 5 * int(profile["age"]) - 161
    return bmi, bmr, bmr * ACTIVITY_FACTORS[profile["activity"]]


def goal_target(tdee: float, goal: str) -> int:
    adjustment = {"Weight Loss": -450, "Maintain": 0, "Weight Gain": 400}[goal]
    return max(800, round(tdee + adjustment))


class PulseFitApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PULSE FIT | Fitness Dashboard")
        self.geometry("1440x900")
        self.minsize(1180, 780)
        self.configure(fg_color=BG)
        self.selected_date = date.today()
        self.active_tab = "Daily Tracker"
        self.profile: sqlite3.Row
        self.target = 0
        self.routine: list[dict[str, Any]] = []
        self.status_var = tk.StringVar(value="")
        self._food_base: tuple[float, float] | None = None
        self._food_entry_after: str | None = None
        self._build_shell()
        self.refresh_profile()
        self.show_tab("Daily Tracker")

    def _build_shell(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.sidebar = ctk.CTkFrame(self, width=272, fg_color=SIDEBAR, corner_radius=0, border_width=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.content = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew", padx=24, pady=20)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent", corner_radius=CORNER_RADIUS)
        brand.pack(fill="x", padx=18, pady=(20, 1))
        ctk.CTkLabel(brand, text="PULSE", font=(FONT, 22, "bold"), text_color=TEXT).pack(side="left")
        ctk.CTkLabel(brand, text="FIT", font=(FONT, 11, "bold"), text_color=GREEN).pack(side="left", padx=(7, 0), pady=(6, 0))
        ctk.CTkLabel(self.sidebar, text="YOUR OFFLINE FITNESS STUDIO", font=(FONT, 9, "bold"), text_color=MUTED).pack(anchor="w", padx=19, pady=(0, 16))
        ctk.CTkLabel(self.sidebar, text="PROFILE & TARGETS", font=(FONT, 9, "bold"), text_color=BLUE_TEXT).pack(anchor="w", padx=14, pady=(0, 6))
        self.profile_card = self._card(self.sidebar)
        self.profile_card.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkLabel(self.profile_card, text="YOUR DETAILS", font=(FONT, 10, "bold"), text_color=TEXT).pack(anchor="w", padx=12, pady=(10, 4))

        self.age_entry = self._profile_entry(self.profile_card, "Age", "28")
        self.gender_menu = self._profile_menu(self.profile_card, "Gender", ("Male", "Female"))
        self.height_entry = self._profile_entry(self.profile_card, "Height (cm)", "175")
        self.weight_entry = self._profile_entry(self.profile_card, "Weight (kg)", "75")
        self.activity_menu = self._profile_menu(self.profile_card, "Activity", ACTIVITIES)
        self.profile_status = ctk.CTkLabel(self.profile_card, text="", font=(FONT, 10), text_color=RED, wraplength=210)
        self.profile_status.pack(anchor="w", padx=12, pady=(2, 0))
        self._button(self.profile_card, "Save & Recalculate", self.save_profile, color=BLUE).pack(fill="x", padx=12, pady=(6, 12))

        self.metrics_card = self._card(self.sidebar)
        self.metrics_card.pack(fill="x", padx=12, pady=(0, 12))
        self.bmi_label = ctk.CTkLabel(self.metrics_card, text="BMI --", font=(FONT, 14, "bold"), text_color=TEXT)
        self.bmi_label.pack(anchor="w", padx=12, pady=(10, 0))
        self.bmr_label = ctk.CTkLabel(self.metrics_card, text="BMR --  |  TDEE --", font=(FONT, 10), text_color=MUTED)
        self.bmr_label.pack(anchor="w", padx=12, pady=(2, 6))
        self.goal_buttons: dict[str, ctk.CTkButton] = {}
        for goal in ("Weight Loss", "Maintain", "Weight Gain"):
            btn = self._button(self.metrics_card, "", lambda value=goal: self.set_goal(value), color=INPUT, text_color=TEXT, height=30)
            btn.pack(fill="x", padx=10, pady=3)
            self.goal_buttons[goal] = btn
        self.target_label = ctk.CTkLabel(self.metrics_card, text="Daily target: -- kcal", font=(FONT, 10, "bold"), text_color=GREEN)
        self.target_label.pack(anchor="w", padx=12, pady=(6, 10))

        ctk.CTkLabel(self.sidebar, text="WORKSPACE", font=(FONT, 9, "bold"), text_color=BLUE_TEXT).pack(anchor="w", padx=14, pady=(0, 5))
        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        for tab in ("Daily Tracker", "Workout Advisor", "Analytics & Graphs"):
            button = self._button(self.sidebar, tab, lambda value=tab: self.show_tab(value), color=INPUT, text_color=TEXT, anchor="w", height=40)
            button.pack(fill="x", padx=12, pady=3)
            self.nav_buttons[tab] = button
        ctk.CTkLabel(self.sidebar, text="PRIVATE BY DESIGN\nAll data stays on this device.", font=(FONT, 10), text_color=MUTED, justify="left").pack(side="bottom", anchor="w", padx=16, pady=14)

    def _card(self, parent: Any) -> ctk.CTkFrame:
        return ctk.CTkFrame(parent, fg_color=CARD, corner_radius=CORNER_RADIUS, border_width=1, border_color=BORDER)

    def _button(self, parent: Any, text: str, command: Any, color: str = BLUE, text_color: str = TEXT, height: int = 34, **kwargs: Any) -> ctk.CTkButton:
        hover = (
            BLUE_HOVER if color == BLUE else
            GREEN_HOVER if color == GREEN else
            RED if color == "#7f1d1d" else
            SURFACE_HOVER if color == INPUT else color
        )
        button_text_color = "#06231f" if color == GREEN and text_color == TEXT else text_color
        return ctk.CTkButton(
            parent, text=text, command=command, fg_color=color, hover_color=hover,
            text_color=button_text_color, corner_radius=CORNER_RADIUS, height=height,
            font=(FONT, 11, "bold"), **kwargs,
        )

    def _profile_entry(self, parent: Any, label: str, value: str) -> ctk.CTkEntry:
        row = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=CORNER_RADIUS)
        row.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(row, text=label, font=(FONT, 10), text_color=MUTED, width=82, anchor="w").pack(side="left")
        entry = ctk.CTkEntry(row, height=30, fg_color=INPUT, border_color=BORDER, text_color=TEXT, font=(FONT, 11), corner_radius=CORNER_RADIUS, border_width=1)
        entry.pack(side="right", fill="x", expand=True)
        entry.insert(0, value)
        return entry

    def _profile_menu(self, parent: Any, label: str, values: tuple[str, ...]) -> ctk.CTkOptionMenu:
        row = ctk.CTkFrame(parent, fg_color="transparent", corner_radius=CORNER_RADIUS)
        row.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(row, text=label, font=(FONT, 10), text_color=MUTED, width=82, anchor="w").pack(side="left")
        menu = ctk.CTkOptionMenu(row, values=list(values), height=30, fg_color=INPUT, button_color=BLUE, button_hover_color=BLUE_HOVER, dropdown_fg_color=CARD, dropdown_hover_color=INPUT, font=(FONT, 10), corner_radius=CORNER_RADIUS)
        menu.pack(side="right", fill="x", expand=True)
        return menu

    def _entry(self, parent: Any, placeholder: str, width: int = 160) -> ctk.CTkEntry:
        return ctk.CTkEntry(parent, placeholder_text=placeholder, width=width, height=38, fg_color=INPUT, border_color=BORDER, text_color=TEXT, placeholder_text_color=MUTED, font=(FONT, 11), corner_radius=CORNER_RADIUS, border_width=1)

    def refresh_profile(self) -> None:
        try:
            with database() as conn:
                self.profile = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
            self.age_entry.delete(0, "end")
            self.age_entry.insert(0, str(self.profile["age"]))
            self.gender_menu.set(self.profile["gender"])
            self.height_entry.delete(0, "end")
            self.height_entry.insert(0, str(self.profile["height_cm"]))
            self.weight_entry.delete(0, "end")
            self.weight_entry.insert(0, str(self.profile["weight_kg"]))
            self.activity_menu.set(self.profile["activity"])
            bmi, bmr, tdee = profile_metrics(self.profile)
            category, color = self._bmi_category(bmi)
            self.bmi_label.configure(text=f"BMI  {bmi:.1f}  ·  {category}", text_color=color)
            self.bmr_label.configure(text=f"BMR {bmr:.0f}  |  TDEE {tdee:.0f} kcal")
            for goal, button in self.goal_buttons.items():
                value = goal_target(tdee, goal)
                button.configure(text=f"{goal}  ·  {value} kcal", fg_color=BLUE if goal == self.profile["goal"] else INPUT)
            self.target = goal_target(tdee, self.profile["goal"])
            self.target_label.configure(text=f"Daily target: {self.target} kcal")
            self.profile_status.configure(text="")
        except (sqlite3.Error, TypeError, ValueError, ZeroDivisionError) as exc:
            self.profile_status.configure(text=f"Could not load profile: {exc}")

    @staticmethod
    def _bmi_category(bmi: float) -> tuple[str, str]:
        if bmi < 18.5:
            return "Underweight", AMBER
        if bmi < 25:
            return "Normal", GREEN
        if bmi < 30:
            return "Overweight", AMBER
        return "Obese", RED

    def save_profile(self) -> None:
        try:
            age = int(self.age_entry.get())
            height = float(self.height_entry.get())
            weight = float(self.weight_entry.get())
            gender, activity = self.gender_menu.get(), self.activity_menu.get()
            if not 13 <= age <= 110:
                raise ValueError("Age must be between 13 and 110.")
            if not 100 <= height <= 250:
                raise ValueError("Height must be between 100 and 250 cm.")
            if not 25 <= weight <= 350:
                raise ValueError("Weight must be between 25 and 350 kg.")
            if gender not in ("Male", "Female") or activity not in ACTIVITIES:
                raise ValueError("Select a valid gender and activity level.")
            with database() as conn:
                conn.execute(
                    "UPDATE profile SET age=?, gender=?, height_cm=?, weight_kg=?, activity=? WHERE id=1",
                    (age, gender, height, weight, activity),
                )
                conn.execute(
                    "INSERT INTO weight_history (logged_on, weight_kg) VALUES (?, ?) "
                    "ON CONFLICT(logged_on) DO UPDATE SET weight_kg=excluded.weight_kg",
                    (date.today().isoformat(), weight),
                )
            self.refresh_profile()
            self._refresh_current_tab()
            self.profile_status.configure(text="Profile saved.", text_color=GREEN)
        except (ValueError, sqlite3.Error) as exc:
            self.profile_status.configure(text=str(exc), text_color=RED)

    def set_goal(self, goal: str) -> None:
        try:
            with database() as conn:
                conn.execute("UPDATE profile SET goal=? WHERE id=1", (goal,))
            self.refresh_profile()
            self._refresh_current_tab()
        except sqlite3.Error as exc:
            self.profile_status.configure(text=f"Could not update goal: {exc}", text_color=RED)

    def show_tab(self, tab: str) -> None:
        self.active_tab = tab
        for name, button in self.nav_buttons.items():
            button.configure(fg_color=BLUE if name == tab else INPUT)
        for widget in self.content.winfo_children():
            widget.destroy()
        try:
            if tab == "Daily Tracker":
                self._build_daily_tab()
            elif tab == "Workout Advisor":
                self._build_advisor_tab()
            else:
                self._build_analytics_tab()
        except (sqlite3.Error, tk.TclError, ValueError) as exc:
            self._show_error(f"Could not open {tab.lower()}: {exc}")

    def _refresh_current_tab(self) -> None:
        self.show_tab(self.active_tab)

    def _show_error(self, message: str) -> None:
        error = ctk.CTkLabel(self.content, text=message, text_color=RED, font=(FONT, 12), wraplength=800)
        error.grid(row=0, column=0, sticky="nw", padx=18, pady=18)

    def _title(self, parent: Any, title: str, subtitle: str = "") -> None:
        ctk.CTkLabel(parent, text=f"PULSE FITNESS  /  {title.upper()}", font=(FONT, 9, "bold"), text_color=GREEN).pack(anchor="w", pady=(1, 3))
        ctk.CTkLabel(parent, text=title, font=(FONT, 26, "bold"), text_color=TEXT).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(parent, text=subtitle, font=(FONT, 12), text_color=MUTED).pack(anchor="w", pady=(4, 14))

    def _build_daily_tab(self) -> None:
        page = ctk.CTkScrollableFrame(self.content, fg_color="transparent", corner_radius=0)
        page.grid(row=0, column=0, sticky="nsew")
        self._title(page, "Daily Tracker", "Log meals and movement, and keep an eye on your daily balance.")

        datebar = self._card(page)
        datebar.pack(fill="x", pady=(4, 12))
        bar = ctk.CTkFrame(datebar, fg_color="transparent", corner_radius=CORNER_RADIUS)
        bar.pack(fill="x", padx=12, pady=10)
        self._button(bar, "‹ Prev Day", lambda: self.change_date(-1), color=INPUT, height=30).pack(side="left")
        self.date_label = ctk.CTkLabel(bar, text="", font=(FONT, 13, "bold"), text_color=TEXT)
        self.date_label.pack(side="left", expand=True)
        self._button(bar, "Today", self.go_today, color=INPUT, height=30).pack(side="right", padx=(6, 0))
        self._button(bar, "Next Day ›", lambda: self.change_date(1), color=INPUT, height=30).pack(side="right")

        self.summary_frame = ctk.CTkFrame(page, fg_color="transparent", corner_radius=CORNER_RADIUS)
        self.summary_frame.pack(fill="x", pady=(0, 12))
        self.summary_frame.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="summary")
        self.summary_values: dict[str, ctk.CTkLabel] = {}
        for index, (key, title, tint) in enumerate((
            ("target", "TARGET GOAL", BLUE_TEXT), ("food", "FOOD EATEN", TEXT),
            ("burned", "WORKOUT BURNED", GREEN), ("net", "NET CALORIES", TEXT),
        )):
            card = self._card(self.summary_frame)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 6, 6 if index < 3 else 0))
            ctk.CTkLabel(card, text=title, font=(FONT, 9, "bold"), text_color=MUTED).pack(anchor="w", padx=12, pady=(10, 2))
            value = ctk.CTkLabel(card, text="--", font=(FONT, 17, "bold"), text_color=tint)
            value.pack(anchor="w", padx=12, pady=(0, 10))
            self.summary_values[key] = value
        self.progress = ctk.CTkProgressBar(page, height=10, progress_color=GREEN, fg_color=BORDER, corner_radius=CORNER_RADIUS)
        self.progress.pack(fill="x", pady=(0, 2))
        self.progress_note = ctk.CTkLabel(page, text="", font=(FONT, 10), text_color=MUTED)
        self.progress_note.pack(anchor="w", pady=(0, 12))

        forms = ctk.CTkFrame(page, fg_color="transparent", corner_radius=CORNER_RADIUS)
        forms.pack(fill="x", pady=(0, 12))
        forms.grid_columnconfigure((0, 1), weight=1, uniform="forms")
        self._build_meal_form(forms)
        self._build_workout_form(forms)
        self.feed_card = self._card(page)
        self.feed_card.pack(fill="both", expand=True, pady=(0, 8))
        ctk.CTkLabel(self.feed_card, text="ACTIVITY FEED", font=(FONT, 12, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 4))
        self.feed = ctk.CTkScrollableFrame(self.feed_card, fg_color="transparent", height=250, corner_radius=CORNER_RADIUS)
        self.feed.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self._refresh_daily()

    def _build_meal_form(self, parent: Any) -> None:
        card = self._card(parent)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ctk.CTkLabel(card, text="Log Meal", font=(FONT, 14, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 8))
        row = ctk.CTkFrame(card, fg_color="transparent", corner_radius=CORNER_RADIUS)
        row.pack(fill="x", padx=12, pady=4)
        self.meal_slot = ctk.CTkOptionMenu(
            row, values=list(MEAL_SLOTS), width=130, fg_color=INPUT,
            button_color=BLUE, button_hover_color=BLUE_HOVER,
            dropdown_fg_color=CARD, dropdown_hover_color=INPUT,
            font=(FONT, 10), corner_radius=CORNER_RADIUS,
        )
        self.meal_slot.pack(side="left", padx=(0, 6))
        self.food_entry = self._entry(card, "Food name", 180)
        self.food_entry.pack(fill="x", padx=12, pady=4)
        self.food_entry.bind("<KeyRelease>", self._schedule_food_suggestion)
        fields = ctk.CTkFrame(card, fg_color="transparent", corner_radius=CORNER_RADIUS)
        fields.pack(fill="x", padx=12, pady=4)
        self.quantity_entry = self._entry(fields, "Qty", 62)
        self.quantity_entry.insert(0, "1")
        self.quantity_entry.pack(side="left", padx=(0, 5))
        self.calories_entry = self._entry(fields, "Calories", 90)
        self.calories_entry.pack(side="left", expand=True, fill="x", padx=3)
        self.protein_entry = self._entry(fields, "Protein g", 90)
        self.protein_entry.pack(side="left", expand=True, fill="x", padx=(3, 0))
        self.quantity_entry.bind("<KeyRelease>", self._scale_food_fields)
        self._button(card, "+ Add Meal", self.add_meal).pack(anchor="e", padx=12, pady=(4, 12))

    def _build_workout_form(self, parent: Any) -> None:
        card = self._card(parent)
        card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        ctk.CTkLabel(card, text="Log Workout", font=(FONT, 14, "bold"), text_color=TEXT).pack(anchor="w", padx=14, pady=(12, 8))
        self.exercise_entry = self._entry(card, "Exercise name (e.g. Running)", 220)
        self.exercise_entry.pack(fill="x", padx=12, pady=4)
        presets = ctk.CTkFrame(card, fg_color="transparent", corner_radius=CORNER_RADIUS)
        presets.pack(fill="x", padx=10, pady=2)
        self.exercise_menu = ctk.CTkOptionMenu(
            presets, values=["Choose preset"] + list(EXERCISE_METS), width=150,
            fg_color=INPUT, button_color=BLUE, button_hover_color=BLUE_HOVER,
            dropdown_fg_color=CARD, dropdown_hover_color=INPUT,
            font=(FONT, 10), corner_radius=CORNER_RADIUS, command=self._select_exercise,
        )
        self.exercise_menu.pack(side="left")
        self.duration_entry = self._entry(card, "Duration mins", 150)
        self.duration_entry.pack(fill="x", padx=12, pady=4)
        self.burn_entry = self._entry(card, "Calories burned (optional)", 180)
        self.burn_entry.pack(fill="x", padx=12, pady=4)
        actions = ctk.CTkFrame(card, fg_color="transparent", corner_radius=CORNER_RADIUS)
        actions.pack(fill="x", padx=12, pady=(4, 12))
        self._button(actions, "+ Log Workout", self.add_workout).pack(side="left", expand=True, fill="x", padx=(0, 4))
        self._button(actions, "Suggest Routine", lambda: self.show_tab("Workout Advisor"), color=GREEN).pack(side="left", expand=True, fill="x", padx=(4, 0))

    def _schedule_food_suggestion(self, _event: Any = None) -> None:
        if self._food_entry_after:
            self.after_cancel(self._food_entry_after)
        self._food_entry_after = self.after(160, self._apply_food_suggestion)

    def _apply_food_suggestion(self) -> None:
        self._food_entry_after = None
        text = self.food_entry.get().strip().casefold()
        if text in FOODS:
            self._food_base = FOODS[text]
            self._scale_food_fields()
        else:
            self._food_base = None

    def _scale_food_fields(self, _event: Any = None) -> None:
        if not self._food_base:
            return
        try:
            quantity = float(self.quantity_entry.get())
            if quantity <= 0 or quantity > 100:
                return
            calories, protein = self._food_base
            self._replace_entry(self.calories_entry, f"{calories * quantity:.0f}")
            self._replace_entry(self.protein_entry, f"{protein * quantity:.1f}")
        except ValueError:
            return

    @staticmethod
    def _replace_entry(entry: ctk.CTkEntry, value: str) -> None:
        entry.delete(0, "end")
        entry.insert(0, value)

    def _refresh_daily(self) -> None:
        if not hasattr(self, "date_label") or not self.date_label.winfo_exists():
            return
        self.date_label.configure(text=self.selected_date.strftime("%A, %B %d, %Y"))
        start = datetime.combine(self.selected_date, datetime.min.time()).isoformat()
        end = (datetime.combine(self.selected_date + timedelta(days=1), datetime.min.time())).isoformat()
        with database() as conn:
            meals = conn.execute("SELECT * FROM meals WHERE logged_at >= ? AND logged_at < ? ORDER BY logged_at", (start, end)).fetchall()
            workouts = conn.execute("SELECT * FROM workouts WHERE logged_at >= ? AND logged_at < ? ORDER BY logged_at", (start, end)).fetchall()
        food_cals = sum(float(row["calories"]) for row in meals)
        protein = sum(float(row["protein"]) for row in meals)
        burned = sum(float(row["calories"]) for row in workouts)
        net = food_cals - burned
        self.summary_values["target"].configure(text=f"{self.target:,} kcal")
        self.summary_values["food"].configure(text=f"{food_cals:,.0f} kcal  ·  {protein:.0f}g protein")
        self.summary_values["burned"].configure(text=f"{burned:,.0f} kcal")
        self.summary_values["net"].configure(text=f"{net:,.0f} kcal", text_color=RED if net > self.target else TEXT)
        ratio = max(0.0, min(1.0, net / self.target if self.target else 0))
        self.progress.set(ratio)
        self.progress.configure(progress_color=RED if net > self.target else GREEN)
        remaining = self.target - net
        self.progress_note.configure(text=f"{abs(remaining):,.0f} kcal {'over' if remaining < 0 else 'remaining'} · net calories against your target")
        for child in self.feed.winfo_children():
            child.destroy()
        items = [("meal", row) for row in meals] + [("workout", row) for row in workouts]
        items.sort(key=lambda item: item[1]["logged_at"])
        if not items:
            ctk.CTkLabel(self.feed, text="Nothing logged for this day yet.", text_color=MUTED, font=(FONT, 11)).pack(anchor="w", padx=8, pady=10)
            return
        for kind, row in items:
            self._activity_row(kind, row)

    def _activity_row(self, kind: str, row: sqlite3.Row) -> None:
        frame = ctk.CTkFrame(self.feed, fg_color=INPUT, corner_radius=CORNER_RADIUS, border_width=1, border_color=BORDER)
        frame.pack(fill="x", padx=4, pady=3)
        timestamp = datetime.fromisoformat(row["logged_at"]).strftime("%I:%M %p")
        if kind == "meal":
            title = f"{row['slot']}  ·  {row['food']} × {row['quantity']:g}"
            detail = f"{row['calories']:.0f} kcal  ·  {row['protein']:.1f}g protein"
            delete_command = lambda item_id=row["id"]: self.delete_item("meals", item_id)
        else:
            title = row["exercise"]
            detail = f"{row['duration']:g} min  ·  {row['calories']:.0f} kcal burned"
            delete_command = lambda item_id=row["id"]: self.delete_item("workouts", item_id)
        ctk.CTkLabel(frame, text=timestamp, width=78, text_color=MUTED, font=(FONT, 10)).pack(side="left", padx=8)
        text_box = ctk.CTkFrame(frame, fg_color="transparent", corner_radius=CORNER_RADIUS)
        text_box.pack(side="left", fill="x", expand=True, pady=5)
        ctk.CTkLabel(text_box, text=title, text_color=TEXT, font=(FONT, 11, "bold"), anchor="w").pack(anchor="w")
        ctk.CTkLabel(text_box, text=detail, text_color=MUTED, font=(FONT, 10), anchor="w").pack(anchor="w")
        self._button(frame, "✕", delete_command, color="#7f1d1d", height=26, width=32).pack(side="right", padx=8)

    def add_meal(self) -> None:
        try:
            food = self.food_entry.get().strip()
            slot = self.meal_slot.get()
            quantity = float(self.quantity_entry.get())
            calories = float(self.calories_entry.get())
            protein = float(self.protein_entry.get())
            if not food:
                raise ValueError("Enter a food name.")
            if slot not in MEAL_SLOTS:
                raise ValueError("Choose a valid meal slot.")
            if quantity <= 0 or quantity > 100 or calories < 0 or protein < 0:
                raise ValueError("Quantity must be positive; calories and protein cannot be negative.")
            with database() as conn:
                conn.execute(
                    "INSERT INTO meals (logged_at, slot, food, quantity, calories, protein) VALUES (?, ?, ?, ?, ?, ?)",
                    (datetime.combine(self.selected_date, datetime.now().time()).isoformat(timespec="seconds"), slot, food, quantity, calories, protein),
                )
            self.food_entry.delete(0, "end")
            self.quantity_entry.delete(0, "end")
            self.quantity_entry.insert(0, "1")
            self.calories_entry.delete(0, "end")
            self.protein_entry.delete(0, "end")
            self._food_base = None
            self._refresh_daily()
        except (ValueError, sqlite3.Error) as exc:
            self._inline_status(f"Meal not added: {exc}")

    def _select_exercise(self, value: str) -> None:
        if value != "Choose preset":
            self._replace_entry(self.exercise_entry, value)

    def _exercise_calories(self, exercise: str, duration: float) -> float:
        met = EXERCISE_METS.get(exercise.casefold().title(), 5.0)
        return met * float(self.profile["weight_kg"]) * duration / 60

    def add_workout(self, exercise: str | None = None, duration: float | None = None, calories: float | None = None, logged_at: datetime | None = None) -> bool:
        try:
            name = (exercise or self.exercise_entry.get()).strip()
            minutes = duration if duration is not None else float(self.duration_entry.get())
            burn = calories if calories is not None else (float(self.burn_entry.get()) if self.burn_entry.get().strip() else self._exercise_calories(name, minutes))
            if not name:
                raise ValueError("Enter an exercise name.")
            if minutes <= 0 or minutes > 1440 or burn < 0:
                raise ValueError("Duration must be between 0 and 1440 minutes; calories cannot be negative.")
            when = logged_at or datetime.combine(self.selected_date, datetime.now().time())
            with database() as conn:
                conn.execute("INSERT INTO workouts (logged_at, exercise, duration, calories) VALUES (?, ?, ?, ?)", (when.isoformat(timespec="seconds"), name, minutes, burn))
            if self.active_tab == "Daily Tracker" and self.selected_date == when.date():
                self._refresh_daily()
            return True
        except (ValueError, sqlite3.Error) as exc:
            self._inline_status(f"Workout not added: {exc}")
            return False

    def delete_item(self, table: str, item_id: int) -> None:
        if table not in ("meals", "workouts"):
            self._inline_status("Could not delete activity: invalid activity type.")
            return
        try:
            with database() as conn:
                conn.execute(f"DELETE FROM {table} WHERE id=?", (item_id,))
            self._refresh_daily()
        except sqlite3.Error as exc:
            self._inline_status(f"Could not delete activity: {exc}")

    def _inline_status(self, message: str) -> None:
        if hasattr(self, "progress_note") and self.progress_note.winfo_exists():
            self.progress_note.configure(text=message, text_color=RED)

    def change_date(self, days: int) -> None:
        self.selected_date += timedelta(days=days)
        self._refresh_daily()

    def go_today(self) -> None:
        self.selected_date = date.today()
        self._refresh_daily()

    def _build_advisor_tab(self) -> None:
        page = ctk.CTkScrollableFrame(self.content, fg_color="transparent", corner_radius=0)
        page.grid(row=0, column=0, sticky="nsew")
        remaining = self._remaining_calories_today()
        calorie_context = f"{remaining:,.0f} kcal remaining today" if remaining >= 0 else f"{abs(remaining):,.0f} kcal over target today"
        self._title(page, "Workout Advisor", f"{self.profile['goal']} plan · {self.profile['weight_kg']:g} kg · {calorie_context}.")
        top = ctk.CTkFrame(page, fg_color="transparent", corner_radius=CORNER_RADIUS)
        top.pack(fill="x", pady=(0, 12))
        self._button(top, "Shuffle Routine", self.generate_routine, color=INPUT).pack(side="left")
        self._button(top, "+ Log Full Routine to Today", self.log_full_routine, color=BLUE).pack(side="right")
        self.routine_status = ctk.CTkLabel(page, text="", font=(FONT, 10), text_color=GREEN)
        self.routine_status.pack(anchor="w", pady=(0, 6))
        self.routine_list = ctk.CTkFrame(page, fg_color="transparent", corner_radius=CORNER_RADIUS)
        self.routine_list.pack(fill="x")
        ctk.CTkLabel(page, text="7-DAY WEEKLY PLAN", font=(FONT, 14, "bold"), text_color=TEXT).pack(anchor="w", pady=(16, 8))
        self.week_plan_frame = ctk.CTkFrame(page, fg_color="transparent", corner_radius=CORNER_RADIUS)
        self.week_plan_frame.pack(fill="x")
        for i in range(7):
            self.week_plan_frame.grid_columnconfigure(i, weight=1, uniform="days")
        self._render_week_plan()
        self.generate_routine()

    def _remaining_calories_today(self) -> float:
        start = datetime.combine(date.today(), datetime.min.time()).isoformat()
        end = datetime.combine(date.today() + timedelta(days=1), datetime.min.time()).isoformat()
        with database() as conn:
            food = conn.execute("SELECT COALESCE(SUM(calories), 0) FROM meals WHERE logged_at >= ? AND logged_at < ?", (start, end)).fetchone()[0]
            burned = conn.execute("SELECT COALESCE(SUM(calories), 0) FROM workouts WHERE logged_at >= ? AND logged_at < ?", (start, end)).fetchone()[0]
        return self.target - (float(food) - float(burned))

    def generate_routine(self) -> None:
        goal = self.profile["goal"]
        weight = float(self.profile["weight_kg"])
        if goal == "Weight Loss":
            catalog = [
                ("Brisk Walk", 4.3, "Moderate"), ("Jogging", 7.0, "High"),
                ("Jump Rope", 11.8, "High"), ("Cycling", 7.5, "Moderate"),
                ("Burpees", 8.0, "High"), ("Mountain Climbers", 8.0, "High"),
                ("Squats", 5.0, "Moderate"), ("Jumping Jacks", 8.0, "High"),
            ]
            choices = random.sample(catalog, 4)
            total_goal = max(300, min(450, round(max(0, self._remaining_calories_today()) * 0.2)))
            burn_rate = sum(met for _, met, _ in choices) * weight / 60
            total_minutes = max(20, min(50, total_goal / burn_rate))
            minutes_each = total_minutes / len(choices)
            self.routine = [
                {"name": name, "duration": round(minutes_each), "calories": round(met * weight * minutes_each / 60), "intensity": level, "sets": f"{round(minutes_each)} min"}
                for name, met, level in choices
            ]
        elif goal == "Weight Gain":
            options = [
                ("Goblet Squat", "4 × 8–10", 5.0), ("Push-ups", "4 × 8–12", 6.0),
                ("Dumbbell Row", "4 × 8–12", 5.0), ("Romanian Deadlift", "3 × 8–10", 6.0),
                ("Overhead Press", "3 × 8–10", 5.0), ("Lunges", "3 × 10 each", 4.5),
            ]
            random.shuffle(options)
            self.routine = [
                {"name": name, "sets": sets, "duration": 8, "calories": round(met * weight * 8 / 60), "intensity": "Strength"}
                for name, sets, met in options[:4]
            ]
        else:
            cardio = random.choice([("Brisk Walk", 4.3), ("Cycling", 7.5), ("Jogging", 7.0)])
            self.routine = [
                {"name": cardio[0], "sets": "20 min", "duration": 20, "calories": round(cardio[1] * weight / 3), "intensity": "Moderate"},
                {"name": random.choice(["Plank", "Mountain Climbers"]), "sets": "3 × 40 sec", "duration": 5, "calories": round(4 * weight / 3), "intensity": "Core"},
                {"name": random.choice(["Squats", "Lunges", "Push-ups"]), "sets": "3 × 12", "duration": 5, "calories": round(5 * weight / 3), "intensity": "Moderate"},
            ]
        self._render_routine()

    def _render_routine(self) -> None:
        for child in self.routine_list.winfo_children():
            child.destroy()
        for item in self.routine:
            card = self._card(self.routine_list)
            card.pack(fill="x", pady=4)
            row = ctk.CTkFrame(card, fg_color="transparent", corner_radius=CORNER_RADIUS)
            row.pack(fill="x", padx=12, pady=10)
            main = ctk.CTkFrame(row, fg_color="transparent", corner_radius=CORNER_RADIUS)
            main.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(main, text=item["name"], text_color=TEXT, font=(FONT, 13, "bold")).pack(anchor="w")
            ctk.CTkLabel(main, text=f"{item['sets']}  ·  {item['intensity']}  ·  {item['calories']} kcal", text_color=MUTED, font=(FONT, 10)).pack(anchor="w", pady=(2, 0))
            self._button(row, "+ Log", lambda exercise=item: self._log_routine_item(exercise), height=30).pack(side="right")

    def _log_routine_item(self, item: dict[str, Any]) -> None:
        when = datetime.combine(date.today(), datetime.now().time())
        if self.add_workout(item["name"], float(item["duration"]), float(item["calories"]), when):
            self.routine_status.configure(text=f"{item['name']} logged for today.", text_color=GREEN)

    def log_full_routine(self) -> None:
        if not self.routine:
            self.routine_status.configure(text="Generate a routine before logging.", text_color=RED)
            return
        now = datetime.combine(date.today(), datetime.now().time())
        try:
            with database() as conn:
                conn.executemany(
                    "INSERT INTO workouts (logged_at, exercise, duration, calories) VALUES (?, ?, ?, ?)",
                    [(now.isoformat(timespec="seconds"), item["name"], item["duration"], item["calories"]) for item in self.routine],
                )
            self.routine_status.configure(text="Full routine logged for today.", text_color=GREEN)
            if self.active_tab == "Daily Tracker" and self.selected_date == date.today():
                self._refresh_daily()
        except sqlite3.Error as exc:
            self.routine_status.configure(text=f"Could not log routine: {exc}", text_color=RED)

    def _render_week_plan(self) -> None:
        for child in self.week_plan_frame.winfo_children():
            child.destroy()
        goal = self.profile["goal"]
        plans = {
            "Weight Loss": ["Cardio + HIIT", "Strength", "Cardio", "Active recovery", "HIIT circuit", "Long walk", "Rest"],
            "Maintain": ["Cardio + core", "Strength", "Cardio", "Mobility", "Strength", "Conditioning", "Rest"],
            "Weight Gain": ["Upper body", "Lower body", "Recovery", "Push strength", "Pull strength", "Legs + core", "Rest"],
        }[goal]
        monday = date.today() - timedelta(days=date.today().weekday())
        for idx, activity in enumerate(plans):
            card = self._card(self.week_plan_frame)
            card.grid(row=0, column=idx, sticky="nsew", padx=3)
            day = (monday + timedelta(days=idx)).strftime("%a")
            ctk.CTkLabel(card, text=day, font=(FONT, 10, "bold"), text_color=BLUE_TEXT).pack(anchor="w", padx=8, pady=(9, 3))
            ctk.CTkLabel(card, text=activity, font=(FONT, 9), text_color=TEXT, wraplength=100, justify="left").pack(anchor="w", padx=8, pady=(0, 9))

    def _build_analytics_tab(self) -> None:
        page = ctk.CTkScrollableFrame(self.content, fg_color="transparent", corner_radius=0)
        page.grid(row=0, column=0, sticky="nsew")
        self._title(page, "Analytics & Graphs", "Your recent calorie balance and body-weight trend.")
        checkin = self._card(page)
        checkin.pack(fill="x", pady=(0, 12))
        row = ctk.CTkFrame(checkin, fg_color="transparent", corner_radius=CORNER_RADIUS)
        row.pack(fill="x", padx=14, pady=12)
        ctk.CTkLabel(row, text="WEIGHT CHECK-IN", font=(FONT, 12, "bold"), text_color=TEXT).pack(side="left", padx=(0, 14))
        self.checkin_entry = self._entry(row, "Today's weight (kg)", 180)
        self.checkin_entry.pack(side="left")
        self.checkin_entry.insert(0, str(self.profile["weight_kg"]))
        self._button(row, "Log Weight", self.log_weight).pack(side="left", padx=8)
        self.analytics_status = ctk.CTkLabel(row, text="", font=(FONT, 10), text_color=GREEN)
        self.analytics_status.pack(side="left", padx=4)
        charts = ctk.CTkFrame(page, fg_color="transparent", corner_radius=CORNER_RADIUS)
        charts.pack(fill="both", expand=True)
        charts.grid_columnconfigure((0, 1), weight=1, uniform="charts")
        charts.grid_rowconfigure(0, weight=1)
        self.calorie_chart_card = self._card(charts)
        self.calorie_chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=4)
        self.weight_chart_card = self._card(charts)
        self.weight_chart_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=4)
        self._draw_charts()

    def log_weight(self) -> None:
        try:
            weight = float(self.checkin_entry.get())
            if not 25 <= weight <= 350:
                raise ValueError("Weight must be between 25 and 350 kg.")
            with database() as conn:
                conn.execute(
                    "INSERT INTO weight_history (logged_on, weight_kg) VALUES (?, ?) "
                    "ON CONFLICT(logged_on) DO UPDATE SET weight_kg=excluded.weight_kg",
                    (date.today().isoformat(), weight),
                )
                conn.execute("UPDATE profile SET weight_kg=? WHERE id=1", (weight,))
            self.refresh_profile()
            self._draw_charts()
            self.analytics_status.configure(text="Weight saved.", text_color=GREEN)
        except (ValueError, sqlite3.Error) as exc:
            self.analytics_status.configure(text=str(exc), text_color=RED)

    def _draw_charts(self) -> None:
        with database() as conn:
            meals = conn.execute("SELECT substr(logged_at, 1, 10) AS day, SUM(calories) AS total FROM meals WHERE logged_at >= ? GROUP BY day", ((date.today() - timedelta(days=6)).isoformat(),)).fetchall()
            workouts = conn.execute("SELECT substr(logged_at, 1, 10) AS day, SUM(calories) AS total FROM workouts WHERE logged_at >= ? GROUP BY day", ((date.today() - timedelta(days=6)).isoformat(),)).fetchall()
            weights = conn.execute("SELECT logged_on, weight_kg FROM weight_history ORDER BY logged_on").fetchall()
        days = [date.today() - timedelta(days=6 - i) for i in range(7)]
        meal_map = {row["day"]: float(row["total"] or 0) for row in meals}
        workout_map = {row["day"]: float(row["total"] or 0) for row in workouts}
        self._clear_chart_card(self.calorie_chart_card, "7-Day Calorie Balance")
        figure = Figure(figsize=(5.2, 4.2), dpi=100, facecolor=CARD)
        axis = figure.add_subplot(111)
        axis.set_facecolor(CARD)
        x = list(range(7))
        axis.bar([value - 0.18 for value in x], [meal_map.get(day.isoformat(), 0) for day in days], width=0.36, color=BLUE, label="Consumed")
        axis.bar([value + 0.18 for value in x], [workout_map.get(day.isoformat(), 0) for day in days], width=0.36, color=GREEN, label="Burned")
        axis.axhline(self.target, color=AMBER, linestyle="--", linewidth=1.5, label="Daily target")
        axis.set_xticks(x, [day.strftime("%a") for day in days])
        axis.set_ylabel("Calories (kcal)", color=MUTED, fontsize=9)
        self._style_axis(axis)
        axis.legend(facecolor=CARD, edgecolor=BORDER, labelcolor=TEXT, fontsize=8, framealpha=0.9)
        figure.tight_layout(pad=1.5)
        self._mount_figure(self.calorie_chart_card, figure)

        self._clear_chart_card(self.weight_chart_card, "Body Weight & BMI Trend")
        figure2 = Figure(figsize=(5.2, 4.2), dpi=100, facecolor=CARD)
        axis2 = figure2.add_subplot(111)
        axis2.set_facecolor(CARD)
        dates = [date.fromisoformat(row["logged_on"]) for row in weights]
        values = [float(row["weight_kg"]) for row in weights]
        bmi_axis = axis2.twinx()
        bmi_axis.set_facecolor(CARD)
        if dates:
            weight_line, = axis2.plot(dates, values, color=BLUE, marker="o", markersize=5, linewidth=2, markeredgecolor=CARD)
            height_m = float(self.profile["height_cm"]) / 100
            bmi_values = [weight / (height_m * height_m) for weight in values]
            bmi_line, = bmi_axis.plot(dates, bmi_values, color=GREEN, marker="s", markersize=4, linewidth=1.7, markeredgecolor=CARD)
            axis2.legend((weight_line, bmi_line), ("Weight", "BMI"), facecolor=CARD, edgecolor=BORDER, labelcolor=TEXT, fontsize=8, framealpha=0.9)
            if len(values) == 1:
                axis2.annotate("Log more check-ins to see your trend", (dates[0], values[0]), xytext=(8, 12), textcoords="offset points", color=MUTED, fontsize=8)
        axis2.set_ylabel("Weight (kg)", color=MUTED, fontsize=9)
        bmi_axis.set_ylabel("BMI", color=MUTED, fontsize=9)
        self._style_axis(axis2)
        self._style_axis(bmi_axis)
        axis2.xaxis.set_major_formatter(DateFormatter("%b %d"))
        figure2.autofmt_xdate()
        figure2.tight_layout(pad=1.5)
        self._mount_figure(self.weight_chart_card, figure2)

    @staticmethod
    def _style_axis(axis: Any) -> None:
        axis.tick_params(colors=MUTED, labelsize=8)
        axis.grid(True, color=BORDER, linewidth=0.6, alpha=0.8)
        axis.set_axisbelow(True)
        for spine in axis.spines.values():
            spine.set_color(BORDER)
        axis.yaxis.label.set_color(MUTED)

    def _clear_chart_card(self, card: ctk.CTkFrame, title: str) -> None:
        for child in card.winfo_children():
            child.destroy()
        ctk.CTkLabel(card, text=title, font=(FONT, 13, "bold"), text_color=TEXT).pack(anchor="w", padx=12, pady=(10, 0))

    @staticmethod
    def _mount_figure(card: ctk.CTkFrame, figure: Figure) -> None:
        canvas = FigureCanvasTkAgg(figure, master=card)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=5, pady=5)


def main() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    try:
        initialize_database()
        app = PulseFitApp()
        app.mainloop()
    except (sqlite3.Error, OSError, tk.TclError) as exc:
        try:
            messagebox.showerror("PULSE // FIT", f"The application could not start:\n{exc}")
        except tk.TclError:
            print(f"PULSE // FIT could not start: {exc}")


if __name__ == "__main__":
    main()
