from typing import Annotated, TypedDict
from uuid import UUID

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from sqlalchemy.orm import Session

from src.core.config import get_settings
from src.repositories.vector import VectorRepository
from src.schemas import ChatResponse, Citation
from src.services.embeddings import EmbeddingService


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    company_id: UUID | None
    context: str
    citations: list[dict]


class EnterpriseAgent:
    def __init__(self, db: Session):
        self.settings = get_settings()
        self.vectors = VectorRepository(db)
        self.embeddings = EmbeddingService()
        self.graph = self._build_graph()

    def _retrieve(self, state: AgentState) -> dict:
        question = str(state["messages"][-1].content)
        chunks = self.vectors.similarity_search(
            self.embeddings.embed(question), state.get("company_id"), limit=6
        )
        citations = [
            {"label": chunk.metadata_.get("title", "Enterprise source"), "url": chunk.metadata_.get("url")}
            for chunk in chunks
        ]
        return {"context": "\n\n".join(chunk.content for chunk in chunks), "citations": citations}

    def _answer(self, state: AgentState) -> dict:
        question = str(state["messages"][-1].content)
        context = state.get("context", "")
        if not context:
            answer = "I could not find indexed evidence for that question. Run the ETL pipeline or broaden the company selection."
        elif self.settings.has_openai:
            llm = ChatOpenAI(api_key=self.settings.openai_api_key, model=self.settings.openai_model, temperature=0)
            response = llm.invoke(
                [
                    SystemMessage(content="Answer as an enterprise intelligence analyst. Use only the retrieved context, cite source numbers like [1], distinguish facts from inference, and do not invent financial data."),
                    HumanMessage(content=f"Context:\n{context}\n\nQuestion: {question}"),
                ]
            )
            answer = str(response.content)
        else:
            answer = f"OpenAI is not configured. Relevant indexed evidence:\n\n{context[:2500]}"
        return {"messages": [AIMessage(content=answer)]}

    def _build_graph(self):
        graph = StateGraph(AgentState)
        graph.add_node("retrieve", self._retrieve)
        graph.add_node("answer", self._answer)
        graph.set_entry_point("retrieve")
        graph.add_edge("retrieve", "answer")
        graph.add_edge("answer", END)
        return graph.compile()

    def ask(self, message: str, company_id: UUID | None = None) -> ChatResponse:
        result = self.graph.invoke(
            {"messages": [HumanMessage(content=message)], "company_id": company_id, "context": "", "citations": []}
        )
        return ChatResponse(
            answer=str(result["messages"][-1].content),
            citations=[Citation(**item) for item in result.get("citations", [])],
            generated_by=self.settings.openai_model if self.settings.has_openai else "retrieval fallback",
        )

