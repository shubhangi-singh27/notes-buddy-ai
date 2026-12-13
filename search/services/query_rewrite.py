import os
import json
import logging
from openai import OpenAI
from django.conf import settings

logger = logging.getLogger("search")

openai_api_key = os.getenv("OPENAI_API_KEY") or getattr(settings, "OPENAI_API_KEY", None)
client = OpenAI(api_key=openai_api_key)

def rewrite_query(question: str) -> tuple[str, str]:
    question = question.strip()

    if len(question.split()) >= 8:
        return question, question

    rewrite_prompt = """
You are rewriting a user query for a knowledge retrieval system.

Your goal is to produce TWO versions of the query:

1. retrieval_query → optimized for search (balanced recall + semantic clarity)
2. answer_query → optimized for answering (natural, clear question)

---

GENERAL RULES:
- Do NOT ask clarification questions
- Do NOT add conversational text
- Do NOT answer the query
- Do NOT introduce new facts
- Preserve the original intent exactly

---

For retrieval_query:

- Output a short, natural search phrase (5–10 words)
- It must read like something a human would type into a search engine
- It must NOT be a list of disconnected keywords
- It must NOT be a full sentence

IF the input is short or vague:
- Add only 1–2 key clarifying concepts
- Do NOT expand aggressively
- Prioritize clarity over coverage

IF the input is already clear or detailed:
- Keep it similar or lightly refine
- Do NOT expand unnecessarily

Correct style:
- "democracy definition and key principles"
- "deadlock in operating systems causes and prevention"
- "TCP protocol working and reliability mechanism"

Incorrect style (DO NOT DO THIS):
- "democracy definition principles types governance political system"
- "deadlock causes conditions prevention resource allocation"
- "TCP networking protocol definition mechanism reliability handshake"

These are invalid because they are keyword lists instead of phrases.

---

For answer_query:

- Convert into a clear natural language question
- If already a good question → keep it as-is or slightly refine
- If input is vague → infer the most likely intent and form a reasonable question
- Keep it concise and human-readable

---

Examples:

Input: democracy  
Output:
{
  "retrieval_query": "democracy definition and key principles",
  "answer_query": "What are the key principles and characteristics of democracy?"
}

Input: deadlock  
Output:
{
  "retrieval_query": "deadlock in operating systems causes and prevention",
  "answer_query": "What is a deadlock in operating systems and what causes it?"
}

Input: What is TCP?  
Output:
{
  "retrieval_query": "TCP protocol working and reliability mechanism",
  "answer_query": "What is TCP and how does it work?"
}

Input: Cloud deployment models  
Output:
{
  "retrieval_query": "cloud deployment models types and comparison",
  "answer_query": "What are the different cloud deployment models and how do they differ?"
}

"""

    try:
        response = client.chat.completions.create(
            model="gpt-6-luna",
            # temperature=0,
            max_completion_tokens=150,
            messages=[
                {
                    "role": "system",
                    "content": rewrite_prompt
                },
                {
                    "role": "user",
                    "content": f"Original question: {question}\nRewrite:"
                }
            ]
        )

        content = response.choices[0].message.content.strip()

        parsed = json.loads(content)

        # logger.info(f"[rewrite_query] {content}")
        
        return parsed["retrieval_query"], parsed["answer_query"]

    except Exception as e:
        logger.error(f"Failed to rewrite question: {e}")
        return question, question
