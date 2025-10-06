
# generic_helper.py
import re

def get_str_from_food_dict(food_dict: dict) -> str:
    return ", ".join([f"{int(qty)} {item}" for item, qty in food_dict.items()])


def extract_session_id(context_name: str) -> str:
    match = re.search(r"/sessions/(.*?)/contexts/", context_name)
    return match.group(1) if match else context_name


def extract_project_id_from_session(session_path: str) -> str:
    # Parses 'projects/{project_id}/agent/sessions/{session_id}'
    match = re.search(r"projects/([^/]+)/agent/", session_path)
    return match.group(1) if match else ''
