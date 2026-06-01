# Open Source Landscape

VisoRAG sits in the multimodal RAG and document AI space.

Comparable project families:

- RAG frameworks: LlamaIndex, Haystack, LangChain, LangGraph.
- Multimodal/document retrieval: ColPali and ColQwen examples.
- Product/document assistants: Dify, Open WebUI, AnythingLLM, Flowise.
- Vector and search infrastructure: Qdrant, Chroma, Weaviate.
- API packaging: FastAPI-based AI services.

This repo intentionally keeps a narrower shape:

- Notebook provenance remains visible.
- Package extraction focuses on preserving the working VisoRAG v8 contract.
- CI uses static and mocked tests because default GitHub runners do not have the required CUDA/model environment.

Recommended GitHub topics:

`vision-rag`, `multimodal-rag`, `document-ai`, `document-question-answering`, `pdf-extraction`, `qwen2-vl`, `colqwen2`, `colpali`, `qdrant`, `fastapi`, `rag`.
