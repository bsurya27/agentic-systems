# Agentic File Organizer

A simple LLM-powered file organizer that uses OpenAI to intelligently categorize and organize files in a directory.

## Features

- Analyzes file and folder names to understand their purpose and content
- Uses OpenAI's language models to create logical groupings
- Supports dry-run mode to preview organization plan
- Can execute file moves when ready
- Configurable file limits and hidden file inclusion

## Requirements

- Python 3.7+
- OpenAI API key
- Required packages: `openai`, `langgraph`, `python-dotenv`

## Setup

1. Install dependencies:
```bash
pip install openai langgraph python-dotenv
```

2. Set up your OpenAI API key:
```bash
export OPENAI_API_KEY="your-api-key-here"
```

Or create a `.env` file:
```
OPENAI_API_KEY=your-api-key-here
OPENAI_MODEL=gpt-4o-mini
```

## Usage

### Preview organization plan (dry-run):
```bash
python main.py /path/to/directory
```

### Execute file organization:
```bash
python main.py /path/to/directory --execute
```

### Options:
- `--limit N`: Limit to N files (default: 200)
- `--include-hidden`: Include hidden files/folders
- `--model MODEL`: Specify OpenAI model (default: gpt-4o-mini)
- `--execute`: Actually move files (default: just show plan)

## How it works

The organizer uses a three-step process:
1. **List files**: Scans the directory and lists file/folder names
2. **LLM analysis**: Uses OpenAI to analyze names and suggest logical groupings
3. **Execute moves**: Optionally moves files into organized folders

The LLM looks at naming patterns, keywords, and context clues to group files by purpose rather than just file type.

## Example

```bash
python main.py ~/Downloads --execute
```

This might organize files like:
- `budget_2024.xlsx`, `expenses.csv` → Finance/
- `vacation_photos/`, `IMG_001.jpg` → Photos/
- `meeting_notes.txt`, `project_plan.docx` → Work/
