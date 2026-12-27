"""Auto-instrument a LangChain chain: no span code in the application at all."""

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from openinference.instrumentation.langchain import LangChainInstrumentor
from phoenix.otel import register

tracer_provider = register(
    project_name="atlas-langchain",
    endpoint="http://localhost:8490/v1/traces",
    batch=True,
    verbose=False,
)
LangChainInstrumentor().instrument(tracer_provider=tracer_provider)

# Stand-in for get_chat_model(): replies are scripted, usage is reported.
model = GenericFakeChatModel(
    messages=iter(
        [
            AIMessage(
                content="Rotate API keys every 90 days [1].",
                usage_metadata={
                    "input_tokens": 412,
                    "output_tokens": 11,
                    "total_tokens": 423,
                },
                response_metadata={"model_name": "gpt-5.4-mini"},
            )
        ]
    )
)
prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "Answer from the context and cite it.\n\n{context}"),
        ("human", "{question}"),
    ]
)
chain = prompt | model | StrOutputParser()

print(chain.invoke({"context": "[1] Keys ...", "question": "How often rotate keys?"}))
tracer_provider.force_flush()
