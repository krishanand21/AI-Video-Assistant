#Actionableitems , decision , questions 

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
import os 


def get_llm():
    return ChatOpenAI(model="gpt-4o-mini",openai_api_key = os.getenv("OPENAI_API_KEY"),temperature=0.2)



def build_chain(system_prompt : str):
    llm = get_llm()
    return (
        RunnablePassthrough() | RunnableLambda(lambda x : {"text" : x}) |ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human","{text}"),
    ]) | llm |StrOutputParser()
    )

def extract_action_items(transcript:str)->str:
    chain = build_chain(
         "You are an expert content analyst. Identify all tasks, recommendations "
"for follow-up, and concrete actions suggested or committed to in the text. "
"This may be a YouTube commentary rather than a formal meeting. "
"Include an action only when the speaker proposes or commits to doing something. "
"Do not invent tasks. Include owner and deadline when available. "
"If none exist, say 'No action items found.'"
    )

    return chain.invoke(transcript)


def extract_key_decisions(transcript: str) -> str:
    chain = build_chain(
        "You are an expert content analyst. Identify explicit decisions, conclusions, "
"and firm positions stated in the transcript. This may be commentary rather "
"than a formal meeting. Distinguish a speaker's conclusions from decisions "
"made by companies discussed in the video. Do not invent decisions. "
"If none exist, say 'No key decisions found.'"
    )
    return chain.invoke(transcript)


def extract_questions(transcript: str) -> str:
    chain = build_chain(
        "You are an expert content analyst. Identify questions that remain unresolved, "
"uncertainties, and issues requiring further investigation. Include questions "
"that are implied by the discussion only when clearly supported by the text. "
"Do not invent questions. If none exist, say 'No open questions found.'"
    )
    return chain.invoke(transcript)