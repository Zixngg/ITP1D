"""
Group 13
Wang Zixing (1011872)
Tan Zi Ning (1011991)
Ng Jun Hao (1011764)
"""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from ticketing_layout import show_ticket_page

# Load mylibrary.py from the same folder as this file.
library_path = Path(__file__).resolve().with_name("mylibrary.py")
library_spec = spec_from_file_location("ticketing_mylibrary", library_path)
mylibrary = module_from_spec(library_spec)
library_spec.loader.exec_module(mylibrary)

show_ticket_page(mylibrary)