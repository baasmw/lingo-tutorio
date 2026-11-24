import os

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field


class Exercise(BaseModel):
    scenario: str = Field(description="A short situation in English.")
    task: str = Field(description="An instruction in English for what to say in Dutch.")


EXERCISE_PROMPT = """Create one short role-play for an intermediate learner practicing Dutch.
Use the learner's topic to choose a realistic everyday situation.
Write the scenario and task in English. Make the learner speak first in Dutch.
Give them a concrete, simple goal and any facts they need for their turn.
Use fictional or self-contained details. Don't include any sample answer."""


def generate_exercise(topic: str) -> Exercise:
    model = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-5.4-mini"),
        timeout=30,
        max_retries=0,
    )
    generator = model.with_structured_output(Exercise)
    exercise = generator.invoke([("system", EXERCISE_PROMPT), ("human", topic)])
    if not isinstance(exercise, Exercise) or not (
        exercise.scenario.strip() and exercise.task.strip()
    ):
        raise ValueError("The model returned an incomplete exercise.")
    return exercise
