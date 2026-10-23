import os
import json
import re
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from groq import Groq
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

load_dotenv()

app = FastAPI(title="HomeFlow AI API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_key = os.getenv("GROQ_API_KEY")
groq_client = Groq(api_key=api_key) if api_key else None
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
DB_PATH = Path(__file__).with_name("homeflow.db")
MEALS = ("breakfast", "lunch", "dinner")


class ChatRequest(BaseModel):
    message: str
    history: list[dict[str, str]] = Field(default_factory=list)


class MealPlanRequest(BaseModel):
    week_start: date | None = None
    dietary_preference: str | None = Field(default=None)
    repeat_previous: bool = False


class ShoppingItemRequest(BaseModel):
    item: str = Field(min_length=1, max_length=300)


class PurchasedRequest(BaseModel):
    purchased: bool


class GenerateShoppingListRequest(BaseModel):
    week_start: date | None = None


def connect_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with connect_db() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS meal_plans (
            meal_date TEXT NOT NULL, meal_type TEXT NOT NULL, meal_name TEXT NOT NULL,
            dietary_preference TEXT NOT NULL, recipe_json TEXT, updated_at TEXT NOT NULL,
            PRIMARY KEY (meal_date, meal_type))""")
        db.execute("""CREATE TABLE IF NOT EXISTS preferences (
            key TEXT PRIMARY KEY, value TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS shopping_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL,
            normalized_item TEXT NOT NULL,
            purchased INTEGER NOT NULL DEFAULT 0,
            source_week TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(normalized_item, source_week))""")


init_db()


def get_pref(key: str) -> str | None:
    with connect_db() as db:
        row = db.execute("SELECT value FROM preferences WHERE key=?", (key,)).fetchone()
        return row["value"] if row else None


def set_pref(key: str, value: str):
    with connect_db() as db:
        db.execute("""INSERT INTO preferences(key,value) VALUES(?,?)
                      ON CONFLICT(key) DO UPDATE SET value=excluded.value""", (key, value))


async def call_mcp_tool(tool_name: str, arguments: dict) -> list[str]:
    async with streamablehttp_client("http://127.0.0.1:8000/mcp") as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            if result.isError:
                raise RuntimeError(f"MCP tool failed: {tool_name}")
            return [getattr(c, "text", str(c)) for c in result.content]


def format_shopping_list(tool_result: list[str]) -> str:
    raw = "\n".join(tool_result).strip()
    if not raw or raw.lower() in {"[]", "none", "null"}:
        return "🛒 Your shopping list is empty."
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            items = [str(x).strip() for x in parsed if str(x).strip()]
            return "🛒 Your shopping list:\n" + "\n".join(f"• {x}" for x in items) if items else "🛒 Your shopping list is empty."
        if isinstance(parsed, str):
            raw = parsed
    except json.JSONDecodeError:
        pass
    lines = [x.strip().lstrip("-•* ").strip() for x in raw.splitlines() if x.strip()]
    if not lines or raw.lower() in {"[]", "none", "null"}:
        return "🛒 Your shopping list is empty."
    return "🛒 Your shopping list:\n" + "\n".join(f"• {x}" for x in lines)


async def add_ingredients(ingredients: list[str]) -> list[str]:
    if not isinstance(ingredients, list) or not ingredients or len(ingredients) > 40:
        raise ValueError("Provide between 1 and 40 ingredients.")
    added = []
    for item in ingredients:
        if isinstance(item, str) and item.strip():
            clean = item.strip()
            await call_mcp_tool("add_item", {"item": clean})
            added.append(clean)
    if not added:
        raise ValueError("No valid ingredients were provided.")
    return added


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def get_plan(start: date) -> list[dict]:
    end = start + timedelta(days=6)
    with connect_db() as db:
        rows = db.execute("""SELECT meal_date,meal_type,meal_name,dietary_preference,recipe_json
            FROM meal_plans WHERE meal_date BETWEEN ? AND ?
            ORDER BY meal_date, CASE meal_type WHEN 'breakfast' THEN 1 WHEN 'lunch' THEN 2 ELSE 3 END""",
            (start.isoformat(), end.isoformat())).fetchall()
    return [dict(r) for r in rows]


def save_plan(preference: str, entries: list[dict]):
    now = datetime.now().isoformat(timespec="seconds")
    with connect_db() as db:
        for item in entries:
            if item.get("meal") not in MEALS or not item.get("name"):
                continue
            db.execute("""INSERT INTO meal_plans
                (meal_date,meal_type,meal_name,dietary_preference,recipe_json,updated_at)
                VALUES (?,?,?,?,?,?)
                ON CONFLICT(meal_date,meal_type) DO UPDATE SET
                meal_name=excluded.meal_name,dietary_preference=excluded.dietary_preference,
                recipe_json=excluded.recipe_json,updated_at=excluded.updated_at""",
                (item["date"], item["meal"], item["name"], preference,
                 json.dumps(item["recipe"], ensure_ascii=False) if item.get("recipe") else None, now))
    set_pref("dietary_preference", preference)


def table_for_plan(entries: list[dict]) -> str:
    days: dict[str, dict[str, str]] = {}
    for item in entries:
        day = item.get("date") or item.get("meal_date")
        meal = item.get("meal") or item.get("meal_type")
        name = item.get("name") or item.get("meal_name")
        if day and meal and name:
            days.setdefault(day, {})[meal] = name
    lines = ["| Day | Breakfast | Lunch | Dinner |", "|---|---|---|---|"]
    for day in sorted(days):
        meals = days[day]
        label = date.fromisoformat(day).strftime("%a, %d %b")
        lines.append(f"| {label} | {meals.get('breakfast','—')} | {meals.get('lunch','—')} | {meals.get('dinner','—')} |")
    return "\n".join(lines)


async def ask_ai(system: str, prompt: str, temperature: float = 0.3) -> dict:
    if groq_client is None:
        raise RuntimeError("GROQ_API_KEY is missing from backend/.env")
    response = groq_client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        temperature=temperature,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content
    if not content:
        raise ValueError("The AI returned an empty response.")
    parsed = json.loads(content)
    if not isinstance(parsed, dict):
        raise ValueError("The AI response was not a JSON object.")
    return parsed


async def make_recipe(dish: str, preference: str | None = None) -> dict:
    recipe = await ask_ai(
        """Return JSON only with keys name, preparation_minutes, cooking_minutes,
        servings, ingredients (array with quantities), steps (array of instruction strings),
        tips (string). Create a practical, realistic home-cooking recipe and include quantities.""",
        f"Recipe for {dish}. Dietary preference: {preference or 'not specified'}.", 0.35)
    if not isinstance(recipe.get("ingredients"), list) or not isinstance(recipe.get("steps"), list):
        raise ValueError("Recipe is incomplete.")
    return recipe


def recipe_ingredients_from_history(history: list[dict[str, str]]) -> tuple[str, list[str]] | None:
    """Find the most recent assistant recipe in chat history and extract its ingredients."""
    for entry in reversed(history[-12:]):
        if entry.get("role") != "assistant":
            continue
        content = str(entry.get("text") or entry.get("content") or "").strip()
        if not content or not re.search(r"\*\*Ingredients\*\*|^Ingredients\s*$", content, re.I | re.M):
            continue
        match = re.search(
            r"(?:\*\*Ingredients\*\*|^Ingredients\s*$)(.*?)(?=\n\s*(?:\*\*Instructions\*\*|Instructions\s*$|\*\*Directions\*\*|Directions\s*$))",
            content, re.I | re.M | re.S,
        )
        if not match:
            continue
        ingredients = []
        for line in match.group(1).splitlines():
            line = re.sub(r"^\s*(?:[•*+-]|\d+[.)])\s*", "", line).strip()
            if not line:
                continue
            # Keep the shopping list readable: store ingredient names, not recipe quantities.
            line = re.sub(r"\s*\([^)]*\)", "", line).strip()
            line = re.sub(r"^\d+(?:\s+\d+/\d+|\.\d+|/\d+)?\s*", "", line)
            line = re.sub(r"^(?:½|¼|¾|⅓|⅔)\s*", "", line)
            line = re.sub(r"^(?:tbsp|tablespoons?|tsp|teaspoons?|cups?|g|kg|ml|l|oz|lbs?|pounds?|cloves?|stalks?|cans?)\b\s*", "", line, flags=re.I)
            line = re.sub(r"\s+", " ", line).strip(" ,.-")
            if line and len(line) <= 160:
                ingredients.append(line)
        if ingredients:
            title_match = re.search(r"^##\s+(.+)$", content, re.M)
            title = title_match.group(1).strip() if title_match else "the recipe"
            return title, list(dict.fromkeys(ingredients))
    return None


def requests_recipe_ingredients(message: str) -> bool:
    text = message.casefold()
    return any(phrase in text for phrase in (
        "all the required ones", "all required ones", "all the ingredients", "all ingredients",
        "these pasta ingredients", "these ingredients", "recipe ingredients", "ingredients to my list",
        "add them to my list", "add them to the list", "add all of them", "add everything to my list",
        "add it to my shopping list", "add these to my shopping list", "add the ingredients",
    )) and any(word in text for word in ("add", "ingredients", "required", "ones", "them", "these", "everything"))


def recipe_text(recipe: dict, fallback_name: str = "Recipe") -> str:
    lines = [
        f"## {recipe.get('name') or fallback_name}",
        f"**Preparation:** {recipe.get('preparation_minutes', '—')} min · "
        f"**Cooking:** {recipe.get('cooking_minutes', '—')} min · "
        f"**Servings:** {recipe.get('servings', 4)}",
        "", "**Ingredients**",
    ]
    lines.extend(f"• {x}" for x in recipe.get("ingredients", []))
    lines.extend(["", "**Instructions**"])
    lines.extend(f"{i}. {step}" for i, step in enumerate(recipe.get("steps", []), 1))
    if recipe.get("tips"):
        lines.extend(["", f"**Tip:** {recipe['tips']}"])
    return "\n".join(lines)


async def make_week(start: date, preference: str) -> list[dict]:
    dates = [(start + timedelta(days=i)).isoformat() for i in range(7)]
    result = await ask_ai(
        """Return JSON only: {"plan":[{"date":"YYYY-MM-DD","meal":"breakfast|lunch|dinner","name":"dish"}]}.
        Return exactly 21 entries: breakfast, lunch, dinner for each of the supplied dates.
        Vegetarian means every dish vegetarian. Non-vegetarian means include meat/fish/eggs in some main meals,
        while breakfast may be vegetarian. Mixed means mix vegetarian and non-vegetarian main meals.
        Avoid repetition and use accessible ingredients.""",
        f"Dates: {dates}. Household preference: {preference}.", 0.4)
    raw = result.get("plan")
    if not isinstance(raw, list):
        raise ValueError("AI did not return a meal plan.")
    allowed = set(dates)
    cleaned, seen = [], set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        day, meal, name = item.get("date"), str(item.get("meal", "")).lower(), item.get("name")
        if day in allowed and meal in MEALS and isinstance(name, str) and name.strip() and (day, meal) not in seen:
            cleaned.append({"date": day, "meal": meal, "name": name.strip()})
            seen.add((day, meal))
    if len(cleaned) != 21:
        raise ValueError("The AI did not return all 21 meals. Please try again.")
    return cleaned


def find_preference(message: str) -> str | None:
    t = message.lower()
    if any(x in t for x in ("non-vegetarian", "non vegetarian", "non-veg", "non veg", "nonveg")):
        return "non-vegetarian"
    if any(x in t for x in ("mixed", "both veg", "veg and non", "sometimes veg")):
        return "mixed"
    if any(x in t for x in ("vegetarian", "veg only", "pure veg", "all veg")):
        return "vegetarian"
    return None


def asks_for_week_plan(message: str) -> bool:
    t = message.lower()
    return any(x in t for x in ("meal plan", "meal planner", "plan meals", "plan dinner", "plan breakfast",
                                "plan lunch", "this week", "weekly menu", "week's meals"))


def target_day(message: str) -> date | None:
    t, today = message.lower(), date.today()
    if "day after tomorrow" in t:
        return today + timedelta(days=2)
    if "tomorrow" in t:
        return today + timedelta(days=1)
    if "today" in t:
        return today
    match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", t)
    if match:
        try:
            return date.fromisoformat(match.group(1))
        except ValueError:
            return None
    return None


def meals_requested(message: str) -> list[str]:
    t = message.lower()
    found = [m for m in MEALS if m in t]
    if any(x in t for x in ("all meals", "all three", "whole day", "entire day", "tomorrow's meals")):
        return list(MEALS)
    if found:
        return found
    if any(x in t for x in ("menu", "meals", "meal plan")):
        return list(MEALS)
    return []


async def calendar_recipe_reply(day: date, meals: list[str]) -> str:
    with connect_db() as db:
        rows = db.execute("SELECT * FROM meal_plans WHERE meal_date=?", (day.isoformat(),)).fetchall()
    saved = {r["meal_type"]: dict(r) for r in rows}
    if not saved:
        return f"No meal plan is saved for {day.strftime('%A, %d %B')} yet. Ask me to plan meals for this week first."
    parts = [f"🍽️ Planned recipes for {day.strftime('%A, %d %B')}"]
    for meal in meals:
        entry = saved.get(meal)
        if not entry:
            parts.append(f"\n**{meal.title()}:** No meal scheduled.")
            continue
        recipe = json.loads(entry["recipe_json"]) if entry["recipe_json"] else None
        if not recipe:
            recipe = await make_recipe(entry["meal_name"], entry["dietary_preference"])
            with connect_db() as db:
                db.execute("UPDATE meal_plans SET recipe_json=?,updated_at=? WHERE meal_date=? AND meal_type=?",
                           (json.dumps(recipe, ensure_ascii=False), datetime.now().isoformat(timespec="seconds"),
                            day.isoformat(), meal))
        parts.append("\n" + recipe_text(recipe, entry["meal_name"]))
    return "\n".join(parts)


def shopping_rows() -> list[dict]:
    with connect_db() as db:
        rows = db.execute("SELECT id,item,purchased,source_week,created_at FROM shopping_items ORDER BY purchased,id").fetchall()
    return [{**dict(row), "purchased": bool(row["purchased"])} for row in rows]


def save_shopping_item(item: str, source_week: str | None = None) -> bool:
    clean = " ".join(item.strip().split())
    if not clean:
        return False
    normalized = clean.casefold()
    with connect_db() as db:
        existing = db.execute(
            "SELECT id FROM shopping_items WHERE normalized_item=? AND source_week IS ?",
            (normalized, source_week),
        ).fetchone()
        if existing:
            return False
        db.execute(
            "INSERT INTO shopping_items(item,normalized_item,purchased,source_week,created_at) VALUES(?,?,0,?,?)",
            (clean, normalized, source_week, datetime.now().isoformat(timespec="seconds")),
        )
    return True


@app.get("/shopping-list")
async def get_persistent_shopping_list():
    items = shopping_rows()
    return {"items": items, "total": len(items), "remaining": sum(not x["purchased"] for x in items),
            "purchased": sum(x["purchased"] for x in items)}


@app.post("/shopping-list")
async def add_persistent_shopping_item(request: ShoppingItemRequest):
    clean = " ".join(request.item.strip().split())
    if not clean:
        raise HTTPException(status_code=400, detail="Shopping item cannot be empty.")
    added = save_shopping_item(clean)
    return {"status": "added" if added else "exists", "items": shopping_rows()}


@app.patch("/shopping-list/{item_id}")
async def update_shopping_item(item_id: int, request: PurchasedRequest):
    with connect_db() as db:
        cursor = db.execute("UPDATE shopping_items SET purchased=? WHERE id=?", (int(request.purchased), item_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Shopping-list item not found.")
    return {"items": shopping_rows()}


@app.delete("/shopping-list/{item_id}")
async def delete_shopping_item(item_id: int):
    with connect_db() as db:
        cursor = db.execute("DELETE FROM shopping_items WHERE id=?", (item_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Shopping-list item not found.")
    return {"items": shopping_rows()}


def _fraction_number(value: str) -> float | None:
    value = value.strip().replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4").replace("⅓", "1/3").replace("⅔", "2/3")
    try:
        if " " in value and "/" in value:
            whole, frac = value.split(None, 1)
            a, b = frac.split("/", 1)
            return float(whole) + float(a) / float(b)
        if "/" in value:
            a, b = value.split("/", 1)
            return float(a) / float(b)
        return float(value)
    except (ValueError, ZeroDivisionError):
        return None


def _parse_grocery_ingredient(raw: object) -> tuple[str, float | None, str | None] | None:
    """Return normalized ingredient, numeric amount, and unit; skip non-purchases."""
    if isinstance(raw, dict):
        label = str(raw.get("name") or raw.get("ingredient") or raw.get("item") or "").strip()
        quantity = str(raw.get("quantity") or raw.get("amount") or "").strip()
        text = f"{quantity} {label}".strip()
    else:
        text = str(raw or "").strip()
    if not text:
        return None
    text = re.sub(r"^optional\s*:\s*", "", text, flags=re.I).strip()
    if re.search(r"\b(optional|for serving|for garnish|garnish|to taste|as needed)\b", text, re.I):
        return None
    # Tap/cooking water is not a grocery purchase.
    if re.search(r"\b(water|ice cubes?)\b", text, re.I):
        return None
    # Skip recipe instructions accidentally returned as ingredients.
    text = re.sub(r"\s*\([^)]*\)", "", text).strip(" ,.-")
    text = re.sub(r"\s+", " ", text)
    # Amount + unit + ingredient; keep amounts uncombined when no reliable unit is found.
    pattern = re.compile(r"^\s*(\d+(?:\s+\d+/\d+|\.\d+|/\d+)?|[½¼¾⅓⅔])\s*(cups?|tbsp|tablespoons?|tsp|teaspoons?|ml|l|liters?|litres?|g|grams?|kg|kilograms?|oz|ounces?|lbs?|pounds?|cloves?|heads?|bunch(?:es)?|fillets?|slices?|large|medium|small|whole|pieces?|cans?|cartons?)\b\s*(.*)$", re.I)
    m = pattern.match(text)
    amount = unit = None
    label = text
    if m:
        amount = _fraction_number(m.group(1))
        unit = m.group(2).lower()
        label = m.group(3).strip(" ,.-")
        unit_alias = {
            "cup":"cup", "cups":"cup", "tablespoon":"tbsp", "tablespoons":"tbsp", "tbsp":"tbsp",
            "teaspoon":"tsp", "teaspoons":"tsp", "tsp":"tsp", "grams":"g", "gram":"g", "g":"g",
            "kilograms":"kg", "kilogram":"kg", "kg":"kg", "liters":"l", "litres":"l", "liter":"l", "litre":"l", "l":"l",
            "ml":"ml", "ounce":"oz", "ounces":"oz", "oz":"oz", "pound":"lb", "pounds":"lb", "lbs":"lb", "lb":"lb",
            "clove":"clove", "cloves":"clove", "head":"head", "heads":"head", "bunch":"bunch", "bunches":"bunch",
            "fillet":"fillet", "fillets":"fillet", "slice":"slice", "slices":"slice", "piece":"piece", "pieces":"piece",
            "can":"can", "cans":"can", "carton":"carton", "cartons":"carton"
        }
        unit = unit_alias.get(unit, unit)
        # Size adjectives are part of the ingredient description, not units to sum.
        if unit in {"large", "medium", "small", "whole"}:
            label = (unit + " " + label).strip()
            unit = "item"
        if unit == "item":
            amount = amount
    if not label:
        # No reliable ingredient name means don't add it.
        return None
    label = label.casefold().strip()
    label = re.sub(r"^(fresh|dried|ground|chopped|minced|grated|sliced|finely chopped|thinly sliced)\s+", "", label)
    label = re.sub(r"\b(peeled|seeded|deveined|trimmed|rinsed|halved|diced|cubed|for cooking)\b", "", label)
    label = re.sub(r"\s+", " ", label).strip(" ,.-")
    # Common variants are merged to one shopping-list ingredient.
    aliases = {
        "garlic cloves":"garlic", "garlic clove":"garlic", "garlic":"garlic",
        "extra virgin olive oil":"olive oil", "unsalted butter":"butter",
        "plain greek yogurt":"greek yogurt", "plain yogurt":"yogurt",
        "fresh lemon juice":"lemon juice", "lemon":"lemon", "lemons":"lemon",
        "eggs":"egg", "chicken breast":"chicken breast", "boneless skinless chicken breasts":"chicken breast",
        "basmati rice":"basmati rice", "white rice":"rice", "long-grain basmati rice":"basmati rice",
        "black pepper":"black pepper", "freshly ground black pepper":"black pepper",
    }
    label = aliases.get(label, label)
    if label in {"tap water", "water", "cooking water"}:
        return None
    return label, amount, unit



@app.post("/shopping-list/generate")
async def generate_shopping_list(request: GenerateShoppingListRequest):
    start = week_start(request.week_start or date.today())
    entries = get_plan(start)
    if not entries:
        raise HTTPException(status_code=400, detail="There is no saved meal plan for this week. Generate a weekly meal plan first.")

    # Grocery lists are names only: recipe quantities are estimates and are not
    # useful as a purchase instruction. Normalize and deduplicate ingredients.
    consolidated_names: set[str] = set()
    generated_recipes = 0
    for entry in entries:
        recipe = json.loads(entry["recipe_json"]) if entry.get("recipe_json") else None
        if not recipe:
            recipe = await make_recipe(entry["meal_name"], entry["dietary_preference"])
            with connect_db() as db:
                db.execute("UPDATE meal_plans SET recipe_json=?,updated_at=? WHERE meal_date=? AND meal_type=?",
                           (json.dumps(recipe, ensure_ascii=False), datetime.now().isoformat(timespec="seconds"),
                            entry["meal_date"], entry["meal_type"]))
            generated_recipes += 1
        for raw in recipe.get("ingredients", []):
            parsed = _parse_grocery_ingredient(raw)
            if parsed:
                name, _amount, _unit = parsed
                if name:
                    consolidated_names.add(name)

    consolidated = sorted(consolidated_names)

    # Replace only this week's previously generated rows. Keep manual items and their purchased states intact.
    with connect_db() as db:
        db.execute("DELETE FROM shopping_items WHERE source_week=?", (start.isoformat(),))
        now = datetime.now().isoformat(timespec="seconds")
        for item in consolidated:
            clean = " ".join(item.strip().split())
            normalized = clean.casefold()
            db.execute("INSERT OR IGNORE INTO shopping_items(item,normalized_item,purchased,source_week,created_at) VALUES(?,?,0,?,?)",
                       (clean, normalized, start.isoformat(), now))
    added = len(consolidated)
    return {"status": "ok", "week_start": start.isoformat(), "week_end": (start + timedelta(days=6)).isoformat(),
            "ingredients_found": len(consolidated), "added": added, "recipes_generated": generated_recipes,
            "items": shopping_rows(),
            "message": f"Created a list of {added} unique grocery ingredients for this week's meals. Quantities, water, and optional/garnish ingredients were excluded."}

@app.get("/health")
async def health():
    return {"status": "ok", "service": "HomeFlow AI", "model": MODEL}


@app.get("/calendar/week")
async def calendar_week(week_start_date: date | None = Query(default=None)):
    start = week_start(week_start_date or date.today())
    entries = get_plan(start)
    return {
        "week_start": start.isoformat(),
        "week_end": (start + timedelta(days=6)).isoformat(),
        "plan": entries,
        "has_plan": bool(entries),
        "sunday_confirmation_due": date.today().weekday() == 6,
    }


@app.post("/calendar/plan")
async def create_calendar_plan(request: MealPlanRequest):
    start = week_start(request.week_start or date.today())
    preference = request.dietary_preference or get_pref("dietary_preference")
    if preference not in {"vegetarian", "non-vegetarian", "mixed"}:
        return {"status": "needs_preference",
                "reply": "Would your household prefer vegetarian all week, non-vegetarian meals, or a mix of both?"}
    existing = get_plan(start)
    if existing and not request.repeat_previous:
        return {"status": "confirmation_required",
                "reply": "A plan already exists for this week. Would you like to keep it or generate a new plan?",
                "plan": existing}
    if request.repeat_previous:
        previous = get_plan(start - timedelta(days=7))
        if previous:
            copied = []
            for item in previous:
                old_date = date.fromisoformat(item["meal_date"])
                new_date = start + timedelta(days=(old_date - (start - timedelta(days=7))).days)
                copied.append({"date": new_date.isoformat(), "meal": item["meal_type"], "name": item["meal_name"]})
            save_plan(preference, copied)
            return {"status": "ok", "week_start": start.isoformat(), "plan": get_plan(start)}
    try:
        entries = await make_week(start, preference)
        save_plan(preference, entries)
        return {"status": "ok", "week_start": start.isoformat(),
                "week_end": (start + timedelta(days=6)).isoformat(),
                "plan": get_plan(start), "table": table_for_plan(entries),
                "reply": "Here is your draft weekly meal plan:\n\n" + table_for_plan(entries) +
                         "\n\nWould you like to change anything before we keep this plan?"}
    except Exception as exc:
        print(f"Meal plan error: {type(exc).__name__}: {exc}")
        raise HTTPException(status_code=502, detail="Couldn't generate the meal plan. Please try again.")


@app.post("/chat")
async def chat(request: ChatRequest):
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    try:
        lower = message.lower()

        # Resolve short follow-ups against the most recent recipe in the chat.
        # This makes requests like "all the required ones" actionable without another question.
        if requests_recipe_ingredients(message):
            prior_recipe = recipe_ingredients_from_history(request.history)
            if prior_recipe:
                recipe_name, ingredients = prior_recipe
                added = []
                for ingredient in ingredients:
                    save_shopping_item(ingredient)
                    try:
                        await call_mcp_tool("add_item", {"item": ingredient})
                    except Exception as mcp_error:
                        # The persistent SQLite list remains authoritative for the UI.
                        print(f"MCP ingredient sync warning: {type(mcp_error).__name__}: {mcp_error}")
                    added.append(ingredient)
                return {"reply": f"✅ Added the ingredients from {recipe_name} to your shopping list:\n" + "\n".join(f"• {x}" for x in added), "action": "add_recipe_ingredients", "items": shopping_rows()}

        # Handle clear-all directly so the AI cannot falsely claim success.
        clear_all_pattern = re.compile(
            r"\b(clear|empty|delete|remove|erase)\b.*\b(everything|all|entire|whole|every item|all items|shopping list|list)\b|"
            r"\b(remove|delete|clear|empty)\s+(everything|all items|the whole list|the entire list)\b",
            re.I,
        )
        if clear_all_pattern.search(message) and any(
            term in lower for term in ("shopping list", "list", "items", "everything", "all")
        ):
            # Clear the persistent UI list, including manual and weekly-generated rows.
            with connect_db() as db:
                db.execute("DELETE FROM shopping_items")
            # Clear the MCP-backed chat list as well; report failure instead of claiming success.
            try:
                await call_mcp_tool("clear_items", {})
            except Exception as clear_error:
                print(f"MCP shopping-list clear error: {type(clear_error).__name__}: {clear_error}")
                raise HTTPException(status_code=502, detail="The saved shopping list was cleared, but the chat list could not be cleared. Make sure the MCP server has been restarted with the updated server.py.")
            return {"reply": "🧹 Your shopping list is now empty. All manually added and weekly-generated items have been removed.", "action": "clear_shopping_list", "items": []}

        # Resolve dietary preference when the assistant has asked for it.
        preference = find_preference(message)
        if preference and (get_pref("awaiting_preference") == "yes" or asks_for_week_plan(message)):
            set_pref("dietary_preference", preference)
            set_pref("awaiting_preference", "no")
            start = week_start(date.today())
            entries = await make_week(start, preference)
            save_plan(preference, entries)
            return {"reply": f"Here is your {preference} meal plan for this week:\n\n{table_for_plan(entries)}\n\nWould you like to change anything?",
                    "action": "meal_plan", "week_start": start.isoformat(), "plan": get_plan(start)}

        day = target_day(message)
        if day and any(x in lower for x in ("recipe", "breakfast", "lunch", "dinner", "meal", "menu")):
            meals = meals_requested(message)
            if meals:
                return {"reply": await calendar_recipe_reply(day, meals), "action": "calendar_recipe"}

        if asks_for_week_plan(message):
            preference = get_pref("dietary_preference")
            if not preference:
                set_pref("awaiting_preference", "yes")
                return {"reply": "Before I create the weekly calendar, what does your household prefer?\n\n• Vegetarian all week\n• Non-vegetarian meals\n• A mix of vegetarian and non-vegetarian meals\n\nTell me your preference and I’ll plan breakfast, lunch, and dinner for all seven days.",
                        "action": "needs_preference"}
            start = week_start(date.today())
            existing = get_plan(start)
            if existing:
                return {"reply": "There is already a plan for this week. Would you like to keep it or create a new one?",
                        "action": "confirm_meal_plan", "plan": existing}
            entries = await make_week(start, preference)
            save_plan(preference, entries)
            return {"reply": "Here is your draft weekly meal plan:\n\n" + table_for_plan(entries) +
                    "\n\nWould you like to change anything before we keep this plan?",
                    "action": "meal_plan", "week_start": start.isoformat(), "plan": get_plan(start)}

        decision = await ask_ai(
            """Return JSON only with keys action, arguments, reply.
            action is one of add_item, add_multiple_items, get_shopping_list, remove_item,
            recipe, recipe_and_add, add_recipe_ingredients, none.
            add_item arguments {"item":"one item"}.
            add_multiple_items arguments {"items":["milk","bread"]}.
            get_shopping_list arguments {}.
            remove_item arguments {"item":"item to remove"}.
            recipe arguments {}.
            recipe_and_add arguments {"item":"recipe name","ingredients":["quantity ingredient"]};
            use only if user explicitly wants recipe and ingredients added.
            add_recipe_ingredients arguments {"item":"recipe name","ingredients":["quantity ingredient"]}.
            Never invent list contents or claim tool success before it executes.
            For recipe actions, reply with recipe details and cooking steps when possible.""",
            message)
        action, args, reply = decision.get("action", "none"), decision.get("arguments", {}), decision.get("reply", "")
        if not isinstance(args, dict) or not isinstance(reply, str):
            raise ValueError("Invalid AI response.")

        if action == "add_multiple_items":
            items = args.get("items")
            if not isinstance(items, list) or not items or len(items) > 40 or not all(isinstance(x, str) and x.strip() for x in items):
                raise ValueError("Invalid shopping-list items.")
            added = []
            for item in items:
                clean = item.strip()
                await call_mcp_tool("add_item", {"item": clean})
                save_shopping_item(clean)
                added.append(clean)
            return {"reply": f"✅ Added {len(added)} items to your shopping list:\n" + "\n".join(f"• {x}" for x in added), "action": action}

        allowed = {"add_item": {"item"}, "get_shopping_list": set(), "remove_item": {"item"}}
        if action in allowed:
            if set(args) != allowed[action]:
                raise ValueError("Invalid shopping-list arguments.")
            if action in {"add_item", "remove_item"}:
                item = args.get("item")
                if not isinstance(item, str) or not item.strip():
                    raise ValueError("Invalid item.")
                args["item"] = item.strip()
            if action == "get_shopping_list":
                # The chat and Shopping List page use the same persistent SQLite source.
                items = shopping_rows()
                output = ("🛒 Your shopping list is empty." if not items else
                          "🛒 Your shopping list:\n" + "\n".join(f"• {row['item']}" + (" ✓" if row['purchased'] else "") for row in items))
                return {"reply": output, "action": action, "items": items}
            if action == "add_item":
                # Keep manually added chat items visible on the Shopping List page.
                clean = args["item"]
                save_shopping_item(clean)
                result = await call_mcp_tool("add_item", {"item": clean})
                output = "✅ " + "\n".join(result)
            else:
                result = await call_mcp_tool(action, args)
                output = "\n".join(result)
            return {"reply": output, "action": action}

        if action == "recipe":
            recipe = await make_recipe(message, get_pref("dietary_preference"))
            return {"reply": recipe_text(recipe, message), "action": "recipe"}

        if action in {"recipe_and_add", "add_recipe_ingredients"}:
            name, ingredients = args.get("item"), args.get("ingredients")
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Recipe name is missing.")
            prefix = ""
            if action == "recipe_and_add":
                recipe = await make_recipe(name, get_pref("dietary_preference"))
                prefix = recipe_text(recipe, name) + "\n\n"
                if not isinstance(ingredients, list) or not ingredients:
                    ingredients = recipe.get("ingredients", [])
            added = await add_ingredients(ingredients)
            for ingredient in added:
                save_shopping_item(ingredient)
            return {"reply": prefix + f"✅ Added ingredients for {name}:\n" + "\n".join(f"• {x}" for x in added), "action": action}

        return {"reply": reply or "I can help manage shopping lists, generate recipes, and plan weekly meals.", "action": "none"}

    except HTTPException:
        raise
    except Exception as exc:
        print(f"HomeFlow error: {type(exc).__name__}: {exc}")
        raise HTTPException(status_code=502, detail="HomeFlow couldn't process your request. Check the Groq API key, model availability, and that the MCP server is running.")
