# Lingo Tutorio

Lingo Tutorio is a Dutch and German conversation practice app
for everyday situations. Pick something you want to practice, such as asking
where the milk is. The app gives you a situation and a task in English.
Choose Dutch or German on the page, write the first message in that language,
and get feedback in English. German is experimental while feedback is being reviewed.
Open **Vocabulary hints** below the task for optional word translations.

## Run locally

You'll need [uv](https://docs.astral.sh/uv/), Python 3.12 or newer, and an
OpenAI API key. From the repository root, copy the example configuration:

```sh
cp env.example .env
```

Set `OPENAI_API_KEY` in `.env`. You can change the model with `OPENAI_MODEL`.
Set `LANGSMITH_TRACING=false` for a run without tracing. To inspect runs in
LangSmith, enable tracing and set `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`,
and the endpoint for your workspace. Git ignores `.env`.

```sh
uv run --locked streamlit run streamlit_app.py
```

The original terminal exercise and assessment also run with
`uv run --locked python main.py`.

## How it works

- [Exercise generation](exercises.py) turns a topic into a situation and a task
  using a Jinja prompt and a Pydantic output schema.
- [Conversation](conversation.py) sends the exercise, previous messages,
  and latest learner message to the model. One structured call per turn returns
  an assessment and a reply in the practice language.
- [Streamlit](streamlit_app.py) keeps the conversation in session state and
  displays feedback beneath the learner message it assesses. Earlier teaching
  feedback stays in the UI while the model receives the dialogue history.

## Assessing a conversation turn

In an early grocery-store exercise, the model marked a clear answer to the
clerk's follow-up as partly achieved because it reapplied the opening task.
After updating, the prompt uses the exercise goal for the opening turn and the immediate
conversation goal for later turns. Now a short answer earns full credit
while still receiving a spelling tip when needed.

Use **Try again** after a reply to revise your latest message. Both
attempts stay visible, and the conversation continues from the revised message.

## Run the conversation evaluation

```sh
uv run --locked python -m evals.run_conversation
uv run --locked python -m evals.run_conversation --language German
```

The [Dutch cases](evals/conversation_cases.json) cover opening turns, follow-ups,
a spelling issue, and a revision. The same file has two draft German cases
for an opening question and a short follow-up. The runner compares task status
and whether language feedback was given. Review the printed feedback and
replies for linguistic accuracy and conversational fit. Each case makes one
model call using the configured OpenAI model.
