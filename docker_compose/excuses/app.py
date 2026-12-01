"""
Dramatic Excuse Generator
=========================
A tiny Shiny for Python app that invents an over-the-top excuse for whatever
you did (or did not do). Built as a demo for packaging a Shiny web app into a
Docker container.

Run locally:   shiny run --reload app.py
Run in Docker: see README.md
"""

import hashlib
import os
import random

import redis

from shiny import App, reactive, render, ui

# ---------------------------------------------------------------------------
# The ingredients of a good excuse
# ---------------------------------------------------------------------------

# label shown in the dropdown -> how the apology describes it
SITUATIONS = {
    "Late to work": "I was late this morning",
    "Forgot a birthday": "I forgot your birthday",
    "Skipped the gym": "I didn't make it to the gym",
    "Didn't reply to messages": "I didn't answer your messages for three days",
    "Ate the last slice of pizza": "the last slice of pizza is gone",
    "Didn't do the dishes": "the dishes are still in the sink",
    "Missed the meeting": "I missed the meeting",
}

OPENINGS = [
    "Okay, you are not going to believe this.",
    "Please sit down before you read this.",
    "I can explain everything. Mostly.",
    "First of all, I want you to know I am fine.",
    "You know how sometimes life just happens?",
]

# The default excuses. With a database they are stored in Redis and read from there.
EXCUSES = [
    "Then my phone autocorrected 'help' to 'hello' and nobody came.",
    "On the way back, a street magician made my bus disappear.",
    "I then had to explain all of this to a police horse.",
    "A tourist asked me for directions and we became lifelong friends.",
    "My cat sat on my laptop and accidentally ordered 40 kg of rice.",
    "There was a solar eclipse. Not a real one, but it felt like one.",
    "I got stuck in a revolving door for what felt like a fortnight.",
    "A fortune teller told me not to leave the house, and who am I to argue?",
    "My alarm clock went on strike for better working conditions.",
    "I lost a bet against a toddler and had to honour the terms.",
]

SIGN_OFFS = [
    "It will never happen again (it will probably happen again).",
    "I have learned a lot about myself today.",
    "I'll make it up to you. Pizza on me. Not that pizza.",
    "Please don't tell anyone. Especially not the goose.",
    "Anyway, I think we have all grown from this.",
]

# Colour of the "Make something up!" button (Bootstrap button classes):
#   "btn-dark" = black, "btn-danger" = red, "btn-success" = green, "btn-primary" = blue
BUTTON_COLOUR = "btn-dark"

VERDICTS = [
    # (max drama, verdict, colour theme)
    (2, "Totally believable", "bg-success"),
    (4, "They'll probably buy it", "bg-info"),
    (6, "Raised eyebrows", "bg-warning"),
    (8, "Nobody believes you", "bg-danger"),
    (10, "Legendary. Tell it at parties.", "bg-dark"),
]


def make_excuse(situation: str, name: str, drama: int, attempt: int, excuses: list) -> dict:
    """Build an excuse. Each attempt (button click) gives a new one, but the same
    inputs and attempt number always give the same excuse, so a demo is reproducible."""
    digest = hashlib.sha256(f"{situation}|{name}|{drama}|{attempt}".encode()).hexdigest()
    rng = random.Random(int(digest[:16], 16))

    verdict, theme = next((v, t) for limit, v, t in VERDICTS if drama <= limit)
    believability = max(1, round(100 - drama * 9.5 - rng.randint(0, 5)))

    return {
        "greeting": f"Dear {name.strip() or 'you'},",
        "opening": rng.choice(OPENINGS),
        "apology": SITUATIONS.get(situation, "something went wrong"),
        "excuse": rng.choice(excuses),
        "sign_off": rng.choice(SIGN_OFFS),
        "verdict": verdict,
        "theme": theme,
        "believability": believability,
        "witnesses": 0 if drama < 3 else rng.randint(drama, drama * 3),
    }


# Database: only used when REDIS_HOST is set (e.g. by docker compose).
# On the first start the empty database is filled with the default excuses;
# after that, the app reads its excuses from Redis.
db = redis.Redis(host=os.environ["REDIS_HOST"], decode_responses=True) if "REDIS_HOST" in os.environ else None
if db is not None and not db.exists("excuses"):
    db.sadd("excuses", *EXCUSES)


def load_excuses() -> list:
    """The excuses from the database, or the built-in list if there is no database."""
    return sorted(db.smembers("excuses")) if db is not None else EXCUSES


# ---------------------------------------------------------------------------
# User interface
# ---------------------------------------------------------------------------

app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.input_select("situation", "What did you do?", choices=list(SITUATIONS)),
        ui.input_text("name", "Who is the excuse for?", value="Boss"),
        ui.input_slider("drama", "Drama level", min=0, max=10, value=7),
        ui.input_action_button("go", "Make something up!", class_=BUTTON_COLOUR),
        width=360,
    ),
    ui.layout_columns(
        ui.output_ui("verdict_box"),
        ui.output_ui("believability_box"),
        ui.output_ui("witness_box"),
    ),
    ui.card(
        ui.card_header("Your excuse"),
        ui.output_ui("excuse"),
    ),
    title="Dramatic Excuse Generator",
    fillable=False,
)


# ---------------------------------------------------------------------------
# Server logic
# ---------------------------------------------------------------------------

def server(input, output, session):

    @reactive.calc
    @reactive.event(input.go, ignore_none=False)  # also run once on start-up
    def current_excuse():
        return make_excuse(input.situation(), input.name(), input.drama(), input.go(), load_excuses())

    @render.ui
    def verdict_box():
        e = current_excuse()
        return ui.value_box("Verdict", e["verdict"], theme=e["theme"])

    @render.ui
    def believability_box():
        return ui.value_box("Believability", f"{current_excuse()['believability']} %")

    @render.ui
    def witness_box():
        return ui.value_box("Witnesses you'll need to bribe", f"{current_excuse()['witnesses']}")

    @render.ui
    def excuse():
        e = current_excuse()
        parts = [
            ui.p(ui.em(e["greeting"])),
            ui.p(f"{e['opening']} {e['apology'][0].upper()}{e['apology'][1:]}, and it was not my fault."),
            ui.p(e["excuse"]),
            ui.p(e["sign_off"]),
            ui.p(ui.em("Sincerely sorry (ish)")),
        ]
        return ui.TagList(*parts)


app = App(app_ui, server)
