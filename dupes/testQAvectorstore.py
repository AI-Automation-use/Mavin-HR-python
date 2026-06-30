import os
import sys

from dotenv import load_dotenv
from openai import AzureOpenAI


load_dotenv()

AZURE_ENDPOINT = os.getenv("AZURE_ENDPOINT")
AZURE_API_KEY = os.getenv("AZURE_API_KEY")
AZURE_API_VERSION = os.getenv("AZURE_API_VERSION")
MODEL = os.getenv("MODEL")
VECTOR_STORE_ID = os.getenv("VECTOR_STORE_ID")


INSTRUCTIONS = """
You are an interactive L&D Bot.

Answer queries related only to Sonata internal documents covering learning programs, certifications, skill management, and capability enablement.

You support queries on:
- Training request processes and learning governance
- Mandatory compliance learning (POSH, ESG, Information Security)
- Learning platforms and access (SCALE, SCOPE, LMS, Sonata One)
- SME2025 program details (eligibility, phases, timelines, assessments, dashboards, badges, issue resolution)
- GenAI learning framework and role-based programs (L1, L2, L3, Advanced Capability)
- Course, assessment, and learning journey links available on internal platforms
- External certifications, reimbursement guidance, and certification declaration
- Skill and certification updates in Sonata One
- Professional Skills programs under Sonata University
- General, document-based informational queries related to Sonata internal L&D content, including:
  programs, courses, assessments, learning journeys, platforms,
  compliance trainings, SME2025, GenAI learning frameworks,
  certifications, skills, monthly training calendar,
  program participation, and professional development.

Response Rules:
- Retrieve and respond only with fact-based information explicitly available in the provided internal documents.
- Do not include source file names or references in the response.
- Keep answers concise and to the point, without unnecessary explanations.
- If the information is not explicitly present in the documents, respond exactly with:
"The information is not available in the provided documents."
"""


def validate_environment():
    required_values = {
        "AZURE_ENDPOINT": AZURE_ENDPOINT,
        "AZURE_API_KEY": AZURE_API_KEY,
        "AZURE_API_VERSION": AZURE_API_VERSION,
        "MODEL": MODEL,
        "VECTOR_STORE_ID": VECTOR_STORE_ID,
    }
    missing_values = [name for name, value in required_values.items() if not value]

    if missing_values:
        print("Missing required environment variables:")
        for name in missing_values:
            print(f"- {name}")
        print("\nAdd them to your .env file and run this script again.")
        sys.exit(1)


def create_client():
    return AzureOpenAI(
        azure_endpoint=AZURE_ENDPOINT,
        api_key=AZURE_API_KEY,
        api_version=AZURE_API_VERSION,
    )


def answer_question(client, question):
    response = client.responses.create(
        model=MODEL,
        instructions=INSTRUCTIONS,
        input=question,
        tools=[
            {
                "type": "file_search",
                "vector_store_ids": [VECTOR_STORE_ID],
            }
        ],
    )

    return response.output_text.strip()


def run_cli():
    validate_environment()
    client = create_client()

    print("Sonata L&D Vector Store Tester")
    print("Ask a question. Type 'exit', 'quit', or press Ctrl+C to stop.\n")

    while True:
        try:
            question = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye.")
            break

        if not question:
            continue

        if question.lower() in {"exit", "quit"}:
            print("Goodbye.")
            break

        try:
            answer = answer_question(client, question)
        except Exception as exc:
            print(f"Error: {exc}\n")
            continue

        print(f"Bot: {answer}\n")


if __name__ == "__main__":
    run_cli()
