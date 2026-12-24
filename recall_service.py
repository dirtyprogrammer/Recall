import time
import os

from memory_engine import (
    extract_memories,
    classify_memory,
    resolve_memory_update,
    get_ai_client,
    MODEL_NAME,
)
from memory_store import get_memory_store, DuplicateMemoryError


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
        # Compare with the closest memories only, to save tokens
        existing_memories = store.search_memories(
            user_id, new_memory["fact"], top_k=5
        )

        decision = classify_memory(new_memory, existing_memories)
        action = decision.get("action")

        if action == "IGNORE":
            results.append({
                "action": "IGNORE",
                "reason": decision.get("reason", "")
            })
            continue

        target = None
        if action == "UPDATE":
            target = _find_target(
                decision.get("target_memory"), existing_memories
            )

        if target is None:
            # ADD, or an UPDATE whose target can't be identified
            saved = store.add_memory(user_id, new_memory)
            results.append({"action": "ADD", "memory": saved})
            continue

        updated_memory = resolve_memory_update(target, new_memory)

        try:
            saved = store.update_memory(user_id, target["id"], updated_memory)
        except DuplicateMemoryError:
            # The new fact is already stored, so remove the outdated one
            store.delete_memory(user_id, target["id"])
            saved = None

        results.append({"action": "UPDATE", "memory": saved})

    return results


def _find_target(target, memories):
    """Gemini may name the old memory by object, ID or fact text."""
    if isinstance(target, dict):
        target = target.get("id") or target.get("fact")

    if not target:
        return None

    return next(
        (
            memory for memory in memories
            if memory["id"] == target
            or _normalize_fact(memory["fact"]) == _normalize_fact(target)
        ),
        None
    )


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

    warning = ""

    # 1. Learn from the student's latest message
    try:
        process_conversation(message, user_id)
    except Exception as e:
        warning = f"\n\n⚠️ Memory was not saved: {e}"

    # 2. Retrieve relevant memories
    try:
        memories = get_relevant_context(message, user_id=user_id, top_k=5)
    except Exception as e:
        memories = []
        warning += f"\n\n⚠️ Memory could not be read: {e}"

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

    return response.text + warning
