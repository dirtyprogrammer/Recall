import time
import os

from memory_engine import (
    extract_memories,
    classify_memory,
    resolve_memory_update,
    get_ai_client,
    MODEL_NAME,
)
from memory_store import get_memory_store


DEFAULT_USER_ID = os.getenv("RECALL_USER_ID", "demo_student")


def _normalize_fact(fact):
    return " ".join(str(fact).strip().lower().split())


def process_conversation(conversation, user_id=DEFAULT_USER_ID):
    """
    Extract memories and apply ADD, UPDATE or IGNORE decisions.
    """

    if not conversation or not conversation.strip():
        return []

    store = get_memory_store()
    new_memories = extract_memories(conversation)

    results = []

    for new_memory in new_memories:
        existing_memories = store.list_memories(user_id)

        decision = classify_memory(
            new_memory,
            existing_memories
        )

        action = decision.get("action")

        if action == "ADD":
            saved = store.add_memory(user_id, new_memory)

            results.append({
                "action": "ADD",
                "memory": saved
            })

        elif action == "UPDATE":
            target_fact = decision.get("target_memory")

            target = next(
                (
                    memory
                    for memory in existing_memories
                    if _normalize_fact(memory.get("fact", ""))
                    == _normalize_fact(target_fact or "")
                ),
                None
            )

            if target is None:
                results.append({
                    "action": "UPDATE_SKIPPED",
                    "reason": "Target memory could not be matched."
                })
                continue

            updated_memory = resolve_memory_update(
                target,
                new_memory
            )

            saved = store.update_memory(
                user_id,
                target["id"],
                updated_memory
            )

            results.append({
                "action": "UPDATE",
                "memory": saved
            })

        else:
            results.append({
                "action": "IGNORE",
                "reason": decision.get("reason", "")
            })

    return results


def get_relevant_context(query, user_id=DEFAULT_USER_ID, top_k=5):
    """
    Retrieve semantically relevant saved memories.
    """

    if not query or not query.strip():
        return []

    store = get_memory_store()

    return store.search_memories(
        user_id=user_id,
        query=query,
        top_k=top_k
    )


def get_saved_memories(user_id=DEFAULT_USER_ID):
    """Return all saved memories for a student."""

    store = get_memory_store()
    return store.list_memories(user_id)


def delete_saved_memory(memory_id, user_id=DEFAULT_USER_ID):
    """Delete one saved memory."""

    store = get_memory_store()

    return store.delete_memory(
        user_id,
        memory_id
    )


def generate_with_retry(client, prompt, max_retries=3):
    for attempt in range(max_retries):
        try:
            return client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt
            )

        except Exception as e:
            error = str(e).lower()

            is_temporary = (
                "503" in error
                or "unavailable" in error
                or "high demand" in error
            )

            if not is_temporary or attempt == max_retries - 1:
                raise

            wait_time = 2 ** (attempt + 1)
            print(
                f"Gemini temporarily unavailable. "
                f"Retrying in {wait_time} seconds..."
            )
            time.sleep(wait_time)

def chat_with_recall(message, user_id=DEFAULT_USER_ID):
    """
    Process a student's message, retrieve useful memories,
    and generate a personalized study response.
    """

    if not message or not message.strip():
        return "Please enter a question."

    # 1. Learn from the student's latest message
    process_conversation(message, user_id)

    # 2. Retrieve relevant memories
    memories = get_relevant_context(
        message,
        user_id=user_id,
        top_k=5
    )

    memory_context = "\n".join(
        f"- {memory['fact']}"
        for memory in memories
    )

    if not memory_context:
        memory_context = "No relevant saved memories."

    # 3. Generate a response using Gemini
    prompt = f"""
You are Recall, an intelligent AI study buddy.

Help the student understand academic topics clearly.

Use simple English and explain concepts step by step.
Give examples when useful.

Relevant information remembered about the student:
{memory_context}

Student's current message:
{message}

Instructions:
- Answer the student's actual question.
- Use saved memories only when relevant.
- Adapt explanations to the student's learning needs.
- Never invent personal information.
- Do not mention memories unnecessarily.
"""

    client = get_ai_client()

    response = generate_with_retry(client, prompt)

    return response.text
