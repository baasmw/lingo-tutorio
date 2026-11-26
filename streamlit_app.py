import os

import streamlit as st
from dotenv import load_dotenv
from openai import APIError

from conversation import TurnResult, respond_to_turn
from exercises import generate_exercise


def main() -> None:
    st.set_page_config(page_title="Lingo Tutorio")
    st.title("Lingo Tutorio")
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        st.error("Set OPENAI_API_KEY in .env to start practicing.")
        return

    with st.form("topic_form"):
        topic = st.text_input("What topic would you like to discuss?")
        generate = st.form_submit_button("Generate exercise")

    if generate:
        if not topic.strip():
            st.warning("Enter a topic to get a practice exercise.")
        else:
            try:
                with st.spinner("Generating your exercise..."):
                    exercise = generate_exercise(topic.strip())
            except (APIError, ValueError):
                st.error("Couldn't generate an exercise. Try again.")
            else:
                # Reset the previous attempt only after the new exercise is ready.
                st.session_state.exercise = exercise
                st.session_state.turns = []
                st.session_state.pop("answer_0", None)

    exercise = st.session_state.get("exercise")
    if exercise is None:
        return

    st.subheader("Situation")
    st.write(exercise.scenario)
    st.subheader("Your task")
    st.write(exercise.task)

    turns: list[tuple[str, TurnResult]] = st.session_state.get("turns", [])
    for index, (learner_message, result) in enumerate(turns):
        with st.chat_message("user"):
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

    with st.form("answer_form"):
        answer = st.text_area("Your message in Dutch", key=f"answer_{len(turns)}")
        submit = st.form_submit_button("Send")

    if submit:
        if not answer.strip():
            st.warning("Enter a message in Dutch to continue.")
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
