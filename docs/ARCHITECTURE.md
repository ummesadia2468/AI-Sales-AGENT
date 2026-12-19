# Architecture

## Component Boundaries

The backend owns secrets, authorization, database access, crawl orchestration,
and AI orchestration. The public widget and React dashboard are browser clients
and must receive only public configuration.

```text
Widget / Dashboard
        |
        v
FastAPI API
        |
        +--> Auth -> Supabase Auth / JWT verification
        |
        +--> Sales Conversation Engine
                 |
                 +--> RAG Retriever -> ChromaDB / compatible vector store
                 +--> Ollama Client -> detected local model
                 +--> Product Catalogue -> verified TShop facts
        |
        +--> Lead Service -> Supabase PostgreSQL
        |
        +--> Crawl Jobs -> Texitech / TShop source pages
```

## Data Flow

1. Public widget sends a validated chat request.
2. Backend creates or loads conversation context.
3. Sales engine identifies requirement and intent.
4. RAG retrieves grounded company/service chunks.
5. Catalogue search retrieves verified product facts.
6. Ollama generates a response from approved context only.
7. Response includes source references and freshness status.
8. Customer consent is required before lead persistence.
9. Existing Texitech inquiry mechanism is used for genuine sales inquiries.

## Security Boundary

Supabase service-role credentials exist only in backend environment variables.
The public widget receives no database credentials. Dashboard authentication
must verify backend authorization on every protected endpoint.

