import os

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from jinja2 import Template
from langsmith import traceable, get_current_run_tree


class Exercise(BaseModel):
    scenario: str = Field(description="A short situation in English.")
    task: str = Field(description="An instruction in English for what to say in Dutch.")


EXERCISE_PROMPT = Template("""Create one short role-play for an intermediate learner practicing Dutch.
Use the learner's topic to choose a realistic everyday situation.
Write the scenario and task in {{ feedback_language }}. 
Give the learner one concrete goal they can express with a short, everyday
Dutch question or request. Write the task in plain language. Avoid requiring
specific product varieties, jargon, or precise translations of English terms.
For a grocery topic, asking where the milk is is enough. Give the learner any
facts they need for their turn.
Use fictional or self-contained details. Don't include any sample answer.""".strip())

@traceable(name="generate_exercise", run_type="chain")
def generate_exercise(topic: str) -> Exercise:
    model = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-5.4-mini"),
        timeout=30,
        max_retries=0,
    )
    generator = model.with_structured_output(Exercise)

    system_prompt = EXERCISE_PROMPT.render(feedback_language="English")

    exercise = generator.invoke([
            ("system", system_prompt), 
            ("human", topic)
        ])
    if not isinstance(exercise, Exercise) or not (
        exercise.scenario.strip() and exercise.task.strip()
    ):
        raise ValueError("The model returned an incomplete exercise.")
    return exercise
