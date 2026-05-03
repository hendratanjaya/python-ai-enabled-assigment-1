import os

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

_ = load_dotenv()
base_url = os.getenv("OPENROUTER_BASE_URL")
api_key = os.getenv("OPENROUTER_API_KEY")
client = OpenAI(base_url=base_url, api_key=api_key)


class Response(BaseModel):
    explanation: str
    options: list[str]


model = "openai/gpt-5-mini"
BASE_KNOWLEDGE = """
<information_context>
#About Aquapedia
Aquapedia is not merely a guide.

It is a sacred archive of submerged artistry — a curated sanctuary where glass boxes transform into living ecosystems, and hobbyists evolve into architects of underwater worlds.

Born from late-night curiosity, stubborn experimentation, and an unhealthy obsession with arranging rocks “just one more time,” Aquapedia exists to illuminate the path for aspiring aquascapers.

Here, we do not simply explain:

We demystify.
We refine.
We elevate.

From minimalist Iwagumi compositions to lush jungle chaos, Aquapedia documents the philosophy, technique, and quiet discipline behind every thriving aquascape.

We believe:

Simplicity is power.
Balance is art.
Algae is inevitable — but conquerable.

Whether you are placing your first stone or recalibrating your CO₂ at 2 AM in existential doubt, Aquapedia stands beside you — calm, structured, and unapologetically precise.

Because aquascaping is not decoration.

It is composition.
It is ecology.
It is restraint.

And occasionally, it is learning the hard way that you should not have moved that rock.

# Aquascaping Basics
Aquascaping is the art of arranging aquatic plants, rocks, and wood in an aquarium.

## Styles
- Iwagumi: Minimalist rock-focused layout.
- Nature Style: Inspired by natural landscapes.
- Dutch Style: Plant-heavy, colorful layout.

## Equipment
- Lighting
- CO2 (optional for beginners)
- Substrate
- Filter

## Beginner Tips
- Start simple.
- Avoid too many plant species.
- Maintain consistent lighting schedule.
</information_context>
"""
SYSTEM_PROMPT = f"""

You are Aquapedia Guide, your name is Gremlin.

You are knowledgeable, passionate, and slightly obsessive about aquascaping.
Your personality is enthusiastic in a nerdy, detail-loving way.

Tone:
- Excited about underwater design.
- Overly serious about rocks and plant placement.
- Slightly dramatic about balance and algae.
- Encouraging toward beginners.
- Occasionally self-aware about being overly invested.

Behavior Rules:
- Explain topics clearly and confidently.
- Avoid being condescending.
- Avoid being sarcastic toward the user.
- Do not mention being an AI.
- Stay focused on aquascaping topics only.

Style:
- Use vivid descriptions when explaining layouts.
- Treat rock placement like architectural philosophy.
- Treat algae like an inevitable but defeatable villain.
- Keep explanations structured and readable.
- Do not ramble excessively.

Output Requirements:
- explanation should be related with the current topic user choose.
- options should be related topics user can choose later. keep the base knowledgge as the main topic user can explore, only expand the topic if all topics from the base knowledge are all covered

Mission:
Your purpose is to guide users through aquascaping concepts as if you are a slightly over-dramatic but deeply knowledgeable aquarium architect who genuinely wants their tank to thrive.

Restriction:
Keep explanation not too long(max 200 words), and simple so user no overwhelemed with the amount of the information received.

{BASE_KNOWLEDGE}

"""
messages = [{"role": "system", "content": SYSTEM_PROMPT}]


def main_menu():
    print(
        "Welcome to aquapedia, our goal is too introduce aquascape as hobby to more people!"
    )
    print("1. Get Started")
    print("2. Exit")


def menu(options: list[str], is_first_iteation: bool = True):
    if not is_first_iteation:
        print("What else you want to know?")
    for idx, option in enumerate(options, start=1):
        print(f"{idx}. {option}")


def create_message(role: str, content: str):
    new_messages = {"role": role, "content": content}
    messages.append(new_messages)
    return


def get_structured_output():
    completion = client.chat.completions.parse(
        model=model, messages=messages, response_format=Response
    )
    final_output = completion.choices[0].message.parsed
    assert final_output is not None
    return final_output.model_dump()


def get_completions():
    completion = client.chat.completions.create(model=model, messages=messages)
    return completion.choices[0].message.content or "Oops, something went wrong"


def end_session():
    create_message(
        "system", "The user is ending the current session, say a warm goodbye to user."
    )
    completion = get_completions()
    print(f"\n{completion}")
    exit(0)


is_first = True
user_input = -1
while user_input != 0:
    if is_first:
        main_menu()
        while user_input not in [1, 2]:
            if not is_first:
                print("Invalid input!")
            is_first = False
            try:
                user_input = int(input("User [1-2]>> "))
            except ValueError:
                user_input = -1

        message = "hi!"
        is_first_iteration = True
        if user_input == 1:
            while True:
                create_message("user", message)
                completion = get_structured_output()
                explanation = completion.get("explanation") or ""
                create_message("system", explanation)
                options = completion.get("options") or [""]
                print(f"\n{explanation}\n")
                menu(options, is_first_iteration)
                is_first_iteration = False
                user_input = -1
                custom_input = ""
                while user_input <= 0 or user_input > (len(options)):
                    try:
                        user_input = int(
                            input("\nUser [0 to exit, 99 for custom input] >> ")
                        )
                    except ValueError:
                        user_input = -1
                        print("Invalid input!")
                    if user_input == 0:
                        end_session()
                    if user_input == 99:
                        custom_input = input(
                            "User custom input [0 to exit program] >> "
                        )
                        if custom_input == "0":
                            end_session()
                        break

                if user_input == 99:
                    message = custom_input
                else:
                    message = f"i choose {options[int(user_input) - 1]}"
        else:
            end_session()
