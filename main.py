import os
import csv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from PIL import Image

# 1. Initialize the Gemini client (it automatically detects your GEMINI_API_KEY env variable)
client = genai.Client(api_key='AIzaSyCoi7wE_5hMS9xz7-12NhaqBCMiuaMCBes')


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

ANSWER_KEY = """
Q1: Match the words(1-5) to their definitions(a-e): the correct order of the answers is : 1. d, 2. a, 3. b, 4. c, 5. e;
Q2: Vocabulary gap fill:  
    1. sell like hot cakes 
    2. turn up 
    3. keen 
    4. formed 
    5. cut out
Q3: Multiple choice: 
    1. are manufactured
    2. will
    3. starts
    4. formed
    5. cutout
Q4: Word Formation:
    1. producer
    2. creative
    3. mysteriously
    4. dramatic
    5. imaginative
Q5: Passive Voice Transformation : (the MOST important part here is for the verb to be in the right sentence!)
    1. The didgeridoo must be kept in its case.
    2. The surveillance camera is being fixed by the technician.
    3. Any discrimination should be reported.
    4. The test results will be given out tomorrow.
Q6: Reported Speech :
    1. Maria said that she loved listening to the bouzouki.
    2. The citizens said that they would vote in the elections.
    3. He asked me if/whether i had downloaded the file.
    4. The teacher told them not to act out the scene there.
Q7: Conditionals : 
    1. were / was
    2. arrive
    3. had not sold out / hadn't sold out
    4. heat
Q8: Phrasal Verbs :
    1. get it down / get down
    2. turn out
    3. sell out
    4. take to
Q9: Sentence Transformation :
    1. if i had seen
    2. was stolen
    3. could buy
"""

RUBRIC = """
Q1 : is worth 5 points
Q2 : is worth 5 points
Q3 : is worth 5 points
Q4 : is worth 5 points
Q5 : is worth 4 points
Q6 : is worth 4 points
Q7 : is worth 4 points
Q8 : is worth 4 points
Q9 : is worth 3 points

Note : 
1. Be flexible and grade like an empathetic linguist. If the answer key says "heat", but the student wrote "can heat", and it fits the blank seamlessly without breaking the English tense or clause structure, mark it as CORRECT and award full points.
2. Only mark an answer wrong if it introduces a genuine grammatical error, breaks semantic logic, or fails a strict spelling constraint explicitly noted in the answer key.
3. For the `correction_note` field in the schema, you MUST prefix the text with a literal newline token (\n) so it displays on the next line down in the output sheet.
"""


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
                        for error in result.list_of_mistakes:
                            # Formats the mistake metrics into a readable block
                            formatted_error_line = (
                                f"Q{error.question_number} Error: "
                                f"Expected '{error.expected_answer}', but got '{error.student_got}'."
                                f"{error.correction_note}"  # This applies the newline shift down
                            )

                            writer.writerow([
                                filename,
                                result.student_name,
                                result.total_score,
                                result.max_score,
                                formatted_error_line
                            ])
                    # Flush the buffer to ensure it saves to disk immediately
                    csv_file.flush()

                    print(f"Successfully graded: {result.student_name} -> {result.total_score}/{result.max_score}")

    print(f"\nPipeline finished! All grades saved to '{CSV_OUTPUT_FILE}'")