import errno
import os
from PIL import Image, UnidentifiedImageError
from PIL.ExifTags import TAGS
import shutil

scandir = "./test_scans/"
outputdir = "./inputs/"
dirname = "Student_"
time_id = 306 # id TAG for DateTime Exif datapoint


def is_valid_image(path):
    try:
        with Image.open(path) as img:
            img.verify()  # checks integrity
        return True
    except Exception:
        return False


all_files = []
# find all scans in test scans folder
for filename in os.listdir(scandir):
    if not is_valid_image(scandir + filename):
        print(f"{filename} is not a valid image")
        continue

    image = Image.open(scandir + filename)
    data = image.getexif()
    try:
        date, time = data[time_id].split(" ")
    except KeyError:
        print(f"{filename} doesn't contain DateTime exif data")
        continue

    y, mo, d = map(int, date.split(":"))
    h, mi, sec = map(int, time.split(":"))

    timestamp = h * 10000 + mi * 100 + sec

    all_files.append((filename, timestamp))

all_files.sort(key=lambda pair: pair[1])
# print(all_files)

# put them into groups starting from the first one taken
if os.path.exists(outputdir):
    print("Directory '" + outputdir + "' already exists, Do you want to overwrite it? (y/n)")
    answer = input()
    if answer.lower() == "y":
        shutil.rmtree(outputdir)
    else:
        exit()

os.mkdir(outputdir)
idx = 1
first = True
for filename, timestamp in all_files:
    if first:
        first = False
        os.mkdir(outputdir + dirname + str(idx))
        shutil.copy(scandir + filename, outputdir + dirname + str(idx) + "/" + filename)

    elif not first:
        shutil.copy(scandir + filename, outputdir + dirname + str(idx) + "/" + filename)
        first = True
        idx += 1




