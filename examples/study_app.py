"""Rehearse a local study chat and an optional selected-model outage."""

import argparse
import os
import sys

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

SMALL = "qwen2.5-0.5b-instruct"
LARGE = "qwen2.5-1.5b-instruct"
QUESTION = "In one short sentence, explain why the Moon shines."
FOLLOW_UP = "Give one everyday analogy for that explanation."
STATUS_HINTS = {
    400: "Check the request and shorten the conversation if it exceeds the model context.",
    401: "Check the gateway bearer token and reconnect.",
    413: "Shorten the conversation and try again.",
    429: "Wait before trying again.",
    503: "The selected model is unavailable. Start its backend or explicitly choose another model.",
    504: "The gateway timed out. Try again when the backend responds.",
}


def complete(client, model, messages):
    raw = client.chat.completions.with_raw_response.create(
        model=model,
        messages=messages,
        stream=False,
        temperature=0,
        max_tokens=64,
    )
    result = raw.parse()
    answer = result.choices[0].message.content if result.choices else None
    backend = raw.headers.get("x-infergate-backend")
    if (
        result.model != model
        or not answer
        or not answer.strip()
        or backend != "llama.cpp"
        or raw.headers.get("x-infergate-fallback") != "none"
        or not raw.headers.get("x-request-id")
    ):
        raise RuntimeError(
            "Expected a nonempty reply and metadata for the pinned model."
        )
    print(f"200 {result.model} via {backend}", flush=True)
    return answer


def rehearse(client, outage=False):
    aliases = {model.id for model in client.models.list()}
    if not {SMALL, LARGE}.issubset(aliases):
        raise RuntimeError("Model discovery must return both manual Qwen aliases.")
    print(f"200 discovered {SMALL} and {LARGE}", flush=True)
    messages = [{"role": "user", "content": QUESTION}]
    if outage:
        try:
            complete(client, SMALL, messages)
        except APIStatusError as error:
            if error.status_code != 503:
                raise
            print(f"Expected {error_message(error)}", flush=True)
        else:
            raise RuntimeError("Expected 503 for the stopped small-model backend.")
        print("Explicitly selecting the large model.", flush=True)
    else:
        answer = complete(client, SMALL, messages)
        complete(
            client,
            SMALL,
            [
                *messages,
                {"role": "assistant", "content": answer},
                {"role": "user", "content": FOLLOW_UP},
            ],
        )
    complete(client, LARGE, messages)


def error_message(error):
    hint = STATUS_HINTS.get(error.status_code, "Check the gateway and try again.")
    details = [f"HTTP {error.status_code}. {hint}"]
    if error.status_code == 429:
        retry_after = error.response.headers.get("retry-after", "")
        if retry_after.isascii() and retry_after.isdecimal():
            details.append(f"Retry after {retry_after} seconds.")
    if error.request_id:
        details.append(f"Request ID {error.request_id}.")
    return " ".join(details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument(
        "--expect-small-unavailable",
        action="store_true",
        help="After stopping the test deployment's small backend, require HTTP 503 for it.",
    )
    args = parser.parse_args()
    token = os.environ.get("INFERGATE_API_KEY")
    if not token:
        parser.error("Set INFERGATE_API_KEY to the gateway's bearer token.")

    try:
        with OpenAI(
            base_url=args.base_url, api_key=token, max_retries=0, timeout=35
        ) as client:
            rehearse(client, outage=args.expect_small_unavailable)
    except APIStatusError as error:
        print(error_message(error), file=sys.stderr)
        return 1
    except APITimeoutError:
        print("The client timed out waiting for the gateway.", file=sys.stderr)
        return 1
    except APIConnectionError:
        print(
            "Could not connect. Check the gateway address and start the gateway.",
            file=sys.stderr,
        )
        return 1
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
