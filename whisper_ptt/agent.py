import json
import logging
import urllib.request
from pathlib import Path

log = logging.getLogger(__name__)

_SYSTEM = (
    "You are a writing assistant. The user dictated the text below as a voice brain dump. "
    "Reformat it to match their writing style shown in the examples. "
    "Rules: if it's already clean, return it unchanged. "
    "Fix structure (bullets, line breaks, paragraphs) only where needed. "
    "Match tone and format from the examples. "
    "Never add content that wasn't spoken. "
    "Return ONLY the reformatted text — no commentary, no explanation."
)


class AgentProcessor:
    def __init__(self, cfg) -> None:
        self.cfg = cfg
        self._knowledge = self._load_knowledge_base()
        if self._knowledge:
            log.info("Knowledge base loaded (%d chars)", len(self._knowledge))
        else:
            log.warning("Knowledge base empty — agent will use generic formatting")

    def _load_knowledge_base(self) -> str:
        kb_dir = Path(__file__).parent / self.cfg.agent.knowledge_base_dir
        if not kb_dir.exists():
            return ""
        parts: list[str] = []
        for f in sorted(kb_dir.glob("*.txt")):
            try:
                content = f.read_text(encoding="utf-8").strip()
            except OSError as exc:
                log.warning("Could not read knowledge base file %s: %s", f.name, exc)
                continue
            if content:
                parts.append(f"=== {f.stem} ===\n{content}")
        return "\n\n".join(parts)

    def process(self, text: str) -> str:
        try:
            return self._call_ollama(text)
        except Exception as exc:
            log.warning("Ollama unavailable (%s) — injecting raw", exc)
            return text

    def _call_ollama(self, text: str) -> str:
        prompt = (
            f"{_SYSTEM}\n\n"
            f"--- STYLE EXAMPLES ---\n{self._knowledge}\n\n"
            f"--- DICTATED TEXT ---\n{text}"
        )
        payload = json.dumps({
            "model": self.cfg.agent.model,
            "prompt": prompt,
            "stream": False,
        }).encode()
        req = urllib.request.Request(
            f"{self.cfg.agent.ollama_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        timeout = self.cfg.agent.ollama_timeout_seconds
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        return data["response"].strip()
