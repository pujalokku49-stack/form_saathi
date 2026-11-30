import json
import os
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ProviderUnavailable(Exception):
    pass


class AssistantProvider(Protocol):
    def reply(self, message: str, scheme: dict | None, language: str) -> str: ...


class DemoProvider:
    def reply(self, message: str, scheme: dict | None, language: str) -> str:
        if scheme:
            if language == "te":
                return (
                    f"{scheme['name_te']} సమాచారం: {scheme['summary_te']} "
                    f"అవసరమైన పత్రాలు: {', '.join(doc['name_te'] for doc in scheme['documents'])}. "
                    f"తాజా వివరాల కోసం అధికారిక మూలం చూడండి: {scheme['official_source']}. "
                    "ఇది మార్గదర్శకం మాత్రమే; ఆమోద హామీ కాదు."
                )
            return (
                f"{scheme['summary']} Required documents include "
                f"{', '.join(doc['name'] for doc in scheme['documents'])}. "
                f"{scheme['assistant_hint']} Official source: {scheme['official_source']}. "
                "This is guidance, not a guarantee of approval."
            )
        if language == "te":
            return (
                "ప్రస్తుతంగా పథకం ఎంపిక చేయబడలేదు. పథకాలను తెరిచి, ఆ పథకానికి సంబంధించిన అర్హత, "
                "పత్రాలు లేదా దరఖాస్తు దశలను అడగండి. మీరు మీ పూర్తి వివరాలు ఇవ్వనవసరం లేదు."
            )
        normalized = message.lower()
        if any(term in normalized for term in ("document", "paper", "proof", "aadhaar")):
            return (
                "Document requirements vary by scheme. Open a scheme under Discover Schemes, then ask "
                "for its document checklist. You can also mark readiness from the Documents page."
            )
        if any(term in normalized for term in ("eligible", "eligibility", "qualify")):
            return (
                "Eligibility checks are scheme-specific. Open a scheme and use Check My Eligibility; "
                "the result only indicates readiness and is not a guarantee of approval."
            )
        if any(term in normalized for term in ("apply", "application", "prepare", "process")):
            return (
                "To prepare an application, open a scheme, review its official procedure, then use "
                "Document Checklist or Application Preparation. This platform does not submit applications."
            )
        return (
            "Ask me about a scheme's benefits, documents, eligibility, or application procedure "
            "after opening a scheme under Discover Schemes."
        )


class OpenAIProvider:
    def __init__(self, api_key: str, model: str, base_url: str):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def reply(self, message: str, scheme: dict | None, language: str) -> str:
        context = "No scheme is currently selected."
        if scheme:
            context = json.dumps({
                "name": scheme["name"],
                "summary": scheme["summary"],
                "benefits": scheme["benefits"],
                "documents": [{"name": d["name"], "purpose": d["purpose"]} for d in scheme["documents"]],
                "procedure": scheme["procedure"],
                "official_source": scheme["official_source"],
                "application_link": scheme["application_link"],
                "assistant_hint": scheme["assistant_hint"],
            }, ensure_ascii=False)
        instructions = (
            "You are FormSaathi, a careful government-scheme information assistant. "
            "Use only the supplied scheme context; never decide eligibility, invent rules, or claim an application was submitted. "
            "Say when the context does not contain an answer. Include the official source when relevant. "
            f"Respond in {'Telugu' if language == 'te' else 'English'} and explain simply. Scheme context: {context}"
        )
        body = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": message},
            ],
            "temperature": 0.2,
        }).encode()
        request = Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=20) as response:
                result = json.loads(response.read())
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise ProviderUnavailable("The configured AI provider could not complete the request.") from exc
        try:
            answer = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderUnavailable("The configured AI provider returned an invalid response.") from exc
        if not isinstance(answer, str) or not answer.strip():
            raise ProviderUnavailable("The configured AI provider returned an empty response.")
        return answer.strip()


def get_ai_provider() -> AssistantProvider:
    provider = os.getenv("FORMSAATHI_LLM_PROVIDER", "demo").lower()
    if provider == "demo":
        return DemoProvider()
    if provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            return DemoProvider()
        return OpenAIProvider(
            api_key=api_key,
            model=os.getenv("FORMSAATHI_LLM_MODEL", "gpt-4o-mini"),
            base_url=os.getenv("FORMSAATHI_LLM_BASE_URL", "https://api.openai.com/v1"),
        )
    raise ProviderUnavailable(f"Unsupported AI provider: {provider}")
