"""Run the evaluation: ask the real assistant every test question and score the answers with a judge model.

Two scores for each answer, both given by an LLM judge:
  correctness   does the answer match the reference answer in dataset.py?
  groundedness  is every claim supported by the passages the search found (nothing made up)?

The questions go to LangSmith as a dataset (created the first time, then reused) and the scores
appear there as an experiment, so you can compare runs after a change.
The judge is a model from a different provider than the app (settings.yaml evals.judge_model, called
through OpenRouter), so the app does not mark its own homework.
"""

import logging
import uuid

from langchain_openai import ChatOpenAI
from langsmith import Client
from openevals.llm import create_llm_as_judge
from openevals.prompts import CORRECTNESS_PROMPT, RAG_GROUNDEDNESS_PROMPT

from src.agent.hr_assistant.cache_middleware import saved
from src.core.config import settings
from src.evaluation.dataset import TEST_CASES
from src.service.retrieval.reranker.reranking import rerank
from src.service.retrieval.retrieval_pipeline import ask, build_agent
from src.service.retrieval.vector_store.qdrant_service import get_retriever, load_vector_store
from src.utils.exceptions import MissingSettingError

logger = logging.getLogger(__name__)


def build_judge() -> ChatOpenAI:
    """The judge model, reached through OpenRouter. Temperature 0 so the same answer gets the same score."""
    if not settings.OPENROUTER_API_KEY:
        raise MissingSettingError("OPENROUTER_API_KEY")
    if not settings.OPENROUTER_BASE_URL:
        raise MissingSettingError("OPENROUTER_BASE_URL")
    return ChatOpenAI(
        model=settings.JUDGE_MODEL,
        base_url=settings.OPENROUTER_BASE_URL,
        api_key=settings.OPENROUTER_API_KEY,
        temperature=0,
    )


def get_or_create_dataset(client: Client):
    """Upload the test questions to LangSmith the first time, then reuse the same dataset."""
    name = settings.EVAL_DATASET_NAME
    if client.has_dataset(dataset_name=name):
        logger.info("Using the existing LangSmith dataset", extra={"event": "eval_dataset_reused", "dataset": name})
        return client.read_dataset(dataset_name=name)

    logger.info("Creating the LangSmith dataset", extra={"event": "eval_dataset_created", "dataset": name})
    dataset = client.create_dataset(dataset_name=name)
    client.create_examples(
        dataset_id=dataset.id,
        examples=[
            {"inputs": {"question": case["question"]}, "outputs": {"answer": case["answer"]}}
            for case in TEST_CASES
        ],
    )
    return dataset


def run_evaluation():
    """Ask every test question and score the answers. Returns the LangSmith experiment results."""
    client = Client()
    dataset = get_or_create_dataset(client)

    saved.clear()  # a saved answer would skip the search, and the score should measure the real pipeline
    agent = build_agent(use_memory=False)
    vector_store = load_vector_store(settings.QDRANT_COLLECTION_NAME)
    retriever = get_retriever(vector_store, k=settings.RERANK_CANDIDATE_K, filter_categories=settings.HR_POLICY_CATEGORIES)

    def answer_question(inputs: dict) -> dict:
        """Ask one question in a new chat. Also repeat the search the tool does, to know what the answer was based on."""
        question = inputs["question"]
        answer = ask(agent, question, thread_id=uuid.uuid4().hex)
        best_passages = rerank(question, retriever.invoke(question), top_n=settings.TOP_K)
        context = "\n\n".join(passage.page_content for passage in best_passages)
        return {"answer": answer, "context": context}

    judge = build_judge()
    correctness_judge = create_llm_as_judge(prompt=CORRECTNESS_PROMPT, feedback_key="correctness", judge=judge)
    groundedness_judge = create_llm_as_judge(prompt=RAG_GROUNDEDNESS_PROMPT, feedback_key="groundedness", judge=judge)

    def groundedness(outputs: dict, **kwargs) -> dict:
        """Score the answer against the passages the search found."""
        return groundedness_judge(outputs={"answer": outputs["answer"]}, context=outputs["context"])

    logger.info("Running the evaluation", extra={"event": "eval_started", "questions": len(TEST_CASES), "judge": settings.JUDGE_MODEL})
    return client.evaluate(
        answer_question,
        data=dataset.name,
        evaluators=[correctness_judge, groundedness],
        experiment_prefix="hr-policy-eval",
        description="HR policy assistant: correctness and groundedness",
    )
