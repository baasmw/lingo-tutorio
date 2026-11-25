import os

from dotenv import load_dotenv
from openai import APIError

from exercises import generate_exercise
from assessment import assess_answer

load_dotenv()

def main() -> None:
	topic = input("What topic would you like to practice? ").strip()
	if not topic:
		print("Enter a topic to get a practice exercise.")
		return


	if not os.getenv("OPENAI_API_KEY"):
		print("Set OPENAI_API_KEY in .env and try again.")
		return

	try:
		exercise = generate_exercise(topic)
	except (APIError, ValueError) as error:
		print(f"Couldn't generate exercise ({type(error).__name__}). Try again.")
		return

	print(f"\nSituation: {exercise.scenario}")
	print(f"Your task: {exercise.task}")


	answer = input("\nYour answer in Dutch: ").strip()
	if not answer:
		print("You haven't entered an answer.")
		return

	try:
		assessment = assess_answer(exercise, answer)
	except (APIError, ValueError) as error:
		print(f"Couldn't read out exercise ({type(error).__name__}). Try again.")
		return

	print(f"Task status: {assessment.task_status.replace('_', ' ')}")
	print(f"Task feedback: {assessment.task_feedback} ")
	if assessment.language_feedback:
		print(f"Language feedback: {assessment.language_feedback}")

if __name__ == "__main__":
	main()
