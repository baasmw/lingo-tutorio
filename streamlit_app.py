import os

import streamlit as st
from dotenv import load_dotenv
from openai import APIError

from conversation import TurnResult, respond_to_turn
from exercises import PRACTICE_LANGUAGES, generate_exercise


def reset_conversation() -> None:
    st.session_state.pop("exercise", None)
    st.session_state.turns = []
    st.session_state.previous_attempts = {}
    st.session_state.revising = False
    st.session_state.pop("answer_0", None)


def main() -> None:
    st.set_page_config(page_title="Lingo Tutorio")
    st.title("Lingo Tutorio")
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        st.error("Set OPENAI_API_KEY in .env to start practicing.")
        return

    target_language = st.selectbox(
        "Practice language",
        PRACTICE_LANGUAGES,
        key="target_language",
        on_change=reset_conversation,
        help="Changing languages starts a new conversation.",
    )

    with st.form("topic_form"):
        topic = st.text_input("What topic would you like to discuss?")
        generate = st.form_submit_button("Generate exercise")

    if generate:
        if not topic.strip():
            st.warning("Enter a topic to get a practice exercise.")
        else:
            try:
                with st.spinner("Generating your exercise..."):
                    exercise = generate_exercise(topic.strip(), target_language)
            except (APIError, ValueError):
                st.error("Couldn't generate an exercise. Try again.")
            else:
                # Reset the previous attempt only after the new exercise is ready.
                reset_conversation()
                st.session_state.exercise = exercise

    exercise = st.session_state.get("exercise")
    if exercise is None:
        return

    st.subheader("Situation")
    st.write(exercise.scenario)
    st.subheader("Your task")
    st.write(exercise.task)
    if exercise.vocabulary_hints:
        with st.expander("Vocabulary hints"):
            for hint in exercise.vocabulary_hints:
                st.write(f"{hint.english} → {hint.translation}")

    turns: list[tuple[str, TurnResult]] = st.session_state.get("turns", [])
    previous_attempts: dict[int, list[tuple[str, TurnResult]]] = (
        st.session_state.get("previous_attempts", {})
    )
    for index, (learner_message, result) in enumerate(turns):
        for earlier_message, earlier_result in previous_attempts.get(index, []):
            with st.chat_message("user"):
                st.caption("Previous attempt")
                st.write(earlier_message)
                st.write(earlier_result.assessment.task_feedback)
                if earlier_result.assessment.language_feedback:
                    st.write(earlier_result.assessment.language_feedback)
        with st.chat_message("user"):
            if index in previous_attempts:
                st.caption("Revised message")
            st.write(learner_message)
            assessment = result.assessment
            label = "Task status" if index == 0 else "Turn status"
            st.caption(f"{label}: {assessment.task_status.replace('_', ' ')}")
            st.write(assessment.task_feedback)
            if assessment.language_feedback:
                st.markdown("**Language feedback**")
                st.write(assessment.language_feedback)
        with st.chat_message("assistant"):
            st.write(result.reply)

    if turns and not st.session_state.get("revising"):
        if st.button("Try again"):
            st.session_state.revising = True
            st.rerun()
    elif st.session_state.get("revising") and st.button("Cancel revision"):
        st.session_state.revising = False
        st.rerun()

    if st.session_state.get("revising"):
        index = len(turns) - 1
        previous_message, previous_result = turns[index]
        earlier = previous_attempts.get(index, [])
        with st.form("revision_form"):
            revised = st.text_area(
                f"Revise your message in {exercise.target_language}",
                value=previous_message,
                key=f"revision_{index}_{len(earlier)}",
            ).strip()
            revise = st.form_submit_button("Check revision")
        if revise:
            if not revised or revised == previous_message:
                st.warning("Change your message before submitting the revision.")
            else:
                history = [(message, result.reply) for message, result in turns[:-1]]
                try:
                    with st.spinner("Checking your revision..."):
                        result = respond_to_turn(
                            exercise,
                            history,
                            revised,
                            previous_attempt=(previous_message, previous_result.assessment),
                        )
                except (APIError, ValueError):
                    st.error("Couldn't check your revision. Try submitting it again.")
                else:
                    previous_attempts[index] = [*earlier, turns[index]]
                    st.session_state.previous_attempts = previous_attempts
                    st.session_state.turns = [*turns[:-1], (revised, result)]
                    st.session_state.revising = False
                    st.rerun()
        return

    with st.form("answer_form"):
        answer = st.text_area(
            f"Your message in {exercise.target_language}", key=f"answer_{len(turns)}"
        )
        submit = st.form_submit_button("Send")

    if submit:
        if not answer.strip():
            st.warning(f"Enter a message in {exercise.target_language} to continue.")
        else:
            history = [(message, result.reply) for message, result in turns]
            try:
                with st.spinner("Preparing your feedback and reply..."):
                    result = respond_to_turn(exercise, history, answer.strip())
            except (APIError, ValueError):
                st.error("Couldn't complete this turn. Try sending your message again.")
            else:
                st.session_state.turns = [*turns, (answer.strip(), result)]
                st.rerun()


if __name__ == "__main__":
    main()
