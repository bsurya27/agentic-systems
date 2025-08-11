from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, TypedDict
from dotenv import load_dotenv

from langgraph.graph import START, END, StateGraph

try:
    from openai import OpenAI
except Exception:  # pragma: no cover
    OpenAI = None  # type: ignore

load_dotenv()
class State(TypedDict, total=False):
    root: str
    limit: int
    include_hidden: bool
    model: str
    execute: bool
    names: List[str]
    plan: Dict[str, Any]
    moved: List[str]
    error: str


def _list_names(state: State) -> State:
    root = Path(state["root"]).resolve()
    limit = int(state.get("limit", 200))
    include_hidden = bool(state.get("include_hidden", False))

    if not root.exists() or not root.is_dir():
        state["error"] = f"not a directory: {root}"
        return state

    names: List[str] = []
    for child in root.iterdir():
        if not include_hidden and child.name.startswith("."):
            continue
        names.append(child.name)
        if len(names) >= limit:
            break
    state["names"] = sorted(names)
    return state


def _llm_suggest(state: State) -> State:
    if OpenAI is None:
        state["error"] = "openai package not available"
        return state

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        state["error"] = "OPENAI_API_KEY not set"
        return state

    client = OpenAI()
    model = state.get("model") or os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    prompt = (
        "You are a smart file organizing assistant.\n"
        "Analyze the file and folder names to understand their PURPOSE and CONTENT, not just file type.\n"
        "Look at naming patterns, keywords, and context clues to group files logically.\n"
        "Examples:\n"
        "- 'budget_2024.xlsx', 'expenses.csv' -> Finance\n"
        "- 'vacation_photos', 'IMG_001.jpg' -> Photos\n"
        "- 'meeting_notes.txt', 'project_plan.docx' -> Work\n"
        "- 'game_save.dat', 'minecraft_world' -> Gaming\n"
        "- 'recipe_book.pdf', 'shopping_list.txt' -> Personal\n"
        "Create meaningful folder names based on content/purpose, not just file extensions.\n"
        "Return STRICT JSON: {\"groups\": {\"FolderName\": [\"filename\", ...]}}.\n"
        "Use 3-6 logical groups. Do not invent filenames. JSON only, no commentary."
    )

    payload = {
        "root": state["root"],
        "names": state.get("names", []),
    }

    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]

    resp = client.chat.completions.create(model=model, messages=messages, temperature=0)
    content = resp.choices[0].message.content or "{}"

    try:
        plan = json.loads(content)
    except json.JSONDecodeError:
        # try to salvage JSON
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1 and end > start:
            plan = json.loads(content[start : end + 1])
        else:
            state["error"] = "LLM did not return valid JSON"
            return state

    if not isinstance(plan, dict) or "groups" not in plan:
        state["error"] = "Invalid plan format"
        return state

    state["plan"] = plan
    return state


def _execute_moves(state: State) -> State:
    if not state.get("execute", False):
        return state
    
    plan = state.get("plan", {})
    groups = plan.get("groups", {})
    root = Path(state["root"]).resolve()
    moved: List[str] = []
    
    for group_name, file_names in groups.items():
        if not file_names:
            continue
        
        # Create group directory
        group_dir = root / group_name
        group_dir.mkdir(exist_ok=True)
        
        for file_name in file_names:
            src = root / file_name
            dst = group_dir / file_name
            
            if not src.exists():
                continue
            if src == dst:  # already in right place
                continue
            if dst.exists():  # avoid overwriting
                continue
                
            try:
                shutil.move(str(src), str(dst))
                moved.append(f"{file_name} -> {group_name}/")
            except Exception:
                continue
    
    state["moved"] = moved
    return state


def build_graph() -> Any:
    builder = StateGraph(State)
    builder.add_node("list_names", _list_names)
    builder.add_node("llm_suggest", _llm_suggest)
    builder.add_node("execute_moves", _execute_moves)
    builder.add_edge(START, "list_names")
    builder.add_edge("list_names", "llm_suggest")
    builder.add_edge("llm_suggest", "execute_moves")
    builder.add_edge("execute_moves", END)
    return builder.compile()


def organize_files(root: str, *, limit: int = 200, include_hidden: bool = False, model: Optional[str] = None, execute: bool = False) -> Dict[str, Any]:
    graph = build_graph()
    state: State = {"root": root, "limit": limit, "include_hidden": include_hidden, "execute": execute}
    if model:
        state["model"] = model
    out = graph.invoke(state)
    if out.get("error"):
        raise RuntimeError(out["error"])
    
    result = {"plan": out.get("plan", {})}
    if execute and "moved" in out:
        result["moved"] = out["moved"]
    return result
