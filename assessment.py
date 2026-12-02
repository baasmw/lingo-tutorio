import os

from typing import Literal
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from jinja2 import Template
from langsmith import traceable, get_current_run_tree

from exercises import Exercise

class Assessment(BaseModel):
	task_status: Literal["achieved", "partly_achieved", "not achieved", "unclear"]
	task_feedback: str
	language_feedback: str | None


ASSESSMENT_PROMPT = Template("""Check out the response from the user role-playing to learn {{ target_language }}.
The user gave a topic and the agent created a scenario. The user responded in {{ target_language }}, and your
task is to judge the response by goal attained, and by its grammar separately. If there's a
grammatical issue worth addressing, mention this, but do keep in mind this is a learner of {{ target_language }}.
Return null for language_feedback when there’s no issue worth correcting.
If the user's response brings the point across, the goal is considered achieved.
Respond in {{ feedback_language }}.""".strip())

@traceable(name="assess_answer", run_type="chain")
def assess_answer(exercise: Exercise, answer: str) -> Assessment:
	model = ChatOpenAI(
		model=os.getenv("OPENAI_MODEL", "gpt-5.4-mini"),
		timeout=30,
		max_retries=0,
	)
	assessing_agent = model.with_structured_output(Assessment)
	system_prompt = ASSESSMENT_PROMPT.render(
		feedback_language="English", target_language=exercise.target_language
	)

	result = assessing_agent.invoke([
		("system", system_prompt),
		(
			"human",
			f"Situation: {exercise.scenario}\n"
			f"Task: {exercise.task}\n"
			f"Learner answer: {answer}",
		),
	])

	if not isinstance(result, Assessment):
		raise ValueError("No assessment returned.")

	return result