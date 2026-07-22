import base64
import os
import csv
from pathlib import Path
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

import env as env

class DetailedMistake(BaseModel):
    question_number: int = Field(description="The number of the question.")
    subquestion_number : int = Field(description="The number of the subquestion.")
    expected_answer: str = Field(description="The exact word or structure from the answer key.")
    student_got: str = Field(description="What the student actually wrote on the paper.")
    correction_note: str = Field(description="Explanation of the error. Must begin with a newline character.")

class StudentGrade(BaseModel):
    student_name: str
    total_score: float
    max_score: float
    # This creates a nested array of items in the JSON response
    list_of_mistakes: list[DetailedMistake] = Field(
        description="A list containing an entry for every single error found. Leave empty if perfect score."
    )


def encode_image(image_path) -> str:
    with open(image_path, "rb") as image:
        image_bytes = image.read()
        return base64.b64encode(image_bytes).decode("utf-8")
    

WORKDIR = Path(__file__).parent
INPUT_DIR = Path(WORKDIR / "inputs")
CSV_OUTPUT_FILE = Path(WORKDIR / "outputs" / "final_grades.csv")

OUTPUT_PARSER = JsonOutputParser(pydantic_object=StudentGrade)
MODEL = "gemma3:4b"
ANSWER_KEY = env.GLOBAL_ANSWER_KEY
RUBRIC = env.GLOBAL_RUBRIC
OUTPUT_FORMAT_INSTRUCTIONS = OUTPUT_PARSER.get_format_instructions()


template = """
    You are an AI teaching assistant grading a handwritten English exam page.

    Answer Key:
    {ANSWER_KEY}

    Rubric:
    {RUBRIC}

    Task: Read the handwriting, determine the student's name from the top of the page(the), grade the answers strictly according to the rubric, and return the data matching the JSON schema.

    {OUTPUT_FORMAT_INSTRUCTIONS}
"""




def grade_folder(folder_path: str) -> StudentGrade:
    content = [{"type": "text", "text": template}]
    for file in os.listdir(folder_path):
        if file.endswith(".png") or file.endswith(".jpg") or file.endswith(".jpeg"):
            image_path = os.path.join(folder_path, file)
            image = encode_image(image_path)
            content.append({
                    "type": "image_url",
                    "image_url": {"url": "data:image/png;base64," + image}
                })

    messages = [("human", content)]

    model = ChatOllama(model=MODEL, format="json", temperature=0.15)

    prompt = ChatPromptTemplate.from_messages(messages=messages)

    chain = prompt | model | OUTPUT_PARSER

    result = chain.invoke({"ANSWER_KEY": ANSWER_KEY, "RUBRIC": RUBRIC, "OUTPUT_FORMAT_INSTRUCTIONS": OUTPUT_FORMAT_INSTRUCTIONS})

    return result


def write_to_csv(result, folder_name):
    file_exists = os.path.isfile(CSV_OUTPUT_FILE)
    if not os.path.exists(CSV_OUTPUT_FILE.parent):
        os.makedirs(CSV_OUTPUT_FILE.parent)

    with open(CSV_OUTPUT_FILE, mode='a', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        if not file_exists:
            writer.writerow(["Folder Name", "Student Name", "Score", "Max Score", "Model", "Notes"])

        if result:
            # Case A: Student got a perfect score (No mistakes list)
            if not result.list_of_mistakes:
                writer.writerow([
                    folder_name,
                    result.student_name,
                    result.total_score,
                    result.max_score,
                    MODEL,
                    "Perfect submission! No mistakes found."
                ])

            # Case B: Student has mistakes. Loop through and write each one.
            else:
                formatted_error_lines = []
                for error in result.list_of_mistakes:
                    # Formats the mistake metrics into a readable block
                    formatted_error_lines.append(
                        f"Q{error.question_number}.{error.subquestion_number} Error: "
                        f"Expected '{error.expected_answer}', but got '{error.student_got}'."
                        f"\n{error.correction_note}"  # This applies the newline shift down
                    )

                writer.writerow([
                    folder_name,
                    result.student_name,
                    result.total_score,
                    result.max_score,
                    MODEL,
                    *formatted_error_lines
                ])


def main():
    for folder in os.listdir(INPUT_DIR):
        folder_path = os.path.join(INPUT_DIR, folder)
        if not os.path.isdir(folder_path):
            print(f"{folder_path} is not a directory, skipping...")
            continue

        print(f"Grading exam in folder: {folder_path}")
        result = grade_folder(folder_path)
        result = StudentGrade(**result)  # TMP FIX Convert the dictionary to a StudentGrade object 
        write_to_csv(result, folder)

if __name__ == "__main__":
    main()
