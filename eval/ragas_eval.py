"""Retrieval-quality eval with RAGAS.

Scores the RAG layer on a small labeled question set using LLM-graded metrics:
  - context_precision: are the retrieved chunks relevant to the question?
  - context_recall:    do the retrieved chunks cover the reference answer?
  - faithfulness:      is the generated answer grounded in the retrieved chunks?

Requires the eval extras and a Claude key:
    uv sync --extra eval
    uv run python -m eval.ragas_eval
"""

from __future__ import annotations

# A small gold set: question + a reference answer grounded in the KB.
EVAL_SET = [
    {
        "question": "How long do I have to get a full refund after upgrading?",
        "reference": "You can get a full refund within 14 days of the purchase or upgrade charge.",
    },
    {
        "question": "What happens after too many failed login attempts?",
        "reference": "The account locks for 30 minutes after five failed attempts; it clears automatically or via a password reset.",
    },
    {
        "question": "What is the API rate limit on the Pro plan?",
        "reference": "120 requests per minute per key on Pro; exceeding it returns HTTP 429 with a Retry-After header.",
    },
    {
        "question": "Can I use the Slack integration on the Free plan?",
        "reference": "No — integrations require the Pro or Business plan.",
    },
    {
        "question": "How do I permanently delete a workspace and how long until data is gone?",
        "reference": "Deleting a workspace starts a 30-day recovery window; after that data is permanently deleted, and backups are purged within a further 90 days.",
    },
]


def build_samples() -> list[dict]:
    """Retrieve contexts and generate an answer for each eval question."""
    from triage_agent.agent.llm import build_client
    from triage_agent.config import settings
    from triage_agent.knowledge.retriever import format_context, retrieve

    client = build_client()
    samples = []
    for item in EVAL_SET:
        chunks = retrieve(item["question"])
        contexts = [c.text for c in chunks]
        msg = client.messages.create(
            model=settings.triage_model,
            max_tokens=400,
            system="Answer the question using ONLY the provided context. Be concise.",
            messages=[
                {
                    "role": "user",
                    "content": f"Context:\n{format_context(chunks)}\n\nQuestion: {item['question']}",
                }
            ],
        )
        answer = next((b.text for b in msg.content if b.type == "text"), "")
        samples.append(
            {
                "user_input": item["question"],
                "response": answer,
                "retrieved_contexts": contexts,
                "reference": item["reference"],
            }
        )
    return samples


def main() -> None:
    from langchain_anthropic import ChatAnthropic
    from ragas import EvaluationDataset, evaluate
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import Faithfulness, LLMContextPrecisionWithReference, LLMContextRecall

    from triage_agent.config import settings

    dataset = EvaluationDataset.from_list(build_samples())
    llm = LangchainLLMWrapper(ChatAnthropic(model=settings.triage_model, max_tokens=1024))

    result = evaluate(
        dataset=dataset,
        metrics=[
            LLMContextPrecisionWithReference(),
            LLMContextRecall(),
            Faithfulness(),
        ],
        llm=llm,
    )
    print(result)


if __name__ == "__main__":
    main()
