import json

from src.interpreter import interpret_request
from src.recommender import load_songs

songs = load_songs("data/songs.csv")

request = "I need calm instrumental music for studying."

plan = interpret_request(request, songs)

print(json.dumps(plan, indent=4))