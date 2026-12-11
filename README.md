# PULSE FIT

A static, browser-based version of the PULSE FIT fitness tracker. It runs without a server-side component, external packages, or network requests. Your profile, meals, workouts, and weight check-ins are stored in this browser's local storage only.

## Local preview

Open `index.html` directly in a modern browser, or serve this folder locally:

```powershell
py -m http.server 8000
```

Then visit `http://localhost:8000`. The same files can be deployed from a GitHub Pages repository or branch.

Use the profile panel to set your details and calorie goal. The dashboard supports date-based meal/workout logging, activity deletion, and daily totals; Workout Advisor creates goal-based routines and a weekly plan; Analytics includes a weight check-in and recent charts. Food calories and workout burn are estimates—use manually entered values when you have better information.

## Desktop app

The original CustomTkinter desktop app is available in `lifeOf.py`. Install its dependencies and run it with Python:

```powershell
python -m pip install -r requirements.txt
python lifeOf.py
```

The desktop app stores its database locally in `fitness_tracker.db`. That file is ignored by Git and is not included in the repository.
