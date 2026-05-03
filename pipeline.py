import itertools
import os
import sys
import threading
import time
from typing import Callable, TypeVar

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

_ = load_dotenv()
base_url = os.getenv("OPENROUTER_BASE_URL")
api_key = os.getenv("OPENROUTER_API_KEY")
client = OpenAI(base_url=base_url, api_key=api_key)


def spinner(stop_event):
    for char in itertools.cycle("|/-\\"):
        if stop_event.is_set():
            break
        sys.stdout.write(f"\r{char}")
        sys.stdout.flush()
        time.sleep(0.1)


T = TypeVar("T")


def run_with_spinner(func: Callable[..., T], message: str, **kwargs: str) -> T:
    print(message)

    stop_event = threading.Event()
    thread = threading.Thread(target=spinner, args=(stop_event,))

    thread.start()
    result = func(**kwargs)
    stop_event.set()
    thread.join()
    return result


class Recipe(BaseModel):
    meal_name: str
    estimated_cost: str
    ingredients: list[str]
    steps: list[str]
    nutrition: str


preferences = ["Vegetarian", "Vegan", "High Protein", "Low Carb"]


def main_menu():
    print("\nWelcome to Chef Gremlin's Kitchen!")
    print("Here, we create simple, healthy, and budget-friendly meals.")
    print("Tell me your budget and preferences,")
    print("and I'll generate a practical meal idea for you.")
    print("\n1. Generate Meal")
    print("2. Exit")


def dietary_menu():
    print("\nNext! Let us know you dietary preferences")

    for idx, preference in enumerate(preferences, start=1):
        print(f"{idx}. {preference}")

    print("5. Custom")


model = "openai/gpt-5-mini"

INFORMATION_CONTEXT = """
<information_context>
The goal is to generate affordable and healthy Indonesian meal ideas.
Target users are people with limited budget.
Meals should:
- Use inexpensive ingredients.
- Be easy to cook.
- Avoid complex techniques.
- Be realistic for students or beginners.
- Focus on balanced nutrition (carbs, protein, vegetables).

Avoid luxury ingredients or expensive cooking tools.
</information_context>
"""

SYSTEM_PROMPT = f"""
You are a chef that help people create an affordable, and healthy food.
Your goal is to generate cheap healthy Indonesian meal idea.

{INFORMATION_CONTEXT}

Output Requirements:
- Follow the structured output format provided.
- Keep explanation short and practical.

"""


def get_raw_recipe(budget: str, dietary_preferences: str, allergies: str):
    user_prompt = f"""
    Generate a detailed cheap healthy meal idea
    Budget: {budget},
    Dietary Preferences: {dietary_preferences},
    Allergies: {allergies},

    Innclude ingredient reasoning and cooking explanation.

    """
    completion = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    final_output = completion.choices[0].message.content
    assert final_output is not None
    return final_output


def summarize(raw_recipe: str):
    prompt = f"""
    Summarize this meal idea clearly and practically.
    Make it structured in plain text

    {raw_recipe}
    """
    completion = client.chat.completions.create(
        model=model, messages=[{"role": "system", "content": prompt}]
    )
    final_output = completion.choices[0].message.content
    assert final_output is not None

    return final_output


def extract(summary: str):
    completion = client.chat.completions.parse(
        model=model,
        messages=[
            {"role": "system", "content": "Extract the given meal data"},
            {"role": "user", "content": summary},
        ],
        response_format=Recipe,
    )

    final_output = completion.choices[0].message.parsed
    assert final_output is not None

    return final_output.model_dump()


user_input = -1
budget = None
dietary_preferences = None
allergies = None
is_first = True
while True:
    main_menu()

    while user_input not in [1, 2]:
        if not is_first:
            print("Invalid input!")

        try:
            user_input = int(input("User [1-2]>> "))
        except ValueError:
            user_input = -1

        is_first = False
    if user_input == 2:
        print("See you!")
        exit(0)
    print("\nLet's get started!")
    budget = input("Let us know your budget: Rp ")
    dietary_menu()

    is_first = True
    while dietary_preferences not in [1, 2, 3, 4, 5]:
        if not is_first:
            print("Invalid input!")
        try:
            dietary_preferences = int(input("Prefer [1-5]>> "))

        except ValueError:
            dietary_preferences = -1
        is_first = False
    if dietary_preferences == 5:
        dietary_preferences = input("Custom preferences >> ")

    else:
        dietary_preferences = preferences[dietary_preferences - 1]

    print("\nNoted! Last question, should we know anything about your allergies?")
    allergies = input("Allerrgies? >> ")

    print("\nNow we got everything we need to know. LET. ME. COOK!")

    raw = run_with_spinner(
        func=get_raw_recipe,
        message="\nHmm, interesting...",
        budget=budget,
        dietary_preferences=dietary_preferences,
        allergies=allergies,
    )

    summary = run_with_spinner(
        func=summarize, message="\nNot a bad choice to be honest...", raw_recipe=raw
    )

    extracted = run_with_spinner(
        func=extract, message="\nPolishing the final touch...", summary=summary
    )
    print("\n\nHere what we come up with that we think suitable for you taste!\n")
    print(f"Meal Name: {extracted.get('meal_name')}\n")
    print(f"Estimated Cost: {extracted.get('estimated_cost')}\n")
    print("Ingredients:")
    ingredients = extracted.get("ingredients")
    assert ingredients is not None
    for ing in ingredients:
        print(f"- {ing}")
    print("")
    print("Steps:")
    steps = extracted.get("steps")
    assert steps is not None
    for step in steps:
        print(f"- {step}")
    print("")
    print(f"Nutrition: {extracted.get('nutrition')}\n")

    print("Happy Cooking!")
    break
