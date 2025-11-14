# Repository Guidelines

## Project Structure & Module Organization
`main.py` boots the PyQt6 application, while core logic is separated into `typing_engine.py` (keystroke orchestration), `ai_generator.py` (Gemini prompts), and `config_manager.py` (encrypted settings). The `ui/` package (`main_window.py`, `widgets.py`, `styles.qss`) owns all widget creation and styling—new interface work should remain there and consume services from the root modules. Place new automated checks inside `tests/`, mirroring module names (`tests/test_config_manager.py`), and keep any future assets or screenshots under `ui/assets/` so installers stay lean.

## Build, Test, and Development Commands
- `python -m venv .venv && .venv\Scripts\activate` — create/enter the expected interpreter.
- `pip install -r requirements.txt` — install PyQt6, Google Generative AI, cryptography, and pynput pins.
- `python main.py` — launch the GUI locally to validate UX, shortcut handling, and countdown flow.
- `python -m pytest tests` — run the unit suite once you add it; use `-k module_name` for focused loops.

## Coding Style & Naming Conventions
Follow PEP 8, 4-space indents, and keep the module-level docstring + type-hint style already present in `AITextGenerator`. Files stay `snake_case.py`, classes stay `PascalCase`, and PyQt slots should read like commands (`on_start_clicked`). Limit UI mutations to `ui/`, funnel palette tweaks through `styles.qss`, and run `python -m black .` plus `python -m isort .` before pushing.

## Testing Guidelines
Favor deterministic unit tests on non-UI modules. Mock `google.generativeai.GenerativeModel` to validate prompt parsing, stub `pynput` when exercising `TypingEngine`, and seed `random` so timing math stays predictable. File tests as `tests/test_<module>.py`, describe behaviors in docstrings, and target ≥80 % coverage outside PyQt layers. When UI work cannot be automated, attach screenshots or short clips plus manual steps in the PR checklist.

## Commit & Pull Request Guidelines
The repo currently lacks git history, so adopt Conventional Commits (`feat: add fallback variations`, `chore: bump PyQt6`). Keep commits small and reference touched modules in the body. PRs must describe intent, link issues or task IDs, list the commands you ran (`pip install`, `python main.py`, `pytest`), and include refreshed UI imagery whenever `ui/main_window.py` or `styles.qss` changes. Request another maintainer’s review before merging and avoid force-pushes after feedback unless you coordinate.

## Security & Configuration Tips
`ConfigManager` stores keys under `~/.typing_simulator`; never check that directory into source control or print decrypted values. When experimenting, pass `ConfigManager(config_dir=".tmp_config")` so tests do not overwrite personal secrets. Keep outbound calls scoped to Gemini HTTPS endpoints and open an issue before introducing new services or telemetry.
