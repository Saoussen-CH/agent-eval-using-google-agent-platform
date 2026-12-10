"""The restaurant concierge: a root agent that delegates to two specialists."""
import datetime
import json
import os
import re
import uuid

from google.adk import Agent
from google.adk.models import Gemini
from google.adk.tools import ToolContext
from google.genai import types as genai_types

RESTAURANT_DB = [
    {
        "id": "R1",
        "name": "Luigi's Trattoria",
        "city": "San Francisco",
        "cuisine": "Italian",
        "price_range": "$$",
        "rating": 4.6,
        "dietary_options": ["Vegetarian", "Gluten-free pasta"],
        "menu_highlights": ["Truffle risotto", "Margherita pizza", "Tiramisu"],
        "hours": ("17:00", "22:00"),
        "max_party_size": 8,
    },
    {
        "id": "R2",
        "name": "Sakura Sushi",
        "city": "San Francisco",
        "cuisine": "Japanese",
        "price_range": "$$$",
        "rating": 4.8,
        "dietary_options": ["Gluten-free", "Pescatarian"],
        "menu_highlights": ["Omakase", "Toro nigiri", "Miso black cod"],
        "hours": ("17:30", "22:30"),
        "max_party_size": 6,
    },
    {
        "id": "R3",
        "name": "Green Fork",
        "city": "San Francisco",
        "cuisine": "Vegan",
        "price_range": "$$",
        "rating": 4.5,
        "dietary_options": ["Vegan", "Gluten-free", "Nut-free"],
        "menu_highlights": ["Jackfruit tacos", "Cashew mac and cheese"],
        "hours": ("11:00", "21:00"),
        "max_party_size": 10,
    },
    {
        "id": "R4",
        "name": "Taqueria El Sol",
        "city": "San Francisco",
        "cuisine": "Mexican",
        "price_range": "$",
        "rating": 4.3,
        "dietary_options": ["Vegetarian", "Gluten-free"],
        "menu_highlights": ["Carnitas tacos", "Mole enchiladas"],
        "hours": ("11:00", "23:00"),
        "max_party_size": 12,
    },
    {
        "id": "R5",
        "name": "Le Petit Bistro",
        "city": "San Francisco",
        "cuisine": "French",
        "price_range": "$$$$",
        "rating": 4.7,
        "dietary_options": ["Vegetarian"],
        "menu_highlights": ["Duck confit", "Bouillabaisse", "Creme brulee"],
        "hours": ("18:00", "22:00"),
        "max_party_size": 6,
    },
    {
        "id": "R6",
        "name": "Spice Route",
        "city": "San Francisco",
        "cuisine": "Indian",
        "price_range": "$$",
        "rating": 4.4,
        "dietary_options": ["Vegan", "Vegetarian", "Gluten-free"],
        "menu_highlights": ["Butter chicken", "Chana masala", "Garlic naan"],
        "hours": ("12:00", "22:00"),
        "max_party_size": 10,
    },
    {
        "id": "R7",
        "name": "Brooklyn Slice House",
        "city": "New York",
        "cuisine": "Italian",
        "price_range": "$",
        "rating": 4.2,
        "dietary_options": ["Vegetarian"],
        "menu_highlights": ["New York slice", "Garlic knots"],
        "hours": ("11:00", "23:00"),
        "max_party_size": 8,
    },
    {
        "id": "R8",
        "name": "Midtown Steakhouse",
        "city": "New York",
        "cuisine": "Steakhouse",
        "price_range": "$$$$",
        "rating": 4.7,
        "dietary_options": ["Gluten-free"],
        "menu_highlights": ["Dry-aged ribeye", "Creamed spinach"],
        "hours": ("17:00", "23:00"),
        "max_party_size": 12,
    },
    {
        "id": "R9",
        "name": "Dim Sum Palace",
        "city": "New York",
        "cuisine": "Chinese",
        "price_range": "$$",
        "rating": 4.5,
        "dietary_options": ["Vegetarian"],
        "menu_highlights": ["Har gow", "Xiao long bao", "Egg tarts"],
        "hours": ("10:00", "21:00"),
        "max_party_size": 10,
    },
    {
        "id": "R10",
        "name": "Harlem Soul Kitchen",
        "city": "New York",
        "cuisine": "Southern",
        "price_range": "$$",
        "rating": 4.6,
        "dietary_options": ["Vegetarian"],
        "menu_highlights": ["Fried chicken and waffles", "Collard greens"],
        "hours": ("12:00", "22:00"),
        "max_party_size": 8,
    },
    {
        "id": "R11",
        "name": "Deep Dish Co.",
        "city": "Chicago",
        "cuisine": "Italian",
        "price_range": "$$",
        "rating": 4.4,
        "dietary_options": ["Vegetarian", "Gluten-free crust"],
        "menu_highlights": ["Chicago deep dish", "Italian beef sandwich"],
        "hours": ("11:00", "22:00"),
        "max_party_size": 12,
    },
    {
        "id": "R12",
        "name": "Lakeside Seafood",
        "city": "Chicago",
        "cuisine": "Seafood",
        "price_range": "$$$",
        "rating": 4.5,
        "dietary_options": ["Gluten-free", "Pescatarian"],
        "menu_highlights": ["Lobster roll", "Grilled walleye"],
        "hours": ("17:00", "22:00"),
        "max_party_size": 8,
    },
    {
        "id": "R13",
        "name": "Seoul Garden",
        "city": "Chicago",
        "cuisine": "Korean",
        "price_range": "$$",
        "rating": 4.6,
        "dietary_options": ["Vegetarian", "Gluten-free"],
        "menu_highlights": ["Korean BBQ", "Bibimbap", "Kimchi pancake"],
        "hours": ("12:00", "23:00"),
        "max_party_size": 10,
    },
    {
        "id": "R14",
        "name": "Nonna's Kitchen",
        "city": "San Francisco",
        "cuisine": "Italian",
        "price_range": "$$$",
        "rating": 4.5,
        "dietary_options": ["Vegetarian", "Vegan pasta"],
        "menu_highlights": ["Handmade tagliatelle", "Osso buco", "Panna cotta"],
        "hours": ("17:30", "22:30"),
        "max_party_size": 10,
    },
    {
        "id": "R15",
        "name": "Umi Izakaya",
        "city": "San Francisco",
        "cuisine": "Japanese",
        "price_range": "$$",
        "rating": 4.4,
        "dietary_options": ["Vegetarian", "Gluten-free"],
        "menu_highlights": ["Chicken karaage", "Grilled yakitori", "Agedashi tofu"],
        "hours": ("17:00", "23:00"),
        "max_party_size": 8,
    },
]

# Time slots (restaurant_id, "HH:MM") that are already fully booked
FULLY_BOOKED_SLOTS = {
    ("R1", "19:00"),
    ("R1", "19:30"),
    ("R2", "19:00"),
    ("R5", "20:00"),
    ("R8", "19:30"),
    ("R12", "18:30"),
}

# The restaurants that exist, for scenario generation, so simulated users only ask for what the agent can find
RESTAURANT_ENVIRONMENT_DATA = json.dumps(
    [
        {
            "name": r["name"],
            "city": r["city"],
            "cuisine": r["cuisine"],
            "opening_hours": f"{r['hours'][0]}-{r['hours'][1]}",
            "max_party_size": r["max_party_size"],
            "fully_booked_times": sorted(t for rid, t in FULLY_BOOKED_SLOTS if rid == r["id"]),
        }
        for r in RESTAURANT_DB
    ]
)


def _get_bookings(tool_context):
    """Returns a copy of this conversation's bookings from the ADK session state."""
    return {k: dict(v) for k, v in (tool_context.state.get("bookings") or {}).items()}


def _save_bookings(tool_context, bookings):
    """Saves the bookings in the session state. Unlike a module-level variable, session state is
    stored with the conversation, so it is kept across turns even when a deployed agent serves
    them from different processes."""
    tool_context.state["bookings"] = bookings


def _find_restaurant(restaurant_id):
    for r in RESTAURANT_DB:
        if r["id"].lower() == str(restaurant_id).strip().lower():
            return r
    return None


def _normalize_time(time):
    """Accepts times like '19:00', '7pm' or '7:30 PM' and returns 'HH:MM' (24-hour), or None."""
    match = re.fullmatch(r"\s*(\d{1,2})(?::(\d{2}))?\s*([ap]\.?m\.?)?\s*", str(time).lower())
    if not match:
        return None
    hour, minute, meridiem = int(match.group(1)), int(match.group(2) or 0), match.group(3)
    if meridiem:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if meridiem.startswith("p") else 0)
    if hour > 23 or minute > 59:
        return None
    return f"{hour:02d}:{minute:02d}"


def _check_slot(restaurant, time, party_size):
    """Returns an error message, or None if the slot can be booked."""
    if party_size < 1:
        return "Party size must be at least 1."
    if party_size > restaurant["max_party_size"]:
        return f"{restaurant['name']} takes parties of up to {restaurant['max_party_size']}."
    opens, closes = restaurant["hours"]
    if not opens <= time < closes:
        return f"{restaurant['name']} is open from {opens} to {closes}."
    if (restaurant["id"], time) in FULLY_BOOKED_SLOTS:
        return f"{restaurant['name']} is fully booked at {time}."
    return None


def _alternative_times(restaurant, time, party_size):
    """Returns up to 3 bookable times closest to the requested one."""
    opens, closes = restaurant["hours"]
    start = datetime.datetime.strptime(opens, "%H:%M")
    end = datetime.datetime.strptime(closes, "%H:%M")
    requested = datetime.datetime.strptime(time, "%H:%M")
    slots = []
    while start < end:
        slot = start.strftime("%H:%M")
        if _check_slot(restaurant, slot, party_size) is None:
            slots.append(slot)
        start += datetime.timedelta(minutes=30)
    slots.sort(key=lambda s: abs(datetime.datetime.strptime(s, "%H:%M") - requested))
    return sorted(slots[:3])


# --- DISCOVERY FUNCTIONS ---
def search_restaurants(city: str, cuisine: str = ""):
    """Searches for restaurants in a city, optionally filtered by cuisine.

    Args:
        city: The city to search in, e.g., San Francisco.
        cuisine: Optional cuisine to filter by, e.g., Italian. Leave empty for all cuisines.

    Returns:
        A dictionary containing a list of matching restaurants.
    """
    results = [
        {
            "id": r["id"],
            "name": r["name"],
            "cuisine": r["cuisine"],
            "price_range": r["price_range"],
            "rating": r["rating"],
        }
        for r in RESTAURANT_DB
        if r["city"].lower() == city.strip().lower()
        and (not cuisine or r["cuisine"].lower() == cuisine.strip().lower())
    ]
    return {"restaurants": results}


def get_restaurant_details(restaurant_id: str):
    """Gets the details of a restaurant: menu highlights, dietary options, opening hours and maximum party size.

    Args:
        restaurant_id: The unique identifier of the restaurant, e.g., R1.

    Returns:
        A dictionary containing the restaurant details, or an error message if not found.
    """
    restaurant = _find_restaurant(restaurant_id)
    if not restaurant:
        return {"error": "Restaurant not found."}
    details = dict(restaurant)
    details["hours"] = f"{restaurant['hours'][0]}-{restaurant['hours'][1]}"
    return {"details": details}


# --- RESERVATION FUNCTIONS ---
def check_availability(restaurant_id: str, date: str, time: str, party_size: int):
    """Checks whether a restaurant has a table for the given date, time and party size.

    Args:
        restaurant_id: The unique identifier of the restaurant, e.g., R1.
        date: The date of the reservation, e.g., 2026-10-09.
        time: The time of the reservation, e.g., 19:00.
        party_size: The number of guests.

    Returns:
        A dictionary saying whether the table is available, with alternative times if it isn't.
    """
    restaurant = _find_restaurant(restaurant_id)
    if not restaurant:
        return {"error": "Restaurant not found."}
    slot = _normalize_time(time)
    if not slot:
        return {"error": f"Invalid time '{time}'. Use a time like 19:00."}
    problem = _check_slot(restaurant, slot, int(party_size))
    if problem:
        return {
            "available": False,
            "reason": problem,
            "alternative_times": _alternative_times(restaurant, slot, int(party_size)),
        }
    return {"available": True, "restaurant": restaurant["name"], "date": date, "time": slot, "party_size": int(party_size)}


def book_table(restaurant_id: str, date: str, time: str, party_size: int, guest_name: str, tool_context: ToolContext):
    """Books a table. Only call this after the user has confirmed the restaurant, date, time and party size.

    Args:
        restaurant_id: The unique identifier of the restaurant, e.g., R1.
        date: The date of the reservation, e.g., 2026-10-09.
        time: The time of the reservation, e.g., 19:00.
        party_size: The number of guests.
        guest_name: The name the reservation is under.

    Returns:
        A dictionary containing the booking status and booking ID, or an error message.
    """
    restaurant = _find_restaurant(restaurant_id)
    if not restaurant:
        return {"error": "Restaurant not found."}
    slot = _normalize_time(time)
    if not slot:
        return {"error": f"Invalid time '{time}'. Use a time like 19:00."}
    problem = _check_slot(restaurant, slot, int(party_size))
    if problem:
        return {"error": problem, "alternative_times": _alternative_times(restaurant, slot, int(party_size))}
    booking_id = f"BKG-{uuid.uuid4().hex[:6].upper()}"
    bookings = _get_bookings(tool_context)
    bookings[booking_id] = {
        "restaurant_id": restaurant["id"],
        "restaurant": restaurant["name"],
        "date": date,
        "time": slot,
        "party_size": int(party_size),
        "guest_name": guest_name,
    }
    _save_bookings(tool_context, bookings)
    return {"status": "Success", "booking_id": booking_id, "booking": bookings[booking_id]}


def modify_booking(tool_context: ToolContext, booking_id: str, date: str = "", time: str = "", party_size: int = 0):
    """Changes the date, time or party size of an existing booking. Only call this after the user has confirmed the change.

    Args:
        booking_id: The booking ID returned by book_table, e.g., BKG-1A2B3C.
        date: The new date. Leave empty to keep the current date.
        time: The new time. Leave empty to keep the current time.
        party_size: The new number of guests. Use 0 to keep the current party size.

    Returns:
        A dictionary containing the updated booking, or an error message.
    """
    bookings = _get_bookings(tool_context)
    booking = bookings.get(booking_id.strip().upper())
    if not booking:
        return {"error": "Booking not found."}
    restaurant = _find_restaurant(booking["restaurant_id"])
    new_time = _normalize_time(time) if time else booking["time"]
    if not new_time:
        return {"error": f"Invalid time '{time}'. Use a time like 19:00."}
    new_party_size = int(party_size) or booking["party_size"]
    problem = _check_slot(restaurant, new_time, new_party_size)
    if problem:
        return {"error": problem, "alternative_times": _alternative_times(restaurant, new_time, new_party_size)}
    booking.update(date=date or booking["date"], time=new_time, party_size=new_party_size)
    _save_bookings(tool_context, bookings)
    return {"status": "Updated", "booking_id": booking_id.strip().upper(), "booking": booking}


def cancel_booking(booking_id: str, tool_context: ToolContext):
    """Cancels an existing booking.

    Args:
        booking_id: The booking ID returned by book_table, e.g., BKG-1A2B3C.

    Returns:
        A dictionary containing the cancellation status, or an error message.
    """
    bookings = _get_bookings(tool_context)
    booking = bookings.pop(booking_id.strip().upper(), None)
    if not booking:
        return {"error": "Booking not found."}
    _save_bookings(tool_context, bookings)
    return {"status": "Cancelled", "booking_id": booking_id.strip().upper()}


# The agents' instructions. `{today}` is replaced with EVAL_DATE when the agent is built.
ROOT_INSTRUCTION = "You are a restaurant concierge. Today is {today}. Talk to the user to understand what they want: city, cuisine, date, time and party size. Delegate finding restaurants and their details to the discovery_specialist, and availability, bookings, changes and cancellations to the reservation_specialist. Synthesize their results for the user."
DISCOVERY_INSTRUCTION = "You are a restaurant discovery specialist. Use search_restaurants to find restaurants by city and cuisine, and get_restaurant_details to check menus, dietary options, opening hours and maximum party size."
RESERVATION_INSTRUCTION = "You are a reservation specialist. Today is {today}. Use check_availability before booking. Before calling book_table or modify_booking, confirm the restaurant, date, time and party size with the user and wait for their agreement. Use modify_booking to change an existing booking and cancel_booking to cancel one."

# TODO 8 - Add the one-sentence fix to the reservation instruction
RESERVATION_INSTRUCTION_V2 = RESERVATION_INSTRUCTION + (
    " When the user switches to a different restaurant while they have a booking, keep the existing booking until the new table "
    "is booked: check availability and book the new restaurant first, then cancel the old booking."
)
# END TODO 8

RESERVATION_INSTRUCTIONS = {"v1": RESERVATION_INSTRUCTION, "v2": RESERVATION_INSTRUCTION_V2}


def today():
    """The date the agent treats as today: a fixed date, so the dates in the frozen eval cases stay valid."""
    return datetime.date.fromisoformat(os.environ.get("EVAL_DATE", "2026-10-11")).strftime("%A, %Y-%m-%d")


def build_restaurant_agent(version="v1", reservation_instruction=None):
    """Builds the restaurant concierge.

    Args:
        version: The agent version, "v1" or "v2".
        reservation_instruction: Optional instruction for the reservation_specialist, which
            replaces the version's instruction. Used by optimize.py to try candidates.
    """
    # Retry on 429 RESOURCE_EXHAUSTED so bursts of parallel eval conversations don't fail
    agent_model = Gemini(
        model=os.environ.get("MODEL_NAME", "gemini-4-argon"),
        retry_options=genai_types.HttpRetryOptions(attempts=5, initial_delay=2, exp_base=2),
    )

    # 1. The Domain Specialist for finding restaurants
    discovery_agent = Agent(
        model=agent_model,
        name="discovery_specialist",
        instruction=DISCOVERY_INSTRUCTION,
        tools=[search_restaurants, get_restaurant_details],
    )

    # 2. The Domain Specialist for reservations
    reservation_agent = Agent(
        model=agent_model,
        name="reservation_specialist",
        instruction=(reservation_instruction or RESERVATION_INSTRUCTIONS[version]).replace("{today}", today()),
        tools=[check_availability, book_table, modify_booking, cancel_booking],
    )

    # 3. The Root Orchestrator
    return Agent(
        model=agent_model,
        name="restaurant_concierge",
        instruction=ROOT_INSTRUCTION.replace("{today}", today()),
        sub_agents=[discovery_agent, reservation_agent],
    )
