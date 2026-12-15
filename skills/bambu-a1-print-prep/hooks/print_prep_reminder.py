"""UserPromptSubmit hook: when a prompt is about 3D printing, remind Claude to load and follow this skill.

Reads the hook JSON on stdin and prints hook JSON with additionalContext, or nothing.
Turn it off with the environment variable BAMBU_PRINT_PREP_REMINDER=0. Standard library only.
"""
import json
import os
import re
import sys

# Words that clearly mean 3D printing. Plain "print" is left out on purpose ("print the logs").
WORDS = re.compile(
    r'\b(3d[- ]?print\w*|printer|slic(e|ed|er|es|ing)|g-?code|gcode|3mf|stl|bambu|a1 ?mini|bambu ?a1|'
    r'filament|nozzle|build ?plate|ams ?lite|brim|raft|infill|makerworld|printables|thingiverse|'
    r'pla|petg|tpu|first layer|spaghetti|stringing|warping)\b',
    re.I)

CONTEXT = (
    "This request involves 3D printing on a Bambu Lab A1 or A1 mini. Before preparing, slicing or advising on any "
    "model, invoke the skill `bambu-a1-print-prep` and follow it, starting with the user's setup "
    "(printer, nozzle, plate, AMS lite or not, filaments on hand).\n"
    "- Printer settings: the A1 / A1 mini 0.4 system presets with their `include` templates resolved.\n"
    "- Start from the designer's own profile in the downloaded 3MF. Default to light parts with a good finish "
    "(2 walls + 15% infill: grid for opaque parts that grip the plate, gyroid for small/tall parts and translucent "
    "filament). Show a Light / Balanced / Max table of sliced grams and time before choosing anything heavier.\n"
    "- Without an AMS lite, plan colours layer by layer with pauses first (`scripts/color_layers.py`).\n"
    "- Run the mandatory pre-flight (`scripts/check_gcode3mf.py`) on every sliced file before delivering it."
)


def main():
    if os.environ.get('BAMBU_PRINT_PREP_REMINDER', '1') == '0':
        return
    try:
        prompt = json.load(sys.stdin).get('prompt', '') or ''
    except Exception:
        return
    if WORDS.search(prompt):
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit',
                                                 'additionalContext': CONTEXT}}))


if __name__ == '__main__':
    main()
