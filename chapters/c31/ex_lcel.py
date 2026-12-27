from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from tests.fakes import scripted

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "You are Atlas. Answer in one sentence."),
        ("human", "{question}"),
    ]
)
model = scripted(
    "PM2.5 is fine particulate matter under 2.5 micrometers across.",
    "Pulse tracks five cities.",
    "Dharan is in Koshi Province.",
)
chain = prompt | model | StrOutputParser()

print(type(chain).__name__, "->", [type(s).__name__ for s in chain.steps])
print(chain.invoke({"question": "What is PM2.5?"}))
print(chain.batch([{"question": "How many cities?"}], config={"max_concurrency": 1}))
for token in chain.stream({"question": "Where is Dharan?"}):
    print(token, end="|")
print()
print(chain.get_input_jsonschema()["required"])
