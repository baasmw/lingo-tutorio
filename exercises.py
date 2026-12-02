import os
from typing import Literal, get_args

from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from jinja2 import Template
from langsmith import traceable, get_current_run_tree


PracticeLanguage = Literal["Dutch", "German"]
PRACTICE_LANGUAGES = get_args(PracticeLanguage)


class VocabularyHint(BaseModel):
    english: str = Field(description="A short English cue from the exercise.")
    translation: str = Field(description="The word or short phrase in the practice language.")


class ExerciseContent(BaseModel):
    scenario: str = Field(description="A short situation in English.")
    task: str = Field(description="An English instruction for the learner's first turn.")
    vocabulary_hints: list[VocabularyHint]


class Exercise(ExerciseContent):
    vocabulary_hints: list[VocabularyHint] = Field(default_factory=list)
    target_language: PracticeLanguage = "Dutch"


EXERCISE_PROMPT = Template("""Create one short role-play for an intermediate learner practicing {{ target_language }}.
Use the learner's topic to choose a realistic everyday situation.
Write the scenario and task in {{ feedback_language }}. 
Give the learner one concrete goal they can express with a short, everyday
{{ target_language }} question or request. Write the task in plain language. Avoid requiring
specific product varieties, jargon, or precise translations of English terms.
For a grocery topic, asking where the milk is is enough. Give the learner any
facts they need for their turn.
Include up to three vocabulary hints for words or short phrases the learner
may need for this task. Give each hint as an English cue and its
{{ target_language }} translation. For nouns, include the usual definite
article when helpful. Use an empty list if no hint is needed.
Use fictional or self-contained details. Don't include any sample answer.""".strip())

@traceable(name="generate_exercise", run_type="chain")
def generate_exercise(topic: str, target_language: PracticeLanguage = "Dutch") -> Exercise:
    if target_language not in PRACTICE_LANGUAGES:
        raise ValueError(f"Unsupported practice language: {target_language}")
    model = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-5.4-mini"),
        timeout=30,
        max_retries=0,
    )
    generator = model.with_structured_output(ExerciseContent)

    system_prompt = EXERCISE_PROMPT.render(
        feedback_language="English", target_language=target_language
    )

    exercise = generator.invoke([
            ("system", system_prompt), 
            ("human", topic)
        ])
    if not isinstance(exercise, ExerciseContent) or not (
        exercise.scenario.strip() and exercise.task.strip()
    ):
        raise ValueError("The model returned an incomplete exercise.")
    return Exercise(
        scenario=exercise.scenario,
        task=exercise.task,
        vocabulary_hints=exercise.vocabulary_hints[:3],
        target_language=target_language,
    )
