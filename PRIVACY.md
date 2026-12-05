# Privacy

NovelClaw is a public open-source project at [github.com/Louis0719/NovelClaw](https://github.com/Louis0719/NovelClaw). The repository as a whole is MIT. The 天命 skill tree (`skills/tianming-novel-system/` and the same files inside the `tianming-novel-system` plugin) stays CC BY-NC-SA 4.0, author 子夜. This file is the privacy notice for that repository and for the three plugins in the self-hosted Codex marketplace `novelclaw-marketplace` (`moshu`, `novel-reader`, `tianming-novel-system`).

There is no separate company, product account, or NovelClaw-operated server behind this repository. The names already used in the repo are the copyright line in `LICENSE` (“Louis Z”) and the marketplace author “Louis / 来财” ([github.com/Louis0719](https://github.com/Louis0719)).

## What runs on your machine

- **moshu** and **tianming-novel-system** are instruction files for your own Codex (or other agent) session. They can read and write files in the project you point them at. moshu’s notes, when you use that flow, go in a local `.moshu/` directory inside that project. Those files stay where you put them.
- **novel-reader** includes a local script, `novel_reader.py`. When you run it, Playwright on your machine opens the URL you passed in (the script’s built-in paths are public novel sites such as 17K). `fetch` for 番茄小说 and 七猫 is a plain HTTPS GET from your machine to that site’s public book page or catalog endpoint. The request leaves from your network. The script does not add an account, a cookie jar, or a call back to this repository.
- The local workbench under `skills/NovelClaw` is separate from those three plugins. Its vector-store setup turns Chroma anonymized telemetry off (`anonymized_telemetry=False`). If you copy `.env.example` to `.env`, API keys and optional Redis or MongoDB settings stay in your environment. Do not commit `.env`.

## What this repository does not receive

This repository does not collect telemetry, does not run a NovelClaw account system, and does not receive the prompts you send to a model. Text you submit through Codex CLI, or through a model provider you configure (the examples name OpenAI, DeepSeek, MiniMax, and others), is handled by that provider under their own terms.

If you use novel-reader, the site you open sees a normal browser request from you. That site’s policy applies to that request. Anything the script prints can later be pasted into a model by you or by your agent; that step is the model provider’s processing, not a NovelClaw service.

## Contact

Questions about this notice: open a GitHub issue at <https://github.com/Louis0719/NovelClaw/issues>.
