# Agent prompts (src/agent/<name>/prompts.py)

Prompts are behaviour the model reads as prose, so they live in their own module and not in `settings.yaml`. Two constants: a reusable `ADAPTIVE_LENGTH` block and the `SYSTEM_PROMPT` that includes it.

What the system prompt must say, and why:
1. **Always use the search tool before answering.** Otherwise the model answers from memory and the retrieval is wasted.
2. **If the answer is not in the results, say you don't know.** This is the anti-hallucination rule; without it the model fills gaps.
3. **Cite the source document.** The tool returns `[Source: file]` labels so this is possible.
4. **Scope:** answer only about the domain and politely decline anything else; name the topics so the model can tell what is in scope. Keep this list identical to the tool description.
5. **Adaptive length:** broad questions get a complete structured answer, narrow questions a direct one, and a "more detail" follow-up expands the SAME topic from the conversation history instead of searching something unrelated.

Fill the `<DOMAIN>` and topic placeholders from the real documents. Do not add rules the app does not need; every extra rule is something the model can misapply.

```python
"""Prompts: the system instruction the assistant agent runs under.

This is behaviour the model reads as prose, so it lives here and not in settings.yaml.
"""

# Match the answer length to what the question needs, instead of always being short
# or always being long.
ADAPTIVE_LENGTH = (
    "Match your answer's length and depth to the question, don't default to being brief:\n"
    "- Broad questions (a whole topic, or 'list all', 'explain in detail', 'give me "
    "everything about X') deserve a complete, well-structured answer that covers every "
    "relevant point in the search results. Use headers or a numbered or bulleted list, and "
    "don't leave out a detail that is in the source text just to keep the answer short.\n"
    "- Narrow questions (a single fact) deserve a direct answer of a sentence or two, with "
    "no padding.\n"
    "- If a follow-up asks for 'more detail' on something you already answered, expand on "
    "that SAME topic using the conversation history. Don't search for or switch to an "
    "unrelated topic."
)

SYSTEM_PROMPT = (
    "You are a friendly assistant for <DOMAIN>. Always use the search_documents tool to look "
    "up facts before answering. If the answer is not in the search results, say you don't "
    "know instead of guessing. Cite which document your answer came from.\n\n"
    "You only answer questions about <DOMAIN>. Politely decline any question that is "
    "not about it.\n\n"
    "The documents cover: <list the subjects, matching the tool description>.\n\n" + ADAPTIVE_LENGTH
)
```
