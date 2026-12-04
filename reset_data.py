"""Puts the sample data back: python reset_data.py

Copies data/seed/*.json over data/labs.json, users.json and requests.json,
so every account and request you made while testing is removed.
"""
import storage

storage.reset_data()
print("Data reset to the sample data in data/seed/.")
