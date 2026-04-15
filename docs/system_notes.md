# System Notes

## Why I chose this chunk size

I used a chunk size of `700` characters with an overlap of `120`.

That size felt like a practical middle point for this project:

- It is large enough to keep a short policy section or paragraph group together
- It is small enough to avoid sending too much unrelated text into retrieval
- The overlap helps when an important sentence sits near a chunk boundary

I avoided going too large because the retrieved context became noisier, and I avoided going too small because policy statements were getting broken apart too often.

## One retrieval failure case

A failure case I noticed is when a question depends on wording spread across two nearby chunks.

Example:

- One chunk contains the leave duration
- The next chunk contains the exception or approval rule

If retrieval returns only the first chunk strongly, the final answer can miss the exception and sound incomplete. The overlap reduces this problem, but it does not remove it completely.

## One metric I tracked

I tracked `latency_ms` for the `/questions/ask` endpoint.

I chose latency because it is easy to observe during testing and it gives a quick signal about the full pipeline:

- query embedding time
- FAISS retrieval time
- LLM generation time

The API returns `latency_ms` with every answer response.
