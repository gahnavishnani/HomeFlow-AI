import { useEffect, useMemo, useRef, useState } from "react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8001";

const SUGGESTIONS = [
  { icon: "cart", text: "Add 2 cartons of milk to my shopping list", category: "shopping" },
  { icon: "list", text: "What do I need to buy?", category: "shopping" },
  { icon: "chef", text: "Give me a recipe for pizza", category: "recipe" },
  { icon: "leaf", text: "Make a shopping list for butter chicken", category: "recipe" },
  { icon: "calendar", text: "Plan dinner for this week", category: "meal" },
  { icon: "sparkles", text: "Remove milk from my list", category: "general" },
];

const FEATURES = [
  {
    icon: "cart",
    title: "Manage Shopping List",
    description: "Add, remove, or view items in your shopping list.",
    prompt: "Add milk to my shopping list",
    tone: "green",
    quote: "“Add milk to my list”",
  },
  {
    icon: "chef",
    title: "Get Recipes",
    description: "Ask for recipes for any dish you want to make.",
    prompt: "Give me a recipe for pasta",
    tone: "orange",
    quote: "“Give me a recipe for pasta”",
  },
  {
    icon: "utensils",
    title: "Plan Meals",
    description: "Tell me what you want to cook and I’ll suggest meals and ingredients.",
    prompt: "Plan dinner for this week",
    tone: "blue",
    quote: "“Plan meals for this week”",
  },
  {
    icon: "sparkles",
    title: "Create Shopping List from a Recipe",
    description: "I can turn any recipe into a shopping list for you.",
    prompt: "Make a shopping list for butter chicken",
    tone: "purple",
    quote: "“Make a shopping list for butter chicken”",
  },
];

const MEAL_TYPES = ["Breakfast", "Lunch", "Dinner"];

function Icon({ name, size = 24, strokeWidth = 1.8 }) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth,
    strokeLinecap: "round",
    strokeLinejoin: "round",
    "aria-hidden": true,
  };

  const paths = {
    home: (
      <>
        <path d="m3 10 9-7 9 7" />
        <path d="M5 9v12h14V9" />
        <path d="M9 21v-7h6v7" />
      </>
    ),
    chat: (
      <>
        <path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8A8.5 8.5 0 0 1 8.7 3.9a8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8z" />
        <path d="M8 12h.01M12 12h.01M16 12h.01" />
      </>
    ),
    cart: (
      <>
        <circle cx="9" cy="21" r="1" />
        <circle cx="20" cy="21" r="1" />
        <path d="M1 1h4l2.7 13.4a2 2 0 0 0 2 1.6h9.7a2 2 0 0 0 2-1.6L23 6H6" />
      </>
    ),
    list: (
      <>
        <path d="M9 6h11M9 12h11M9 18h11" />
        <path d="M4 6h.01M4 12h.01M4 18h.01" />
      </>
    ),
    chef: (
      <>
        <path d="M6 13.5a4.5 4.5 0 1 1 1.2-8.8A5.2 5.2 0 0 1 17 5a4.5 4.5 0 0 1 1 8.8V21H6z" />
        <path d="M6 17h12M10 17v4M14 17v4" />
      </>
    ),
    calendar: (
      <>
        <rect x="3" y="5" width="18" height="16" rx="2" />
        <path d="M16 3v4M8 3v4M3 10h18" />
      </>
    ),
    utensils: (
      <>
        <path d="M7 3v7M4 3v4a3 3 0 0 0 6 0V3M7 10v11M16 3v18M16 3c4 2 4 7 0 9" />
      </>
    ),
    sparkles: (
      <>
        <path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3Z" />
        <path d="m19 14 1.1 2.9L23 18l-2.9 1.1L19 22l-1.1-2.9L15 18l2.9-1.1L19 14ZM5 2l.8 2.2L8 5l-2.2.8L5 8l-.8-2.2L2 5l2.2-.8L5 2Z" />
      </>
    ),
    leaf: (
      <>
        <path d="M20.5 3.5C11 3.5 4 6.5 4 14a6 6 0 0 0 6 6c7.5 0 10.5-7 10.5-16.5Z" />
        <path d="M3 21c3-6 7-9 13-12" />
      </>
    ),
    settings: (
      <>
        <circle cx="12" cy="12" r="3" />
        <path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.6a8 8 0 0 1-1.7 1l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.7-1l-1.7.6-1.4-2.4 1.4-1.1a7 7 0 0 1 0-2l-1.4-1.1 1.4-2.4 1.7.6a8 8 0 0 1 1.7-1l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.7 1l1.7-.6 1.4 2.4-1.4 1.1a7 7 0 0 1 0 2Z" transform="translate(-1 -1) scale(1.08)" />
      </>
    ),
    sun: (
      <>
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4M2 12h2m16 0h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
      </>
    ),
    send: (
      <>
        <path d="m22 2-7 20-4-9-9-4Z" />
        <path d="M22 2 11 13" />
      </>
    ),
    paperclip: (
      <>
        <path d="m21.4 11.1-8.5 8.5a5.5 5.5 0 0 1-7.8-7.8l9.2-9.2a3.7 3.7 0 0 1 5.2 5.2l-9.2 9.2a1.8 1.8 0 0 1-2.6-2.6l8.5-8.5" />
      </>
    ),
  };

  return <svg {...common}>{paths[name] || paths.sparkles}</svg>;
}

/* Date helpers for the weekly meal calendar. */
function getMonday(date) {
  const result = new Date(date);
  result.setHours(12, 0, 0, 0);

  const day = result.getDay();
  result.setDate(result.getDate() + (day === 0 ? -6 : 1 - day));

  return result;
}

function dateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");

  return `${year}-${month}-${day}`;
}

function shiftWeek(dateString, amount) {
  const date = new Date(`${dateString}T12:00:00`);
  date.setDate(date.getDate() + amount * 7);
  return dateKey(date);
}

function formatDate(dateString, options = {}) {
  return new Date(`${dateString}T12:00:00`).toLocaleDateString(
    "en-US",
    options
  );
}

/* Weekly timetable connected to the FastAPI calendar endpoints. */
function MealPlannerCalendar({ onRecipeClick }) {
  const [weekStart, setWeekStart] = useState(() =>
    dateKey(getMonday(new Date()))
  );
  const [plan, setPlan] = useState([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [preference, setPreference] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const days = useMemo(() => {
    const monday = new Date(`${weekStart}T12:00:00`);

    return Array.from({ length: 7 }, (_, index) => {
      const date = new Date(monday);
      date.setDate(monday.getDate() + index);

      return {
        date: dateKey(date),
        day: date.toLocaleDateString("en-US", { weekday: "short" }),
        fullDay: date.toLocaleDateString("en-US", { weekday: "long" }),
        number: date.getDate(),
      };
    });
  }, [weekStart]);

  const weekLabel = `${formatDate(weekStart, {
    month: "long",
    day: "numeric",
  })} – ${formatDate(shiftWeek(weekStart, 1), {
    month: "long",
    day: "numeric",
    year: "numeric",
  })}`;

  async function loadWeek() {
    setLoading(true);
    setError("");
    setNotice("");

    try {
      const response = await fetch(
        `${API_BASE}/calendar/week?week_start_date=${weekStart}`
      );

      if (!response.ok) {
        throw new Error("Could not load the meal calendar.");
      }

      const data = await response.json();
      setPlan(data.plan || []);
    } catch (err) {
      setError(err.message || "Could not load the calendar.");
      setPlan([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadWeek();
    // loadWeek is intentionally called whenever the displayed week changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [weekStart]);

  function findMeal(dayDate, mealType) {
    return plan.find(
      (item) =>
        item.meal_date === dayDate &&
        item.meal_type?.toLowerCase() === mealType.toLowerCase()
    );
  }

  async function generatePlan() {
    if (!preference) {
      setNotice("Choose a dietary preference before creating your weekly plan.");
      return;
    }

    setGenerating(true);
    setNotice("");
    setError("");

    try {
      const response = await fetch(`${API_BASE}/calendar/plan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          week_start: weekStart,
          dietary_preference: preference,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not generate the meal plan.");
      }

      if (data.status === "needs_preference") {
        setNotice(data.reply);
      } else if (data.status === "confirmation_required") {
        setPlan(data.plan || []);
        setNotice(
          "A plan already exists for this week. Your saved plan has been kept unchanged."
        );
      } else {
        setPlan(data.plan || []);
        setNotice("Your weekly meal plan is ready!");
      }
    } catch (err) {
      setError(err.message || "Could not generate the meal plan.");
    } finally {
      setGenerating(false);
    }
  }

  return (
    <section className="calendar-page">
      <div className="calendar-heading">
        <div>
          <p className="calendar-eyebrow">YOUR HOUSEHOLD</p>
          <h1>Weekly Meal Planner</h1>
          <p className="calendar-subtitle">
            Plan your week, one meal at a time.
          </p>
        </div>
      </div>

      <div className="calendar-toolbar">
        <button
          className="calendar-nav-button"
          type="button"
          onClick={() => setWeekStart((current) => shiftWeek(current, -1))}
          aria-label="Previous week"
        >
          ←
        </button>

        <div className="calendar-week-label">{weekLabel}</div>

        <button
          className="calendar-nav-button"
          type="button"
          onClick={() => setWeekStart((current) => shiftWeek(current, 1))}
          aria-label="Next week"
        >
          →
        </button>

        <button
          className="calendar-today-button"
          type="button"
          onClick={() => setWeekStart(dateKey(getMonday(new Date())))}
        >
          This week
        </button>
      </div>

      <div className="calendar-grid-wrap">
        <table className="meal-calendar">
          <thead>
            <tr>
              <th className="meal-type-heading">MEALS</th>

              {days.map((day) => (
                <th key={day.date}>
                  <span className="calendar-day-name">{day.day}</span>
                  <span className="calendar-day-number">{day.number}</span>
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {MEAL_TYPES.map((mealType) => (
              <tr key={mealType}>
                <th className="meal-type-cell" scope="row">
                  {mealType}
                </th>

                {days.map((day) => {
                  const meal = findMeal(day.date, mealType);

                  return (
                    <td key={`${day.date}-${mealType}`}>
                      <button
                        className={`calendar-meal-button ${
                          meal ? "has-meal" : "empty-meal"
                        }`}
                        type="button"
                        disabled={loading}
                        onClick={() => {
                          if (meal) {
                            onRecipeClick(
                              `Give me the recipe for ${meal.meal_name}, planned for ${day.fullDay}, ${day.date}.`
                            );
                          } else {
                            setNotice(
                              `No ${mealType.toLowerCase()} is planned for ${day.fullDay} yet. Generate a plan or ask HomeFlow to suggest one.`
                            );
                          }
                        }}
                        title={
                          meal
                            ? `Get the recipe for ${meal.meal_name}`
                            : `No ${mealType.toLowerCase()} planned`
                        }
                      >
                        {loading ? "…" : meal?.meal_name || "＋ Add meal"}
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {loading && (
        <div className="calendar-status" role="status">
          Loading your saved meal plan…
        </div>
      )}

      {notice && (
        <div className="calendar-status" role="status">
          {notice}
        </div>
      )}

      {error && (
        <div className="calendar-error" role="alert">
          <span>{error}</span>
          <button type="button" onClick={loadWeek}>
            Retry
          </button>
        </div>
      )}

      <div className="calendar-plan-panel">
        <div>
          <h2>{plan.length ? "Your weekly plan" : "Plan your week"}</h2>
          <p>
            {plan.length
              ? "Select a planned meal to ask HomeFlow for its recipe."
              : "Choose your household's food preference to generate a weekly timetable."}
          </p>
        </div>

        <div className="calendar-preferences" aria-label="Dietary preference">
          {[
            ["vegetarian", "Vegetarian"],
            ["non-vegetarian", "Non-vegetarian"],
            ["mixed", "A mix of both"],
          ].map(([value, label]) => (
            <button
              key={value}
              className={`preference-button ${
                preference === value ? "selected" : ""
              }`}
              type="button"
              onClick={() => setPreference(value)}
              aria-pressed={preference === value}
            >
              {label}
            </button>
          ))}
        </div>

        <button
          className="calendar-generate-button"
          type="button"
          onClick={generatePlan}
          disabled={generating || loading}
        >
          {generating
            ? "Creating your plan…"
            : plan.length
              ? "Check / Create Plan"
              : "Generate Weekly Plan"}
        </button>
      </div>
    </section>
  );
}

function ShoppingListPage() {
  const [items, setItems] = useState([]);
  const [newItem, setNewItem] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadItems() {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_BASE}/shopping-list`);
      if (!response.ok) throw new Error(`Could not load shopping list (${response.status}).`);
      const data = await response.json();
      setItems(Array.isArray(data.items) ? data.items : []);
    } catch (err) {
      setError(`${err.message} Make sure the API server is running on port 8001.`);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadItems(); }, []);

  async function addItem(event) {
    event.preventDefault();
    const item = newItem.trim();
    if (!item || busy) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API_BASE}/shopping-list`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ item }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not add item.");
      setItems(Array.isArray(data.items) ? data.items : []);
      setNewItem("");
      setNotice(data.status === "exists" ? "That item is already on your list." : "Item added.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function togglePurchased(item) {
    setError("");
    const next = !item.purchased;
    setItems((current) => current.map((row) => row.id === item.id ? { ...row, purchased: next } : row));
    try {
      const response = await fetch(`${API_BASE}/shopping-list/${item.id}`, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ purchased: next }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not update item.");
      setItems(Array.isArray(data.items) ? data.items : []);
    } catch (err) { setError(err.message); await loadItems(); }
  }

  async function deleteItem(item) {
    setError("");
    try {
      const response = await fetch(`${API_BASE}/shopping-list/${item.id}`, { method: "DELETE" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not remove item.");
      setItems(Array.isArray(data.items) ? data.items : []);
      setNotice(`${item.item} removed.`);
    } catch (err) { setError(err.message); }
  }

  async function generateWeeklyList() {
    setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(`${API_BASE}/shopping-list/generate`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not generate weekly list.");
      setItems(Array.isArray(data.items) ? data.items : []);
      setNotice(data.message || "Weekly shopping list generated.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function clearList() {
    if (!items.length || busy) return;
    setBusy(true); setError(""); setNotice("");
    try {
      // Clear the list through the same chat command so SQLite and MCP are both cleared.
      const response = await fetch(`${API_BASE}/chat`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: "Clear everything from my shopping list" }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not clear shopping list.");
      await loadItems();
      setNotice(data.reply || "Shopping list cleared.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  const remaining = items.filter((item) => !item.purchased).length;
  const card = { background: "var(--card, #fff)", border: "1px solid var(--border, #e6e8df)", borderRadius: 18, padding: 20 };
  const button = { border: 0, borderRadius: 12, padding: "11px 15px", fontWeight: 650, cursor: "pointer" };

  return (
    <section style={{ maxWidth: 900, margin: "0 auto", padding: "12px 0 36px", color: "var(--text, #27352b)" }}>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 16, justifyContent: "space-between", alignItems: "center", marginBottom: 22 }}>
        <div><p style={{ margin: "0 0 6px", color: "#72916d", fontWeight: 700, letterSpacing: 1 }}>YOUR HOUSEHOLD</p><h1 style={{ margin: 0, fontSize: 32 }}>Shopping List 🛒</h1><p style={{ margin: "8px 0 0", opacity: .75 }}>Tick off items as you shop. Your list is saved automatically.</p></div>
        <div style={{ ...card, padding: "12px 18px", minWidth: 110 }}><strong style={{ fontSize: 25 }}>{remaining}</strong><div style={{ fontSize: 13, opacity: .7 }}>left to buy</div></div>
      </div>
      <form onSubmit={addItem} style={{ ...card, display: "flex", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
        <input value={newItem} onChange={(e) => setNewItem(e.target.value)} placeholder="Add an item, e.g. oat milk" aria-label="New shopping item" style={{ flex: "1 1 220px", minWidth: 0, border: "1px solid #d9dfd4", borderRadius: 12, padding: "12px 14px", font: "inherit" }} />
        <button type="submit" disabled={!newItem.trim() || busy} style={{ ...button, background: "#527b54", color: "white", opacity: busy ? .6 : 1 }}>+ Add item</button>
        <button type="button" disabled={busy} onClick={generateWeeklyList} style={{ ...button, background: "#edf3e9", color: "#355b39" }}>{busy ? "Working…" : "Generate from this week’s meals"}</button>
      </form>
      {(error || notice) && <div role="status" style={{ ...card, marginBottom: 14, padding: "12px 16px", color: error ? "#a12b2b" : "#355b39" }}>{error || notice}</div>}
      <div style={card}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, marginBottom: 14 }}><h2 style={{ margin: 0, fontSize: 20 }}>Items <span style={{ opacity: .6, fontSize: 15 }}>({items.length})</span></h2><div style={{ display: "flex", gap: 8 }}><button type="button" onClick={loadItems} style={{ ...button, background: "#f1f3ef", color: "#3c4c3d" }}>Refresh</button><button type="button" onClick={clearList} disabled={!items.length || busy} style={{ ...button, background: "#fff0ed", color: "#a43e32" }}>Clear all</button></div></div>
        {loading ? <p>Loading your shopping list…</p> : items.length === 0 ? <div style={{ textAlign: "center", padding: "38px 12px" }}><div style={{ fontSize: 38 }}>🧺</div><h3 style={{ marginBottom: 6 }}>Your list is empty</h3><p style={{ opacity: .7, margin: 0 }}>Add an item or generate a list from your weekly meals.</p></div> : <div style={{ display: "grid", gap: 2 }}>{items.map((item) => <div key={item.id} style={{ display: "flex", alignItems: "center", gap: 12, padding: "12px 4px", borderBottom: "1px solid var(--border, #edf0e9)" }}><input type="checkbox" checked={Boolean(item.purchased)} onChange={() => togglePurchased(item)} aria-label={`Mark ${item.item} as ${item.purchased ? "not purchased" : "purchased"}`} style={{ width: 20, height: 20, accentColor: "#527b54", cursor: "pointer", flexShrink: 0 }} /><span style={{ flex: 1, textDecoration: item.purchased ? "line-through" : "none", opacity: item.purchased ? .55 : 1 }}>{item.item}</span><button type="button" onClick={() => deleteItem(item)} aria-label={`Remove ${item.item}`} title="Remove item" style={{ border: 0, background: "transparent", color: "#a43e32", fontSize: 21, cursor: "pointer", padding: "2px 8px" }}>×</button></div>)}</div>}
      </div>
    </section>
  );
}

function App() {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState(() => {
    try {
      const saved = localStorage.getItem("homeflow_chat_messages_v1");
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });
  const [loading, setLoading] = useState(false);
  const [activeNav, setActiveNav] = useState("Chat");
  const [darkMode, setDarkMode] = useState(false);
  const [showChat, setShowChat] = useState(false);
  const [showCalendar, setShowCalendar] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (showChat) {
      messagesEndRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "end",
      });
    }
  }, [messages, loading, showChat]);

  async function sendMessage(e, overrideText) {
    e?.preventDefault();

    const userMessage = (overrideText ?? message).trim();

    if (!userMessage || loading) return;

    setShowCalendar(false);
    setShowChat(true);
    setActiveNav("Chat");
    setMessages((prev) => [...prev, { role: "user", text: userMessage }]);
    setMessage("");
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMessage, history: messages.slice(-12).map(({ role, text }) => ({ role, text })) }),
      });

      if (!response.ok) {
        let detail = "";

        try {
          detail = (await response.json()).detail || "";
        } catch {
          // The response may not contain a JSON body.
        }

        throw new Error(detail || `Request failed: ${response.status}`);
      }

      const data = await response.json();

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: data.reply || "I couldn't generate a response. Please try again.",
        },
      ]);
    } catch (error) {
      console.error("HomeFlow API error:", error);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: "I couldn't connect to HomeFlow right now. Please check that the MCP server on port 8000 and API server on port 8001 are running, then try again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function choosePrompt(text) {
    setShowCalendar(false);
    setMessage(text);
    setShowChat(true);
    setActiveNav("Chat");

    requestAnimationFrame(() => {
      document.querySelector(".composer-input")?.focus();
    });
  }

  function navigate(label) {
    setActiveNav(label);

    if (label === "Meal Planner") {
      setShowCalendar(true);
      setShowChat(false);
    } else if (label === "Shopping List") {
      setShowCalendar(false);
      setShowChat(false);
    } else if (label === "Recipes") {
      choosePrompt("Give me a recipe for pasta");
    } else if (label === "Chat") {
      setShowCalendar(false);
      setShowChat(messages.length > 0);
    } else if (label === "Settings") {
      setShowCalendar(false);
      setShowChat(false);
    }
  }

  function goHome() {
    setShowCalendar(false);
    setShowChat(false);
    setActiveNav("Chat");
  }

  return (
    <div className={`app-shell ${darkMode ? "dark-mode" : ""}`}>
      <aside className="sidebar">
        <button
          className="brand"
          type="button"
          onClick={goHome}
          aria-label="HomeFlow AI home"
        >
          <span className="brand-mark">
            <Icon name="home" size={35} strokeWidth={2.1} />
          </span>
          <span className="brand-copy">
            <strong>HomeFlow AI</strong>
            <small>Your Household Assistant</small>
          </span>
        </button>

        <nav className="side-nav" aria-label="Main navigation">
          {[
            ["Chat", "chat"],
            ["Shopping List", "cart"],
            ["Recipes", "chef"],
            ["Meal Planner", "calendar"],
            ["Settings", "settings"],
          ].map(([label, icon]) => (
            <button
              key={label}
              className={`nav-item ${activeNav === label ? "active" : ""}`}
              onClick={() => navigate(label)}
              type="button"
            >
              <Icon name={icon} size={24} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-note">
          <div className="plant-art" aria-hidden="true">
            <span className="plant-leaf leaf-one" />
            <span className="plant-leaf leaf-two" />
            <span className="plant-leaf leaf-three" />
            <span className="plant-leaf leaf-four" />
            <span className="plant-stem" />
            <span className="plant-pot" />
          </div>

          <div className="sidebar-note-copy">
            <h3>A smarter, happier home starts here.</h3>
            <p>
              Plan meals, manage your shopping list, and get household help —
              all in one place.
            </p>
          </div>
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div className="mobile-brand">
            <Icon name="home" size={24} />
            <strong>HomeFlow AI</strong>
          </div>

          <div className="topbar-actions">
            {!showChat && (
              <button
                className="icon-button theme-toggle"
                type="button"
                onClick={() => setDarkMode((value) => !value)}
                aria-label="Toggle dark mode"
              >
                <Icon name="sun" size={23} />
              </button>
            )}
          </div>
        </header>

        <div className="page-content">
          {activeNav === "Shopping List" ? (
            <ShoppingListPage />
          ) : showCalendar ? (
            <MealPlannerCalendar
              onRecipeClick={(prompt) => sendMessage(null, prompt)}
            />
          ) : !showChat ? (
            <>
              <section className="hero-banner">
                <div
                  className="hero-kitchen hero-kitchen-left"
                  aria-hidden="true"
                >
                  <span className="kitchen-leaf" />
                  <span className="cutting-board" />
                  <span className="fruit fruit-one" />
                  <span className="fruit fruit-two" />
                  <span className="fruit fruit-three" />
                </div>

                <div
                  className="hero-kitchen hero-kitchen-right"
                  aria-hidden="true"
                >
                  <span className="counter-jar jar-one" />
                  <span className="counter-jar jar-two" />
                  <span className="kitchen-sprig" />
                </div>

                <div className="hero-content">
                  <h1>
                    Hi! I’m HomeFlow AI{" "}
                    <span className="hero-house">🏠</span>
                    <span className="hero-sparkle">✦</span>
                  </h1>
                  <p>
                    Your friendly household assistant. I can help you with
                    shopping lists,
                    <br className="desktop-break" /> recipes, meal planning,
                    and more.
                  </p>
                </div>
              </section>

              <section className="feature-grid" aria-label="HomeFlow features">
                {FEATURES.map((feature) => (
                  <button
                    className="feature-card"
                    key={feature.title}
                    type="button"
                    onClick={() => choosePrompt(feature.prompt)}
                  >
                    <span className={`feature-icon ${feature.tone}`}>
                      <Icon
                        name={feature.icon}
                        size={30}
                        strokeWidth={1.9}
                      />
                    </span>
                    <h2>{feature.title}</h2>
                    <p>{feature.description}</p>
                    <span className="feature-quote">{feature.quote}</span>
                  </button>
                ))}
              </section>

              <section className="suggestion-section">
                <h2>Try asking me...</h2>

                <div className="suggestion-grid">
                  {SUGGESTIONS.map((item) => (
                    <button
                      className="suggestion-pill"
                      key={item.text}
                      type="button"
                      onClick={() => choosePrompt(item.text)}
                    >
                      <span className={`suggestion-icon ${item.category}`}>
                        <Icon name={item.icon} size={23} />
                      </span>
                      <span>{item.text}</span>
                    </button>
                  ))}
                </div>
              </section>
            </>
          ) : (
            <section className="chat-view">
              <div className="chat-view-heading">
                <span className="chat-heading-icon">
                  <Icon name="home" size={24} />
                </span>

                <div>
                  <h1>Your home, in harmony.</h1>
                  <p>What can I help you with today?</p>
                </div>

                <div className="chat-heading-actions">
                  <button
                    className="back-home"
                    onClick={() => {
                      setMessages([]);
                      setMessage("");
                      setShowChat(false);
                      setShowCalendar(false);
                      setActiveNav("Chat");
                    }}
                    type="button"
                    title="Start a new conversation"
                  >
                    New chat
                  </button>
                  <button className="back-home" onClick={goHome} type="button">Home</button>
                </div>
              </div>

              <div className="messages" aria-live="polite">
                {messages.map((item, index) => (
                  <div
                    className={`message-row ${item.role}`}
                    key={`${index}-${item.role}`}
                  >
                    {item.role === "assistant" && (
                      <div className="message-avatar">
                        <Icon name="sparkles" size={17} />
                      </div>
                    )}

                    <div className="message-bubble">{item.text}</div>
                  </div>
                ))}

                {loading && (
                  <div className="message-row assistant">
                    <div className="message-avatar">
                      <Icon name="sparkles" size={17} />
                    </div>
                    <div className="message-bubble typing">
                      <span />
                      <span />
                      <span />
                    </div>
                  </div>
                )}

                <div ref={messagesEndRef} />
              </div>
            </section>
          )}

          {!showCalendar && activeNav !== "Shopping List" && activeNav !== "Settings" && (
            <section
              className={`composer-wrap ${showChat ? "composer-chat" : ""}`}
            >
              <form className="composer" onSubmit={sendMessage}>
                <input
                  className="composer-input"
                  value={message}
                  onChange={(event) => setMessage(event.target.value)}
                  placeholder="Ask me anything about your home, meals, or shopping list..."
                  aria-label="Message HomeFlow AI"
                  disabled={loading}
                />

                <div className="composer-bottom">
                  <div className="composer-tags">
                    <button
                      type="button"
                      className="composer-tag"
                      onClick={() => choosePrompt("Show my shopping list")}
                    >
                      <Icon name="cart" size={18} />
                      Shopping List
                    </button>

                    <button
                      type="button"
                      className="composer-tag"
                      onClick={() => choosePrompt("Give me a recipe for pasta")}
                    >
                      <Icon name="chef" size={18} />
                      Recipe
                    </button>

                    <button
                      type="button"
                      className="composer-tag"
                      onClick={() => navigate("Meal Planner")}
                    >
                      <Icon name="calendar" size={18} />
                      Meal Plan
                    </button>

                    <button
                      type="button"
                      className="composer-tag"
                      onClick={() =>
                        document.querySelector(".composer-input")?.focus()
                      }
                    >
                      <Icon name="sparkles" size={18} />
                      General
                    </button>
                  </div>

                  <div className="composer-actions">
                    <button
                      type="button"
                      className="attach-button"
                      aria-label="Attachment (coming soon)"
                      title="Attachments coming soon"
                    >
                      <Icon name="paperclip" size={22} />
                    </button>

                    <button
                      type="submit"
                      className="send-button"
                      disabled={loading || !message.trim()}
                      aria-label="Send message"
                    >
                      <Icon name="send" size={23} />
                    </button>
                  </div>
                </div>
              </form>

              {showChat && (
                <p className="chat-footnote">
                  HomeFlow AI · A simulated Alexa+ experience
                </p>
              )}
            </section>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
