import os
from PIL import Image
from PIL.ExifTags import TAGS
import shutil
from pathlib import Path

workdir = Path(__file__).parent



scandir = Path(workdir /"test_scans")
outputdir = Path(workdir / "inputs")
directory_name = "Student_"
time_id = 306 # id TAG for DateTime Exif datapoint

def is_valid_image(path):
    try:
        with Image.open(path) as img:
            img.verify()  # checks integrity
        return True
    except Exception:
        return False

def check_errors(date_data):
    if date_data is None:
        print("No date data")
    if len(date_data[0]) > 1:
        print("Some entries are from different years")
    if len(date_data[1]) > 1:
        print("Some entries are from different months")
    if len(date_data[2]) > 1:
        print("Some entries are from different days")


def sort_to_input_dir():
    all_files = []
    date_data = [set(), set(), set()] # year, month, day


    # find all scans in test scans folder
    for filename in os.listdir(scandir):
        img_pth = Path(scandir) / filename
        if not is_valid_image(img_pth):
            print(f"{filename} is not a valid image")
            continue

        image = Image.open(img_pth)
        data = image.getexif()
        try:
            date, time = data[time_id].split(" ")
        except KeyError:
            print(f"{filename} doesn't contain DateTime exif data")
            continue

        y, mo, d = map(int, date.split(":"))
        h, mi, sec = map(int, time.split(":"))

        timestamp = h * 10000 + mi * 100 + sec
        date_data[0].add(y)
        date_data[1].add(mo)
        date_data[2].add(d)

        all_files.append((filename, timestamp))

    if len(all_files) % 2 == 1:
        print("Odd number of files, check if all tests are in 'test_scans'")

    check_errors(date_data)

    all_files.sort(key=lambda pair: pair[1])

    # put them into groups starting from the first one taken
    if os.path.exists(outputdir):
        print("Directory '" + outputdir + "' already exists, Do you want to overwrite it? (y/n)")
        answer = input()
        if answer.lower() == "y":
            print("Overwriting...")
            shutil.rmtree(outputdir)
        else:
            print("Aborting...")
            exit()

    os.mkdir(outputdir)
    idx = 1
    first = True
    for filename, timestamp in all_files:
        dirname = directory_name + str(idx)
        src = Path(scandir) / filename
        dst = Path(outputdir) / dirname
        if first:
            first = False
            os.mkdir(dst)
        elif not first:
            first = True
            idx += 1

        shutil.copy(src, dst / filename)


if __name__ == "__main__":

    sort_to_input_dir()



