"""Run the labeled conversation cases and print results for manual review."""

import argparse
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import APIError

from assessment import Assessment
from conversation import respond_to_turn
from exercises import PRACTICE_LANGUAGES, Exercise


CASES_PATH = Path(__file__).with_name("conversation_cases.json")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=PRACTICE_LANGUAGES, default="Dutch")
    args = parser.parse_args()

    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run the conversation evaluation.")
        return 2

    cases = [
        case
        for case in json.loads(CASES_PATH.read_text(encoding="utf-8"))
        if case["exercise"].get("target_language", "Dutch") == args.language
    ]
    status_matches = 0
    issue_matches = 0
    errors = 0

    print(f"Practice language: {args.language}")
    print(f"Model: {os.getenv('OPENAI_MODEL', 'gpt-5.4-mini')}")
    for case in cases:
        exercise = Exercise.model_validate(case["exercise"])
        history = [tuple(pair) for pair in case["history"]]
        expected = case["expected"]
        previous = case.get("previous_attempt")
        previous_attempt = None
        if previous is not None:
            previous_attempt = (
                previous["answer"], Assessment.model_validate(previous["assessment"])
            )

        print(f"\n{case['id']}")
        try:
            result = respond_to_turn(
                exercise, history, case["answer"], previous_attempt=previous_attempt
            )
        except (APIError, ValueError) as error:
            print(f"  Run failed ({type(error).__name__})")
            errors += 1
            continue

        assessment = result.assessment
        expected_status = expected["task_status"]
        expected_issue = expected["language_issue"]
        status_matches += assessment.task_status == expected_status
        issue_matches += bool(assessment.language_feedback) == (expected_issue is not None)
        print(f"  Task status: {assessment.task_status} (expected {expected_status})")
        print(f"  Task feedback: {assessment.task_feedback}")
        print(f"  Language feedback: {assessment.language_feedback or 'None'}")
        print(f"  Expected language issue: {expected_issue}")
        print(f"  {exercise.target_language} reply: {result.reply}")
        print(f"  Review notes: {expected['notes']}")

    completed = len(cases) - errors
    print(f"\nCases completed: {completed}/{len(cases)}")
    if completed:
        print(f"Task status matches: {status_matches}/{completed}")
        print(f"Language feedback presence matches: {issue_matches}/{completed}")
    print(f"Run errors: {errors}")
    return int(status_matches != len(cases) or issue_matches != len(cases) or errors > 0)


if __name__ == "__main__":
    raise SystemExit(main())
