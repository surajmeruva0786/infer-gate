"""Use the OpenAI client with a local InferGate bearer key."""

import argparse
import os

from openai import OpenAI


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--model", default="qwen2.5-0.5b-instruct")
    parser.add_argument("prompt", nargs="?", default="Say hello.")
    args = parser.parse_args()
    with OpenAI(
        base_url=args.base_url, api_key=os.environ["INFERGATE_API_KEY"], max_retries=0
    ) as client:
        response = client.chat.completions.create(
            model=args.model,
            messages=[{"role": "user", "content": args.prompt}],
            stream=False,
        )
        print(response.model, response.choices[0].message.content)


if __name__ == "__main__":
    main()
