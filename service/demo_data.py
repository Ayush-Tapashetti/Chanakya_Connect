"""Demo network for presentations: python run.py with SEED_DEMO=1 on an empty database.

Everyone gets the password `demo12345`. Timestamps are back-dated over the last two
days with a fake clock so the feed has a realistic order.
"""
from __future__ import annotations

import itertools
import sqlite3
import time

from service.app_service import AppService

DEMO_PASSWORD = "demo12345"

# username, name, programme, year, bio, skills
USERS = [
    ("asha", "Asha Rao", "B.Tech CSE (AI)", 3, "Building a campus bus tracker.", ["Python", "Flask", "Maps"]),
    ("ravi", "Ravi Kumar", "B.Tech CSE", 3, "Likes graphs and compilers.", ["C++", "Algorithms"]),
    ("meera", "Meera Iyer", "B.Tech ECE", 2, "Arduino and sensors.", ["Embedded C", "IoT"]),
    ("kiran", "Kiran Shetty", "B.Tech CSE", 3, "Backend developer in training.", ["Go", "SQL", "Docker"]),
    ("sneha", "Sneha Patil", "B.Tech AI & DS", 2, "Studying how recommender systems work.", ["Python", "Pandas"]),
    ("arjun", "Arjun Nair", "B.Tech Mechanical", 4, "Drone frames and CAD.", ["SolidWorks", "3D printing"]),
    ("divya", "Divya Menon", "B.Tech CSE", 1, "New here, learning web development.", ["HTML", "React"]),
    ("rohan", "Rohan Gupta", "B.Tech CSE (AI)", 4, "Final-year project on NLP.", ["PyTorch", "NLP"]),
    ("ananya", "Ananya Sharma", "B.Tech ECE", 3, "FPGA and signal processing.", ["Verilog", "MATLAB"]),
    ("vikram", "Vikram Singh", "B.Tech CSE", 2, "Competitive programming.", ["C++", "Python"]),
    ("pooja", "Pooja Reddy", "B.Tech AI & DS", 3, "Data visualisation for campus data.", ["D3", "SQL"]),
    ("imran", "Imran Khan", "B.Tech CSE", 4, "Open-source contributor.", ["Rust", "Linux"]),
]

# accepted connections (by username): a chain asha-ravi-meera-kiran-sneha plus extra links
CONNECTIONS = [
    ("asha", "ravi"), ("asha", "vikram"), ("ravi", "meera"), ("ravi", "vikram"), ("ravi", "rohan"),
    ("meera", "kiran"), ("meera", "ananya"), ("kiran", "sneha"), ("kiran", "imran"),
    ("sneha", "pooja"), ("rohan", "pooja"), ("arjun", "ananya"), ("vikram", "imran"),
]

# pending requests (sender, receiver)
REQUESTS = [("divya", "asha"), ("pooja", "asha"), ("asha", "kiran")]

# author, text (in the order they were "written")
POSTS = [
    ("ravi", "Finished a BFS visualiser: it animates each ring of friends-of-friends. Looking for testers."),
    ("meera", "Soil-moisture sensor node runs for 3 weeks on two AA cells. Notes on the sleep mode in the thread."),
    ("kiran", "Idea: use a trie for the course-code search in the timetable app. O(length) per keystroke."),
    ("sneha", "Compared Jaccard and cosine similarity on our club-membership data. Jaccard was easier to explain."),
    ("rohan", "Our NLP project now summarises lecture notes. Accuracy is okay, speed is the problem."),
    ("vikram", "Weekly contest tomorrow 7 pm in Lab 3. Beginners welcome, we will go through problem solutions after."),
    ("imran", "Merged my first PR into a Rust CLI tool. Happy to pair on first contributions."),
    ("ananya", "Implemented a FIR filter on the FPGA board. Timing closed at 100 MHz."),
    ("ravi", "Heaps are underrated: merging sorted feeds from k friends is just k pointers and one priority queue."),
    ("pooja", "Draft dashboard of library footfall by hour. Feedback on the colours please."),
    ("asha", "Bus tracker v0.2: live positions on the map, still need a better way to handle GPS gaps."),
    ("kiran", "Dockerised the backend of the lost-and-found app. Compose file is in the repo."),
]


def seed_database(conn: sqlite3.Connection, iterations: int) -> bool:
    """Fill an EMPTY database with the demo network. Returns False if it was not empty."""
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] != 0:
        return False
    start = int(time.time() * 1000) - 2 * 24 * 3600 * 1000  # two days ago
    ticks = itertools.count(start, 17 * 60 * 1000)  # each action 17 minutes after the last
    svc = AppService(conn, clock=lambda: next(ticks), pbkdf2_iterations=iterations)
    ids = {
        username: svc.sign_up(username, DEMO_PASSWORD, name, programme, year, bio, skills).user_id
        for username, name, programme, year, bio, skills in USERS
    }
    for a, b in CONNECTIONS:
        svc.send_request(ids[a], ids[b])
        svc.accept_request(ids[b], ids[a])
    for sender, receiver in REQUESTS:
        svc.send_request(ids[sender], ids[receiver])
    for author, text in POSTS:
        svc.create_post(ids[author], text)
    return True  # the connection stays open: the real service is built on it next
