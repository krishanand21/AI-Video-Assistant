import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from core.vector_store import build_vector_store, load_vector_store, get_retriever
from core.transcriber import format_timestamp

from core.vector_store import load_vector_store_for_meeting

def get_llm():
    return ChatOpenAI(model="gpt-4o-mini",openai_api_key = os.getenv("OPENAI_API_KEY"),temperature=0.3)


def format_docs(docs):
    return "\n\n".join([doc.page_content for doc in docs])

def build_rag_chain(transcript:str):

    vector_store = build_vector_store(transcript)

    retriever = get_retriever(vector_store, k = 4)

    llm = get_llm()

    prompt = ChatPromptTemplate.from_messages(

        [(
            "system",
            """You are an expert meeting assistant. Answer the user's question 
based ONLY on the meeting transcript context provided below.

If the answer is not found in the context, say: 
"I could not find this information in the meeting transcript."

Always be concise and precise. If quoting someone, mention it clearly.

Context from meeting transcript:
{context}""",
        ),
        ("human", "{question}"),
    ]
    )

    #full LCEL Rag pipeline 

    rag_chain = (

        {"context" : retriever | RunnableLambda(format_docs),
         "question": RunnablePassthrough()
         }
         |prompt|llm|StrOutputParser()
    )

    return rag_chain


def load_rag_chain():
    vector_store = load_vector_store()
    retriever = get_retriever(vector_store)

    llm = get_llm()
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """You are an expert meeting assistant. Answer the user's question 
based ONLY on the meeting transcript context provided below.

If the answer is not found in the context, say: 
"I could not find this information in the meeting transcript."

Always be concise and precise. If quoting someone, mention it clearly.

Context from meeting transcript:
{context}""",
        ),
        ("human", "{question}"),
    ])

    rag_chain = (
        {
            "context":  retriever | RunnableLambda(format_docs),
            "question": RunnablePassthrough(),
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    return rag_chain


def ask_question(rag_chain, question:str) -> str:
    return rag_chain.invoke(question)


def _youtube_timestamp_url(source_url: str, seconds: float) -> str:
    """Return the source URL with its start time set to the citation position."""
    parts = urlsplit(source_url)
    query = [(key, value) for key, value in parse_qsl(parts.query) if key.lower() not in {"t", "start"}]
    query.append(("t", str(max(0, int(seconds)))))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))

def format_docs_with_timestamps(docs):
    """Provide transcript context with exact timestamp citations for the LLM."""
    formatted_chunks = []
    for doc in docs:
        start = doc.metadata.get("start_time")
        end = doc.metadata.get("end_time")
        if start is None or end is None:
            citation = "[timestamp unavailable]"
        else:
            label = f"[{format_timestamp(start)} - {format_timestamp(end)}]"
            source_url = doc.metadata.get("source_url")
            if source_url:
                citation = f"{label}({_youtube_timestamp_url(source_url, start)})"
            else:
                citation = label
        formatted_chunks.append(f"Citation: {citation}\nTranscript: {doc.page_content}")
    return "\n\n".join(formatted_chunks)

def build_rag_chain_with_citations(vector_store):
    retriever = get_retriever(vector_store, k=4)
    llm = get_llm()

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """You are an expert meeting assistant. Answer the user's question based ONLY on the meeting transcript context provided below.

CRITICAL INSTRUCTION:
For every factual point, include the exact Citation supplied with its supporting context chunk. Copy the citation exactly, including its link when present. Never write [N/A] or invent a timestamp. If a context chunk says [timestamp unavailable], do not present it as a timestamp citation.

If the answer is not found in the context, say: "I could not find this information in the meeting transcript."

Context from meeting transcript:
{context}""",
        ),
        ("human", "{question}"),
    ])

    rag_chain = (
        {
            "context": retriever | RunnableLambda(format_docs_with_timestamps),
            "question": RunnablePassthrough(),
        }
        | prompt
        | llm
        | StrOutputParser()
    )
    return rag_chain

def load_meeting_rag_chain(
    meeting_id: str,
    transcript_version: int = 1
):
    vector_store = load_vector_store_for_meeting(
        meeting_id=meeting_id,
        transcript_version=transcript_version
    )

    return build_rag_chain_with_citations(vector_store)