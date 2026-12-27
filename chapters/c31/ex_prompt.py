from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "You are Atlas, the Pulse Labs assistant. Answer in {style}."),
        MessagesPlaceholder("history", optional=True),
        ("human", "{question}"),
    ]
)
print(prompt.input_variables)
value = prompt.invoke({"style": "one sentence", "question": "What is PM2.5?"})
for message in value.to_messages():
    print(f"{message.type:>6}: {message.content}")
