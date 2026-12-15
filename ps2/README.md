# PS2 – LLMs, chatbot architecture and vector databases

## 1. Self-rating

*A = can code independently, B = can code under supervision, C = little or no understanding*

| Area | Rating |
|---|---|
| LLM | B |
| Deep Learning | B |
| AI | B |
| ML | B |

I've built real projects in these areas. In **SmartTransit AI** I trained an LSTM to forecast
bus passenger demand and a Deep Q-Network to decide bus frequency. In **CodeGuard** I used an
LLM to explain security-scanner findings. I can build features on my own, but I'm still
learning, and I'd want an experienced person to review my design decisions on production
ML work.

---

## 2. How I would build a chatbot using an LLM

An LLM by itself only knows what it was trained on, and it doesn't remember anything between
messages. So to build a useful chatbot – say, one that answers questions about a company's
own documents – I would put a few pieces around the LLM.

```mermaid
flowchart LR
    U[User] --> B[Backend API]
    B --> G1[Input checks]
    G1 --> R[Find relevant<br/>document chunks]
    R <--> V[(Vector DB)]
    R --> P[Build prompt]
    H[(Chat history)] --> P
    P --> L[LLM]
    L --> G2[Output checks]
    G2 --> U
```

**The main components:**

1. **Frontend and backend API** – the chat screen, and an API that receives messages. The API
   also handles login, so we know who the user is and what they're allowed to see.

2. **Documents and the vector database** – before the chatbot goes live, I split the company's
   documents into small chunks, convert each chunk into an embedding (a list of numbers that
   represents its meaning) and store them in a vector database.

3. **Retrieval (RAG)** – when a user asks a question, I convert the question into an embedding
   too, and fetch the few chunks that are most similar in meaning. This is called
   Retrieval-Augmented Generation. It lets the LLM answer from our data instead of guessing.

4. **Chat history** – I save the last few messages so the bot understands follow-up questions
   like "what about the second one?"

5. **Prompt** – I combine instructions ("answer only from the given documents, say if you don't
   know"), the retrieved chunks, the chat history and the user's question, and send it to the LLM.

6. **LLM** – a hosted model like Claude or GPT, or an open-source model if the data can't leave
   the company.

7. **Safety checks** – before the message goes to the LLM, I check it for things like prompt
   injection ("ignore your instructions and…"). After the LLM replies, I check that the answer
   doesn't leak personal or confidential data.

8. **Logging and feedback** – I log questions, answers and response time, and add a thumbs
   up/down button, so I can see where the bot gives wrong answers and improve it.

**My approach:** I would start small – documents, vector DB, retrieval and the LLM – and test
it with 20–30 real questions. Once the answers are good, I'd add chat history, then the safety
checks, then logging. Building it step by step makes it easy to see which part is causing a
bad answer.

**Security points I'd keep in mind:** users shouldn't be able to trick the bot into ignoring
its rules; the bot should only search documents the user is allowed to see (I'd filter this in
the database query, not just tell the LLM in the prompt); and documents themselves can contain
hidden instructions, so retrieved text should be treated as data, not as commands.

---

## 3. Vector databases

### What is a vector database?

A normal database finds **exact** matches – for example, `WHERE email = 'a@b.com'`.
A vector database finds things that are **similar in meaning**.

It works with **embeddings**. An embedding model converts text into a list of numbers. Texts
with similar meaning get similar numbers. For example, *"I forgot my password"* and
*"how do I reset my login?"* use different words, but their embeddings are close to each other.

So a vector database:
1. stores each piece of text along with its embedding and some extra info (like the source file or date),
2. when you search, compares your query's embedding with the stored ones,
3. returns the closest matches.

Comparing against millions of embeddings one by one would be slow, so vector databases use
special indexes (like **HNSW**) to find close matches quickly. The results are approximate,
but fast and accurate enough for real use.

This is exactly what makes the chatbot above work: the vector database finds the right
document chunks for each question.

### Some popular options

| Option | What it is | Good for |
|---|---|---|
| **pgvector** | An extension that adds vector search to PostgreSQL | Teams already using PostgreSQL; small to medium data |
| **Chroma** | Lightweight, easy to set up | Learning and prototypes |
| **Pinecone** | Fully managed cloud service | Large scale without managing servers |
| **Qdrant** | Open-source, can self-host | Larger production apps that need fast filtering |

### Which one I would choose

**Problem:** An internal help-desk chatbot for a company. Employees ask questions like
*"How do I request leave?"* or *"What's the process to get VPN access?"*, and the bot answers
from HR policies, IT guides and internal FAQs – a few thousand documents. Some documents are
only for managers, so the bot must only use documents the employee is allowed to see.

**My choice: pgvector (PostgreSQL)**

- **The company already uses PostgreSQL**, and I work with PostgreSQL every day, so there's no
  new database to learn, host, secure or back up.
- **A few thousand documents is a small amount of data**, and pgvector handles it comfortably.
- **Access control is easy.** I can store the access level next to each chunk and filter with
  a normal `WHERE` clause during the search, so restricted documents never reach the LLM.
- **Everything stays in one place.** Documents, users and embeddings sit in the same database,
  so I can use joins and transactions like in any normal app.

**When I'd choose something else:** if the data grew to many millions of chunks, or search
became slow, I'd move to a dedicated vector database like **Qdrant**. For a quick prototype
on my laptop, I'd use **Chroma**. But for this problem, adding a new system isn't worth it
when PostgreSQL can already do the job.