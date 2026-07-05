import os
from multiprocessing import Pool

def process_file(path):
    """opens the csv file and reads its content"""
    with open(path, "r") as f:
        return f.read()

def scan_folder(parent, main_file):
    """reads all the csv files in the parent folder"""
    paths = [f"{parent}/{f}" for f in os.listdir(parent) if f.endswith(".csv")]
    with Pool() as pool:
        results = pool.map(process_file, paths)
    for content in results:
        main_file.write(content)

def fill_file(path: str, folder: str):
    """fills a parent file with all the csv files in the folder"""
    open(f"{folder}_files.csv", 'w').close()
    with open(f"{folder}_files.csv", "a") as file:
        file.write("time,temperature\n")
        scan_folder(f"{path}/{folder}", file)