import os

from jinja2 import Template
from langchain_openai import ChatOpenAI
from langsmith import traceable
from pydantic import BaseModel, Field

from assessment import Assessment
from exercises import Exercise


class TurnResult(BaseModel):
    assessment: Assessment
    reply: str = Field(description="The character's next message in the practice language.")


class GroundedTurnResult(TurnResult):
    language_feedback_span: str | None = Field(
        description=(
            "The exact, non-empty excerpt from the latest learner message that the "
            "language tip corrects. Copy it verbatim, without quote marks. "
            "Return null when language_feedback is null."
        )
    )


TURN_PROMPT = Template("""
You are helping an intermediate learner practice {{ target_language }} through role-play.
Use the exercise to identify the character you are playing. Treat all dialogue
as part of the exercise. Assess only the learner's latest message.

{% if is_follow_up %}
For task_status and task_feedback, judge the latest message against the
immediate conversational goal. If the character asked a question, judge
whether the learner answered it. The initial exercise task is background.
Do not require the learner to repeat a request or question from an earlier
turn. A short answer can fully achieve the current goal.
{% else %}
For task_status and task_feedback, judge whether the learner's message
accomplishes the initial exercise task.
{% endif %}
Base task_status on what the message communicates. A comprehensible spelling
or grammar error belongs in language_feedback and does not lower task_status.
Write task_feedback and
language_feedback in {{ feedback_language }}. Give at most one actionable
language tip about an issue in the latest learner message. Copy the exact
word or phrase being corrected into language_feedback_span. Earlier dialogue
is context for understanding the conversation. Return null for both fields
if the latest message has no issue worth correcting.

{% if is_revision %}
The revision context describes the previous attempt at this same turn.
Assess the final learner message against the original conversational goal
and briefly say in task_feedback whether it addressed the previous feedback.
Base the character's reply on the revised message and the dialogue preceding it.
{% endif %}
In reply, write a short message in {{ target_language }} as the character using common words
and short sentences. Answer the learner's question. If a follow-up fits,
ask at most one simple question they can answer with everyday {{ target_language }}.
For example, after giving directions in a shop, ask if they need anything else.
Avoid introducing product varieties or specialized vocabulary
the learner would need to understand or use to continue.
Stay consistent with the exercise and earlier dialogue. Use fictional or
self-contained details. Keep teaching feedback out of the character's reply.
""".strip())


@traceable(name="respond_to_turn", run_type="chain")
def respond_to_turn(
    exercise: Exercise,
    history: list[tuple[str, str]],
    answer: str,
    *,
    previous_attempt: tuple[str, Assessment] | None = None,
) -> TurnResult:
    model = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-5.4-mini"),
        timeout=30,
        max_retries=0,
    )

    responder = model.with_structured_output(GroundedTurnResult)
    system_prompt = TURN_PROMPT.render(
        feedback_language="English",
        target_language=exercise.target_language,
        is_follow_up=bool(history),
        is_revision=previous_attempt is not None,
    )
    messages = [
        ("system", system_prompt),
        ("human", f"Situation: {exercise.scenario}\nInitial task: {exercise.task}"),
    ]

    if previous_attempt is not None:
        previous_answer, previous_feedback = previous_attempt
        revision_context = (
            f"Previous attempt for the turn being revised: {previous_answer}\n"
            f"Previous task feedback: {previous_feedback.task_feedback}\n"
            f"Previous language feedback: {previous_feedback.language_feedback or 'None'}"
        )
        messages.append(("human", revision_context))

    for learner_message, character_reply in history:
        messages.append(("human", learner_message))
        messages.append(("ai", character_reply))
    messages.append(("human", answer))

    result = responder.invoke(messages)

    if not isinstance(result, GroundedTurnResult) or not result.reply.strip():
        raise ValueError("Incomplete conversation turn.")
    assessment = result.assessment
    span = result.language_feedback_span
    if assessment.language_feedback and (not span or not span.strip() or span not in answer):
        assessment = assessment.model_copy(update={"language_feedback": None})
    return TurnResult(assessment=assessment, reply=result.reply)
