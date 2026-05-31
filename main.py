import os
import csv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from PIL import Image

from env import *

# 1. Initialize the Gemini client (it automatically detects your GEMINI_API_KEY env variable)
client = genai.Client(api_key=GEMINI_API_KEY)


# 2. Define how we want the grading data structured
class DetailedMistake(BaseModel):
    question_number: int = Field(description="The number of the question.")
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

# 3. Setup your configurations
IMAGE_FOLDER = "./test_scans"  # Create a folder with this name and drop your photos inside
CSV_OUTPUT_FILE = "final_grades.csv"

ANSWER_KEY = GLOBAL_ANSWER_KEY
RUBRIC = GLOBAL_RUBRIC



def grade_single_image(image_path: str) -> StudentGrade:
    """Opens a local image and sends it to Gemini Pro for grading."""
    try:
        img = Image.open(image_path)
    except Exception as e:
        print(f"Skipping {image_path}: Could not open image file. Error: {e}")
        return None

    prompt = f"""
    You are an AI teaching assistant grading a handwritten English exam page.

    Answer Key:
    {ANSWER_KEY}

    Rubric:
    {RUBRIC}

    Task: Read the handwriting, determine the student's name from the top of the page, grade the answers strictly according to the rubric, and return the data matching the JSON schema.
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',  # Best model for parsing handwriting and grammar nuances
            contents=[img, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=StudentGrade,
                temperature=0.15  # Low temperature keeps grading strict and consistent
            ),
        )
        return response.parsed
    except Exception as e:
        print(f"API Error processing {image_path}: {e}")
        return None


# --- Main Automation Loop ---
if __name__ == "__main__":
    if not os.path.exists(IMAGE_FOLDER):
        print(f"Error: Please create a folder named '{IMAGE_FOLDER}' and put your test images inside.")
        exit()

    # Prepare CSV file and write headers if it doesn't exist yet
    file_exists = os.path.isfile(CSV_OUTPUT_FILE)
    with open(CSV_OUTPUT_FILE, mode='a', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        if not file_exists:
            writer.writerow(["File Name", "Student Name", "Score", "Max Score", "Notes"])

        # Iterate through every file in your folder
        print("Starting local loop grading pipeline...")
        for filename in os.listdir(IMAGE_FOLDER):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                full_path = os.path.join(IMAGE_FOLDER, filename)
                print(f"\nProcessing local file: {filename}")

                # Hit the API
                result = grade_single_image(full_path)

                if result:
                    # Case A: Student got a perfect score (No mistakes list)
                    if not result.list_of_mistakes:
                        writer.writerow([
                            filename,
                            result.student_name,
                            result.total_score,
                            result.max_score,
                            "Perfect submission! No mistakes found."
                        ])

                    # Case B: Student has mistakes. Loop through and write each one.
                    else:
                        formatted_error_lines = []
                        for error in result.list_of_mistakes:
                            # Formats the mistake metrics into a readable block
                            formatted_error_lines.append(
                                f"Q{error.question_number} Error: "
                                f"Expected '{error.expected_answer}', but got '{error.student_got}'."
                                f"{error.correction_note}"  # This applies the newline shift down
                            )

                        writer.writerow([
                            filename,
                            result.student_name,
                            result.total_score,
                            result.max_score,
                            *formatted_error_lines
                        ])
                    # Flush the buffer to ensure it saves to disk immediately
                    csv_file.flush()

                    print(f"Successfully graded: {result.student_name} -> {result.total_score}/{result.max_score}")

    print(f"\nPipeline finished! All grades saved to '{CSV_OUTPUT_FILE}'")