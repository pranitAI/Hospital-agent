from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from pinecone import Pinecone, ServerlessSpec
from dotenv import load_dotenv
import os
import time

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = "hospital-agent"

# Initialize Pinecone
pc = Pinecone(api_key=PINECONE_API_KEY)

# Create index if not exists
if INDEX_NAME not in [i.name for i in pc.list_indexes()]:
    pc.create_index(
        name=INDEX_NAME,
        dimension=1536,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )
    time.sleep(5)

index = pc.Index(INDEX_NAME)

# Initialize embeddings
embeddings = OpenAIEmbeddings(
    openai_api_base=OPENROUTER_BASE_URL,
    openai_api_key=OPENROUTER_API_KEY,
    model="openai/text-embedding-3-small"
)

# Initialize LLM
llm = ChatOpenAI(
    openai_api_base=OPENROUTER_BASE_URL,
    openai_api_key=OPENROUTER_API_KEY,
    model_name="arcee-ai/trinity-mini:free"
)

# Load hospital knowledge base
def load_knowledge_base():
    loader = TextLoader("knowledge_base/hospital_info.txt", encoding="utf-8")
    documents = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    chunks = splitter.split_documents(documents)
    texts = [chunk.page_content for chunk in chunks]
    embeddings_list = embeddings.embed_documents(texts)

    vectors = []
    for i, (text, embedding) in enumerate(zip(texts, embeddings_list)):
        vectors.append({
            "id": f"hospital_{i}",
            "values": embedding,
            "metadata": {"text": text}
        })

    batch_size = 100
    for i in range(0, len(vectors), batch_size):
        batch = vectors[i:i+batch_size]
        index.upsert(vectors=batch)

    print(f"✅ Knowledge base loaded! {len(chunks)} chunks stored.")
    return len(chunks)

# Get AI response
def get_response(question: str, patient_name: str = "Patient", channel: str = "website"):
    question_embedding = embeddings.embed_query(question)

    results = index.query(
        vector=question_embedding,
        top_k=3,
        include_metadata=True
    )

    context = "\n".join([match.metadata["text"] for match in results.matches])

    messages = [
        SystemMessage(content=f"""You are a helpful AI assistant for City Care Hospital in Pune.
You are talking to {patient_name} via {channel}.

Your job is to:
1. Answer questions about the hospital, doctors, services and timings
2. Help patients book appointments
3. Collect patient details when needed
4. Be friendly, professional and empathetic

When patient wants to book appointment, collect:
- Their name
- Phone number
- Which doctor or department they need
- Preferred date and time

Always respond in a warm, professional manner.
If you cannot answer something, ask them to call +91-9876543210.

Hospital Information:
{context}"""),
        HumanMessage(content=question)
    ]

    response = llm.invoke(messages)
    return response.content

# Check if knowledge base is already loaded
def is_knowledge_base_loaded():
    try:
        stats = index.describe_index_stats()
        return stats.total_vector_count > 0
    except:
        return False