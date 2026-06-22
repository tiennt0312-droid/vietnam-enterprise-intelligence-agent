# Architecture

```mermaid
flowchart LR
    U[Analyst] --> UI[Streamlit]
    UI --> API[FastAPI]
    API --> S[Service layer]
    S --> R[Repositories]
    R --> PG[(PostgreSQL)]
    R --> V[(pgvector)]
    WEB[Public web + news RSS] --> ETL[ETL pipeline]
    ETL --> PG
    ETL --> EMB[OpenAI embeddings]
    EMB --> V
    V --> LG[LangGraph RAG agent]
    PG --> LG
    LG --> API
    OAI[OpenAI API] --> LG
```

## Data lineage

Every company and article retains its origin URL. Each vector chunk links back to a company or article and stores source metadata. Generated analysis is instructed to separate evidence from inference and degrade safely when the OpenAI key is absent.

