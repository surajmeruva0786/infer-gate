"""Native Ollama text chat for the imported local Qwen pair."""

import hashlib
import re
from dataclasses import replace
from datetime import datetime

import httpx

from src.infergate.llama import PAIR, GatewayError, Llama

OLLAMA_PAIR = tuple(
    replace(model, alias=f"ollama/{model.alias}", port=18434, backend="ollama")
    for model in PAIR
)
IMPORTED_SHA256 = {
    "0.5.gguf": "969a560cd5d289a304ed169d293a9c6687c088ac5390077690d7e567cc938ee7",
    "1.5.gguf": "098cb604ff3cc846891b7e8c00abe4f52f5c6fdc936e21e7e41f2eaf22c1c7cb",
}
EMBEDDED_TEMPLATE_SHA256 = (
    "d5495a1e5db0611132a97e46a65dbb64a642a499421228b9c8b93229097fa9a4"
)
SYSTEM = "You are Qwen, created by Alibaba Cloud. You are a helpful assistant."
TEMPLATE = (
    "{{ range .Messages }}<|im_start|>{{ .Role }}\n{{ .Content }}<|im_end|>\n"
    "{{ end }}<|im_start|>assistant\n"
)
CHAT_TIMEOUT = httpx.Timeout(10, connect=2, read=25)


def tag(deployment):
    return "infergate/" + deployment.alias.split("/", 1)[1] + ":day6"


def messages_for_chat(messages):
    return (
        messages
        if messages[0]["role"] == "system"
        else [
            {"role": "system", "content": SYSTEM},
            *messages,
        ]
    )


def render_chat(messages):
    return (
        "".join(
            f"<|im_start|>{message['role']}\n{message['content']}<|im_end|>\n"
            for message in messages_for_chat(messages)
        )
        + "<|im_start|>assistant\n"
    )


class Ollama:
    def __init__(self, client):
        self.client = client

    async def available(self, deployment):
        try:
            response = await self.client.post(
                deployment.url + "/api/show", json={"model": tag(deployment)}
            )
            data = response.raise_for_status().json()
            source = re.search(
                r"(?m)^FROM [^\r\n]*sha256[:-]([0-9a-f]{64})[\s]*$", data["modelfile"]
            )
            return (
                source is not None
                and source[1] == IMPORTED_SHA256[deployment.file]
                and TEMPLATE in data["modelfile"]
                and (
                    data["template"] == TEMPLATE
                    or hashlib.sha256(data["template"].encode()).hexdigest()
                    == EMBEDDED_TEMPLATE_SHA256
                )
                and not data.get("system")
            )
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            return False

    async def fits(self, deployment, messages, output):
        # UTF-8 bytes bound Qwen byte-level BPE tokens. Reserve one for BOS.
        return (
            len(render_chat(messages).encode("utf-8")) + 1 + output
            <= deployment.context
        )

    async def generate(self, deployment, request, request_id):
        if "grammar" in request:
            raise GatewayError(503, "Ollama does not support the frozen letter grammar")
        settings = {
            "num_ctx": deployment.context,
            "num_predict": request["max_tokens"],
            "num_gpu": 0,
            "stop": ["<|im_end|>", "<|im_start|>"],
        }
        settings.update(
            {key: request[key] for key in ("seed", "temperature") if key in request}
        )
        raw = await Llama(self.client, None).post(
            deployment,
            "/api/chat",
            {
                "model": tag(deployment),
                "messages": messages_for_chat(request["messages"]),
                "stream": False,
                "options": settings,
            },
            timeout=CHAT_TIMEOUT,
        )
        try:
            text = raw["message"]["content"]
            finish = raw["done_reason"]
            if (
                raw["done"] is not True
                or not isinstance(text, str)
                or finish not in ("stop", "length")
                or raw["model"] != tag(deployment)
            ):
                raise ValueError()
            response = {
                "id": f"chatcmpl-{request_id}",
                "object": "chat.completion",
                "created": int(datetime.fromisoformat(raw["created_at"]).timestamp()),
                "model": deployment.alias,
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": text},
                        "finish_reason": finish,
                    }
                ],
            }
            if "prompt_eval_count" in raw and "eval_count" in raw:
                prompt, completion = (
                    int(raw["prompt_eval_count"]),
                    int(raw["eval_count"]),
                )
                response["usage"] = {
                    "prompt_tokens": prompt,
                    "completion_tokens": completion,
                    "total_tokens": prompt + completion,
                }
            return response
        except (KeyError, ValueError, TypeError, OverflowError):
            raise GatewayError(502, "Invalid inference backend response") from None
