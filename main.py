import os
import csv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from PIL import Image

import TMP.Automated_Exam_Grader.env as env

# 1. Initialize the Gemini client (it automatically detects your GEMINI_API_KEY env variable)

client = genai.Client(api_key=env.GEMINI_API_KEY)


# 2. Define how we want the grading data structured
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

# 3. Setup your configurations
IMAGE_FOLDER = "./inputs/"  # ADD SUBFOLDERS
CSV_OUTPUT_FILE = "outputs/final_grades_1.csv"

ANSWER_KEY = env.GLOBAL_ANSWER_KEY
RUBRIC = env.GLOBAL_RUBRIC

# model = 'gemini-2.5-flash'
model = 'gemma-4-31b-it'

temp = 0.15

prompt = f"""
    You are an AI teaching assistant grading a handwritten English exam page.

    Answer Key:
    {ANSWER_KEY}

    Rubric:
    {RUBRIC}

    Task: Read the handwriting, determine the student's name from the top of the page, grade the answers strictly according to the rubric, and return the data matching the JSON schema.
"""


# uses glob operator to send all images,
# so if you have just one image in a subfolder
# it can just send that single image
def grade_images(images_folder_path: str) -> list[StudentGrade]:
    imgs = []
    for image_path in os.listdir(images_folder_path):
        full_path = os.path.join(images_folder_path, image_path)
        img = Image.open(full_path)
        imgs.append(img)

    try:
        response = client.models.generate_content(
            model=model,
            contents=[*imgs, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=StudentGrade,
                temperature=temp,  # Low temperature keeps grading strict and consistent
            ),
        )
        return response.parsed
    except Exception as e:
        print(f"API Error processing images in: {images_folder_path}: {e}")
        return None


def write_to_csv(result, folder_name):
    file_exists = os.path.isfile(CSV_OUTPUT_FILE)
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
                    model,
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
                    model,
                    *formatted_error_lines
                ])

def grade_subfolders():
        print("Grading Pairs of images from all folders...")

        folder_path = IMAGE_FOLDER
        folder_name = os.path.basename(folder_path)

        print(f"\nProcessing folder: {folder_name}")

        # Assume main folder contains subfolders for both images of each students test
        for subfolder in os.listdir(folder_path):
            # Hit the API
            subfolder_path = os.path.join(folder_path, subfolder)

            result = grade_images(subfolder_path)

            write_to_csv(result, subfolder)

            print(f"Successfully graded: {result.student_name} -> {result.total_score}/{result.max_score}")


# --- Main Automation Loop ---
if __name__ == "__main__":
    if not os.path.exists(IMAGE_FOLDER):
        print(f"Error: Please create a folder named '{IMAGE_FOLDER}' and put your test images inside.")
        exit()

    # Assumes each test image pair is stored in a subfolder in the main folder
    # Also I think it helps the model if they are named
    # "front" and "back" appropriately
    grade_subfolders()

    print(f"\nPipeline finished! All grades saved to '{CSV_OUTPUT_FILE}'")