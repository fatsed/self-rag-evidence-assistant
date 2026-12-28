import json
from groq.types.chat import ChatCompletionUserMessageParam
from src.config import get_groq_client, missing_api_key_message

client = get_groq_client()

def critique_evidence_chunk(question, chunk):
    """
    Use the language model to evaluate one retrieved evidence chunk.
    """
    if client is None:
        return {
            "evidence_label": "Unknown",
            "evidence_reason": missing_api_key_message(),
        }

    prompt = f"""
        You are evaluating one retrieved evidence chunk for a Self-RAG-style assistant.
        
        Question:
        {question}
        
        Evidence chunk:
        {chunk["text"]}
        
        Evaluate whether this evidence chunk is useful for answering the question.
        
        Return only valid JSON using this exact structure:
        
        {{
          "evidence_label": "Relevant / Partially relevant / Irrelevant",
          "evidence_reason": "One short sentence explaining why."
        }}
        
        Rules:
        - Use Relevant if the evidence directly helps answer the question.
        - Use Partially relevant if the evidence is related but does not fully answer the question.
        - Use Irrelevant if the evidence does not help answer the question.
        - Do not include markdown.
        - Do not include extra text outside the JSON.
        """

    messages: list[ChatCompletionUserMessageParam] = [
        {
            "role": "user",
            "content": prompt,
        }
    ]

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.0,
            response_format={"type": "json_object"},
        )

        critique_text = response.choices[0].message.content.strip()
        result = json.loads(critique_text)
        if not isinstance(result, dict):
            raise ValueError("Evidence critique must be a JSON object")
        if result.get("evidence_label") not in ("Relevant", "Partially relevant", "Irrelevant"):
            raise ValueError("Invalid evidence label")
        reason = result.get("evidence_reason")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Missing evidence reason")
        return {"evidence_label": result["evidence_label"], "evidence_reason": reason.strip()}

    except Exception:
        return {
            "evidence_label": "Unknown",
            "evidence_reason": "Evidence critique failed or returned an invalid response.",
        }

def critique_retrieved_evidence(question, retrieved_chunks):
    """
    Add LLM-based evidence critique labels and reasons to retrieved chunks.
    """
    critiqued_chunks = []

    for chunk in retrieved_chunks:
        critique = critique_evidence_chunk(question, chunk)

        updated_chunk = {
            **chunk,
            "retrieval_label": chunk.get("evidence_label", "Unknown"),
            "evidence_label": critique.get(
                "evidence_label",
                "Unknown"
            ),
            "evidence_reason": critique.get(
                "evidence_reason",
                "No evidence critique reason provided."
            ),
        }

        critiqued_chunks.append(updated_chunk)

    return critiqued_chunks