import json
import asyncio
from prompt_toolkit.input import create_input
from prompt_toolkit.keys import Keys
from rich.console import Console
from rich.panel import Panel
from rich.theme import Theme
from ascii_logo import ASCII_LOGO_SMALL

custom_theme = Theme({
    "link": "#76b900",
    "repr.number": "bold",
    "welcome_panel": "#507050 on #F0F0F0",
    "welcome_panel_border": "bold #76b900 on #F0F0F0",
    "prompt_question_title": "bold white on #76b900",
    "prompt_question_description": "white on #505050",
    "prompt_question": "bold #76b900",
    "prompt_question_hint": "#76b900",
    "prompt_option_style_highlighted": "bold #76b900 on white blink",
    "prompt_option_style_normal": "#F0F0F0 on #B0B0B0",
    "prompt_option_description": "white on #505050",
})

# Styling
CONSOLE_WIDTH = 80

console = Console(width=CONSOLE_WIDTH, theme=custom_theme)


def load_cli_config():
    with open("test.json", "r") as f:
        return json.load(f)


config = load_cli_config()

WELCOME_PANEL_CONTENT = f"""
{ASCII_LOGO_SMALL}
{config.get('project_description', '')}\n
[bold]GitHub[/bold]: {config.get('project_github_url', '')}
[bold]Documentation[/bold]: {config.get('project_documentation_url', '')}
"""


welcome_panel = Panel(
    WELCOME_PANEL_CONTENT,
    title=f"Welcome to the {config.get('project_name', '')} v{config.get('project_version', '')} installation wizard",
    subtitle=config.get('project_copyright', ''),   
    style="welcome_panel",
    border_style="welcome_panel_border"
)
console.print(welcome_panel)
console.print()


def _select_option(selector_type: str, prompt: str) -> None:
    pass


def _display_prompt_header(idx: int, title: str, description: str) -> None:
    console.print(f"{idx}. {title}", style="prompt_question_title", justify="center")
    console.print(description, style="prompt_question_description", justify="left")
    console.print()


def _display_question_body(selector_type: str, prompt: str, blinking: bool = False) -> None:
    console.print(prompt, style="prompt_question", justify="left")
    if selector_type == "single_choice":    
        console.print("(Use arrow or number keys to navigate, press [bold]Enter[/bold] to select)", style="prompt_question_hint")
    elif selector_type == "multi_choice":
        console.print("(Use arrow or number keys to navigate, press [bold]Space[/bold] to select, press [bold]Enter[/bold] to confirm)", style="prompt_question_hint")
    else:
        raise ValueError(f"Invalid selector type: {selector_type}")


def _get_options_width(options: list[dict]) -> int:
    return max([len(option['option']) for option in options])


def _display_options(options: list[dict], idx_selected: set[int], idx_hilighted: int) -> None:
    width = _get_options_width(options) + 2
    for idx, option in enumerate(options):
        option_style = "prompt_option_style_highlighted" if idx == idx_hilighted else "prompt_option_style_normal"
        char_selected = "*" if idx in idx_selected else " "
        console.print(f"({option['key']}) {char_selected} ", end="", width=width)
        console.print(option['option'], style=option_style, justify="center", width=width)
    console.print()
    console.print(options[idx_hilighted]['description'], style="prompt_option_description", justify="center")


def _move_cursor_up(n: int) -> None:
    print("\033[A" * n, end="")


async def process_multi_choice_selection(idx, question: dict) -> set[int]:
    prompt = question.get('prompt', '')
    title = question.get('title', prompt)
    description = question.get('description', '')
    default_id = question.get('default_id', None)
    options = question['options']
    keys = [option['key'] for option in options]

    _display_prompt_header(idx, title, description)
    _display_question_body("multi_choice", prompt, blinking=True)
    if default_id is not None:
        idx_selected = {next((idx for idx, option in enumerate(options) if option['id'] == default_id), None)}
    else:
        idx_selected = set()

    idx_hilighted = 0
    _display_options(options, idx_selected, idx_hilighted)

    done = asyncio.Event()
    input = create_input()

    def _keys_ready():
        nonlocal idx_hilighted
        n_options = len(options)

        for key_press in input.read_keys():
            if key_press.key == Keys.Enter:
                done.set()
            elif key_press.key == ' ':
                if idx_hilighted in idx_selected:
                    idx_selected.remove(idx_hilighted)
                else:
                    idx_selected.add(idx_hilighted)
            elif key_press.key == Keys.Up:
                idx_hilighted = max(0, idx_hilighted - 1)
            elif key_press.key == Keys.Down:
                idx_hilighted = min(n_options - 1, idx_hilighted + 1)
            elif key_press.key in keys:
                idx_hilighted = keys.index(key_press.key)

        _move_cursor_up(n_options + 2)
        _display_options(options, idx_selected, idx_hilighted)

    with input.raw_mode():
        with input.attach(_keys_ready):
            await done.wait()

    return idx_selected

async def process_single_choice_selection(idx, question: dict) -> int:
    prompt = question.get('prompt', '')
    title = question.get('title', prompt)
    description = question.get('description', '')
    default_id = question.get('default_id', None)
    options = question['options']
    keys = [option['key'] for option in options]

    _display_prompt_header(idx, title, description)
    _display_question_body("single_choice", prompt, blinking=True)
    if default_id is not None:
        idx_selected = next((idx for idx, option in enumerate(options) if option['id'] == default_id), None)
    else:
        idx_selected = 0

    idx_hilighted = idx_selected
    _display_options(options, {idx_selected}, idx_hilighted)

    done = asyncio.Event()
    input = create_input()

    def _keys_ready():
        nonlocal idx_hilighted
        nonlocal idx_selected
        n_options = len(options)

        for key_press in input.read_keys():
            if key_press.key == Keys.Enter:
                done.set()
            elif key_press.key == Keys.Up:
                idx_hilighted = max(0, idx_hilighted - 1)
            elif key_press.key == Keys.Down:
                idx_hilighted = min(n_options - 1, idx_hilighted + 1)
            elif key_press.key in keys:
                idx_hilighted = keys.index(key_press.key)
        
        idx_selected = idx_hilighted
        _move_cursor_up(n_options + 2)
        _display_options(options, {idx_selected}, idx_hilighted)

    with input.raw_mode():
        with input.attach(_keys_ready):
            await done.wait()

    return idx_selected

selection_questions = config['selection_questions']
for idx, question in enumerate(selection_questions):
    type = question['type']
    if question.get('available_if', None) is not None:
        if_question = question['question_id']
        if_options = question['option_ids_selected']
        if if_question in indices:
            continue
        else:
            continue

    if type == 'single_choice':
        index = asyncio.run(process_single_choice_selection(idx + 1, question))
        print(index)
    elif type == 'multi_choice':
        indices = asyncio.run(process_multi_choice_selection(idx + 1, question))
        print(indices)