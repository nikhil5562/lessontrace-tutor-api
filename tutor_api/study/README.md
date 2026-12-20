# Study notes

New to programming? Start with the [30 beginner notes](../../learn/README.md).
Then read these six sheets in order. They describe the build in stages, but the
checkout contains the finished API, including authentication. Paths such as
`tutor/agent.py` are relative to `tutor_api/`. Finish with the
[interview walkthrough](interview.md).

1. **Run it.** Follow the [API setup guide](../README.md) and explore
   `http://127.0.0.1:8000/docs`. Start with public endpoints. Use the tests
   for model-backed routes if you do not want to make paid requests.
2. **Read the sheet** and open each file it names as you go.
3. **Break it on purpose.** Do the exercises in the sheet and read the error
   you get before fixing it.
4. **Rebuild one piece from a blank file.** Close the original, write it
   again, and run the tests. This is the part that makes the project yours.
5. **Answer the interview questions out loud** without looking, then check.

| Step | Sheet | Skills |
| --- | --- | --- |
| 1 | [FastAPI on PostgreSQL](01_fastapi_postgres.md) | HTTP, Pydantic, SQL, migrations, pytest, Docker Compose |
| 2 | [Embeddings and pgvector](02_embeddings_pgvector.md) | Chunking, embeddings, cosine similarity, vector search, retrieval metrics |
| 3 | [Hybrid search and cited answers](03_hybrid_search_langchain.md) | LangChain, BM25, reciprocal rank fusion, reranking |
| 4 | [LangGraph tutor and safeguards](04_langgraph_agent_safeguards.md) | LangGraph, tool calling, sandboxing, auth, budgets |
| 5 | [Evaluation and tracing](05_evaluation_tracing.md) | Ragas, retrieval metrics, Langfuse |
| 6 | [Docker, CI, and Azure](06_docker_ci_azure.md) | Container images, CI, OIDC, Azure Container Apps |
