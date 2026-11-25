import os

import streamlit as st
from dotenv import load_dotenv
from openai import APIError

from assessment import assess_answer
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
                st.session_state.pop("answer", None)
                st.session_state.pop("assessment", None)

    exercise = st.session_state.get("exercise")
    if exercise is None:
        return

    st.subheader("Situation")
    st.write(exercise.scenario)
    st.subheader("Your task")
    st.write(exercise.task)

    with st.form("answer_form"):
        answer = st.text_area("Your answer in Dutch", key="answer")
        submit = st.form_submit_button("Get feedback")

    if submit:
        st.session_state.pop("assessment", None)
        if not answer.strip():
            st.warning("Enter an answer in Dutch to get feedback.")
        else:
            try:
                with st.spinner("Assessing your answer..."):
                    st.session_state.assessment = assess_answer(exercise, answer.strip())
            except (APIError, ValueError):
                st.error("Couldn't assess your answer. Try submitting it again.")

    assessment = st.session_state.get("assessment")
    if assessment is not None:
        st.subheader("Feedback")
        st.write(f"Task status: {assessment.task_status.replace('_', ' ')}")
        st.write(assessment.task_feedback)
        if assessment.language_feedback:
            st.markdown("**Language feedback**")
            st.write(assessment.language_feedback)


if __name__ == "__main__":
    main()
