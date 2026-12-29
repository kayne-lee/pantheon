"""Broken CSV parser that strips quotes without handling quoted commas."""


def parse_csv(text):
    if not text:
        return []
    return [[cell.strip('"') for cell in line.split(",")] for line in text.splitlines()]
