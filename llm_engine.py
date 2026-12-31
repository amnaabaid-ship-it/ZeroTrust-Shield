import json
import time
from urllib.request import Request, urlopen

OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
MODEL_NAME = "qwen3:0.6b"


class LLMError(Exception):
    pass


def generate_response(system_prompt, user_prompt):

    payload = {
        "model": MODEL_NAME,
        "system": system_prompt,
        "prompt": user_prompt,
        "stream": False,
        "keep_alive": "30m",
        "think": False,
        "options": {
            "temperature": 0.1,
            "num_predict": 150,
            "num_ctx": 2048
        }
    }

    request = Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    started = time.perf_counter()

    try:

        with urlopen(request, timeout=120) as response:

            data = json.loads(
                response.read().decode("utf-8")
            )

        answer = data.get("response", "").strip()

        if not answer:
            raise LLMError("Empty AI response")

        return {
            "response": answer,
            "model": data.get("model", MODEL_NAME),
            "generated_tokens": data.get("eval_count", 0),
            "processing_time": round(
                time.perf_counter() - started, 2
            ),
            "source": "Actual local LLM inference"
        }

    except Exception as error:

        raise LLMError(
            f"LLM request failed: {error}"
        ) from error


if __name__ == "__main__":

    result = generate_response(
        "You are an e-commerce customer support assistant. "
        "Answer using only supplied facts.",
        "Order ID 1234, Status shipped. "
        "Generate a short customer response."
    )

    print("AI Model:", result["model"])
    print("Response:", result["response"])
    print("Generated Tokens:", result["generated_tokens"])
    print("Processing Time:", result["processing_time"])
    print("Source:", result["source"])
    print("LLM CONNECTION SUCCESSFUL")