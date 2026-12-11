(() => {
  "use strict";

  const STORAGE_KEY = "pulse-fit-browser-data-v1";
  const ACTIVITY_FACTORS = { Sedentary: 1.2, Light: 1.375, Moderate: 1.55, Active: 1.725 };
  const FOODS = {
    roti: [110, 3], chapati: [110, 3], "white rice": [205, 4.3], rice: [205, 4.3],
    "brown rice": [215, 5], "boiled egg": [78, 6.3], egg: [78, 6.3], eggs: [156, 12.6],
    omelette: [154, 11], "chicken breast": [165, 31], "chicken curry": [240, 24],
    paneer: [265, 18], dal: [180, 12], lentils: [180, 12], oats: [150, 5],
    banana: [105, 1.3], apple: [95, .5], orange: [62, 1.2], milk: [122, 8],
    curd: [98, 5], yogurt: [100, 5], bread: [80, 3], "whole wheat bread": [90, 4],
    "peanut butter": [95, 4], "whey protein": [120, 24], idli: [58, 2], dosa: [168, 4],
    poha: [250, 5], upma: [220, 6], salad: [60, 2], almonds: [164, 6],
    "black coffee": [2, .3], tea: [35, 1], "green tea": [2, 0], potato: [130, 3],
    "sweet potato": [115, 3], tofu: [144, 17], fish: [180, 25], salmon: [208, 22],
    tuna: [132, 29], beef: [250, 26], turkey: [135, 29], broccoli: [55, 4],
    spinach: [23, 3], avocado: [160, 2], cheese: [113, 7], "cottage cheese": [98, 11],
    hummus: [166, 8], chickpeas: [164, 9], "kidney beans": [127, 9], pasta: [221, 8],
    noodles: [220, 7], quinoa: [120, 4.4], corn: [96, 3.4], cucumber: [16, .7],
    tomato: [22, 1.1], strawberries: [49, 1], peanuts: [161, 7], "protein bar": [200, 20],
    pancakes: [227, 6], cereal: [150, 4], granola: [200, 5]
  };
  const MEAL_SLOTS = ["Breakfast", "Morning Snack", "Lunch", "Evening Snack", "Dinner", "Late Night"];
  const EXERCISES = {
    Running: 9.8, "Brisk Walk": 4.3, Cycling: 7.5, "Push-ups": 6, Squats: 5,
    "Jump Rope": 11.8, "Weight Training": 5, HIIT: 8, Jogging: 7, Burpees: 8,
    "Mountain Climbers": 8, "Jumping Jacks": 8, Plank: 3, Lunges: 4.5,
    "Goblet Squat": 5, "Dumbbell Row": 5, "Romanian Deadlift": 6, "Overhead Press": 5
  };
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const escapeHTML = value => String(value).replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[char]));
  const localDate = (date = new Date()) => {
    const adjusted = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
    return adjusted.toISOString().slice(0, 10);
  };
  const defaultData = () => ({
    profile: { age: 28, gender: "Male", height: 175, weight: 75, activity: "Moderate", goal: "Maintain" },
    meals: [], workouts: [], weights: [{ date: localDate(), weight: 75 }]
  });
  let state = loadData();
  let selectedDate = localDate();
  let currentPage = "tracker";
  let routine = [];

  function loadData() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
      if (!saved || !saved.profile) return defaultData();
      const base = defaultData();
      return {
        profile: { ...base.profile, ...saved.profile },
        meals: Array.isArray(saved.meals) ? saved.meals : [],
        workouts: Array.isArray(saved.workouts) ? saved.workouts : [],
        weights: Array.isArray(saved.weights) && saved.weights.length ? saved.weights : base.weights
      };
    } catch {
      return defaultData();
    }
  }
  function persist() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
      return true;
    } catch {
      return false;
    }
  }
  function metrics() {
    const p = state.profile;
    const heightM = Number(p.height) / 100;
    const bmi = Number(p.weight) / (heightM * heightM);
    const bmr = 10 * Number(p.weight) + 6.25 * Number(p.height) - 5 * Number(p.age) + (p.gender === "Male" ? 5 : -161);
    const tdee = bmr * ACTIVITY_FACTORS[p.activity];
    const adjustment = { "Weight Loss": -450, Maintain: 0, "Weight Gain": 400 }[p.goal] || 0;
    return { bmi, bmr, tdee, targets: { "Weight Loss": Math.max(800, Math.round(tdee - 450)), Maintain: Math.max(800, Math.round(tdee)), "Weight Gain": Math.max(800, Math.round(tdee + 400)) }, target: Math.max(800, Math.round(tdee + adjustment)) };
  }
  function dayRecords(collection, day) { return state[collection].filter(item => item.date === day); }
  function totals(day) {
    const meals = dayRecords("meals", day);
    const workouts = dayRecords("workouts", day);
    return {
      food: meals.reduce((sum, item) => sum + Number(item.calories || 0), 0),
      protein: meals.reduce((sum, item) => sum + Number(item.protein || 0), 0),
      burned: workouts.reduce((sum, item) => sum + Number(item.calories || 0), 0)
    };
  }
  function shortDate(value, options = { weekday: "long", month: "short", day: "numeric" }) {
    return new Date(`${value}T12:00:00`).toLocaleDateString(undefined, options);
  }
  function formatNumber(value, digits = 0) { return Number(value || 0).toLocaleString(undefined, { maximumFractionDigits: digits, minimumFractionDigits: digits }); }
  function bmiCategory(bmi) {
    if (bmi < 18.5) return "Underweight";
    if (bmi < 25) return "Healthy range";
    if (bmi < 30) return "Overweight";
    return "Obesity range";
  }
  function initializeProfile() {
    const p = state.profile;
    const form = $("#profile-form");
    form.elements.age.value = p.age;
    form.elements.gender.value = p.gender;
    form.elements.height.value = p.height;
    form.elements.weight.value = p.weight;
    form.elements.activity.value = p.activity;
    const calc = metrics();
    $("#bmi-number").textContent = calc.bmi.toFixed(1);
    $("#bmi-category").textContent = bmiCategory(calc.bmi);
    $("#bmr-value").textContent = `${formatNumber(calc.bmr)} kcal`;
    $("#tdee-value").textContent = `${formatNumber(calc.tdee)} kcal`;
    $("#bmi-number").style.color = calc.bmi >= 25 || calc.bmi < 18.5 ? "var(--amber)" : "var(--green)";
    $("#loss-target").textContent = `${formatNumber(calc.targets["Weight Loss"])} kcal`;
    $("#maintain-target").textContent = `${formatNumber(calc.targets.Maintain)} kcal`;
    $("#gain-target").textContent = `${formatNumber(calc.targets["Weight Gain"])} kcal`;
    $$("[data-goal]").forEach(button => button.classList.toggle("active", button.dataset.goal === p.goal));
  }
  function setPage(page) {
    currentPage = page;
    $$(".nav-link").forEach(button => button.classList.toggle("active", button.dataset.page === page));
    const titles = { tracker: ["Daily tracker", "PULSE FITNESS / DAILY TRACKER"], advisor: ["Workout advisor", "PULSE FITNESS / WORKOUT ADVISOR"], analytics: ["Analytics", "PULSE FITNESS / ANALYTICS"] };
    $("#page-title").textContent = titles[page][0];
    $("#page-kicker").textContent = titles[page][1];
    if (page === "tracker") renderTracker();
    if (page === "advisor") renderAdvisor();
    if (page === "analytics") renderAnalytics();
  }
  function renderTracker() {
    const t = totals(selectedDate);
    const calc = metrics();
    const remaining = calc.target - t.food + t.burned;
    const percent = Math.min(100, t.food / calc.target * 100);
    $("#view").innerHTML = `
      <p class="page-intro">Make today count. Log what you eat and how you move.</p>
      <div class="card date-toolbar">
        <div><div class="eyebrow">YOUR DAY</div><div class="date-label">${escapeHTML(shortDate(selectedDate))}</div></div>
        <div class="date-controls">
          <button class="button button-quiet" type="button" data-shift="-1" aria-label="Previous day">←</button>
          <input class="date-input" id="selected-date" type="date" value="${selectedDate}" aria-label="Select date">
          <button class="button button-quiet" type="button" data-shift="1" aria-label="Next day">→</button>
          <button class="button button-quiet" type="button" data-today>Today</button>
        </div>
      </div>
      <div class="summary-grid">
        <article class="card summary-card summary-blue"><div class="summary-label">Food consumed</div><div class="summary-value">${formatNumber(t.food)} <small>kcal</small></div><div class="summary-note">Today’s intake</div></article>
        <article class="card summary-card summary-green"><div class="summary-label">Protein</div><div class="summary-value">${formatNumber(t.protein)} <small>g</small></div><div class="summary-note">From logged meals</div></article>
        <article class="card summary-card summary-green"><div class="summary-label">Activity burn</div><div class="summary-value">${formatNumber(t.burned)} <small>kcal</small></div><div class="summary-note">Logged workouts</div></article>
        <article class="card summary-card summary-amber"><div class="summary-label">Daily target</div><div class="summary-value">${formatNumber(calc.target)} <small>kcal</small></div><div class="summary-note">${escapeHTML(state.profile.goal)} goal</div></article>
      </div>
      <section class="card progress-panel">
        <div class="progress-top"><strong>Calorie progress</strong><span>${formatNumber(remaining)} kcal ${remaining < 0 ? "over target" : "remaining"}</span></div>
        <div class="progress-track" role="progressbar" aria-label="Calories consumed toward daily target" aria-valuenow="${Math.round(percent)}" aria-valuemin="0" aria-valuemax="100"><div class="progress-fill" style="width:${percent}%"></div></div>
        <div class="progress-caption"><span>${formatNumber(t.food)} kcal consumed</span><span>${formatNumber(calc.target)} kcal goal · workouts add to remaining</span></div>
      </section>
      <div class="two-column">
        <section class="card">
          <div class="card-heading"><div><h2>Log a meal</h2><p>Food suggestions estimate calories & protein.</p></div><span class="eyebrow">NUTRITION</span></div>
          <form id="meal-form" class="log-form">
            <label class="field full">Food or drink<input name="food" placeholder="e.g. chicken breast" list="food-options" autocomplete="off" required><datalist id="food-options">${Object.keys(FOODS).map(food => `<option value="${food}">`).join("")}</datalist></label>
            <div class="field-row full">
              <label class="field">Meal<select name="slot">${MEAL_SLOTS.map(slot => `<option>${slot}</option>`).join("")}</select></label>
              <label class="field">Quantity<input name="quantity" type="number" min="0.1" max="100" step="0.1" value="1" required></label>
            </div>
            <div class="field-row full">
              <label class="field">Calories · kcal<input name="calories" type="number" min="0" max="20000" step="1" placeholder="0" required></label>
              <label class="field">Protein · g<input name="protein" type="number" min="0" max="1000" step="0.1" placeholder="0" required></label>
            </div>
            <p class="inline-message" id="meal-message" role="status"></p>
            <button type="submit" class="button button-primary full">+ Add meal</button>
          </form>
        </section>
        <section class="card">
          <div class="card-heading"><div><h2>Log a workout</h2><p>Calories are estimated from exercise and your weight.</p></div><span class="eyebrow">MOVEMENT</span></div>
          <form id="workout-form" class="log-form">
            <label class="field full">Exercise<select name="exercise">${Object.keys(EXERCISES).map(name => `<option>${name}</option>`).join("")}<option value="Custom">Custom activity…</option></select></label>
            <label class="field full hidden" id="custom-exercise-wrap">Activity name<input name="customExercise" maxlength="60" placeholder="Enter activity"></label>
            <div class="field-row full">
              <label class="field">Duration · min<input name="duration" type="number" min="1" max="1440" step="1" value="30" required></label>
              <label class="field">Calories · kcal<input name="burn" type="number" min="0" max="10000" step="1" placeholder="Auto estimate"></label>
            </div>
            <p class="inline-message" id="workout-message" role="status"></p>
            <button type="submit" class="button button-green full">+ Add workout</button>
          </form>
        </section>
      </div>
      <section class="card feed-panel">
        <div class="card-heading"><div><h2>Activity feed</h2><p>Meals and workouts logged on ${escapeHTML(shortDate(selectedDate))}.</p></div><span class="eyebrow">${dayRecords("meals", selectedDate).length + dayRecords("workouts", selectedDate).length} ENTRIES</span></div>
        <div class="feed-list" id="feed-list"></div>
      </section>`;
    renderFeed();
    bindTracker();
  }
  function renderFeed() {
    const entries = [
      ...dayRecords("meals", selectedDate).map(item => ({ ...item, type: "meal" })),
      ...dayRecords("workouts", selectedDate).map(item => ({ ...item, type: "workout" }))
    ].sort((a, b) => b.createdAt.localeCompare(a.createdAt));
    $("#feed-list").innerHTML = entries.length ? entries.map(item => `
      <div class="feed-item">
        <div class="feed-icon ${item.type}">${item.type === "meal" ? "◉" : "↗"}</div>
        <div><div class="feed-name">${escapeHTML(item.type === "meal" ? item.food : item.exercise)}</div><div class="feed-detail">${item.type === "meal" ? `${escapeHTML(item.slot)} · ${formatNumber(item.quantity, 1)} serving${item.quantity === 1 ? "" : "s"} · ${formatNumber(item.protein, 1)}g protein` : `${formatNumber(item.duration)} min workout`}</div></div>
        <div class="feed-right"><div class="feed-calories">${formatNumber(item.calories)} kcal${item.type === "workout" ? " burned" : ""}</div><button class="delete-button" type="button" data-delete="${item.type}" data-id="${escapeHTML(item.id)}" aria-label="Delete ${escapeHTML(item.type)} entry">×</button></div>
      </div>`).join("") : `<div class="empty-state">Nothing logged yet. Add a meal or workout to get started.</div>`;
  }
  function bindTracker() {
    $("#selected-date").addEventListener("change", event => { selectedDate = event.target.value || localDate(); renderTracker(); });
    $$("[data-shift]").forEach(button => button.addEventListener("click", () => {
      const date = new Date(`${selectedDate}T12:00:00`);
      date.setDate(date.getDate() + Number(button.dataset.shift));
      selectedDate = localDate(date); renderTracker();
    }));
    $("[data-today]").addEventListener("click", () => { selectedDate = localDate(); renderTracker(); });
    $("#meal-form").elements.food.addEventListener("input", updateFoodSuggestion);
    $("#meal-form").elements.quantity.addEventListener("input", updateFoodSuggestion);
    $("#meal-form").addEventListener("submit", event => {
      event.preventDefault();
      const form = event.currentTarget;
      const food = form.elements.food.value.trim();
      const quantity = Number(form.elements.quantity.value);
      const calories = Number(form.elements.calories.value);
      const protein = Number(form.elements.protein.value);
      if (!food || quantity <= 0 || quantity > 100 || calories < 0 || protein < 0) return setMessage($("#meal-message"), "Enter a food, positive quantity, and valid nutrition values.", true);
      state.meals.push({ id: makeId(), date: selectedDate, createdAt: new Date().toISOString(), food, slot: form.elements.slot.value, quantity, calories, protein });
      persist(); renderTracker();
    });
    const workoutForm = $("#workout-form");
    workoutForm.elements.exercise.addEventListener("change", () => {
      $("#custom-exercise-wrap").classList.toggle("hidden", workoutForm.elements.exercise.value !== "Custom");
      workoutForm.elements.burn.value = "";
    });
    workoutForm.addEventListener("submit", event => {
      event.preventDefault();
      const form = event.currentTarget;
      const exercise = form.elements.exercise.value === "Custom" ? form.elements.customExercise.value.trim() : form.elements.exercise.value;
      const duration = Number(form.elements.duration.value);
      const burn = form.elements.burn.value === "" ? estimateBurn(exercise, duration) : Number(form.elements.burn.value);
      if (!exercise || duration < 1 || duration > 1440 || burn < 0 || !Number.isFinite(burn)) return setMessage($("#workout-message"), "Enter a valid activity, duration, and calorie amount.", true);
      state.workouts.push({ id: makeId(), date: selectedDate, createdAt: new Date().toISOString(), exercise, duration, calories: burn });
      persist(); renderTracker();
    });
    $$("[data-delete]").forEach(button => button.addEventListener("click", () => {
      const collection = button.dataset.delete === "meal" ? "meals" : "workouts";
      state[collection] = state[collection].filter(entry => entry.id !== button.dataset.id);
      persist(); renderTracker();
    }));
  }
  function updateFoodSuggestion() {
    const form = $("#meal-form");
    const food = form.elements.food.value.trim().toLowerCase();
    const quantity = Number(form.elements.quantity.value);
    if (!FOODS[food] || !Number.isFinite(quantity) || quantity <= 0) return;
    form.elements.calories.value = Math.round(FOODS[food][0] * quantity);
    form.elements.protein.value = (FOODS[food][1] * quantity).toFixed(1).replace(/\.0$/, "");
  }
  function estimateBurn(exercise, duration) {
    return Math.round((EXERCISES[exercise] || 5) * Number(state.profile.weight) * duration / 60);
  }
  function makeId() { return globalThis.crypto && crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(36).slice(2)}`; }
  function setMessage(element, message, error = false) { element.textContent = message; element.classList.toggle("error", error); }

  function createRoutine() {
    const weight = Number(state.profile.weight);
    const calorie = (name, minutes, met) => Math.round(met * weight * minutes / 60);
    const pick = list => list[Math.floor(Math.random() * list.length)];
    if (state.profile.goal === "Weight Loss") {
      const options = [["Brisk Walk", 4.3, "Steady"], ["Cycling", 7.5, "Moderate"], ["Jogging", 7, "Moderate"], ["Jump Rope", 11.8, "High"], ["HIIT", 8, "High"], ["Mountain Climbers", 8, "High"], ["Jumping Jacks", 8, "Moderate"], ["Burpees", 8, "High"]];
      const choices = [...options].sort(() => Math.random() - .5).slice(0, 4);
      const minutes = 8;
      return choices.map(([name, met, intensity]) => ({ name, duration: minutes, calories: calorie(name, minutes, met), sets: `${minutes} min`, intensity }));
    }
    if (state.profile.goal === "Weight Gain") {
      const options = [["Goblet Squat", "4 × 8–10", 5], ["Push-ups", "4 × 8–12", 6], ["Dumbbell Row", "4 × 8–12", 5], ["Romanian Deadlift", "3 × 8–10", 6], ["Overhead Press", "3 × 8–10", 5], ["Lunges", "3 × 10 each", 4.5]];
      return [...options].sort(() => Math.random() - .5).slice(0, 4).map(([name, sets, met]) => ({ name, sets, duration: 8, calories: calorie(name, 8, met), intensity: "Strength" }));
    }
    const cardio = pick([["Brisk Walk", 4.3], ["Cycling", 7.5], ["Jogging", 7]]);
    return [
      { name: cardio[0], sets: "20 min", duration: 20, calories: calorie(cardio[0], 20, cardio[1]), intensity: "Moderate" },
      { name: pick(["Plank", "Mountain Climbers"]), sets: "3 × 40 sec", duration: 5, calories: calorie("Plank", 5, 4), intensity: "Core" },
      { name: pick(["Squats", "Lunges", "Push-ups"]), sets: "3 × 12", duration: 5, calories: calorie("Squats", 5, 5), intensity: "Moderate" }
    ];
  }
  function renderAdvisor() {
    const calc = metrics();
    const day = totals(localDate());
    const remaining = calc.target - day.food + day.burned;
    const routines = routine.length ? routine : (routine = createRoutine());
    const plans = {
      "Weight Loss": ["Cardio + HIIT", "Strength", "Cardio", "Active recovery", "HIIT circuit", "Long walk", "Rest"],
      Maintain: ["Cardio + core", "Strength", "Cardio", "Mobility", "Strength", "Conditioning", "Rest"],
      "Weight Gain": ["Upper body", "Lower body", "Recovery", "Push strength", "Pull strength", "Legs + core", "Rest"]
    }[state.profile.goal];
    const monday = new Date(); monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
    $("#view").innerHTML = `
      <p class="page-intro">A practical routine shaped around your goal and current profile.</p>
      <section class="card advisor-hero">
        <div class="hero-top"><div><p class="eyebrow">BUILT FOR YOUR ${escapeHTML(state.profile.goal.toUpperCase())} GOAL</p><h2>Your next session</h2><p>${formatNumber(Math.max(0, remaining))} kcal remaining today · ${formatNumber(state.profile.weight, 1)} kg body weight</p></div>
        <div class="hero-actions"><button type="button" class="button button-quiet" id="shuffle-routine">↻ Shuffle routine</button><button type="button" class="button button-primary" id="log-full-routine">+ Log full routine</button></div></div>
      </section>
      <div class="routine-list">${routines.map((item, index) => `<article class="card routine-item"><div><h3>${escapeHTML(item.name)}</h3><p>${escapeHTML(item.sets)} · ${escapeHTML(item.intensity)} · ${formatNumber(item.calories)} kcal</p></div><button class="button button-quiet" data-log-routine="${index}" type="button">+ Log</button></article>`).join("")}</div>
      <p class="inline-message" id="routine-message" role="status"></p>
      <div class="section-title"><h2>Your week at a glance</h2><p>Suggested split · ${escapeHTML(state.profile.goal)}</p></div>
      <div class="weekly-grid">${plans.map((plan, index) => { const date = new Date(monday); date.setDate(monday.getDate() + index); const iso = localDate(date); return `<article class="card week-day ${iso === localDate() ? "today" : ""}"><b>${date.toLocaleDateString(undefined, { weekday: "short" })} · ${date.getDate()}</b><span>${escapeHTML(plan)}</span></article>`; }).join("")}</div>
      <p class="data-disclaimer">Workout calorie burn is an estimate based on activity intensity and profile weight. Adjust your routine to your fitness level and take recovery days when needed.</p>`;
    $("#shuffle-routine").addEventListener("click", () => { routine = createRoutine(); renderAdvisor(); });
    $("#log-full-routine").addEventListener("click", () => {
      const now = new Date().toISOString();
      routine.forEach(item => state.workouts.push({ id: makeId(), date: localDate(), createdAt: now, exercise: item.name, duration: item.duration, calories: item.calories }));
      persist(); setMessage($("#routine-message"), "Full routine logged for today.");
    });
    $$("[data-log-routine]").forEach(button => button.addEventListener("click", () => {
      const item = routine[Number(button.dataset.logRoutine)];
      state.workouts.push({ id: makeId(), date: localDate(), createdAt: new Date().toISOString(), exercise: item.name, duration: item.duration, calories: item.calories });
      persist(); setMessage($("#routine-message"), `${item.name} logged for today.`);
    }));
  }

  function renderAnalytics() {
    const latestWeight = [...state.weights].sort((a, b) => b.date.localeCompare(a.date))[0]?.weight ?? state.profile.weight;
    $("#view").innerHTML = `
      <p class="page-intro">Spot patterns over time. Your charts are drawn locally from your saved entries.</p>
      <section class="card analytics-checkin">
        <div><p class="eyebrow">WEIGHT CHECK-IN</p><h2>Log today’s weight</h2></div>
        <form id="weight-form" class="checkin-controls"><label class="field"><span class="hidden">Weight in kilograms</span><input name="weight" type="number" min="25" max="350" step="0.1" value="${formatNumber(latestWeight, 1)}" required aria-label="Today's weight in kilograms"></label><button class="button button-primary" type="submit">Save check-in</button><span class="inline-message" id="weight-message" role="status"></span></form>
      </section>
      <div class="chart-grid">
        <section class="card chart-card"><div class="card-heading"><div><h2>7-day calorie balance</h2><p>Food consumed, activity burned & daily target</p></div><div class="analytics-stat"><b>${formatNumber(metrics().target)}</b> kcal target</div></div><canvas id="calorie-chart" aria-label="Bar chart of calories consumed and burned over the last seven days"></canvas><p class="chart-note">Calories are grouped by day. The dashed line marks your current daily target.</p></section>
        <section class="card chart-card"><div class="card-heading"><div><h2>Body weight & BMI trend</h2><p>Weight check-ins with BMI calculated from height</p></div><div class="analytics-stat"><b>${formatNumber(latestWeight, 1)}</b> kg latest</div></div><canvas id="weight-chart" aria-label="Line chart of weight and BMI check-ins"></canvas><p class="chart-note">BMI is an estimate and is not a diagnosis. Add check-ins to see your personal trend.</p></section>
      </div>
      <p class="data-disclaimer">Charts display your recent seven days of calorie logs and all saved weight check-ins. Nothing is sent outside this browser.</p>`;
    $("#weight-form").addEventListener("submit", event => {
      event.preventDefault();
      const weight = Number(event.currentTarget.elements.weight.value);
      if (weight < 25 || weight > 350) return setMessage($("#weight-message"), "Weight must be between 25 and 350 kg.", true);
      const day = localDate();
      const existing = state.weights.find(entry => entry.date === day);
      if (existing) existing.weight = weight; else state.weights.push({ date: day, weight });
      state.profile.weight = weight;
      persist(); initializeProfile(); renderAnalytics(); setMessage($("#weight-message"), "Weight saved.");
    });
    drawCharts();
  }
  function drawCharts() {
    drawCalorieChart($("#calorie-chart"));
    drawWeightChart($("#weight-chart"));
  }
  function setupCanvas(canvas, height = 275) {
    const width = Math.max(280, canvas.clientWidth);
    const ratio = window.devicePixelRatio || 1;
    canvas.width = width * ratio; canvas.height = height * ratio;
    const ctx = canvas.getContext("2d");
    ctx.scale(ratio, ratio);
    ctx.clearRect(0, 0, width, height);
    return { ctx, width, height };
  }
  function chartText(ctx, text, x, y, color = "#96a6ba", size = 10, align = "left") {
    ctx.fillStyle = color; ctx.font = `${size}px system-ui, sans-serif`; ctx.textAlign = align; ctx.fillText(text, x, y);
  }
  function drawCalorieChart(canvas) {
    if (!canvas) return;
    const { ctx, width, height } = setupCanvas(canvas);
    const days = Array.from({ length: 7 }, (_, index) => {
      const date = new Date(); date.setDate(date.getDate() - (6 - index));
      return localDate(date);
    });
    const rows = days.map(day => totals(day));
    const maximum = Math.max(metrics().target, 1000, ...rows.map(item => Math.max(item.food, item.burned))) * 1.15;
    const left = 40, right = 12, top = 18, bottom = 40, plotH = height - top - bottom, plotW = width - left - right;
    ctx.strokeStyle = "#233448"; ctx.lineWidth = 1;
    for (let tick = 0; tick <= 4; tick++) {
      const y = top + plotH * tick / 4;
      ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(width - right, y); ctx.stroke();
      chartText(ctx, `${Math.round(maximum * (1 - tick / 4) / 1000 * 10) / 10}k`, left - 7, y + 3, "#718198", 9, "right");
    }
    const targetY = top + plotH * (1 - metrics().target / maximum);
    ctx.setLineDash([5, 4]); ctx.strokeStyle = "#fbbf63"; ctx.beginPath(); ctx.moveTo(left, targetY); ctx.lineTo(width - right, targetY); ctx.stroke(); ctx.setLineDash([]);
    const slot = plotW / 7, barWidth = Math.min(13, slot * .28);
    rows.forEach((item, index) => {
      const center = left + slot * (index + .5);
      const consumedH = item.food / maximum * plotH, burnedH = item.burned / maximum * plotH;
      ctx.fillStyle = "#6878f2"; ctx.fillRect(center - barWidth - 2, top + plotH - consumedH, barWidth, consumedH);
      ctx.fillStyle = "#39d6b0"; ctx.fillRect(center + 2, top + plotH - burnedH, barWidth, burnedH);
      chartText(ctx, new Date(`${days[index]}T12:00:00`).toLocaleDateString(undefined, { weekday: "short" }).slice(0, 2), center, height - 15, "#96a6ba", 9, "center");
    });
    ctx.fillStyle = "#6878f2"; ctx.fillRect(left, height - 10, 8, 8); chartText(ctx, "Consumed", left + 12, height - 3, "#96a6ba", 9);
    ctx.fillStyle = "#39d6b0"; ctx.fillRect(left + 86, height - 10, 8, 8); chartText(ctx, "Burned", left + 98, height - 3, "#96a6ba", 9);
    ctx.setLineDash([4, 3]); ctx.strokeStyle = "#fbbf63"; ctx.beginPath(); ctx.moveTo(left + 165, height - 6); ctx.lineTo(left + 180, height - 6); ctx.stroke(); ctx.setLineDash([]); chartText(ctx, "Target", left + 184, height - 3, "#96a6ba", 9);
  }
  function drawWeightChart(canvas) {
    if (!canvas) return;
    const { ctx, width, height } = setupCanvas(canvas);
    const entries = [...state.weights].sort((a, b) => a.date.localeCompare(b.date)).slice(-10);
    const left = 42, right = 42, top = 24, bottom = 40, plotH = height - top - bottom, plotW = width - left - right;
    if (!entries.length) { chartText(ctx, "Log a weight check-in to start your trend", width / 2, height / 2, "#96a6ba", 12, "center"); return; }
    const weights = entries.map(item => Number(item.weight));
    const bmis = weights.map(weight => weight / ((Number(state.profile.height) / 100) ** 2));
    const minW = Math.min(...weights) - 1, maxW = Math.max(...weights) + 1;
    const minB = Math.min(...bmis) - 1, maxB = Math.max(...bmis) + 1;
    ctx.strokeStyle = "#233448"; ctx.lineWidth = 1;
    for (let index = 0; index <= 4; index++) {
      const y = top + plotH * index / 4;
      ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(width - right, y); ctx.stroke();
      chartText(ctx, (maxW - (maxW - minW) * index / 4).toFixed(0), left - 7, y + 3, "#718198", 9, "right");
      chartText(ctx, (maxB - (maxB - minB) * index / 4).toFixed(0), width - right + 7, y + 3, "#718198", 9);
    }
    const pointX = index => entries.length === 1 ? left + plotW / 2 : left + plotW * index / (entries.length - 1);
    const line = (values, minimum, maximum, color) => {
      ctx.strokeStyle = color; ctx.lineWidth = 2.5; ctx.beginPath();
      values.forEach((value, index) => {
        const x = pointX(index), y = top + plotH * (1 - (value - minimum) / (maximum - minimum));
        if (index) ctx.lineTo(x, y); else ctx.moveTo(x, y);
      }); ctx.stroke();
      values.forEach((value, index) => {
        const x = pointX(index), y = top + plotH * (1 - (value - minimum) / (maximum - minimum));
        ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x, y, 3.5, 0, Math.PI * 2); ctx.fill();
      });
    };
    line(weights, minW, maxW, "#6878f2"); line(bmis, minB, maxB, "#39d6b0");
    const labels = entries.length > 5 ? [entries[0], entries[Math.floor((entries.length - 1) / 2)], entries[entries.length - 1]] : entries;
    labels.forEach(item => {
      const index = entries.indexOf(item);
      chartText(ctx, new Date(`${item.date}T12:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric" }), pointX(index), height - 15, "#96a6ba", 9, "center");
    });
    ctx.fillStyle = "#6878f2"; ctx.fillRect(left, height - 10, 8, 8); chartText(ctx, "Weight · kg", left + 12, height - 3, "#96a6ba", 9);
    ctx.fillStyle = "#39d6b0"; ctx.fillRect(left + 100, height - 10, 8, 8); chartText(ctx, "BMI", left + 112, height - 3, "#96a6ba", 9);
  }

  $("#profile-form").addEventListener("submit", event => {
    event.preventDefault();
    const form = event.currentTarget;
    const age = Number(form.elements.age.value), height = Number(form.elements.height.value), weight = Number(form.elements.weight.value);
    const message = $("#profile-message");
    if (!Number.isInteger(age) || age < 13 || age > 110) return setMessage(message, "Age must be between 13 and 110.", true);
    if (height < 100 || height > 250) return setMessage(message, "Height must be between 100 and 250 cm.", true);
    if (weight < 25 || weight > 350) return setMessage(message, "Weight must be between 25 and 350 kg.", true);
    state.profile = { ...state.profile, age, gender: form.elements.gender.value, height, weight, activity: form.elements.activity.value };
    updateWeight(weight); persist(); initializeProfile(); setMessage(message, "Profile saved.");
    if (currentPage === "tracker") renderTracker();
    if (currentPage === "advisor") renderAdvisor();
    if (currentPage === "analytics") renderAnalytics();
  });
  $$("[data-goal]").forEach(button => button.addEventListener("click", () => {
    state.profile.goal = button.dataset.goal; routine = []; persist(); initializeProfile();
    if (currentPage === "tracker") renderTracker();
    if (currentPage === "advisor") renderAdvisor();
  }));
  $$(".nav-link").forEach(button => button.addEventListener("click", () => setPage(button.dataset.page)));
  function updateWeight(weight) {
    const today = localDate();
    const existing = state.weights.find(entry => entry.date === today);
    if (existing) existing.weight = weight; else state.weights.push({ date: today, weight });
  }
  window.addEventListener("resize", () => {
    if (currentPage === "analytics") drawCharts();
  });
  initializeProfile();
  setPage("tracker");
})();
